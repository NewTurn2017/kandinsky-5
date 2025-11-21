"""
RunPod Serverless Handler for Kandinsky 5.0 Image-to-Video Model
"""
import os
import base64
import io
import tempfile
import traceback
from pathlib import Path
from typing import Dict, Any

import runpod
import torch
from PIL import Image

from kandinsky import get_I2V_pipeline

# Global variable to store the pipeline
pipeline = None


def load_pipeline():
    """Initialize the I2V pipeline on first run"""
    global pipeline

    if pipeline is not None:
        return pipeline

    print("Loading Kandinsky 5.0 I2V model...")

    # Set up device
    device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')

    device_map = {
        "dit": device,
        "vae": device,
        "text_embedder": device
    }

    # Initialize pipeline with config
    config_path = os.environ.get('CONFIG_PATH', './configs/k5_lite_i2v_5s_sft_sd.yaml')

    pipeline = get_I2V_pipeline(
        device_map=device_map,
        conf_path=config_path,
        cache_dir="./weights/",
        offload=False,  # Set to True if running low on VRAM
        quantized_qwen=True,  # Use quantized text encoder to save memory
    )

    print("Pipeline loaded successfully!")
    return pipeline


def decode_base64_image(base64_string: str) -> Image.Image:
    """Decode base64 string to PIL Image"""
    image_data = base64.b64decode(base64_string)
    image = Image.open(io.BytesIO(image_data))
    return image.convert('RGB')


def encode_video_to_base64(video_path: str) -> str:
    """Encode video file to base64 string"""
    with open(video_path, 'rb') as f:
        video_bytes = f.read()
    return base64.b64encode(video_bytes).decode('utf-8')


def handler(job: Dict[str, Any]) -> Dict[str, Any]:
    """
    RunPod serverless handler for I2V generation

    Expected input format:
    {
        "input": {
            "image": "base64_encoded_image_string",  # Required
            "prompt": "Description of the video",     # Required
            "time_length": 5,                         # Optional, default 5 seconds
            "seed": 42,                               # Optional, random if not provided
            "num_steps": 100,                         # Optional, default from config
            "guidance_weight": 5.0,                   # Optional, default from config
            "negative_prompt": "text"                 # Optional
        }
    }

    Returns:
    {
        "video": "base64_encoded_video_string",
        "seed": 42,
        "prompt": "expanded prompt used"
    }
    """
    try:
        # Get input data
        job_input = job.get("input", {})

        # Validate required inputs
        if "image" not in job_input:
            return {"error": "Missing required parameter: image"}

        if "prompt" not in job_input:
            return {"error": "Missing required parameter: prompt"}

        # Load pipeline if not already loaded
        pipe = load_pipeline()

        # Parse input parameters
        image_base64 = job_input["image"]
        prompt = job_input["prompt"]
        time_length = job_input.get("time_length", 5)
        seed = job_input.get("seed", None)
        num_steps = job_input.get("num_steps", None)
        guidance_weight = job_input.get("guidance_weight", None)
        negative_prompt = job_input.get("negative_prompt",
            "Static, 2D cartoon, cartoon, 2d animation, paintings, images, worst quality, low quality, ugly, deformed, walking backwards")

        # Validate parameters
        if not isinstance(time_length, int) or time_length not in [5, 10]:
            return {"error": "time_length must be 5 or 10 seconds"}

        # Decode input image
        print(f"Decoding input image...")
        input_image = decode_base64_image(image_base64)

        # Create temporary file for output
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp_file:
            output_path = tmp_file.name

        try:
            print(f"Generating video with prompt: '{prompt}'")
            print(f"Parameters: time_length={time_length}s, seed={seed}, num_steps={num_steps}")

            # Generate video
            result = pipe(
                text=prompt,
                image=input_image,
                time_length=time_length,
                seed=seed,
                num_steps=num_steps,
                guidance_weight=guidance_weight,
                negative_caption=negative_prompt,
                save_path=output_path,
                progress=True,
            )

            # Encode video to base64
            print("Encoding output video...")
            video_base64 = encode_video_to_base64(output_path)

            return {
                "video": video_base64,
                "seed": seed,
                "prompt": prompt,
                "time_length": time_length,
            }

        finally:
            # Clean up temporary file
            if os.path.exists(output_path):
                os.remove(output_path)

    except Exception as e:
        error_msg = f"Error during generation: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return {"error": error_msg}


if __name__ == "__main__":
    print("Starting RunPod Serverless Worker for Kandinsky 5.0 I2V...")
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    # Start the serverless worker
    runpod.serverless.start({"handler": handler})

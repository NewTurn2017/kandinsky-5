"""
Local testing script for RunPod handler
Run this to test the handler locally before deploying to RunPod
"""
import base64
import json
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from runpod_handler import handler


def load_image_as_base64(image_path: str) -> str:
    """Load image and convert to base64"""
    with open(image_path, 'rb') as f:
        image_data = f.read()
    return base64.b64encode(image_data).decode('utf-8')


def test_handler():
    """Test the handler with a sample image"""
    print("Testing RunPod handler locally...")

    # Check if test image exists
    test_image_path = "./assets/test_image.jpg"
    if not Path(test_image_path).exists():
        print(f"Error: Test image not found at {test_image_path}")
        print("Please provide a test image or update the path")
        return

    # Prepare test input
    print(f"Loading test image from {test_image_path}...")
    image_base64 = load_image_as_base64(test_image_path)

    test_job = {
        "input": {
            "image": image_base64,
            "prompt": "The bear plays balalaika slowly",
            "time_length": 5,
            "seed": 42,
            "num_steps": 50,  # Reduced for faster testing
            "guidance_weight": 5.0
        }
    }

    print("\nTest job input:")
    print(json.dumps({
        "input": {
            **test_job["input"],
            "image": f"<base64_image_{len(image_base64)}_bytes>"
        }
    }, indent=2))

    # Run handler
    print("\n" + "=" * 50)
    print("Running handler...")
    print("=" * 50 + "\n")

    result = handler(test_job)

    # Check result
    print("\n" + "=" * 50)
    print("Result:")
    print("=" * 50)

    if "error" in result:
        print(f"\nError occurred: {result['error']}")
        return False

    print(f"\nSuccess!")
    print(f"Seed: {result.get('seed')}")
    print(f"Time length: {result.get('time_length')}s")
    print(f"Video size: {len(result.get('video', ''))} bytes (base64)")

    # Save output video
    output_path = "./test_output.mp4"
    if "video" in result:
        video_data = base64.b64decode(result["video"])
        with open(output_path, "wb") as f:
            f.write(video_data)
        print(f"\nVideo saved to: {output_path}")

    return True


if __name__ == "__main__":
    try:
        success = test_handler()
        if success:
            print("\n✓ Test completed successfully!")
        else:
            print("\n✗ Test failed!")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

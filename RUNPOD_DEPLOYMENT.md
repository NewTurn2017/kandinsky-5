# RunPod Serverless Deployment Guide for Kandinsky 5.0 I2V

이 가이드는 Kandinsky 5.0 Image-to-Video 모델을 RunPod Serverless 환경에 배포하는 방법을 설명합니다.

## 목차
1. [사전 준비사항](#사전-준비사항)
2. [Docker 이미지 빌드](#docker-이미지-빌드)
3. [RunPod에 배포](#runpod에-배포)
4. [WebUI 사용](#webui-사용)
5. [API 사용 예제](#api-사용-예제)
6. [문제 해결](#문제-해결)

## 사전 준비사항

### 필수 요구사항
- RunPod 계정 (https://www.runpod.io/)
- Docker 설치 (https://www.docker.com/)
- Docker Hub 또는 다른 컨테이너 레지스트리 계정
- 최소 24GB VRAM을 가진 GPU (권장: A100, A6000, RTX 4090)

### 모델 다운로드
배포 전에 모델 가중치를 다운로드해야 합니다:

```bash
# Kandinsky 프로젝트 루트 디렉토리에서 실행
python download_models.py --models kandinskylab/Kandinsky-5.0-I2V-Lite-5s
```

## Docker 이미지 빌드

### 1. 프로젝트 준비
```bash
cd kandinsky-5
```

### 2. Docker 이미지 빌드
```bash
# 이미지 빌드 (시간이 오래 걸릴 수 있습니다)
docker build -f Dockerfile.runpod -t kandinsky-i2v-runpod:latest .
```

### 3. Docker 이미지 테스트 (선택사항)
로컬에서 테스트하려면:

```bash
# RunPod 로컬 API 서버로 테스트
docker run --gpus all -p 8000:8000 \
  -e RUNPOD_API_KEY=test \
  kandinsky-i2v-runpod:latest \
  python runpod_handler.py --rp_serve_api --rp_api_host=0.0.0.0 --rp_api_port=8000
```

테스트 요청:
```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "image": "BASE64_ENCODED_IMAGE",
      "prompt": "A cat walking towards the camera"
    }
  }'
```

### 4. Docker 이미지 푸시
```bash
# Docker Hub에 로그인
docker login

# 이미지에 태그 추가
docker tag kandinsky-i2v-runpod:latest YOUR_USERNAME/kandinsky-i2v-runpod:latest

# 이미지 푸시
docker push YOUR_USERNAME/kandinsky-i2v-runpod:latest
```

## RunPod에 배포

### 1. RunPod 콘솔 접속
1. https://www.runpod.io/ 에 로그인
2. 왼쪽 메뉴에서 "Serverless" 클릭

### 2. 새 템플릿 생성
1. "Templates" 탭으로 이동
2. "New Template" 클릭
3. 다음 정보 입력:
   - **Template Name**: Kandinsky 5.0 I2V
   - **Container Image**: `YOUR_USERNAME/kandinsky-i2v-runpod:latest`
   - **Container Disk**: 50 GB (모델 가중치용)
   - **Environment Variables** (선택사항):
     ```
     CONFIG_PATH=/app/configs/k5_lite_i2v_5s_sft_sd.yaml
     ```
4. "Save Template" 클릭

### 3. Endpoint 생성
1. "Endpoints" 탭으로 이동
2. "New Endpoint" 클릭
3. 다음 정보 입력:
   - **Endpoint Name**: kandinsky-i2v-endpoint
   - **Select Template**: 방금 생성한 템플릿 선택
   - **GPU Types**: A100 또는 A6000 선택 (최소 24GB VRAM)
   - **GPUs**: 1
   - **Max Workers**: 원하는 수 (예: 3)
   - **Idle Timeout**: 5 seconds (비용 절약)
   - **Flash Boot**: 활성화 (빠른 시작)
4. "Deploy" 클릭

### 4. Endpoint 정보 확인
배포가 완료되면:
- **Endpoint ID** 복사 (API 호출에 필요)
- **API Key** 확인 (RunPod 설정에서 확인 가능)

## WebUI 사용

### 1. WebUI 열기
```bash
# webui 디렉토리에서
cd webui
# 간단한 HTTP 서버 실행
python -m http.server 8080
```

브라우저에서 `http://localhost:8080` 접속

### 2. WebUI 설정
1. **Upload Image**: 변환할 이미지 업로드
2. **Prompt**: 원하는 비디오 동작 설명 입력
   - 예: "The bear plays balalaika slowly"
3. **Video Duration**: 5초 또는 10초 선택
4. **RunPod API Endpoint**:
   ```
   https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/runsync
   ```
5. **RunPod API Key**: RunPod API 키 입력
6. **Generate Video** 클릭

### 3. 결과 확인
- 생성이 완료되면 비디오가 자동으로 재생됩니다
- 비디오를 다운로드하려면 우클릭 > "동영상 저장"

## API 사용 예제

### Python 예제
```python
import requests
import base64
import json

def image_to_base64(image_path):
    with open(image_path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')

def generate_video(image_path, prompt, endpoint_id, api_key):
    url = f"https://api.runpod.ai/v2/{endpoint_id}/runsync"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    payload = {
        "input": {
            "image": image_to_base64(image_path),
            "prompt": prompt,
            "time_length": 5,
            "seed": 42,
            "num_steps": 100,
            "guidance_weight": 5.0
        }
    }

    response = requests.post(url, json=payload, headers=headers)
    result = response.json()

    if "error" in result:
        print(f"Error: {result['error']}")
        return None

    # Save video
    video_data = base64.b64decode(result["video"])
    with open("output.mp4", "wb") as f:
        f.write(video_data)

    print(f"Video saved! Seed: {result['seed']}")
    return result

# 사용 예제
endpoint_id = "YOUR_ENDPOINT_ID"
api_key = "YOUR_API_KEY"
image_path = "./test_image.jpg"
prompt = "A cat walking towards the camera"

result = generate_video(image_path, prompt, endpoint_id, api_key)
```

### cURL 예제
```bash
# 이미지를 base64로 변환
IMAGE_BASE64=$(base64 -w 0 test_image.jpg)

# API 요청
curl -X POST https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/runsync \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d "{
    \"input\": {
      \"image\": \"$IMAGE_BASE64\",
      \"prompt\": \"A cat walking towards the camera\",
      \"time_length\": 5,
      \"seed\": 42
    }
  }"
```

### JavaScript/Node.js 예제
```javascript
const fs = require('fs');
const axios = require('axios');

async function generateVideo(imagePath, prompt, endpointId, apiKey) {
    const imageBuffer = fs.readFileSync(imagePath);
    const imageBase64 = imageBuffer.toString('base64');

    const url = `https://api.runpod.ai/v2/${endpointId}/runsync`;

    try {
        const response = await axios.post(url, {
            input: {
                image: imageBase64,
                prompt: prompt,
                time_length: 5,
                seed: 42
            }
        }, {
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${apiKey}`
            }
        });

        const result = response.data;

        if (result.error) {
            console.error('Error:', result.error);
            return null;
        }

        // Save video
        const videoBuffer = Buffer.from(result.video, 'base64');
        fs.writeFileSync('output.mp4', videoBuffer);

        console.log('Video saved! Seed:', result.seed);
        return result;

    } catch (error) {
        console.error('Error:', error.message);
        return null;
    }
}

// 사용 예제
const endpointId = 'YOUR_ENDPOINT_ID';
const apiKey = 'YOUR_API_KEY';
const imagePath = './test_image.jpg';
const prompt = 'A cat walking towards the camera';

generateVideo(imagePath, prompt, endpointId, apiKey);
```

## 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `image` | string | ✅ | - | Base64로 인코딩된 입력 이미지 |
| `prompt` | string | ✅ | - | 비디오 생성을 위한 텍스트 프롬프트 |
| `time_length` | int | ❌ | 5 | 비디오 길이 (5 또는 10초) |
| `seed` | int | ❌ | random | 재현성을 위한 랜덤 시드 |
| `num_steps` | int | ❌ | 100 | 디퓨전 스텝 수 (높을수록 품질 향상) |
| `guidance_weight` | float | ❌ | 5.0 | CFG 가중치 (높을수록 프롬프트 준수도 증가) |
| `negative_prompt` | string | ❌ | (기본값) | 부정적 프롬프트 |

## 출력 형식

성공 응답:
```json
{
  "video": "BASE64_ENCODED_VIDEO",
  "seed": 42,
  "prompt": "expanded prompt text",
  "time_length": 5
}
```

에러 응답:
```json
{
  "error": "Error message description"
}
```

## 성능 및 비용 최적화

### GPU 선택
- **A100 (40GB/80GB)**: 최고 성능, 가장 빠른 생성 속도
- **A6000 (48GB)**: 균형잡힌 성능과 비용
- **RTX 4090 (24GB)**: 경제적이지만 약간 느림

### 비용 절감 팁
1. **Idle Timeout 설정**: Worker가 사용되지 않을 때 자동으로 중지되도록 설정
2. **Max Workers 조정**: 트래픽에 맞게 worker 수 조정
3. **Flash Boot 활성화**: 빠른 시작으로 대기 시간 감소
4. **Quantization 사용**: `quantized_qwen=True`로 메모리 사용량 감소

### 처리 시간
- 5초 비디오 (100 steps): 약 2-3분
- 10초 비디오 (100 steps): 약 4-5분

## 문제 해결

### 1. Out of Memory 에러
**문제**: CUDA out of memory 에러 발생

**해결방법**:
- `runpod_handler.py`에서 `offload=True` 설정
- 더 큰 VRAM을 가진 GPU 선택 (A100, A6000)
- `quantized_qwen=True` 확인

### 2. 모델 로딩 실패
**문제**: 모델 가중치를 찾을 수 없음

**해결방법**:
- Docker 빌드 시 모델이 포함되었는지 확인
- Container Disk 크기가 충분한지 확인 (최소 50GB)
- 모델 다운로드 스크립트 실행 확인

### 3. 느린 생성 속도
**문제**: 비디오 생성이 너무 오래 걸림

**해결방법**:
- `num_steps` 값을 줄임 (예: 50)
- Flash Attention 사용 확인
- 더 빠른 GPU 선택

### 4. API 요청 타임아웃
**문제**: API 요청이 타임아웃됨

**해결방법**:
- `/runsync` 대신 `/run` 엔드포인트 사용 (비동기 처리)
- 클라이언트 타임아웃 값 증가
- Webhook을 사용하여 완료 알림 받기

### 5. 이미지 업로드 에러
**문제**: Base64 인코딩 에러

**해결방법**:
- 이미지 크기가 너무 크지 않은지 확인 (최대 10MB 권장)
- Base64 인코딩 시 data URL prefix 제거
- 이미지 포맷이 지원되는지 확인 (JPEG, PNG)

## 추가 리소스

- [RunPod 문서](https://docs.runpod.io/)
- [Kandinsky 5.0 GitHub](https://github.com/kandinskylab/kandinsky-5)
- [RunPod Python SDK](https://github.com/runpod/runpod-python)

## 라이선스

이 프로젝트는 원본 Kandinsky 5.0 프로젝트의 라이선스를 따릅니다.

## 지원

문제가 있거나 질문이 있으시면:
1. GitHub Issues에 문제 보고
2. RunPod Discord 커뮤니티 참여
3. Kandinsky Lab 문서 확인

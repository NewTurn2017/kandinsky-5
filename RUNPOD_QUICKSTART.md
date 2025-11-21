# RunPod Serverless - 빠른 시작 가이드

Kandinsky 5.0 Image-to-Video 모델을 RunPod에 배포하는 간단한 가이드입니다.

## 5분 만에 배포하기

### 1. 모델 다운로드
```bash
python download_models.py --models kandinskylab/Kandinsky-5.0-I2V-Lite-5s
```

### 2. Docker 이미지 빌드 및 푸시
```bash
# 빌드
docker build -f Dockerfile.runpod -t kandinsky-i2v-runpod:latest .

# 태그
docker tag kandinsky-i2v-runpod:latest YOUR_USERNAME/kandinsky-i2v-runpod:latest

# 푸시
docker push YOUR_USERNAME/kandinsky-i2v-runpod:latest
```

### 3. RunPod에서 배포
1. https://www.runpod.io/console/serverless 접속
2. **Templates** → **New Template**
   - Image: `YOUR_USERNAME/kandinsky-i2v-runpod:latest`
   - Container Disk: 50GB
3. **Endpoints** → **New Endpoint**
   - 템플릿 선택
   - GPU: A100 또는 A6000
   - Workers: 1-3개
4. **Deploy** 클릭

### 4. 테스트
```python
import requests
import base64

def generate_video(image_path, prompt):
    with open(image_path, 'rb') as f:
        image_b64 = base64.b64encode(f.read()).decode()

    response = requests.post(
        "https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/runsync",
        headers={
            "Authorization": "Bearer YOUR_API_KEY",
            "Content-Type": "application/json"
        },
        json={
            "input": {
                "image": image_b64,
                "prompt": prompt,
                "time_length": 5
            }
        }
    )

    result = response.json()

    # 비디오 저장
    with open("output.mp4", "wb") as f:
        f.write(base64.b64decode(result["video"]))

# 사용
generate_video("test.jpg", "A cat walking towards the camera")
```

## WebUI 사용

```bash
cd webui
python -m http.server 8080
```

브라우저에서 `http://localhost:8080` 열기

## 로컬 테스트

```bash
# 핸들러 테스트
python test_runpod_local.py

# Docker로 테스트
docker run --gpus all -p 8000:8000 \
  kandinsky-i2v-runpod:latest \
  python runpod_handler.py --rp_serve_api --rp_api_host=0.0.0.0
```

## 주요 파일

- `runpod_handler.py` - RunPod 핸들러
- `Dockerfile.runpod` - Docker 이미지 정의
- `webui/index.html` - 웹 인터페이스
- `RUNPOD_DEPLOYMENT.md` - 상세 문서

## 문제 해결

### Out of Memory
→ `runpod_handler.py`에서 `offload=True` 설정

### 느린 생성
→ `num_steps` 값 줄이기 (예: 50)

### API 타임아웃
→ `/run` 엔드포인트 사용 (비동기)

## 추가 정보

전체 문서: [RUNPOD_DEPLOYMENT.md](./RUNPOD_DEPLOYMENT.md)

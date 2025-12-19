import torch

print(f"PyTorch 버전: {torch.__version__}")
print(f"CUDA 사용 가능 여부: {torch.cuda.is_available()}")
print(f"GPU 장치 이름: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else '없음'}")
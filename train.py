import time
from ultralytics import YOLO

# 윈도우에서 멀티프로세싱(workers)을 쓰려면 이 구문이 필수입니다.
if __name__ == '__main__':
    
    # 1. 모델 불러오기 (가장 가벼운 버전인 nano 버전 사용)
    model = YOLO('yolo11n.pt')

    print("🚀 RTX 5070 Ti로 고속 학습을 시작합니다...")
    
    # 2. 시작 시간 기록
    start_time = time.time()
    start_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))
    print(f"▶ 시작 시간: {start_str}")

    # 3. 학습 시작 (최적화 옵션 추가)
    # results 변수에 학습 결과를 받으면 나중에 분석하기 좋습니다.
    results = model.train(
        data='data.yaml',   # 데이터셋 설정 파일
        epochs=300,         # 공부 횟수
        imgsz=640,          # 이미지 크기
        
        # [속도 향상 옵션]
        device=0,           # 0번 GPU (5070 Ti) 강제 사용
        batch=8,           # 한 번에 64장씩 처리 (메모리 에러 나면 32로 줄이세요)
        workers=8,          # 데이터 로딩 일꾼 8명 (CPU 코어 활용)
        exist_ok=True,
        amp=False,   # <-- 정밀도 고정 (필수)
        cache=True,         # 이미지를 RAM에 캐싱하여 속도 극대화
        name='lineage_v11_4', # 결과 파일이 저장될 폴더 이름 지정 (관리하기 편함)
        mosaic=1.0,      # 4장을 합쳐서 위치를 섞음 (필수!)
        translate=0.1,   # 이미지를 상하좌우로 10% 정도 움직임
        scale=0.5,       # 이미지를 확대/축소해서 크기 변화를 줌
        fliplr=0.5       # (캐릭터 좌우 대칭이 가능하다면) 좌우 반전 50% 확률
    )

    # 4. 종료 시간 기록 및 계산
    end_time = time.time()
    duration = end_time - start_time
    
    # 분, 초로 변환
    minutes = int(duration // 60)
    seconds = int(duration % 60)

    print("-" * 50)
    print(f"✅ 학습 완료!")
    print(f"▶ 시작 시간: {start_str}")
    print(f"▶ 종료 시간: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time))}")
    print(f"⏱️ 총 소요 시간: {minutes}분 {seconds}초")
    print("-" * 50)
import time
import os  # [필수] 경로 계산을 위해 추가
from ultralytics import YOLO

if __name__ == '__main__':
    # ======================================================
    # [경로 설정] 폴더 구조가 바뀌어도 안전하게 찾는 방법
    # ======================================================
    # 1. 현재 파일(train.py)의 위치
    CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))

    # 2. 프로젝트 루트 폴더 (tools 폴더의 상위 폴더인 aiTrain2)
    #    만약 train.py가 루트에 있다면 이 줄은 BASE_DIR = CURRENT_FILE_PATH 로 바꾸면 됩니다.
    BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)

    # 3. data.yaml 파일의 절대 경로 생성
    #    (사용자님 말씀대로 dataset 폴더 바로 안에 있다고 가정)
    DATA_PATH = os.path.join(BASE_DIR, 'dataset', 'data.yaml')

    # 만약 dataset/processed 안에 있다면 아래 주석을 풀고 위를 주석처리하세요
    # DATA_PATH = os.path.join(BASE_DIR, 'dataset', 'processed', 'data.yaml')

    # ======================================================

    # 1. 모델 불러오기
    model = YOLO('yolo11n.pt')

    print("🚀 RTX 5070 Ti로 고속 학습을 시작합니다...")

    # 2. 시작 시간 기록
    start_time = time.time()
    start_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))
    print(f"▶ 시작 시간: {start_str}")

    # 3. 학습 시작
    results = model.train(
        # [수정된 부분 1] 위에서 계산한 절대 경로 사용
        data=DATA_PATH,

        # [수정된 부분 2] 결과 저장 위치 지정
        # project를 지정하지 않으면 tools/runs/detect/... 에 생겨서 지저분해집니다.
        # 루트 폴더의 runs/detect 폴더에 저장되도록 설정합니다.
        project=os.path.join(BASE_DIR, 'runs', 'detect'),
        name='lineage_v11_4',  # 프로젝트 내의 폴더 이름

        epochs=300,
        imgsz=640,
        device=0,
        batch=8,
        workers=8,
        exist_ok=True,
        amp=False,
        cache=True,
        mosaic=1.0,
        translate=0.1,
        scale=0.5,
        fliplr=0.5
    )

    # 4. 종료 시간 기록 및 계산
    end_time = time.time()
    duration = end_time - start_time
    minutes = int(duration // 60)
    seconds = int(duration % 60)

    print("-" * 50)
    print(f"✅ 학습 완료!")
    print(f"▶ 시작 시간: {start_str}")
    print(f"▶ 종료 시간: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time))}")
    print(f"⏱️ 총 소요 시간: {minutes}분 {seconds}초")
    print("-" * 50)
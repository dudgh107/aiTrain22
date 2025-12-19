import numpy as np
from ultralytics import YOLO
import cv2
import mss
import pygetwindow as gw
import time

# ==========================================
# [설정] 게임 창 제목을 여기에 정확히 적어주세요
# target_title = "미디어 플레이어"  # 예: "Lineage", "리니지" 등
target_title = "Lineage"  # 예: "Lineage", "리니지" 등
#target_title = "미디어 플레이어"  # 예: "Lineage", "리니지" 등
# ==========================================

model = YOLO('runs/detect/lineage_v11/weights/best.pt') 

print(f"'{target_title}' 창을 찾는 중...")

try:
    # 게임 창 찾기
    game_window = gw.getWindowsWithTitle(target_title)[0]
    print(f"게임 창 발견! 위치: {game_window.left}, {game_window.top} 크기: {game_window.width}x{game_window.height}")
except IndexError:
    print(f"오류: '{target_title}' 게임 창을 못 찾았어요. 게임을 켜두셨나요?")
    exit()

with mss.mss() as sct:
    while True:
        # 게임 창이 이동했을 수도 있으니 계속 위치 업데이트 (선택사항)
        # 속도를 위해 위치 고정이라면 while문 밖으로 빼도 됩니다.
        if game_window.isActive == False:
             # 창이 최소화되면 캡처가 안될 수 있음
             pass

        # 캡처 영역 설정 (창의 위치와 크기 그대로 가져옴)
        monitor = {
            "top": game_window.top, 
            "left": game_window.left, 
            "width": game_window.width, 
            "height": game_window.height
        }

        # 캡처 및 변환
        img_array = np.array(sct.grab(monitor))
        frame = cv2.cvtColor(img_array, cv2.COLOR_BGRA2BGR)

        # AI 탐지
        results = model.track(frame, persist=True, conf=0.5, verbose=False)
        annotated_frame = results[0].plot()

        # 결과 보여주기
        cv2.imshow('Lineage AI Test', annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cv2.destroyAllWindows()
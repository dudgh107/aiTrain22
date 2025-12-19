import cv2
import numpy as np
import pydirectinput
import pygetwindow as gw
import win32gui
import win32con
import time
import os
from PIL import ImageGrab
from ultralytics import YOLO
import logging

# ================= 사용자 설정 구간 =================
WINDOW_TITLE = "Lineage"           # 게임 창 제목

# [수정] 맨 앞 '/' 제거 (상대경로) 및 오타 수정 ('dumgeon' -> 'dungeon')
# 만약 사용자님 폴더명이 진짜로 'dumgeon'이라면 다시 바꾸셔도 됩니다.
TEMPLATE_PATH = 'mapImage/dumgeon/mine.png' 

MODEL_PATH = 'runs/detect/lineage_v11/weights/best.pt' 
TARGET_CLASS = ["halpas doll", "reddopel"] 
CONF_THRESHOLD = 0.7 
LOCATION_CONFIDENCE = 0.8 
ATTACK_COOLDOWN = 1.5 
# ===================================================

# 1. 로깅 기본 설정
logging.basicConfig(
    filename='detection_log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
print("로그 시스템이 시작되었습니다. detection_log.txt에 저장됩니다.")

# 2. 모델 로드
if not os.path.exists(MODEL_PATH):
    print(f"오류: 모델 파일({MODEL_PATH})이 없습니다.")
    exit()
    
print("AI 모델 로딩 중...", end='\r')
try:
    model = YOLO(MODEL_PATH)
    print("AI 모델 로딩 완료!      ")
except Exception as e:
    print(f"\n[Error] 모델 로딩 실패: {e}")
    exit()

# 전역 변수
last_attack_time = 0

def bring_window_to_front(hwnd):
    """게임을 맨 앞으로 가져오는 함수"""
    try:
        if win32gui.IsIconic(hwnd): 
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False

def check_location(game_window):
    """사냥터인지 확인하는 함수"""
    try:
        win_x, win_y = game_window.left, game_window.top
        
        roi_x1 = win_x + 1165 
        roi_y1 = win_y + 235
        roi_x2 = roi_x1 + 128
        roi_y2 = roi_y1 + 25
        
        # 화면 캡처
        screen = ImageGrab.grab(bbox=(roi_x1, roi_y1, roi_x2, roi_y2))
        roi = np.array(screen)
        roi = cv2.cvtColor(roi, cv2.COLOR_RGB2BGR)
        
        # [방어 코드] 템플릿 파일 존재 확인
        if not os.path.exists(TEMPLATE_PATH):
            # 파일이 없으면 에러 내지 말고 False 반환 (화면엔 보여줌)
            print(f"파일없음:")
            return False, roi 
            
        template = cv2.imread(TEMPLATE_PATH)
        
        # [방어 코드] 이미지가 깨졌거나 로드 실패 시
        if template is None:
            return False, roi

        res = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
        
        if max_val >= LOCATION_CONFIDENCE:
            return True, roi 
        else:
            return False, roi
            
    except Exception as e:
        print(f"위치 체크 에러: {e}")
        return False, None

def run_bot_loop():
    global last_attack_time
    
    print("=== 자동 사냥 시작 (종료: q) ===")
    
    while True:
        try:
            # 1. 게임 창 찾기
            windows = gw.getWindowsWithTitle(WINDOW_TITLE)
            if not windows:
                print("게임 창을 찾을 수 없습니다.", end='\r')
                time.sleep(2)
                continue
                
            game_window = windows[0]
            hwnd = game_window._hWnd 

            # 2. 사냥터 확인
            is_dungeon, loc_img = check_location(game_window)
            
            # 디버깅: 사냥터 인식 화면 보여주기
            if loc_img is not None:
                cv2.imshow("Location Check", loc_img)

            if not is_dungeon:
                print(f"[{time.strftime('%H:%M:%S')}] 대기 중... (사냥터 아님)", end='\r')
                if cv2.waitKey(1) & 0xFF == ord('q'): break
                time.sleep(1)
                continue

            # ================= [사냥터 진입 성공] =================
            
            # 3. 전체 화면 캡처
            win_x, win_y = game_window.left, game_window.top
            win_w, win_h = game_window.width, game_window.height
            
            screen_bbox = (win_x, win_y, win_x + win_w, win_y + win_h)
            screen = ImageGrab.grab(bbox=screen_bbox)
            frame = np.array(screen)
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            # 4. YOLO 추론
            results = model(frame, verbose=False)
            
            target_found = False
            
            # 5. 결과 분석 및 그리기
            for result in results:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    name = model.names[cls_id]
                    
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    # 박스 그리기
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, f"{name} {conf:.2f}", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

                    # [수정됨] 로그 기록 로직
                    if conf > 0.5:
                        log_msg = f"객체: {name}, 정확도: {conf:.2f}, 좌표: ({x1}, {y1})"
                        logging.info(log_msg)  # <--- 파일 저장 코드 추가됨
                        print(f"🎯 타겟 발견: {name} ({conf:.2f})")
                        # print(f"[디텍로그] {log_msg}") # 너무 시끄러우면 주석 처리

                    # 공격 조건 확인
                    if name in TARGET_CLASS and conf >= CONF_THRESHOLD:
                        target_found = True
                        print(f"🎯 타겟 발견: {name} ({conf:.2f})")
            
            # 6. 공격 실행 (쿨타임 체크)
            current_time = time.time()
            if target_found:
                if (current_time - last_attack_time > ATTACK_COOLDOWN):
                    print(f"\n🔥 [공격] F7 사용! ({time.strftime('%H:%M:%S')})")
                    
                    bring_window_to_front(hwnd)
                    time.sleep(0.01)
                    pydirectinput.press('f7')
                    
                    last_attack_time = current_time
                else:
                    print(f"⚔️ 쿨타임 대기 중...", end='\r')
            else:
                print(f"👀 적 탐색 중...", end='\r')

            # 7. 모니터링 창 띄우기
            cv2.imshow("AI Vision", cv2.resize(frame, (960, 540)))

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        except Exception as e:
            print(f"\n에러 발생: {e}")
            time.sleep(1)

    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_bot_loop()
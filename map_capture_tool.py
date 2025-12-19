import cv2
import numpy as np
import pyautogui
import pygetwindow as gw
import os
import time

# ================= 설정 구간 =================
GAME_WINDOW_TITLE = "Lineage"  # 게임 창 제목 (정확히 입력하세요)
SAVE_FOLDER = "map_images/new_captures" # 저장할 폴더
# ============================================

def create_folder(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)

def main():
    create_folder(SAVE_FOLDER)
    print(f"=== 맵 데이터 수집기 시작 ===")
    print(f"대상 윈도우: {GAME_WINDOW_TITLE}")
    print(f"저장 경로: {SAVE_FOLDER}")
    print(f"[S] 키: 현재 이미지 저장")
    print(f"[Q] 키: 프로그램 종료")

    while True:
        # 1. 게임 윈도우 찾기
        windows = gw.getWindowsWithTitle(GAME_WINDOW_TITLE)
        
        if not windows:
            print(f"게임 창 '{GAME_WINDOW_TITLE}'을 찾을 수 없습니다. 대기 중...", end='\r')
            time.sleep(1)
            continue
            
        game_window = windows[0]

        # 2. 좌표 계산 (사용자가 준 공식 적용)
        # 윈도우가 최소화 되어있으면 스킵
        if game_window.left < -10000: 
            continue

        try:
            win_x, win_y = game_window.left, game_window.top
            
            # 말씀하신 오프셋 적용
            roi_x = win_x + 1095
            roi_y = win_y + 235
            roi_w = 188
            roi_h = 30

            # 3. 해당 영역 스크린샷 (mss가 더 빠르지만 코드가 간단한 pyautogui 사용)
            # region=(x, y, w, h)
            screenshot = pyautogui.screenshot(region=(roi_x, roi_y, roi_w, roi_h))
            
            # OpenCV 형식으로 변환 (RGB -> BGR)
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            # 4. 실시간 미리보기 창 띄우기 (확대해서 보여줌)
            # 3배 확대해서 잘 잡혔는지 확인하기 쉽게 함
            display_frame = cv2.resize(frame, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_NEAREST)
            cv2.imshow("ROI Preview (Press 's' to save)", display_frame)

            # 5. 키 입력 처리
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'): # 종료
                break
            
            elif key == ord('s'): # 저장
                # 캡처 잠시 멈춤
                filename = input(">>> 저장할 파일명 입력 (예: giran_town): ")
                if filename.strip():
                    full_path = os.path.join(SAVE_FOLDER, f"{filename}.png")
                    cv2.imwrite(full_path, frame)
                    print(f" [저장 완료] {full_path}")
                else:
                    print(" [취소] 파일명을 입력하지 않았습니다.")
                
                # 입력받는 동안 게임창이 포커스를 잃었을 수 있으므로 다시 클릭해주거나 대기
                print("다시 캡처를 시작합니다...")

        except Exception as e:
            print(f"에러 발생: {e}")
            time.sleep(1)

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
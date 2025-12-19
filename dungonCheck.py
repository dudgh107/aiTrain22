import cv2
import numpy as np
import pygetwindow as gw  # [추가] 윈도우 찾기용
from PIL import ImageGrab
import time
import os

# ================= 설정 구간 =================
WINDOW_TITLE = "Lineage"            # 리니지 창 제목 (정확해야 함)
TEMPLATE_PATH = 'dungeon_check.png' # 템플릿 이미지
CONFIDENCE = 0.8
# ============================================


def find_and_check():
    try:
        # 1. 게임 창 찾기 (요청하신 부분)
        windows = gw.getWindowsWithTitle(WINDOW_TITLE)
        
        if not windows:
            print(f"오류: '{WINDOW_TITLE}' 게임 창을 찾을 수 없습니다.")
            return False
            
        game_window = windows[0] # 리스트의 첫 번째 창 선택

        # (옵션) 창이 최소화 되어있으면 복구
        if game_window.isMinimized:
            game_window.restore()
        
        # 2. 게임 창의 실제 위치와 크기 가져오기
        # win_x, win_y: 게임 창의 왼쪽 위 모서리 좌표 (전체 화면 기준)
        win_x, win_y = game_window.left, game_window.top
        win_w, win_h = game_window.width, game_window.height

        # 3. ROI 좌표 계산 (게임 창 위치 기준 상대 좌표)
        # 게임 창 내부에서의 비율로 계산하므로 창을 옮겨도 인식됩니다.
        roi_x1 = win_x + 1095
        roi_y1 = win_y + 235
        
        # 오른쪽 끝(x2) = 시작점 + 너비(188)
        roi_x2 = roi_x1 + 188
        
        # 아래쪽 끝(y2) = 시작점 + 높이(30)
        roi_y2 = roi_y1 + 30

        # 화면 밖으로 나가지 않게 안전장치
        # (듀얼 모니터 등의 이슈 방지)
        if roi_x1 < 0 or roi_y1 < 0:
            print("경고: 게임 창이 화면 밖으로 나갔습니다.")
            
        # 4. 화면 캡처 및 자르기
        # bbox=(좌, 상, 우, 하)를 넣으면 해당 부분만 캡처해서 속도가 더 빠름
        screen = ImageGrab.grab(bbox=(roi_x1, roi_y1, roi_x2, roi_y2))
        roi = np.array(screen)
        roi = cv2.cvtColor(roi, cv2.COLOR_RGB2BGR)

        # 5. 템플릿 매칭 (기존과 동일)
        if not os.path.exists(TEMPLATE_PATH):
            return False

        template = cv2.imread(TEMPLATE_PATH)
        
        # 크기 방어 코드
        if template.shape[0] > roi.shape[0] or template.shape[1] > roi.shape[1]:
             print("오류: ROI 영역이 템플릿보다 작습니다.")
             return False

        res = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

        # 6. 결과 확인 및 디버깅
        if max_val >= CONFIDENCE:
            # 인식 성공 시 초록 박스
            h, w = template.shape[:2]
            cv2.rectangle(roi, max_loc, (max_loc[0] + w, max_loc[1] + h), (0, 255, 0), 2)
            cv2.imshow("ROI Search Area", roi)
            print(f"▶ 사냥터 확인됨! (일치도: {max_val:.2f})", end='\r')
            return True
        else:
            # 실패 시 그냥 화면만 보여줌
            cv2.imshow("ROI Search Area", roi)
            # print(f"▷ 사냥터 아님... (일치도: {max_val:.2f})", end='\r')
            return False

    except Exception as e:
        print(f"\n오류 발생: {e}")
        return False

# 실행 루프
print("검사 시작... (종료: q)")
while True:
    find_and_check()
    
    # 이 부분이 수정되었습니다
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
        
    time.sleep(0.5)

cv2.destroyAllWindows()
import time
import cv2
import numpy as np
import pygetwindow as gw
from PIL import ImageGrab
from ultralytics import YOLO
import config
import utils
import math

class LineageAutoHunter:
    def __init__(self):
        self.model = None
        self.last_attack_time = 0
        self.arduino = utils.ArduinoController()
        self.saver = utils.ImageSaver()
        
        self.target_hwnd = None

    def get_lineage_windows(self):
        """[수정됨] 실행 중인 모든 'Lineage' 윈도우를 조건 없이 다 가져오기"""
        found_windows = []
        try:
            # 1. 'Lineage'가 제목에 포함된 모든 창을 찾습니다.
            all_windows = gw.getWindowsWithTitle('Lineage')

            print(f"🔍 검색된 전체 윈도우 개수: {len(all_windows)}")  # 디버깅용 로그

            for win in all_windows:
                # 2. 봇 프로그램 자체(Auto Bot)만 제외하고 다 추가합니다.
                if "Auto Bot" in win.title:
                    continue

                # [수정] visible 체크나 크기 체크를 제거했습니다.
                # (최소화된 창도 목록에 뜨게 하기 위함)
                found_windows.append(win)

        except Exception as e:
            print(f"❌ 윈도우 검색 실패: {e}")

        return found_windows
    def load_model(self):
        try:
            self.model = YOLO(config.MODEL_PATH)
            return True, "AI 모델 로딩 완료"
        except Exception as e:
            return False, f"모델 로딩 실패: {e}"

    def get_game_window(self):
        """
        [수정] 
        1. target_hwnd가 설정되어 있으면 해당 ID를 가진 창을 찾아서 반환.
        2. 없으면 제목에 'Lineage'가 포함된 첫 번째 창 반환.
        """
        try:
            all_windows = gw.getAllWindows()
            
            # 1. 사용자가 선택한 특정 창이 있는 경우 (우선순위 1등)
            if self.target_hwnd:
                for win in all_windows:
                    if win._hWnd == self.target_hwnd:
                        return win
            
            # 2. 선택된 게 없으면 그냥 'Lineage' 들어간 거 아무거나 찾음 (우선순위 2등)
            for win in all_windows:
                if win.title and config.WINDOW_TITLE in win.title:
                    return win
                    
        except Exception as e:
            print(f"창 검색 오류: {e}")
            
        return None

    def capture_screen(self, x, y, w, h):
        # [수정] 좌표를 정수로 변환하여 에러 방지
        x, y, w, h = int(x), int(y), int(w), int(h)
        screen = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        img_np = np.array(screen)
        return cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

    def check_location(self, game_window, offset_x, offset_y):
        try:
          
            # [핵심 수정] 좌표 계산 시 int 변환
            roi_x = int(game_window.left) + int(offset_x)
            roi_y = int(game_window.top) + int(offset_y)
            
            roi_x = game_window.left + offset_x
            roi_y = game_window.top + offset_y
            roi_img = self.capture_screen(roi_x, roi_y, config.BASE_WIDTH, config.BASE_HEIGHT)
            
            template = cv2.imread(config.TEMPLATE_PATH)
            if template is None:
              return False, roi_img, "템플릿 없음"

            res = cv2.matchTemplate(roi_img, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(res)
            
            is_match = max_val >= config.LOCATION_CONFIDENCE
            return is_match, roi_img, max_val
        except Exception as e:
            return False, None, str(e)

    def detect_and_attack(self, game_window):
        """YOLO로 몹 인식 후 공격 판정"""
        
        if not self.model:
            return None, False

        # [수정] 좌표 가져오기
        left, top, width, height = game_window.left, game_window.top, game_window.width, game_window.height
        
        frame = self.capture_screen(left, top, width, height)
        clean_frame = frame.copy()
        
        h, w = frame.shape[:2]
        center_x, center_y = w // 2, h // 2
        
        # 중앙 표시
        r = 30 
        cv2.rectangle(frame, (center_x - r, center_y - r), (center_x + r, center_y + r), (255, 255, 255), 3)

        results = self.model(frame, verbose=False)
        target_found = False
        saved_success = False 
        
        current_time = time.time()
        
        for result in results:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                name = self.model.names[cls_id]
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                
                # 중앙 내 캐릭터 제외 로직
                if (x1 <= center_x <= x2) and (y1 <= center_y <= y2):
                    continue
                
                # 박스 그리기
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"{name} {conf:.2f}", (x1, y1-10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
                
                if name in config.TARGET_CLASS:
                    if not saved_success:
                        if self.saver.save_data(clean_frame, results[0].plot()):
                            saved_success = True 
                    
                if name in config.TARGET_CLASS and conf >= config.CONF_THRESHOLD:
                    target_found = True
                    
        is_triggered = False
        
        if target_found and (current_time - self.last_attack_time >= config.ATTACK_COOLDOWN):
            self.activate_lineage() 
            self.arduino.send_f7()
            self.last_attack_time = current_time
            is_triggered = True
            
        return frame, is_triggered
    
    def activate_lineage(self):
        """[수정] 저장된 타겟 핸들이 있으면 그것을, 없으면 검색해서 활성화"""
        try:
            # 1. 타겟 핸들이 있으면 바로 utils 사용 (가장 빠르고 정확함)
            if self.target_hwnd:
                utils.bring_window_to_front(self.target_hwnd)
                time.sleep(0.1)
                return

            # 2. 타겟이 없으면 기존 방식대로 검색
            game_window = self.get_game_window()
            if game_window:
                utils.bring_window_to_front(game_window._hWnd)
                time.sleep(0.1)
                
        except Exception as e:
            print(f"창 활성화 오류: {e}")
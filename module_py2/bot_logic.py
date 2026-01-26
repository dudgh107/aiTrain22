import time
import cv2
import numpy as np
import pygetwindow as gw
from PIL import ImageGrab
from ultralytics import YOLO
import config
import utils
import math
import os

class LineageAutoHunter:
    def __init__(self):
        self.model = None
        self.last_attack_time = 0
        self.arduino = utils.ArduinoController()
        self.saver = utils.ImageSaver()
        
        self.target_hwnd = None

        self.idle_seq_index = 0  # 0~9번 이미지 순서 기억
        self.last_idle_action_time = 0  # 마지막으로 대기 행동을 한 시간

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

        # [수정] 변수명 통일 (l, t, w, h -> left, top, width, height)
        left, top, width, height = int(game_window.left), int(game_window.top), int(game_window.width), int(
            game_window.height)

        frame = self.capture_screen(left, top, width, height)
        clean_frame = frame.copy()

        # 프레임 크기 기준 중앙 좌표
        fh, fw = frame.shape[:2]
        center_x, center_y = fw // 2, fh // 2

        # 중앙 표시
        r = 30
        cv2.rectangle(frame, (center_x - r, center_y - r), (center_x + r, center_y + r), (255, 255, 255), 3)

        results = self.model(frame, verbose=False)
        target_found = False
        saved_success = False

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
                cv2.putText(frame, f"{name} {conf:.2f}", (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                # 타겟 저장 로직
                if name in config.TARGET_CLASS:
                    if not saved_success:
                        #if self.saver.save_data(clean_frame, results[0].plot()):
                        #    saved_success = True
                        pass

                            # 타겟 발견 여부 체크
                if name in config.TARGET_CLASS and conf >= config.CONF_THRESHOLD:
                    target_found = True

        # 2. 전투 마크 확인 (이미 공격 중인지)
        is_fighting = self.is_combat_active(game_window)
        if is_fighting:
            cv2.putText(frame, "COMBAT MODE", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        current_time = time.time()
        is_triggered = False

        # ============================================================
        # [CASE 1] 몬스터 발견 OR 전투 중 -> 공격 (자동 공격이므로 Pass)
        # ============================================================
        if target_found or is_fighting:
            self.last_idle_action_time = current_time

        # ============================================================
        # [CASE 2] 몬스터 없음 & 전투 아님 & 2초 경과 -> F7 이동(텔레포트)
        # ============================================================
        elif not is_fighting:
            # 2초 체크
            if current_time - self.last_idle_action_time >= config.IDLE_CHECK_INTERVAL:

                seq_img = config.IDLE_SEQUENCE_IMAGES[self.idle_seq_index]
                print(
                    f"✈️ [이동] F7 누르고 '{seq_img}' 클릭 시도 ({self.idle_seq_index + 1}/{len(config.IDLE_SEQUENCE_IMAGES)})")

                # 1. 리니지 창 활성화
                self.activate_lineage()

                # 스샷을찍는다.
                self.saver.save_data(clean_frame, results[0].plot())


                # 2. F7 누르기 (이동 메뉴 호출)
                self.arduino.send_key('F7')
                time.sleep(0.5)  # 메뉴 뜰 때까지 약간 대기

                # 3. 순서에 맞는 이미지(장소) 찾아서 클릭
                full_path = os.path.join(config.BASE_DIR, 'mapImage', 'anchor', seq_img)

                if os.path.exists(full_path):
                    template = cv2.imread(full_path)
                    if template is not None:
                        # 화면 다시 캡처 (메뉴가 떴을 테니) - [수정] 변수명 통일 (left, top, width, height)
                        menu_frame = self.capture_screen(left, top, width, height)
                        res = cv2.matchTemplate(menu_frame, template, cv2.TM_CCOEFF_NORMED)
                        _, max_val, _, max_loc = cv2.minMaxLoc(res)

                        if max_val >= 0.8:
                            # [수정] 클릭 좌표 계산 시에도 left, top 사용
                            click_x = left + max_loc[0] + (template.shape[1] // 2)
                            click_y = top + max_loc[1] + (template.shape[0] // 2)

                            print(f"   👉 발견! 클릭: {seq_img}")
                            utils.click_at(click_x, click_y)
                            time.sleep(0.1)
                            utils.click_at(click_x, click_y)
                            time.sleep(0.1)
                        else:
                            print(f"   ❌ 메뉴에서 '{seq_img}'를 못 찾았습니다.")

                # 4. ESC 누르기 (메뉴 닫기)
                self.arduino.send_key('ESC')

                # 5. 다음 장소로 인덱스 넘기기
                self.idle_seq_index = (self.idle_seq_index + 1) % len(config.IDLE_SEQUENCE_IMAGES)

                # 6. 시간 갱신
                self.last_idle_action_time = current_time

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

    # [NEW] Ctrl+A를 눌러서 이름을 능동적으로 확인하는 함수 (경로 에러 수정됨)
    def identify_window_name(self, win_obj):
        try:
            char_map = getattr(config, 'CHARACTER_MAP', {})
            if not char_map:
                return win_obj.title

            print(f"🕵️ [{win_obj.title}] 신원 확인 시작...")

            # 1. 윈도우 활성화
            utils.bring_window_to_front(win_obj._hWnd)
            time.sleep(0.2)

            # 2. Ctrl + A 입력
            self.arduino.send_hotkey(['ctrl'], 'a')
            time.sleep(0.3)

            # 3. 화면 캡처
            l, t, w, h = win_obj.left, win_obj.top, win_obj.width, win_obj.height
            target_img = self.capture_screen(l, t, w, h)

            best_name = None
            max_score = 0

            # ==========================================================
            # [수정] config.BASE_IMG_PATH 대신 직접 경로 생성
            # ==========================================================
            # mapImage/anchor 폴더 경로를 직접 만듭니다.
            anchor_path = os.path.join(config.BASE_DIR, 'mapImage', 'anchor')
            # ==========================================================

            # 4. 비교 시작
            for img_name, char_name in char_map.items():
                # 위에서 만든 anchor_path 사용
                full_path = os.path.join(anchor_path, img_name)

                if not os.path.exists(full_path):
                    # print(f"파일 없음: {full_path}") # 필요시 주석 해제
                    continue

                template = cv2.imread(full_path)
                if template is None: continue

                try:
                    res = cv2.matchTemplate(target_img, template, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, _ = cv2.minMaxLoc(res)

                    if max_val > 0.85 and max_val > max_score:
                        max_score = max_val
                        best_name = char_name
                except:
                    pass

            # 5. ESC 입력 (닫기)
            self.arduino.send_key('ESC')
            time.sleep(0.2)

            # 6. 결과 반환
            if best_name:
                print(f"   ✅ 식별 성공: {best_name}")
                return best_name
            else:
                print(f"   ❌ 식별 실패 (기본 제목 사용)")
                return win_obj.title

        except Exception as e:
            print(f"   ⚠️ 식별 중 에러: {e}")
            return win_obj.title

    def is_combat_active(self, game_window):
        try:
            # 1. 화면 중앙 좌표 계산
            cx, cy = int(game_window.width // 2), int(game_window.height // 2)

            # 2. 캡처 영역 설정 (수정됨)
            # X축: 중앙 기준 좌우 100픽셀 (총 폭 200) - 그대로 유지
            l = int(game_window.left) + cx - 100

            # [★핵심 수정] Y축: 중앙(cy)보다 120픽셀 아래부터 시작해서 150픽셀 높이만큼 캡처
            # (이렇게 하면 캐릭터 발밑 ~ 체력바 사이의 공간을 찍게 됩니다)
            t = int(game_window.top) + cy + 120

            # 높이 150만큼 캡처 (폭 200, 높이 150)
            center_img = self.capture_screen(l, t, 200, 150)

            # (디버깅용) 봇이 어디를 보고 있는지 궁금하면 아래 주석을 풀어 이미지를 저장해보세요
            # cv2.imwrite("debug_combat_check.png", center_img)

            # 템플릿 매칭
            full_path = os.path.join(config.BASE_DIR, 'mapImage', 'anchor', config.COMBAT_MARKER_IMG)
            if not os.path.exists(full_path):
                # 파일이 없으면 "전투 표시 없음"으로 간주
                return False

            template = cv2.imread(full_path)
            if template is None: return False

            res = cv2.matchTemplate(center_img, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(res)

            # 일치율 80% 이상이면 전투 중
            return max_val >= 0.8

        except Exception:
            return False
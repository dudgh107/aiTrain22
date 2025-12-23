import time
import threading
import cv2
import os
import routine_config
import utils
import config


class DailyRoutineManager:
    def __init__(self, main_gui):
        self.gui = main_gui
        self.arduino = main_gui.hunter.arduino
        self.hunter = main_gui.hunter

    # [UI 버튼용] 별도 쓰레드 생성 (기존 start_routine)
    def start_routine(self, win_obj, routine_name):
        if routine_name not in routine_config.ROUTINES:
            print(f"⚠️ 정의되지 않은 루틴: {routine_name}")
            return
        # 쓰레드에서 sync 함수를 호출
        t = threading.Thread(target=self.run_routine_sync, args=(win_obj, routine_name), daemon=True)
        t.start()

    # [스케줄러용/내부용] 직접 실행 (블로킹: 끝날 때까지 대기함)
    def run_routine_sync(self, win_obj, routine_name):
        """실제 루틴 로직이 돌아가는 곳"""
        if routine_name not in routine_config.ROUTINES:
            return

        steps = routine_config.ROUTINES[routine_name]
        last_anchor_pos = None

        print(f"🔄 [루틴: {routine_name}] 시작 ({win_obj.title})")

        try:
            # ==============================================================
            # [수정] 보조창이면 '제자리(오른쪽)'로 이동시키면서 켭니다.
            # ==============================================================

            # 1. 메인 창인지 보조 창인지 확인
            is_main = (self.gui.main_window_obj and win_obj == self.gui.main_window_obj)

            if is_main:
                # 메인 창이면 그냥 앞으로 가져오기만 함
                utils.bring_window_to_front(win_obj._hWnd)
            else:
                # ★ 보조 창이면 '좌표를 지정해서' 이동과 동시에 켭니다. (번쩍임 방지)
                main_w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
                sub_x = config.START_X + main_w
                sub_y = config.START_Y
                sub_w = getattr(config, 'SUB_WINDOW_WIDTH', 800)
                sub_h = getattr(config, 'SUB_WINDOW_HEIGHT', 600)

                utils.move_and_show_window(win_obj._hWnd, sub_x, sub_y, sub_w, sub_h)

            time.sleep(0.5)  # 창이 이동하고 뜨는 시간 대기

            # 2. 확실한 활성화를 위해 '제목 표시줄' 강제 클릭
            # (이제 창이 제자리에 갔으니 좌표 계산이 정확해집니다)
            force_x = win_obj.left + (win_obj.width // 2)
            force_y = win_obj.top + 10

            if force_x > 0 and force_y > 0:
                utils.click_at(force_x, force_y)

            time.sleep(0.5)

            for i, step in enumerate(steps):
                action = step["type"]

                # --- [Cmd] ---
                if action == "cmd":
                    cmd_text = step["value"]
                    print(f"   Step {i + 1}: 명령어 '{cmd_text}'")
                    self.arduino.send_key('ENTER')
                    time.sleep(0.2)
                    self.arduino.send_key('ESC')
                    time.sleep(0.2)
                    self.arduino.send_key('ENTER')
                    time.sleep(0.5)
                    self.arduino.type_string(cmd_text)
                    time.sleep(0.3)
                    self.arduino.send_key('ENTER')

                # --- [Wait] ---
                elif action == "wait":
                    time.sleep(step["value"])

                # --- [Check] ---
                elif action == "check":
                    img_name = step["value"]
                    should_stop = step.get("stop_on_fail", True)
                    fail_key = step.get("fail_action", None)
                    print(f"   Step {i + 1}: 확인 중 ({img_name})...")

                    found, pos = self._check_image_on_screen(win_obj, img_name)
                    if found:
                        print(f"      --> [성공]")
                        last_anchor_pos = pos
                    else:
                        print(f"      --> [실패]")
                        if fail_key:
                            self.arduino.send_key(fail_key)
                            time.sleep(0.5)
                        if should_stop:
                            print(f"      ⛔ 루틴 중단.")
                            return

                # --- [Click] ---
                elif action == "click":
                    offset_x, offset_y = step["x"], step["y"]
                    use_anchor = step.get("from_anchor", False)
                    final_x, final_y = 0, 0

                    if use_anchor:
                        if last_anchor_pos is None: continue
                        final_x = last_anchor_pos[0] + offset_x
                        final_y = last_anchor_pos[1] + offset_y
                    else:
                        final_x = win_obj.left + offset_x
                        final_y = win_obj.top + offset_y

                    utils.click_at(final_x, final_y)
                elif action == "key":
                    key_name = step["value"]
                    print(f"   Step {i + 1}: 키 입력 '{key_name}'")
                    self.arduino.send_key(key_name)
                    time.sleep(0.3)  # 키 누르고 잠깐 대기

            # ==========================================================
            # [수정] 메인 창이 아니면(=보조창이면) 작업 후 최소화
            # ==========================================================
            # 메인 윈도우 객체와 현재 작업한 윈도우 객체가 다르면 최소화 실행
            if self.gui.main_window_obj and win_obj != self.gui.main_window_obj:
                print(f"   📉 보조창이므로 최소화합니다.")
                time.sleep(0.5)  # 잠시 대기
                utils.minimize_window(win_obj._hWnd)

            print(f"✅ [루틴 완료] {win_obj.title}")

        except Exception as e:
            print(f"❌ 루틴 에러: {e}")

    def _check_image_on_screen(self, win_obj, img_filename, timeout=3):
        # (기존 코드와 동일)
        full_path = os.path.join(routine_config.BASE_IMG_PATH, img_filename)
        if not os.path.exists(full_path):
            print(f"❌ 파일이 없습니다. {full_path}")
            return False, None
        template = cv2.imread(full_path)
        if template is None: return False, None

        start_time = time.time()
        while time.time() - start_time < timeout:
            l, t, w, h = win_obj.left, win_obj.top, win_obj.width, win_obj.height
            screen = self.hunter.capture_screen(l, t, w, h)
            res = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)
            print(f"🎇 일치률 max_val=: {max_val}")
            if max_val >= 0.8:
                return True, (l + max_loc[0], t + max_loc[1])
            time.sleep(0.5)
        return False, None
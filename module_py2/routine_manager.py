import time
import threading
import cv2
import os
import win32gui
import routine_config
import utils
import config
import numpy as np


class DailyRoutineManager:
    def __init__(self, main_gui):
        self.gui = main_gui
        self.arduino = main_gui.hunter.arduino
        self.hunter = main_gui.hunter
        self.current_main_hwnd = None

        # [★ 중요] 받아온 main_app(메인 프로그램)을 내 변수에 저장

    # [UI 버튼용] 별도 쓰레드 생성 (기존 start_routine)
    def start_routine(self, win_obj, routine_name):

        # ★ 실행할 때마다 JSON을 새로 읽어옵니다.
        current_routines = routine_config.load_routines_from_json()

        if routine_name not in current_routines:
            print(f"⚠️ 정의되지 않은 루틴: {routine_name}")
            return
        # 쓰레드에서 sync 함수를 호출
        t = threading.Thread(target=self.run_routine_sync, args=(win_obj, routine_name), daemon=True)
        t.start()

    def run_routine_sync(self, win_obj, routine_name):
        """특정 윈도우에서 루틴을 동기적(순차적)으로 실행"""

        # ========================================================
        # [수정] self.main_app -> self.gui 로 변경
        # ========================================================
        if self.gui and self.gui.disable_routine_var.get():
            return  # 체크박스 켜져있으면 바로 종료

        current_routines = routine_config.load_routines_from_json()

        if routine_name not in current_routines:
            print(f"❌ 루틴 없음: {routine_name}")
            return

        steps = current_routines[routine_name]
        last_anchor_pos = None

        print(f"🔄 [루틴: {routine_name}] 시작 ({win_obj.title})")

        is_originally_minimized = win32gui.IsIconic(win_obj._hWnd)

        try:
            # ==============================================================
            # [수정] self.main_app -> self.gui 로 변경
            # ==============================================================
            is_main = False
            # 메인 윈도우 객체 확인
            if self.gui and self.gui.main_window_obj:
                is_main = (win_obj._hWnd == self.gui.main_window_obj._hWnd)

            #창을 앞으로 가져온다.

            if not is_main:
                # 보조 창이라면 -> 지정된 '보조석' 좌표로 강제 이동
                main_w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
                sub_x = config.START_X + main_w
                sub_y = config.START_Y
                sub_w = getattr(config, 'SUB_WINDOW_WIDTH', 800)
                sub_h = getattr(config, 'SUB_WINDOW_HEIGHT', 600)

                # 이동 및 크기 조절 (이 과정에서 보통 화면에 나타남)
                utils.move_and_show_window(win_obj._hWnd, sub_x, sub_y, sub_w, sub_h)
                time.sleep(0.2)  # 이동 후 렌더링 대기

            utils.bring_window_to_front(win_obj._hWnd)
            time.sleep(0.2)

            force_x = win_obj.left + (win_obj.width // 2)
            force_y = win_obj.top + 10

            if force_x > 0 and force_y > 0:
                utils.click_at(force_x, force_y)

            time.sleep(0.2)

            for i, step in enumerate(steps):

                # [수정] self.main_app -> self.gui 로 변경
                if self.gui and self.gui.disable_routine_var.get():
                    print(f"🛑 [중단] 사용자 요청('루틴 실행안함')으로 종료.")
                    break

                action = step["type"]

                # ... (이하 나머지 step 실행 로직은 기존과 동일) ...
                if action == "cmd":
                    cmd_text = step["value"]
                    print(f"   Step {i + 1}: 명령어 '{cmd_text}'")

                    # 1. 채팅창 초기화 (엔터 -> ESC -> 엔터)
                    # 혹시 채팅창이 닫혀있거나 이상한 상태일 수 있으므로 확실하게 엽니다.
                    self.arduino.send_key('ENTER')
                    time.sleep(0.2)
                    self.arduino.send_key('ESC')
                    time.sleep(0.2)
                    self.arduino.send_key('ENTER')
                    time.sleep(0.5)

                    # 2. 명령어 타이핑 (아두이노가 글자를 칩니다)
                    self.arduino.type_string(cmd_text)
                    time.sleep(0.3)

                    # 3. 전송 (엔터)
                    self.arduino.send_key('ENTER')

                elif action == "wait":
                    time.sleep(step["value"])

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
                    time.sleep(0.3)

                elif action == "function":
                    func_name = step["value"]
                    print(f"   Step {i + 1}: 특수 기능 실행 '{func_name}'")

                    if func_name == "screenshot":
                        self._action_screenshot(win_obj)
                    elif func_name == "smart_process":
                        self._action_smart_process(win_obj, step)
                    elif func_name == "conditional_click":
                        self._action_conditional_click(win_obj, step)
                    elif func_name == "match_name":
                        self._action_match_name(win_obj, step)
                    elif func_name == "smart_sequence":
                        self._action_smart_sequence(win_obj, step)
                    # ▼▼▼▼▼ [여기 추가] 상태 보장 기능 연결 ▼▼▼▼▼
                    elif func_name == "ensure_state":
                        self._action_ensure_state(win_obj, step)
                    elif func_name == "ensure_pss_state":
                        self._action_ensure_pss_state(win_obj, step)

            print(f"✅ [루틴 완료] {win_obj.title}")

        except Exception as e:
            print(f"⚠️ 루틴 실행 중 에러: {e}")

        finally:
            if not is_main:
                print(f"   📉 작업 종료: 보조창 최소화")
                utils.minimize_window(win_obj._hWnd)
                time.sleep(0.5)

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

    # [새로 추가할 메소드] 스크린샷 찍어서 저장
    def _action_screenshot(self, win_obj):
        try:
            # 1. 저장할 폴더 만들기
            save_dir = "routine_screenshots"
            if not os.path.exists(save_dir):
                os.makedirs(save_dir)

            # 2. 파일명 생성 (창이름_시간.png)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            # 윈도우 제목에 특수문자가 있을 수 있으니 안전하게 변경
            safe_title = "".join([c for c in win_obj.title if c.isalnum() or c in (' ', '_')]).strip()
            filename = f"{safe_title}_{timestamp}.png"
            full_path = os.path.join(save_dir, filename)

            # 3. 화면 캡처 (hunter의 capture_screen 재사용)
            l, t, w, h = win_obj.left, win_obj.top, win_obj.width, win_obj.height
            img = self.hunter.capture_screen(l, t, w, h)

            # 4. 저장
            cv2.imwrite(full_path, img)
            print(f"      📸 스크린샷 저장 완료: {full_path}")

        except Exception as e:
            print(f"      ❌ 스크린샷 실패: {e}")

        # [NEW] 단축키 -> 스샷 -> 이미지 찾기 -> 클릭 까지 한방에 하는 만능 함수

    def _action_smart_process(self, win_obj, step_data):
        try:
            # 1. JSON에서 파라미터(옵션) 꺼내오기
            # (없으면 None이나 False로 기본값 설정)
            pre_keys = step_data.get("pre_keys", [])  # 예: ["CTRL", "q"]
            save_shot = step_data.get("save_shot", False)  # 스샷 저장 여부
            find_img = step_data.get("find_image", None)  # 찾을 이미지 파일명
            do_click = step_data.get("do_click", False)  # 클릭 여부
            # [NEW] 마지막에 ESC 누를지 여부 (기본값: False)
            press_esc = step_data.get("press_esc", False)

            print(f"      🤖 스마트 프로세스 시작: 키={pre_keys}, 이미지={find_img}")

            # -----------------------------------------------
            # [단계 1] 단축키 입력 (예: CTRL 누르고 q 누르고 떼기)
            # -----------------------------------------------
            if pre_keys:
                # 키가 2개 이상이면 (예: ["ctrl", "q"]) -> 아두이노 단축키 함수 호출
                if len(pre_keys) > 1:
                    # 마지막 키가 실제 누를 키(q), 그 앞에는 다 특수키(ctrl)라고 가정
                    target_key = pre_keys[-1]  # 'q'
                    modifiers = pre_keys[:-1]  # ['ctrl']

                    print(f"      ⌨ 단축키 동시 입력(Arduino): {modifiers} + {target_key}")

                    # ★ utils.py에 추가한 함수 호출
                    if hasattr(self.arduino, 'send_hotkey'):
                        self.arduino.send_hotkey(modifiers, target_key)
                    else:
                        print("      ❌ 오류: utils.py에 send_hotkey 함수가 없습니다!")

                # 키가 1개면 그냥 입력
                else:
                    key = pre_keys[0]
                    print(f"      ⌨ 키 입력(Arduino): {key}")
                    self.arduino.send_key(key)

                time.sleep(1.0)  # 키 입력 후 대기

            # -----------------------------------------------
            # [단계 2] 스크린샷 저장 (옵션)
            # -----------------------------------------------
            if save_shot:
                self._action_screenshot(win_obj)  # 기존 스샷 함수 재사용

            # -----------------------------------------------
            # [단계 3] 이미지 찾기 및 클릭
            # -----------------------------------------------
            if find_img:
                print(f"      🔎 이미지 검색 중: {find_img}")
                found, pos = self._check_image_on_screen(win_obj, find_img, timeout=2)

                if found:
                    print(f"      ✅ 이미지 발견! 좌표: {pos}")
                    if do_click:
                        # 이미지의 중앙을 클릭
                        # pos는 이미지의 좌상단이므로, 템플릿 크기의 절반만큼 더해주면 좋음
                        # 여기서는 단순하게 pos(찾은 위치) + 10 정도 오프셋 줌
                        click_x = pos[0] + 10
                        click_y = pos[1] + 10

                        utils.click_at(click_x, click_y)
                        print("      🖱️ 클릭 완료")
                else:
                    print("      ❌ 이미지를 찾을 수 없습니다.")
            # -----------------------------------------------
            # [단계 4] 스크린샷 저장 (옵션)
            # -----------------------------------------------
            # -----------------------------------------------
            # [단계 4] (추가됨) 마무리 ESC 입력
            # -----------------------------------------------
            if press_esc:
                print("      🔚 [마무리] ESC 키 입력")
                self.arduino.send_key('ESC')
                time.sleep(0.5)

        except Exception as e:
            print(f"      ⚠️ 스마트 프로세스 에러: {e}")

    # [NEW] 미리 준비한 이미지들 중 하나와 매칭되는지 확인
    def _action_match_name(self, win_obj, step_data):
        try:
            # 1. JSON에서 설정 가져오기
            anchor_img = step_data.get("anchor_image", None)
            offset_x = step_data.get("offset_x", 0)
            offset_y = step_data.get("offset_y", 0)
            area_w = step_data.get("width", 100)
            area_h = step_data.get("height", 30)

            # 후보군 (파일명: 실제이름) 딕셔너리
            # 예: { "name_orc.png": "오크", "name_dragon.png": "드래곤" }
            candidates = step_data.get("candidates", {})
            pre_keys = step_data.get("pre_keys", [])

            print(f"      🔍 이름 매칭 시작: 후보 {len(candidates)}개")

            # 2. [선행 동작] 단축키 (필요시 사용, 예: Ctrl+A로 정보창 띄우기)
            if pre_keys:
                print(f"      ⌨ 매칭 전 키 입력: {pre_keys}")
                modifiers = pre_keys[:-1]
                key = pre_keys[-1]
                self.arduino.send_hotkey(modifiers, key)
                time.sleep(1.0)

                # 3. 앵커(기준점) 찾기
            start_x, start_y = win_obj.left, win_obj.top

            # 앵커가 있으면 그 위치를 기준으로, 없으면 창 좌상단 기준
            if anchor_img:
                found, pos = self._check_image_on_screen(win_obj, anchor_img, timeout=2)
                if found:
                    start_x, start_y = pos
                    print(f"      ✅ 앵커 기준점: {pos}")
                else:
                    print("      ⚠️ 앵커를 못 찾음. 창 좌상단 기준으로 진행합니다.")

            # 4. 비교할 영역(ROI) 캡처
            roi_x = int(start_x + offset_x)
            roi_y = int(start_y + offset_y)

            # 캡처 (비교 대상인 원본 화면)
            target_img = self.hunter.capture_screen(roi_x, roi_y, area_w, area_h)

            # 디버깅용: 내가 지금 어디를 보고 있는지 저장해보려면 주석 해제
            # cv2.imwrite("debug_roi.png", target_img)

            best_match_name = None
            highest_score = 0

            # 5. 후보 이미지들과 하나씩 비교 (순회)
            for img_filename, real_name in candidates.items():

                # 이미지 경로 (routine_config.BASE_IMG_PATH 경로 사용)
                full_path = os.path.join(routine_config.BASE_IMG_PATH, img_filename)

                if not os.path.exists(full_path):
                    print(f"      ❌ 파일 없음: {img_filename}")
                    continue

                template = cv2.imread(full_path)

                # 템플릿 매칭 실행
                # (주의: 캡처한 영역보다 템플릿 이미지가 크면 에러납니다. 템플릿을 작게 만드세요!)
                try:
                    res = cv2.matchTemplate(target_img, template, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, _ = cv2.minMaxLoc(res)

                    # print(f"      - {real_name}: 일치율 {max_val:.2f}")

                    # 일치율이 0.85(85%) 이상이고, 지금까지 중 1등이면 갱신
                    if max_val > 0.85 and max_val > highest_score:
                        highest_score = max_val
                        best_match_name = real_name

                except Exception as match_err:
                    # 이미지 크기 차이 등으로 에러날 경우 무시
                    pass

            # 6. 결과 판정
            if best_match_name:
                print(f"      🎉 [식별 성공] 대상: {best_match_name} (정확도: {highest_score:.2f})")

                # ★ 여기서 식별된 이름으로 특정 행동을 하고 싶으면 추가 로직 작성
                # if best_match_name == "보스몬스터":
                #     self.arduino.send_key('F5')

            else:
                print("      ❌ 매칭되는 이름이 없습니다.")

        except Exception as e:
            print(f"      ⚠️ 매칭 에러: {e}")

    # ========================================================
    # [★ 추가됨] 조건부 클릭 로직 구현
    # ========================================================
    def _action_conditional_click(self, win_obj, step_data):
        try:
            skip_img = step_data.get("skip_if_found", None)  # 있으면 스킵할 이미지
            target_img = step_data.get("target_image", None)  # 없으면 클릭할 이미지
            offset_x = step_data.get("x", 5)
            offset_y = step_data.get("y", 5)

            # 1. 스킵 조건 확인 (이 이미지가 있으면 이미 돌아가는 중이므로 클릭 안 함)
            if skip_img:
                print(f"      👀 스킵 조건 확인 중: {skip_img}")
                found, _ = self._check_image_on_screen(win_obj, skip_img, timeout=1.0)

                if found:
                    print(f"      ⏭️ [SKIP] '{skip_img}' 발견됨 -> 클릭을 건너뜁니다.")
                    return  # 함수 종료 (클릭 실행 X)

            # 2. 타겟 이미지 찾기 및 클릭 (스킵 조건이 없을 때만 실행)
            if target_img:
                print(f"      🔎 클릭 대상 찾기: {target_img}")
                found, pos = self._check_image_on_screen(win_obj, target_img, timeout=2.0)

                if found:
                    click_x = pos[0] + offset_x
                    click_y = pos[1] + offset_y
                    utils.click_at(click_x, click_y)
                    print(f"      🖱️ [클릭] '{target_img}' 클릭 완료")
                else:
                    print(f"      ⚠️ 클릭 대상 '{target_img}'를 찾을 수 없습니다.")

        except Exception as e:
            print(f"      ⚠️ 조건부 클릭 에러: {e}")

    def _action_smart_sequence(self, win_obj, step_data):
        """
        [N단계 스마트 시퀀스]
        1. 정의된 단계(steps)의 **마지막**부터 역순으로 이미지를 찾습니다.
        2. 가장 먼저 발견된 이미지(가장 후반부 단계)를 시작점으로 잡습니다.
        3. 시작점부터 마지막 단계까지 순서대로 클릭하며 진행합니다.
        """
        try:
            steps = step_data.get("steps", [])
            if not steps:
                print("      ⚠️ 설정된 단계(steps)가 없습니다.")
                return

            main_desc = step_data.get("desc", "스마트 시퀀스")
            print(f"      🧠 [{main_desc}] 상태 파악 중... (총 {len(steps)}단계)")

            start_index = -1
            initial_pos = None

            # -------------------------------------------------------
            # [Step 1] 역순 탐색: "내가 지금 어디까지 와있나?" 확인
            # -------------------------------------------------------
            # 예: 4 -> 3 -> 2 -> 1 순서로 검사
            for i in range(len(steps) - 1, -1, -1):
                step = steps[i]
                img_name = step.get("image")

                # 빠르게 상태만 훑어봄 (0.5초)
                found, pos = self._check_image_on_screen(win_obj, img_name, timeout=0.5)

                if found:
                    start_index = i
                    initial_pos = pos
                    print(f"      📍 현재 상태 감지됨: {i + 1}단계 ('{img_name}')")
                    break  # 가장 늦은 단계를 찾았으니 탐색 중단

            if start_index == -1:
                print("      ❌ 현재 화면에서 어떠한 단계의 이미지도 찾을 수 없습니다.")
                return

            # -------------------------------------------------------
            # [Step 2] 정순 실행: 감지된 지점부터 끝까지 실행
            # -------------------------------------------------------
            print(f"      🚀 {start_index + 1}단계부터 실행을 시작합니다.")

            for i in range(start_index, len(steps)):
                current_step = steps[i]
                img_name = current_step.get("image")
                desc = current_step.get("desc", f"{i + 1}단계")

                # 클릭 좌표 계산을 위한 변수
                target_pos = None

                # (A) 시작 단계인 경우: 아까 찾은 좌표(initial_pos) 바로 사용
                if i == start_index:
                    target_pos = initial_pos

                # (B) 후속 단계인 경우: 화면에 나타날 때까지 기다려서 찾음
                else:
                    print(f"      ⏳ 다음 단계 대기 중... ({desc})")
                    # 이전 클릭 반응 대기 (최대 3초)
                    found, pos = self._check_image_on_screen(win_obj, img_name, timeout=3.0)
                    if found:
                        target_pos = pos
                    else:
                        print(f"      ❌ [중단] 다음 단계 '{img_name}'가 나타나지 않아 종료합니다.")
                        break

                # 클릭 실행
                if target_pos:
                    offset_x = current_step.get("x", 0)
                    offset_y = current_step.get("y", 0)

                    click_x = target_pos[0] + offset_x
                    click_y = target_pos[1] + offset_y

                    print(f"      🖱️ [실행] {desc} 클릭")
                    utils.click_at(click_x, click_y)

                    # 클릭 후 딜레이 (다음 창 뜨는 시간 확보)
                    time.sleep(0.5)

            print("      ✅ 시퀀스 종료")

        except Exception as e:
            print(f"      ⚠️ 스마트 시퀀스 에러: {e}")

    def _action_ensure_state(self, win_obj, step_data):
        """
        [상태 보장] - 색상 구분 가능
        1. pass_if_found (ON 이미지)가 있으면 -> "이미 켜져있음" -> 통과
        2. click_if_found (OFF 이미지)가 있으면 -> "꺼져있음" -> 클릭
        """
        try:
            pass_img = step_data.get("pass_if_found")
            click_img = step_data.get("click_if_found")
            desc = step_data.get("desc", "상태 체크")

            print(f"      🛡️ [상태 보장] {desc}")

            # ---------------------------------------------------
            # 1. 이미 원하는 상태(ON)인지 확인
            # ---------------------------------------------------
            if pass_img:
                # 색상 구분을 위해 정확도(0.9)를 약간 높게 잡는 것이 좋습니다.
                # 하지만 기본값(0.8)으로도 색이 다르면 매칭 점수가 확 떨어져서 구분 잘 됩니다.
                found, _ = self._check_image_on_screen(win_obj, pass_img, timeout=1.0)

                if found:
                    print(f"      ✅ [Pass] '{pass_img}' 발견됨 -> 이미 ON 상태입니다.")
                    return  # 아무것도 안 하고 종료

            # ---------------------------------------------------
            # 2. 원하지 않는 상태(OFF)라면 클릭해서 켜기
            # ---------------------------------------------------
            if click_img:
                found, pos = self._check_image_on_screen(win_obj, click_img, timeout=1.0)

                if found:
                    # 클릭 좌표 계산
                    offset_x = step_data.get("x", 0)
                    offset_y = step_data.get("y", 0)
                    click_x = pos[0] + offset_x
                    click_y = pos[1] + offset_y

                    print(f"      🔘 [Click] '{click_img}' 발견(OFF 상태) -> 클릭하여 켭니다.")
                    utils.click_at(click_x, click_y)
                    time.sleep(0.5)  # 클릭 후 반영 대기
                else:
                    # ON도 아니고 OFF도 아니면? (창이 가려졌거나 다른 화면일 수 있음)
                    print(f"      ⚠️ [Unknown] '{pass_img}'도 아니고 '{click_img}'도 아닙니다.")

        except Exception as e:
            print(f"      ⚠️ 상태 보장 에러: {e}")

    # ========================================================
    # [★ 추가됨] PSS 상태 제어 (ON/OFF 통합)
    # ========================================================
    def _action_ensure_pss_state(self, win_obj, step_data):
        """
        [PSS 상태 제어 - ON/OFF 통합]
        1. target_image(PSS 버튼) 위치를 찾습니다.
        2. 해당 위치의 색상을 분석해 ON(붉은색)인지 OFF(회색)인지 판별합니다.
        3. desired_state ("ON" 또는 "OFF")와 비교하여, 다르면 클릭합니다.
        """
        try:
            target_img = step_data.get("target_image")
            # 원하는 상태 (ON 또는 OFF, 기본값 ON)
            desired_state = step_data.get("desired_state", "ON").upper()
            desc = step_data.get("desc", f"PSS {desired_state} 전환")

            print(f"      🕹️ [PSS 제어] 목표: {desired_state} | {desc}")

            # 1. 버튼 위치 찾기
            found, pos = self._check_image_on_screen(win_obj, target_img, timeout=2.0)
            if not found:
                print(f"      ❌ PSS 버튼 위치({target_img})를 찾을 수 없습니다.")
                return

            # 2. 이미지 로드 및 분석 영역 설정
            full_path = os.path.join(routine_config.BASE_IMG_PATH, target_img)
            template = cv2.imread(full_path)
            h, w = template.shape[:2]

            # 현재 화면 캡처
            l, t = win_obj.left, win_obj.top
            screen_img = self.hunter.capture_screen(l, t, win_obj.width, win_obj.height)

            # 찾은 위치(pos)는 창 절대좌표이므로, 캡처 이미지 내 상대좌표로 변환해야 함
            # _check_image_on_screen은 (l+x, t+y)를 반환하므로,
            # crop_x = pos[0] - l, crop_y = pos[1] - t
            crop_x = pos[0] - l
            crop_y = pos[1] - t
            
            # 중앙 부분만 색상 분석하기 위해 마진을 줍니다 (테두리 제외)
            margin_w, margin_h = int(w * 0.25), int(h * 0.25)

            # 안전 장치: 이미지 범위를 벗어나지 않도록
            y1 = max(0, crop_y + margin_h)
            y2 = min(screen_img.shape[0], crop_y + h - margin_h)
            x1 = max(0, crop_x + margin_w)
            x2 = min(screen_img.shape[1], crop_x + w - margin_w)

            roi = screen_img[y1:y2, x1:x2]

            if roi.size == 0:
                print("      ⚠️ 분석할 영역이 잘못되었습니다.")
                return

            # 3. 색상 분석 (BGR 평균)
            avg_color = np.mean(roi, axis=(0, 1))  # [Blue, Green, Red]
            blue, green, red = avg_color[0], avg_color[1], avg_color[2]

            # 4. 현재 상태 판별 (Red가 Blue, Green보다 유의미하게 높으면 ON)
            # 기준값 20은 상황에 따라 조정 가능
            is_current_on = (red > blue + 20 and red > green + 20)
            current_status_str = "ON (붉은색)" if is_current_on else "OFF (회색)"

            print(f"      📊 현재 상태: {current_status_str} (R={red:.1f}, G={green:.1f}, B={blue:.1f})")

            # 5. 행동 결정 (현재 상태 vs 원하는 상태)
            should_click = False

            if desired_state == "ON":
                if not is_current_on:  # 켜고 싶은데 꺼져있다면 -> 클릭
                    print("      👉 꺼져있으므로 클릭하여 켭니다.")
                    should_click = True
                else:
                    print("      ✅ 이미 켜져있습니다. (Pass)")

            elif desired_state == "OFF":
                if is_current_on:  # 끄고 싶은데 켜져있다면 -> 클릭
                    print("      👉 켜져있으므로 클릭하여 끕니다.")
                    should_click = True
                else:
                    print("      ✅ 이미 꺼져있습니다. (Pass)")

            # 6. 클릭 실행
            if should_click:
                # 클릭 오프셋 (기본 중앙)
                offset_x = step_data.get("x", w // 2)
                offset_y = step_data.get("y", h // 2)
                
                # pos는 화면 절대 좌표
                utils.click_at(pos[0] + offset_x, pos[1] + offset_y)
                time.sleep(0.5)

        except Exception as e:
            print(f"      ⚠️ PSS 제어 에러: {e}")
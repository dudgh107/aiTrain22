import tkinter as tk
from tkinter import scrolledtext, ttk

import win32gui
from PIL import Image, ImageTk
import cv2
import threading
import time
import config as config
from bot_logic import LineageAutoHunter
import pygetwindow as gw
import traceback
import utils

# UI 분리 모듈
from gui_components import LineageGUIBuilder
from routine_manager import DailyRoutineManager


class LineageBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Bot (Integrated Ver)")

        # 봇 로직
        self.hunter = LineageAutoHunter()

        self.is_running = False

        self.disable_routine_var = tk.BooleanVar(value=False)

        # [통계 변수 초기화]
        self.start_time = None
        self.tel_count = 0  # 인식텔 횟수 변수

        self.offset_x = config.BASE_OFFSET_X
        self.offset_y = config.BASE_OFFSET_Y

        # 윈도우 관리 변수
        self.main_hwnd_id = None
        self.active_sub_hwnd = None
        self.main_window_obj = None
        self.window_map = {}
        self.ui_rows = {}
        self.log_widgets = {}
        self.main_log_widget = None

        self.routine_combo = None

        # [NEW] 인식된 캐릭터 이름을 저장할 딕셔너리 {핸들(ID): "이름"}
        self.recognized_names = {}

        # [▼ 추가할 코드] Show 버튼 객체들을 저장할 딕셔너리
        self.show_buttons = {}

        # [NEW] 탭 위젯(Frame) -> HWND 매핑용 딕셔너리
        self.tab_to_hwnd = {}

        self.routine_manager = DailyRoutineManager(self)

        # 루틴 실행 중인지 체크하는 플래그 (사냥 일시정지용)
        self.is_routine_processing = False

        # UI 빌더 인스턴스
        self.gui_builder = LineageGUIBuilder(self)

        self._init_ui()

        # [NEW] 탭 변경 이벤트 바인딩 (탭 클릭 시 보조창 활성화)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # 초기화 후 작업
        self.root.after(100, self.load_initial_model)
        self.root.after(200, self.refresh_window_buttons)

        # [NEW] 프로그램 시작 2초 뒤에 '이름 스캔'을 한 번 자동으로 수행 (별도 쓰레드)
        self.root.after(2000, lambda: threading.Thread(target=self.scan_all_names, daemon=True).start())

        # 미리보기 스레드
        threading.Thread(target=self.preview_loop, daemon=True).start()

        # [NEW] 스케줄러 시작
        threading.Thread(target=self.schedule_loop, daemon=True).start()

    # [NEW] 전체 창을 돌면서 이름을 인식하는 함수 (별도 버튼용)
    def scan_all_names(self):
        if not self.windows:
            self.log("⚠️ 스캔할 윈도우가 없습니다.")
            return

        self.log("🕵️ [전체 스캔] 모든 창의 캐릭터 이름을 확인합니다...")

        # [설정] 자동으로 메인으로 잡을 캐릭터 이름
        AUTO_MAIN_NAME = "설화검"
        found_main_hwnd = None  # 찾으면 여기에 핸들 저장

        for i, win in enumerate(self.windows):
            self.log(f"   [{i + 1}/{len(self.windows)}] '{win.title}' 확인 중...")

            # 1. 현재 메인 윈도우인지 확인
            is_current_main = (self.main_window_obj and win._hWnd == self.main_window_obj._hWnd)

            # 2. 이름 인식 실행
            name = self.hunter.identify_window_name(win)
            self.recognized_names[win._hWnd] = name

            # 3. 우리가 찾는 '설화기사'인가?
            is_future_main = False
            if name == AUTO_MAIN_NAME:
                found_main_hwnd = win._hWnd
                is_future_main = True
                self.log(f"   🎉 '{AUTO_MAIN_NAME}' 발견! (스캔 종료 후 메인으로 설정예정)")

            # 4. 창 최소화 (내리기)
            # 현재 메인도 아니고, 앞으로 메인이 될 녀석('설화검')도 아니면 내린다.
            if not is_current_main and not is_future_main:
                self.log(f"   📉 '{name}' 창을 다시 최소화합니다.")
                utils.minimize_window(win._hWnd)
                time.sleep(0.5)

                # ==========================================================
        # [NEW] 스캔 종료 후 '설화검'를 메인으로 등극시키기
        # ==========================================================
        if found_main_hwnd:
            self.log(f"👑 '{AUTO_MAIN_NAME}'를 메인 윈도우로 자동 설정합니다.")

            # 메인 스레드에서 set_main_window 함수를 실행하도록 요청
            self.root.after(0, lambda: self.set_main_window(found_main_hwnd))

            # 화면 맨 앞으로 가져오기
            time.sleep(0.2)
            utils.bring_window_to_front(found_main_hwnd)

        else:
            # 설화검가 없으면 원래 메인 창을 다시 복구
            if self.main_window_obj:
                utils.bring_window_to_front(self.main_window_obj._hWnd)

        self.log("✅ 전체 스캔 완료! 목록을 갱신합니다.")

        # UI 업데이트
        self.root.after(100, self.refresh_window_buttons)

    def _init_ui(self):
        self.selected_main_var = tk.IntVar(value=0)
        self.client_list_frame = None
        self.gui_builder.init_main_layout()

    # [수정] 이제 이 함수는 '스캔'을 하지 않고, 저장된 이름만 보여줍니다. (빠름)
    def refresh_window_buttons(self):
        """윈도우 목록 갱신 (가로 배치 Grid 적용)"""

        if not hasattr(self, 'scrollable_frame') or self.scrollable_frame is None:
            return

        try:
            self.notebook.unbind("<<NotebookTabChanged>>")
        except:
            pass

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self.tab_to_hwnd = {}
        for tab in self.notebook.tabs():
            self.notebook.forget(tab)

        main_tab = tk.Frame(self.notebook, bg="#f0f0f0")
        self.notebook.add(main_tab, text=" 모니터링 ")
        self._build_main_tab(main_tab)

        try:
            windows = self.hunter.get_lineage_windows()
        except AttributeError:
            windows = []
        self.windows = windows
        self.window_map = {win._hWnd: win for win in windows}

        if not windows:
            tk.Label(self.scrollable_frame, text="리니지 창 없음", font=self.font_std, bg="white").pack(pady=10)
        else:
            current_selection = None
            if self.main_window_obj:
                current_selection = self.main_window_obj._hWnd
                for i, win in enumerate(self.windows):
                    if win._hWnd == current_selection:
                        self.windows.insert(0, self.windows.pop(i))
                        break

            ITEMS_PER_ROW = 2

            for i, win in enumerate(self.windows):
                hwnd = win._hWnd
                is_main = (self.main_window_obj and hwnd == self.main_window_obj._hWnd)

                # ========================================================
                # [수정] 매번 스캔하지 않고, 저장된 이름이 있으면 그거 씀
                # ========================================================
                # 1. 저장된 이름 가져오기 (없으면 원래 제목 사용)
                display_name = self.recognized_names.get(hwnd, win.title)

                # 2. 이름 자르기
                if len(display_name) > 8:
                    display_name = display_name[:8] + ".."

                btn_text = f"[{i + 1}] {display_name}"
                if is_main: btn_text = f"★ {btn_text}"
                # ========================================================

                row_idx = i // ITEMS_PER_ROW
                col_idx = i % ITEMS_PER_ROW

                cell_frame = tk.Frame(self.scrollable_frame, bd=1, relief="solid",
                                      bg="white" if not is_main else "#e3f2fd")
                cell_frame.grid(row=row_idx, column=col_idx, padx=2, pady=2, sticky="nsew")

                is_active_sub = (self.active_sub_hwnd == hwnd)
                bg_color = "#2196F3" if is_main else "#f0f0f0"
                fg_color = "white" if is_main else "black"

                btn = tk.Button(cell_frame, text=btn_text, font=("맑은 고딕", 8),
                                bg=bg_color, fg=fg_color, width=12,
                                command=lambda h=hwnd: self.set_main_window(h))
                btn.pack(side="left", fill="both", expand=True, padx=1)

                is_actually_visible = not win.isMinimized
                curr_bg = "red" if is_actually_visible else "lightgray"
                curr_fg = "white" if is_actually_visible else "black"

                if is_actually_visible and not is_main:
                    self.active_sub_hwnd = hwnd

                show_btn = tk.Button(cell_frame, text="Show", font=("Arial", 7),
                                     bg=curr_bg, fg=curr_fg,
                                     command=lambda h=hwnd: self.toggle_sub_window(h))
                show_btn.pack(side="right", fill="y", padx=1)
                self.show_buttons[hwnd] = show_btn

                if not is_main:
                    # 탭 제목에도 인식된 이름 사용
                    tab_title = f" {display_name} "
                    aux_tab = tk.Frame(self.notebook, bg="#f0f0f0")
                    self.notebook.add(aux_tab, text=tab_title)
                    self.tab_to_hwnd[str(aux_tab)] = hwnd
                    self._build_aux_tab(aux_tab, i + 1, win)

            for col in range(ITEMS_PER_ROW):
                self.scrollable_frame.grid_columnconfigure(col, weight=1)

        self.update_list_style()
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def _build_main_tab(self, parent):
        self.gui_builder.build_main_tab_ui(parent)

    def _build_aux_tab(self, parent, idx, win_obj):
        self.gui_builder.build_aux_tab_ui(parent, idx, win_obj)

    def set_main_window(self, hwnd):
        """리스트에서 버튼 클릭 시 해당 창을 메인으로 설정"""
        # 1. 현재 hwnd에 해당하는 윈도우 객체 찾기
        target_win = None

        # self.windows 리스트에서 찾기
        if hasattr(self, 'windows'):
            for win in self.windows:
                if win._hWnd == hwnd:
                    target_win = win
                    break

        if target_win is None:
            self.log(f"❌ 윈도우를 찾을 수 없습니다: {hwnd}")
            return
        # ========================================================
        # [▼ 추가된 부분] 기존 메인 창이 있다면 최소화(내리기)
        # ========================================================
        # self.main_window_obj가 존재하고, 그게 지금 선택한 창이 아니라면(즉, 다른 창으로 바꿀 때)
        if self.main_window_obj and self.main_window_obj._hWnd != hwnd:
            try:
                # 기존 메인 창을 최소화합니다.
                utils.minimize_window(self.main_window_obj._hWnd)
            except Exception as e:
                print(f"기존 메인창 정리 실패: {e}")
        # ========================================================
        # 2. 내부 변수 업데이트
        self.main_hwnd_id = hwnd
        self.main_window_obj = target_win
        self.hunter.target_hwnd = hwnd  # 봇 로직에도 메인 창 핸들 전달

        # ========================================================
        # [★ 핵심 수정] 메인이 되었으니, '활성 보조창' 변수에서 즉시 삭제!
        # ========================================================
        if self.active_sub_hwnd == hwnd:
            self.active_sub_hwnd = None
        # ========================================================

        self.log(f"★ 메인 윈도우 변경됨: {target_win.title}")

        # 3. 윈도우 이동 (메인 위치로 이동)
        try:
            w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
            h = getattr(config, 'MAIN_WINDOW_HEIGHT', 720)
            # config.START_X, START_Y 위치로 이동
            utils.move_and_show_window(hwnd, config.START_X, config.START_Y, w, h)
        except Exception as e:
            print(f"창 이동 실패: {e}")

        # 4. UI 전체 새로고침 (메인이 리스트 맨 위로 올라가게 재정렬)
        self.refresh_window_buttons()

    def on_main_radio_changed(self):
        """메인 변경 -> 내부 변수 업데이트 -> 리스트 재정렬(Refresh)"""
        hwnd = self.selected_main_var.get()
        if hwnd in self.window_map:
            self.main_hwnd_id = hwnd
            self.main_window_obj = self.window_map[hwnd]
            self.hunter.target_hwnd = hwnd

            # 메인 창 이동
            w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
            h = getattr(config, 'MAIN_WINDOW_HEIGHT', 720)
            utils.move_and_show_window(hwnd, config.START_X, config.START_Y, w, h)

            self.log(f"★ 메인 설정 변경됨: {self.main_window_obj.title}")

            # [핵심 3] 변경 즉시 UI 새로고침 (메인을 맨 위로 올리기 위해)
            self.refresh_window_buttons()

    def on_tab_changed(self, event):
        """[핵심 4] 탭 클릭 시 해당 보조창 활성화"""
        try:
            # 현재 선택된 탭의 위젯 이름(ID) 가져오기
            selected_tab_id = self.notebook.select()

            # 메인 탭이면 무시 (매핑에 없음)
            if selected_tab_id not in self.tab_to_hwnd:
                return

            target_hwnd = self.tab_to_hwnd[selected_tab_id]

            # 이미 활성화된 창이면 무시 (깜빡임 방지)
            if self.active_sub_hwnd == target_hwnd:
                return

            # 해당 윈도우 객체 찾아서 띄우기 (강제 활성화)
            if target_hwnd in self.window_map:
                win_obj = self.window_map[target_hwnd]
                self.activate_sub_window(win_obj, force_show=True)

        except Exception as e:
            # 초기화 중 발생할 수 있는 에러 무시
            pass

    # [NEW] 버튼 클릭 시 호출되는 토글 함수
    def toggle_sub_window(self, hwnd):
        if hwnd in self.window_map:
            # 윈도우 객체를 찾아 activate_sub_window에 넘김
            self.activate_sub_window(self.window_map[hwnd])

    # [수정] 보조 창 켜기/끄기 및 버튼 색상 변경 로직
    def activate_sub_window(self, win, force_show=False):
        target_hwnd = win._hWnd

        # =================================================================
        # [NEW] 1. 메인 윈도우인 경우: 제자리에서 내렸다(최소화) 올렸다(복구) 토글
        # =================================================================
        if target_hwnd == self.main_hwnd_id:
            # (1) 현재 최소화 상태라면 -> 복구 (메인 위치로)
            if win32gui.IsIconic(target_hwnd):
                w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
                h = getattr(config, 'MAIN_WINDOW_HEIGHT', 720)

                # 메인 위치(START_X, START_Y)로 복구
                utils.move_and_show_window(target_hwnd, config.START_X, config.START_Y, w, h)

                # 버튼 빨간색(켜짐)
                if target_hwnd in self.show_buttons:
                    self.show_buttons[target_hwnd].config(bg="red", fg="white")

            # (2) 현재 화면에 떠 있다면 -> 최소화 (숨김)
            else:
                utils.minimize_window(target_hwnd)

                # 버튼 회색(꺼짐)
                if target_hwnd in self.show_buttons:
                    self.show_buttons[target_hwnd].config(bg="lightgray", fg="black")

            return  # 메인 처리 끝났으니 리턴


        # 2. [끄기 로직] 이미 켜져있는 창을 다시 누른 경우
        # (force_show가 False일 때만 토글 동작)
        if self.active_sub_hwnd == target_hwnd and not force_show:
            utils.minimize_window(target_hwnd)  # 창 내리기

            # 버튼 색상 원래대로(회색) 복구
            if target_hwnd in self.show_buttons:
                self.show_buttons[target_hwnd].config(bg="lightgray", fg="black")

            self.active_sub_hwnd = None
            self.update_list_style()
            return

        # 3. [켜기 로직] 새로운 창 띄우기
        try:
            # (A) 기존에 켜져 있던 다른 창이 있다면? -> 내리고 회색으로 변경
            if self.active_sub_hwnd and self.active_sub_hwnd != target_hwnd:
                prev_hwnd = self.active_sub_hwnd

                utils.minimize_window(prev_hwnd)
                if prev_hwnd in self.show_buttons:
                    self.show_buttons[prev_hwnd].config(bg="lightgray", fg="black")

            # (B) 새 창 위치 계산 및 이동
            main_w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
            sub_w = getattr(config, 'SUB_WINDOW_WIDTH', 800)
            sub_h = getattr(config, 'SUB_WINDOW_HEIGHT', 600)

            target_x = config.START_X + main_w
            target_y = config.START_Y

            utils.move_and_show_window(target_hwnd, target_x, target_y, sub_w, sub_h)
            self.active_sub_hwnd = target_hwnd

            # (C) 현재 버튼을 빨간색으로 변경
            if target_hwnd in self.show_buttons:
                self.show_buttons[target_hwnd].config(bg="red", fg="white")

            self.update_list_style()

        except Exception as e:
            self.log(f"보조창 이동 실패: {e}")

    def update_list_style(self):
        """테두리 색상 업데이트"""
        for hwnd, frame in self.ui_rows.items():
            try:
                if hwnd == self.main_hwnd_id:
                    frame.config(highlightbackground="red", highlightcolor="red", highlightthickness=3)
                elif hwnd == self.active_sub_hwnd:
                    frame.config(highlightbackground="blue", highlightcolor="blue", highlightthickness=3)
                else:
                    frame.config(highlightbackground="lightgray", highlightcolor="lightgray", highlightthickness=1)
            except:
                pass

    # ... (start_bot, stop_bot, manual_f7, log, load_initial_model, preview_loop, run_loop, update_image 는 기존 유지)
    def start_bot(self):
        self.is_running = True

        # [시작 시 초기화]
        self.start_time = time.time()  # 현재 시간 기록 (여기서부터 시간 흐름)
        self.tel_count = 0  # 횟수 0으로 리셋

        # UI 초기화 (시작 버튼 누르면 00:00:00, 0회로 바뀜)
        if hasattr(self, 'lbl_run_time'):
            self.lbl_run_time.config(text="00:00:00")
        if hasattr(self, 'lbl_tel_count'):
            self.lbl_tel_count.config(text="0 회")

        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self.run_loop, daemon=True).start()
        self.log(">>> AI 자동 사냥 시작")

    def stop_bot(self):
        self.is_running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.log(">>> AI 자동 사냥 중지")

    def manual_f7(self):
        try:
            self.log("🖱️ 수동 F7 전송")
            if self.main_window_obj:
                utils.bring_window_to_front(self.main_window_obj._hWnd)
            self.hunter.arduino.send_f7()
        except Exception as e:
            self.log(f"F7 실패: {e}")

    def test_routine(self):
        def _run():
            try:
                # 1. 콤보박스에서 선택된 루틴 이름 가져오기
                if not hasattr(self, 'routine_combo'):
                    self.log("❌ UI 로딩 중 오류: 콤보박스를 찾을 수 없습니다.")
                    return

                target_routine = self.routine_combo.get()

                if not target_routine:
                    self.log("⚠️ 실행할 루틴을 선택해주세요.")
                    return

                # 2. config.SCHEDULE_LIST에서 해당 루틴의 target 찾기
                # 기본값은 "ALL"로 두지만, 설정이 있으면 덮어씁니다.
                target_scope = "ALL"

                for item in config.SCHEDULE_LIST:
                    if item["routine"] == target_routine:
                        target_scope = item["target"]
                        break  # 첫 번째 발견된 설정 사용

                self.log(f"🧪 테스트 실행: {target_routine}")
                self.log(f"   👉 대상: {target_scope}")

                # 3. 실행 (이제 설정된 타겟인 ["사이술", ...]이 넘어갑니다)
                self.execute_scheduled_job(target_routine, target_scope)

            except Exception as e:
                self.log(f"test_routine 실패: {e}")
                import traceback
                traceback.print_exc()

        # 별도 스레드를 만들어서 실행
        threading.Thread(target=_run, daemon=True).start()

    # [NEW] 이름 또는 "ALL"을 받아서 대상 윈도우(들)을 찾아내는 함수
    # [NEW] 이름(문자열) 또는 이름목록(배열)을 받아서 대상 윈도우들을 찾아내는 함수
    def get_target_windows(self, target_scope):
        """
        target_scope:
          - "ALL" : 모든 창
          - "설화검" : 문자열 하나
          - ["설화검", "요정캐릭"] : 이름 배열
        """

        # 1. "ALL"인 경우 바로 전체 반환
        # (리스트로 ["ALL"] 이렇게 들어올 경우도 대비)
        if target_scope == "ALL" or target_scope == "전체" or (
                isinstance(target_scope, list) and "ALL" in target_scope):
            return self.windows

        targets = []

        # 2. 입력값을 무조건 리스트 형태로 통일 (편리한 처리를 위해)
        # 예: "설화검" -> ["설화검"]
        target_names = []
        if isinstance(target_scope, list):
            target_names = target_scope
        else:
            target_names = [str(target_scope)]

        # 3. 윈도우 목록을 돌면서, 타겟 이름 목록에 있는지 확인
        for win in self.windows:
            # 인식된 이름 가져오기 (없으면 윈도우 제목 사용)
            recog_name = self.recognized_names.get(win._hWnd, win.title)

            # 내 이름이 타겟 리스트 안에 포함되어 있는가?
            # 예: "설화검" 가 ["설화검", "요정캐릭"] 안에 있는가? -> True
            if recog_name in target_names:
                targets.append(win)

        if not targets:
            self.log(f"⚠️ 지정된 대상 {target_names} 을(를) 찾을 수 없습니다.")

        return targets

    def log(self, msg):
        timestamp = time.strftime('%H:%M:%S')
        full_msg = f"[{timestamp}] {msg}\n"
        print(msg)
        if self.main_log_widget:
            self.main_log_widget.insert(tk.END, full_msg)
            self.main_log_widget.see(tk.END)

    def load_initial_model(self):
        success, msg = self.hunter.load_model()
        self.log(msg)

    def preview_loop(self):
        while True:
            # [수정] 봇이 실행 중일 때는 미리보기 스레드가 화면 갱신을 멈춤 (충돌 방지)
            if not self.is_running:
                target = self.main_window_obj
                if target:
                    try:
                        l, t, w, h = int(target.left), int(target.top), int(target.width), int(target.height)
                        frame = self.hunter.capture_screen(l, t, w, h)
                        # 봇이 꺼져있을 때만 여기서 업데이트
                        self.root.after(0, self.update_image, self.main_canvas, frame, (800, 450))
                    except:
                        pass
            time.sleep(0.1)

    def run_loop(self):
        while self.is_running:
            try:
                if not self.main_window_obj:
                    time.sleep(1)
                    continue

                # ★ 중요: 루틴 작업 중이면 사냥 로직 건너뜀 (Pause)
                #if self.is_routine_processing:
                    #time.sleep(1)
                    #continue

                # ==========================================
                # [1] 가동 시간 실시간 업데이트 로직
                # ==========================================
                if self.start_time:
                    elapsed = int(time.time() - self.start_time)
                    h = elapsed // 3600
                    m = (elapsed % 3600) // 60
                    s = elapsed % 60
                    time_str = f"{h:02}:{m:02}:{s:02}"
                    # UI 갱신
                    self.root.after(0, lambda t=time_str: self.lbl_run_time.config(text=t))

                # 1. 사냥터 위치 체크
                is_dungeon, loc_img, val = self.hunter.check_location(self.main_window_obj, self.offset_x,
                                                                      self.offset_y)

                if loc_img is not None:
                    self.root.after(0, self.update_image, self.loc_canvas, loc_img)

                if is_dungeon:
                    self.root.after(0, lambda: self.lbl_location_status.config(text="✔ 사냥터 (정상)", fg="green"))

                    # [수정] detect_and_attack이 반환하는 '그림 그려진 frame'을 받습니다.
                    processed_frame, is_triggered = self.hunter.detect_and_attack(self.main_window_obj)

                    # ==========================================
                    # [2] 인식텔 카운트 로직
                    # ==========================================
                    if is_triggered:
                        self.tel_count += 1
                        # UI 갱신
                        self.root.after(0, lambda c=self.tel_count: self.lbl_tel_count.config(text=f"{c} 회"))

                    # [수정] 결과 이미지가 있다면 메인 화면(Canvas)에 업데이트 합니다.
                    if processed_frame is not None:
                        self.root.after(0, self.update_image, self.main_canvas, processed_frame, (800, 450))
                else:
                    self.root.after(0, lambda: self.lbl_location_status.config(text="❌ 마을/인식불가", fg="red"))

                    # 사냥터가 아닐 때도 화면은 보여줘야 하니 원본이라도 출력 (선택사항)
                    # frame = self.hunter.capture_screen(...)
                    # self.root.after(0, self.update_image, self.main_canvas, frame, (800, 450))

                time.sleep(0.01)
            except Exception as e:
                self.log(f"에러: {e}")
                traceback.print_exc()  # 에러 상세 출력
                time.sleep(1)

    def update_image(self, widget, cv2_img, size=None):
        if cv2_img is None: return
        try:
            rgb_img = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb_img)
            if size:
                pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)
            tk_img = ImageTk.PhotoImage(image=pil_img)
            widget.configure(image=tk_img, text="")
            widget.image = tk_img
        except:
            pass

    # main.py 내부의 메서드 수정

    # ------------------------------------------------------------------
    # [NEW] 스케줄러 & 전체 실행 로직 (수정됨)
    # ------------------------------------------------------------------
    def schedule_loop(self):
        """백그라운드에서 매분 시간을 체크하고 설정된 루틴을 실행"""
        self.log("🕒 스케줄러가 시작되었습니다.")
        last_run_time = ""

        while True:
            now_str = time.strftime("%H:%M")  # 예: "09:10"

            # 1. 1분이 지났는지 먼저 체크 (중복 실행 방지)
            if now_str != last_run_time:

                # 2. config.SCHEDULE_LIST를 순회하며 현재 시간과 맞는 게 있는지 확인
                target_routine = None
                target_scope = "ALL"  # 기본값

                for item in config.SCHEDULE_LIST:
                    if item["time"] == now_str:
                        target_routine = item["routine"]
                        target_scope = item.get("target", "ALL")
                        break  # 찾았으면 루프 탈출

                # 3. 맞는 시간이 있으면 실행
                if target_routine:

                    # ========================================================
                    # [▼ 추가] 체크박스가 켜져 있으면 실행 스킵
                    # ========================================================
                    if self.disable_routine_var.get():
                        self.log(f"🛑 [스킵] '{target_routine}' 예약 시간이지만 '루틴 실행안함'이 체크됨.")
                        last_run_time = now_str  # 시간은 갱신해서 계속 시도하지 않게 함
                        continue
                    # ========================================================

                    self.log(f"⏰ [알림] 예약된 시간({now_str})입니다. '{target_routine}' 루틴을 시작합니다.")
                    last_run_time = now_str  # 실행 시간 기록

                    # 해당 루틴 이름으로 실행
                    self.execute_scheduled_job(target_routine, target_scope)

            time.sleep(1)

    def _action_ensure_pss_state(self, win_obj, step_data):
        """
        [PSS 상태 제어 - ON/OFF 통합]
        1. 현재 색상을 분석해 ON(붉은색)인지 OFF(회색)인지 판별
        2. desired_state ("ON" 또는 "OFF")와 비교
        3. 서로 다르면 클릭하여 상태 변경
        """
        try:
            target_img = step_data.get("target_image")
            # 원하는 상태 가져오기 (기본값은 ON)
            desired_state = step_data.get("desired_state", "ON").upper()
            desc = step_data.get("desc", f"PSS {desired_state} 전환")

            print(f"      🕹️ [PSS 제어] 목표: {desired_state} | {desc}")

            # 1. 버튼 위치 찾기
            found, pos = self._check_image_on_screen(win_obj, target_img, timeout=2.0)
            if not found:
                print(f"      ❌ PSS 버튼 위치를 찾을 수 없습니다.")
                return

            # 2. 이미지 잘라내기 (Crop) 및 색상 분석
            full_path = os.path.join(routine_config.BASE_IMG_PATH, target_img)
            template = cv2.imread(full_path)
            h, w = template.shape[:2]

            l, t, _, _ = win_obj.left, win_obj.top, win_obj.width, win_obj.height
            screen_img = self.hunter.capture_screen(l, t, win_obj.width, win_obj.height)

            crop_x, crop_y = pos[0], pos[1]
            margin_w, margin_h = int(w * 0.25), int(h * 0.25)

            roi = screen_img[crop_y + margin_h: crop_y + h - margin_h,
            crop_x + margin_w: crop_x + w - margin_w]

            avg_color = np.mean(roi, axis=(0, 1))  # [Blue, Green, Red]
            blue, green, red = avg_color[0], avg_color[1], avg_color[2]

            # 3. 현재 상태 판별 (Red가 압도적이면 ON)
            is_current_on = (red > blue + 20 and red > green + 20)
            current_status_str = "ON (붉은색)" if is_current_on else "OFF (회색)"

            print(f"      📊 현재 상태: {current_status_str} (R={red:.1f}, G={green:.1f}, B={blue:.1f})")

            # 4. 행동 결정 (현재 상태 vs 원하는 상태)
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

            # 5. 클릭 실행
            if should_click:
                offset_x = step_data.get("x", 0)
                offset_y = step_data.get("y", 0)
                utils.click_at(pos[0] + offset_x, pos[1] + offset_y)
                time.sleep(0.5)

        except Exception as e:
            print(f"      ⚠️ PSS 제어 에러: {e}")
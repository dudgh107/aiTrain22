import tkinter as tk
from tkinter import scrolledtext, ttk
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

        # 미리보기 스레드
        threading.Thread(target=self.preview_loop, daemon=True).start()

        # [NEW] 스케줄러 시작
        threading.Thread(target=self.schedule_loop, daemon=True).start()

    def _init_ui(self):
        self.selected_main_var = tk.IntVar(value=0)
        self.client_list_frame = None
        self.gui_builder.init_main_layout()

    def refresh_window_buttons(self):
        """윈도우 목록 갱신 (가로 배치 Grid 적용)"""

        if not hasattr(self, 'scrollable_frame') or self.scrollable_frame is None:
            return

        # 1. 탭 이벤트 잠시 끄기 & 기존 위젯 청소
        try:
            self.notebook.unbind("<<NotebookTabChanged>>")
        except:
            pass

        # 스크롤 프레임 내부 비우기 (중요)
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        # 탭 초기화
        self.tab_to_hwnd = {}
        for tab in self.notebook.tabs():
            self.notebook.forget(tab)

        # 메인 탭(모니터링) 다시 생성
        main_tab = tk.Frame(self.notebook, bg="#f0f0f0")
        self.notebook.add(main_tab, text=" 모니터링 ")
        self._build_main_tab(main_tab)

        # 2. 윈도우 목록 가져오기
        try:
            windows = self.hunter.get_lineage_windows()
        except AttributeError:
            windows = []
        self.windows = windows
        self.window_map = {win._hWnd: win for win in windows}

        # 3. 목록 채우기 (Grid 배치)
        if not windows:
            tk.Label(self.scrollable_frame, text="리니지 창 없음", font=self.font_std, bg="white").pack(pady=10)
        else:
            # 메인 윈도우를 리스트 맨 앞으로
            current_selection = None
            if self.main_window_obj:
                current_selection = self.main_window_obj._hWnd
                for i, win in enumerate(self.windows):
                    if win._hWnd == current_selection:
                        self.windows.insert(0, self.windows.pop(i))
                        break

            # ========================================================
            # [수정됨] 가로 배치 설정 (한 줄에 2개씩)
            # ========================================================
            ITEMS_PER_ROW = 2  # 한 줄에 몇 개씩 넣을지 설정 (2개 추천)

            # 메인/보조 창 이동용 좌표
            main_w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
            sub_x = config.START_X + main_w
            sub_y = config.START_Y
            sub_w = getattr(config, 'SUB_WINDOW_WIDTH', 800)
            sub_h = getattr(config, 'SUB_WINDOW_HEIGHT', 600)

            for i, win in enumerate(self.windows):
                hwnd = win._hWnd
                is_main = (self.main_window_obj and hwnd == self.main_window_obj._hWnd)



                # Grid 위치 계산 (행, 열)
                row_idx = i // ITEMS_PER_ROW
                col_idx = i % ITEMS_PER_ROW

                # 각 클라이언트를 담을 작은 박스 (Cell)
                cell_frame = tk.Frame(self.scrollable_frame, bd=1, relief="solid",
                                      bg="white" if not is_main else "#e3f2fd")  # 메인은 색 다르게

                # grid로 배치 (sticky="ew"로 가로 꽉 채움)
                cell_frame.grid(row=row_idx, column=col_idx, padx=2, pady=2, sticky="nsew")

                # 버튼 텍스트 구성
                # 너무 길면 잘리니까 앞에서 8글자만 보여주거나 조절
                title_short = win.title if len(win.title) < 10 else win.title[:8] + ".."
                btn_text = f"[{i + 1}] {title_short}"
                if is_main: btn_text = f"★ {btn_text}"

                is_active_sub = (self.active_sub_hwnd == hwnd)
                bg_color = "#2196F3" if is_main else "#f0f0f0"
                fg_color = "white" if is_main else "black"

                # [1] 이름 버튼 (메인 설정 기능)
                btn = tk.Button(cell_frame, text=btn_text, font=("맑은 고딕", 8),
                                bg=bg_color, fg=fg_color, width=12,  # 너비 고정
                                command=lambda h=hwnd: self.set_main_window(h))
                btn.pack(side="left", fill="both", expand=True, padx=1)

                is_actually_visible = not win.isMinimized

                # 2. 색상 결정 (실제로 보이면 빨강, 아니면 회색)
                curr_bg = "red" if is_actually_visible else "lightgray"
                curr_fg = "white" if is_actually_visible else "black"

                # 3. [중요] 만약 실제로 떠 있다면, 봇의 기억(변수)도 업데이트해줌 (동기화)
                # (단, 메인 윈도우가 아닌 경우에만)
                if is_actually_visible and not is_main:
                    self.active_sub_hwnd = hwnd

                # 4. 버튼 생성
                show_btn = tk.Button(cell_frame, text="Show", font=("Arial", 7),
                                     bg=curr_bg, fg=curr_fg,
                                     command=lambda h=hwnd: self.toggle_sub_window(h))

                show_btn.pack(side="right", fill="y", padx=1)

                self.show_buttons[hwnd] = show_btn

               # --- 우측 탭 생성 (메인은 제외) ---
                if not is_main:
                    tab_title = f" {title_short} "
                    aux_tab = tk.Frame(self.notebook, bg="#f0f0f0")
                    self.notebook.add(aux_tab, text=tab_title)
                    self.tab_to_hwnd[str(aux_tab)] = hwnd
                    self._build_aux_tab(aux_tab, i + 1, win)

            # Grid 컬럼 비율 조정 (꽉 차게)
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

        # 1. 메인 창 보호 (메인 창은 보조 화면으로 못 보냄)
        if target_hwnd == self.main_hwnd_id:
            self.log("⚠️ 메인 창은 보조 화면으로 띄울 수 없습니다.")
            return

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
        try:
            self.execute_scheduled_job("OPEN_MAIL", "ALL")
        except Exception as e:
            self.log(f"test_routine 실패: {e}")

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
                    self.log(f"⏰ [알림] 예약된 시간({now_str})입니다. '{target_routine}' 루틴을 시작합니다.")
                    last_run_time = now_str  # 실행 시간 기록

                    # 해당 루틴 이름으로 실행
                    self.execute_scheduled_job(target_routine, target_scope)

            time.sleep(1)

    def execute_scheduled_job(self, routine_name, target_scope="ALL"):
        """메인창 -> 보조창 순서대로 루틴 실행"""
        # [수정] 인자로 routine_name을 받아서 그 루틴을 실행함

        # 1. 사냥 일시정지 (run_loop가 멈춤)
        self.is_routine_processing = True
        self.log("⚠️ 전체 루틴 수행을 위해 사냥을 잠시 멈춥니다.")

        # [변경] config에서 읽는 게 아니라 매개변수로 받은 이름을 사용
        target_routine = routine_name

        # 2. 실행 대상 수집 (메인 + 보조창들)
        targets = []

        # (1) 메인 포함 여부 확인
        if target_scope in ["ALL", "MAIN"]:
            if self.main_window_obj:
                targets.append(self.main_window_obj)

        # (2) 보조 포함 여부 확인
        if target_scope in ["ALL", "SUB"]:
            # window_map에는 모든 창이 들어있으므로 메인이 아닌 것만 골라냄
            for hwnd, win in self.window_map.items():
                if win != self.main_window_obj:
                    targets.append(win)

        self.log(f"📋 총 {len(targets)}개의 창에서 '{target_routine}' 작업을 수행합니다.")

        # 3. 순차 실행 (하나 끝나면 다음거)
        for idx, win in enumerate(targets):
            self.log(f"▶ [{idx + 1}/{len(targets)}] {win.title} 작업 중...")

            # 여기서 'run_routine_sync'를 씁니다. (끝날 때까지 대기)
            self.routine_manager.run_routine_sync(win, target_routine)

            # 창 사이에 잠깐 쉼
            time.sleep(1.0)

        # 4. 사냥 재개
        self.log("🎉 모든 루틴 완료! 사냥을 다시 시작합니다.")
        self.is_routine_processing = False

        # 메인 창 복귀
        if self.main_window_obj:
            utils.bring_window_to_front(self.main_window_obj._hWnd)


if __name__ == "__main__":
    root = tk.Tk()
    app = LineageBotGUI(root)
    root.mainloop()
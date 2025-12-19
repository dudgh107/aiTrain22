import tkinter as tk
from tkinter import scrolledtext
from PIL import Image, ImageTk
import cv2
import threading
import time
import config as config
from bot_logic import LineageAutoHunter
import pygetwindow as gw 
import traceback  
import utils

class LineageBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Bot (Modular Ver)")
        self.font_bold = ("Malgun Gothic", 12, "bold")

        self.hunter = LineageAutoHunter()
        
        self.is_running = False
        self.offset_x = config.BASE_OFFSET_X
        self.offset_y = config.BASE_OFFSET_Y
        self.last_loc_state = None
        self.target_window = None # [중요] 타겟 윈도우 변수 초기화

        self.cnt_return = 0
        self.cnt_die = 0
        self.cnt_teleport = 0
        
        self._init_ui()
        self.root.after(100, self.load_initial_model)
        threading.Thread(target=self.preview_loop, daemon=True).start()

    def _init_ui(self):
        # 1. 창 크기 및 위치 설정
        win_w = 1700
        win_h = 750 # 높이를 조금 늘렸습니다
        screen_h = self.root.winfo_screenheight()
        x_pos = 0
        y_pos = screen_h - win_h - 60
        self.root.geometry(f"{win_w}x{win_h}+{x_pos}+{y_pos}")

        # 2. 메인 모니터링 영역 (왼쪽 검은 화면)
        self.left_frame = tk.Frame(self.root, width=960, height=540, bg="black")
        self.left_frame.pack(side="left", fill="both", expand=True)
        
        self.main_canvas = tk.Label(self.left_frame, text="게임 대기중...", fg="white", bg="black")
        self.main_canvas.pack(expand=True, fill="both")
        
        # 3. 사이드바 (오른쪽 제어 패널)
        self.sidebar = tk.Frame(self.root, bg="#f0f0f0", width=600)
        self.sidebar.pack(side="right", fill="both", expand=True)

        self.top_panel = tk.Frame(self.sidebar, bg="#f0f0f0")
        self.top_panel.pack(side="top", fill="both", expand=True, padx=5, pady=5)

        # 상단 패널을 좌/우로 나눔
        self.panel_left = tk.Frame(self.top_panel, bg="#f0f0f0")
        self.panel_left.pack(side="left", fill="both", expand=True, padx=5)

        self.panel_right = tk.Frame(self.top_panel, bg="#f0f0f0")
        self.panel_right.pack(side="right", fill="both", expand=True, padx=5)

        # =========================================================
        # [복구됨] 좌측 패널: 위치 상태, 통계, 상태 메시지
        # =========================================================
        self.lbl_location_status = tk.Label(self.panel_left, text="[ 위치 인식 상태 ]", font=("맑은 고딕", 12, "bold"), bg="#f0f0f0")
        self.lbl_location_status.pack(pady=10)

        self.loc_canvas = tk.Label(self.panel_left, text="No Data", bg="darkgray", width=30, height=2)
        self.loc_canvas.pack(pady=5)

        self.stats_frame = tk.LabelFrame(self.panel_left, text="[ 사냥 통계 ]", font=("맑은 고딕", 11, "bold"), padx=10, pady=10)
        self.stats_frame.pack(fill="x", pady=20)

        # 통계 항목 생성 함수 호출
        self.create_stat_row(self.stats_frame, "🏠 마을귀환", "cnt_restart", "blue")
        self.create_stat_row(self.stats_frame, "☠️  사 망", "cnt_die", "red")
        self.create_stat_row(self.stats_frame, "⚡ 인식텔", "cnt_teleport", "purple")

        self.lbl_status = tk.Label(self.panel_left, text="현재 상태: 대기중 💤", font=("맑은 고딕", 11), fg="green", bg="#f0f0f0")
        self.lbl_status.pack(pady=20)

        # =========================================================
        # [복구됨] 우측 패널: 봇 제어 버튼 + [신규] 클라이언트 관리
        # =========================================================
        
        # 1. 봇 제어 버튼 (시작/중지/테스트)
        self.control_frame = tk.LabelFrame(self.panel_right, text="[ 봇 제어 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.control_frame.pack(fill="x", pady=10)

        self.btn_start = tk.Button(self.control_frame, text="▶ AI 시작", bg="#28a745", fg="white", font=("맑은 고딕", 12, "bold"), command=self.start_bot)
        self.btn_start.pack(fill="x", pady=5)

        self.btn_stop = tk.Button(self.control_frame, text="⏹ 중지", bg="#dc3545", fg="white", font=("맑은 고딕", 12, "bold"), command=self.stop_bot)
        self.btn_stop.pack(fill="x", pady=5)

        self.btn_test = tk.Button(self.control_frame, text="🛠 F7 클릭 테스트", bg="orange", fg="white", command=self.manual_f7)
        self.btn_test.pack(fill="x", pady=5)

        # 2. 클라이언트 관리 (2열 배치 디자인 적용)
        self.window_select_frame = tk.LabelFrame(self.panel_right, text="[ 클라이언트 관리 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.window_select_frame.pack(fill="x", pady=5)

        self.btn_refresh = tk.Button(self.window_select_frame, text="🔄 목록 새로고침", command=self.refresh_window_buttons, height=1)
        self.btn_refresh.pack(side="top", fill="x", pady=(0, 5))

        # 리스트가 들어갈 프레임
        self.client_list_frame = tk.Frame(self.window_select_frame)
        self.client_list_frame.pack(fill="both", expand=True)

        # =========================================================
        # 하단: 로그 영역
        # =========================================================
        self.log_group = tk.LabelFrame(self.sidebar, text="[ 시스템 로그 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.log_group.pack(side="bottom", fill="both", expand=True, padx=5, pady=5)

        self.log_text = scrolledtext.ScrolledText(self.log_group, height=10, state='normal')
        self.log_text.pack(fill="both", expand=True)

        # 변수 초기화
        self.selected_main_var = tk.IntVar(value=0)
        self.main_hwnd_id = None
        self.main_window_obj = None
        self.window_map = {} 
        self.ui_rows = {}

        # 초기 실행
        self.refresh_window_buttons()
        
    def create_stat_row(self, parent, title, var_name, color):
        lbl = self.create_stat_card(parent, title, "#f0f0f0", color)
        if var_name == "cnt_restart": self.lbl_return_val = lbl
        elif var_name == "cnt_die": self.lbl_death_val = lbl
        elif var_name == "cnt_teleport": self.lbl_teleport_val = lbl

    def create_stat_card(self, parent, title, bg_color, text_color):
        frame = tk.Frame(parent, bg=bg_color, padx=10, pady=8)
        frame.pack(fill="x", padx=15, pady=3)
        tk.Label(frame, text=title, font=self.font_bold, bg=bg_color, fg=text_color).pack(side="left")
        val_label = tk.Label(frame, text="0 회", font=self.font_bold, bg=bg_color, fg=text_color)
        val_label.pack(side="right")
        return val_label

    def refresh_window_buttons(self):
        """[수정] 리니지 창 목록을 2열 그리드로 배치"""
        # 1. 기존 목록 삭제
        for widget in self.client_list_frame.winfo_children():
            widget.destroy()
        
        self.window_map = {}

        try:
            windows = gw.getWindowsWithTitle("Lineage")
        except:
            windows = []
            self.log(">> 윈도우 검색 오류")

        if not windows:
            tk.Label(self.client_list_frame, text="실행된 창이 없습니다.").pack(pady=5)
            return

        # 2. 그리드 컬럼 설정 (반반 나누기)
        self.client_list_frame.grid_columnconfigure(0, weight=1)
        self.client_list_frame.grid_columnconfigure(1, weight=1)

        # 3. 목록 생성 (2열 배치)
        for i, win in enumerate(windows):
            hwnd = win._hWnd
            self.window_map[hwnd] = win 

            # 그리드 위치 계산 (i가 0,1,2,3... 일 때)
            row_idx = i // 2   # 0, 0, 1, 1, 2... (줄 번호)
            col_idx = i % 2    # 0, 1, 0, 1, 0... (칸 번호)

            # 개별 아이템 프레임 (테두리 추가해서 구분감 줌)
            item_frame = tk.Frame(self.client_list_frame, bd=0, bg="white", 
                                  highlightbackground="lightgray", highlightcolor="lightgray", highlightthickness=2)
            item_frame.grid(row=row_idx, column=col_idx, sticky="ew", padx=3, pady=3)
            
            # 나중에 색을 바꾸기 위해 저장
            self.ui_rows[hwnd] = item_frame
            # [라디오] 메인
            rb = tk.Radiobutton(item_frame, text="Main", variable=self.selected_main_var, 
                                value=hwnd, command=self.on_main_radio_changed, 
                                bg="white", font=("맑은 고딕", 9))
            rb.pack(side="left", padx=2)

            # [버튼] 보조 띄우기 (텍스트 간소화)
            # 예: "Win 1 ▶ 보조"
            btn_text = f"Win {i+1} ▶ 보조"
            btn = tk.Button(item_frame, text=btn_text, bg="#e1e1e1", font=("맑은 고딕", 9),
                            command=lambda w=win: self.activate_sub_window(w), height=1)
            btn.pack(side="left", fill="x", expand=True, padx=2)

        self.log(f"총 {len(windows)}개의 클라이언트 발견 (2열 배치)")
        
        if self.main_hwnd_id and self.main_hwnd_id in self.window_map:
            self.selected_main_var.set(self.main_hwnd_id)
        else:
            self.selected_main_var.set(0)
            
        # 스타일 업데이트 호출
        self.update_list_style()
    def update_list_style(self):
        """현재 상태(메인, 보조)에 따라 리스트의 테두리 색상을 변경"""
        for hwnd, frame in self.ui_rows.items():
            try:
                # 1. 메인 창인 경우 -> 빨간색 (Red)
                if hwnd == self.main_hwnd_id:
                    frame.config(highlightbackground="red", highlightcolor="red", highlightthickness=3)
                
                # 2. 현재 활성화된 보조 창인 경우 -> 초록색 (Green)
                elif hwnd == self.active_sub_hwnd:
                    frame.config(highlightbackground="#00D26A", highlightcolor="#00D26A", highlightthickness=3)
                
                # 3. 일반 상태 -> 회색 (Gray)
                else:
                    frame.config(highlightbackground="lightgray", highlightcolor="lightgray", highlightthickness=1)
            except:
                pass
              
    def on_main_radio_changed(self):
        """라디오 버튼 선택 시 호출 -> 해당 창을 메인으로 설정"""
        selected_hwnd = self.selected_main_var.get()
        
        if selected_hwnd in self.window_map:
            win_obj = self.window_map[selected_hwnd]
            self.main_window_obj = win_obj
            self.main_hwnd_id = selected_hwnd
            self.hunter.target_hwnd = selected_hwnd # 봇 로직에도 타겟 전달
            
            # 메인 창 위치 잡기 (좌측 상단 0,0)
            # utils.move_and_show_window(hwnd, x, y, w, h)
            # 메인 창 크기는 고정(예: 800x600)하거나 현재 크기 유지
            utils.move_and_show_window(selected_hwnd, 0, 0, 800, 600)
            
            self.log(f"★ 메인 창 변경 완료: {selected_hwnd}")
        else:
            self.log("⚠️ 선택된 창을 찾을 수 없습니다.")

    def activate_sub_window(self, target_window_obj):
        """[보조창 버튼] 클릭 시 -> 메인 창 오른쪽에 붙이기"""
        target_hwnd = target_window_obj._hWnd
        
        # 1. 메인이 설정되어 있는지 확인
        if not self.main_hwnd_id:
            self.log("⚠️ 먼저 'Main' 라디오 버튼을 선택해주세요!")
            return
        
        # 2. 메인 창과 동일한지 체크 (메인을 보조로 띄우려 할 때)
        if target_hwnd == self.main_hwnd_id:
            self.log("⚠️ 이미 메인 창으로 설정되어 있습니다.")
            return

        try:
            # 3. 위치 계산 (메인 창 바로 오른쪽)
            main_w = 800 # 메인 창 너비 (설정값에 따라 변경 가능)
            
            target_x = main_w  # X = 800
            target_y = 0       # Y = 0
            
            # 4. 다른 보조 창들은 최소화 (선택 사항)
            # 현재 보고 싶은 것만 딱 띄우기 위해 나머지는 내림
            for hwnd, win in self.window_map.items():
                if hwnd != self.main_hwnd_id and hwnd != target_hwnd:
                    utils.minimize_window(hwnd)

            # 5. 해당 창 이동 및 활성화
            utils.move_and_show_window(target_hwnd, target_x, target_y, 800, 600)
            self.log(f"▷ 보조창 활성화: {target_hwnd}")
            
        except Exception as e:
            self.log(f"보조창 이동 실패: {e}")
    
    def log(self, msg):
        timestamp = time.strftime('%H:%M:%S')
        formatted_msg = f"[{timestamp}] {msg}"
        print(formatted_msg)
        if hasattr(self, 'log_text') and self.log_text is not None:
            try:
                self.log_text.insert(tk.END, f"{formatted_msg}\n")
                self.log_text.see(tk.END)
            except: pass
              
    def activate_specific_window(self, window_obj):
        try:
            target_hwnd = window_obj._hWnd
            self.log(f"🔄 창 정리 중... (Target: {target_hwnd})")

            # [추가된 로직] 1. 다른 모든 리니지 창 찾아서 최소화
            all_windows = gw.getAllWindows()
            for win in all_windows:
                # 제목에 Lineage가 있고, 타겟 창이 아니라면 -> 최소화
                if win.title and "Lineage" in win.title:
                    if win._hWnd != target_hwnd:
                        utils.minimize_window(win._hWnd)
            
            # 잠시 대기 (애니메이션 등 고려)
            time.sleep(0.1)

            # 2. 타겟 창만 강력하게 활성화 (utils 사용)
            utils.bring_window_to_front(target_hwnd)
            
            # 3. 봇 타겟 설정
            self.target_window = window_obj
            self.hunter.target_hwnd = target_hwnd
            
            self.log(f"🎯 타겟 설정 완료: {window_obj.title}")
            
        except Exception as e:
            self.log(f"창 전환 실패: {e}")
            traceback.print_exc()

    def load_initial_model(self):
        success, msg = self.hunter.load_model()
        self.log(msg)

    def update_stats(self):
        self.lbl_return_val.config(text=f"{self.cnt_return} 회")
        self.lbl_death_val.config(text=f"{self.cnt_die} 회")
        self.lbl_teleport_val.config(text=f"{self.cnt_teleport} 회")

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

    def start_bot(self):
        self.is_running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self.run_loop, daemon=True).start()
        self.log("자동 사냥 시작")

    def stop_bot(self):
        self.is_running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.log("사냥 중지")

    def manual_f7(self):
        try:
            self.hunter.activate_lineage()
            self.hunter.arduino.send_f7()
            self.log("🖱️ [수동] F7 신호 전송 완료!")
        except Exception as e:
            self.log(f"⚠️ 전송 실패: {e}")
            
    def preview_loop(self):
        while True:
            if not self.is_running and self.target_window is not None:
                try:
                    win = self.target_window
                    # [수정] 좌표 정수 변환 (안전장치)
                    l, t, w, h = int(win.left), int(win.top), int(win.width), int(win.height)
                    frame = self.hunter.capture_screen(l, t, w, h)
                    self.root.after(0, self.update_image, self.main_canvas, frame, (960, 540))
                except Exception:
                    pass
            time.sleep(0.1)

    def run_loop(self):
        """[수정] AI 사냥 루프: 함수명 불일치 수정 완료"""
        while self.is_running:
          
            try:
                if self.target_window:
                  game_window = self.target_window
                else:
                  game_window = self.hunter.get_game_window()
                
                if not game_window:
                    self.log("게임 창을 찾을 수 없습니다.")
                    time.sleep(2)
                    continue

                is_dungeon, loc_img, val = self.hunter.check_location(game_window, self.offset_x, self.offset_y)
                
                if loc_img is not None:
                    self.root.after(0, self.update_image, self.loc_canvas, loc_img)
                
                if is_dungeon:
                    if self.last_loc_state != "dungeon":
                        self.log(f"✅ 사냥터 진입 (정확도: {val:.2f})")
                        self.last_loc_state = "dungeon"
                        self.root.after(0, lambda: self.lbl_location_status.config(text="현재 상태: 사냥중 🔥", fg="green"))
                    
                    # [핵심 수정] process_frame -> detect_and_attack 으로 변경
                    frame, attack_triggered = self.hunter.detect_and_attack(game_window)
                    
                    # 이미 detect_and_attack 내부에서 공격(아두이노 F7)을 수행하므로 카운트만 올림
                    if attack_triggered:
                        self.cnt_teleport += 1
                        self.root.after(0, self.update_stats)
                    
                    
                    if frame is not None:
                        self.root.after(0, self.update_image, self.main_canvas, frame, (960, 540))

                else:
                    if self.last_loc_state != "village":
                        self.log("⛔ 대기중 (마을/이동)")
                        self.last_loc_state = "village"
                        self.root.after(0, lambda: self.lbl_location_status.config(text="현재 상태: 대기중 💤", fg="red"))
                    
                    # 좌표 안전하게 정수변환
                    l, t, w, h = int(game_window.left), int(game_window.top), int(game_window.width), int(game_window.height)
                    frame = self.hunter.capture_screen(l, t, w, h)
                    self.root.after(0, self.update_image, self.main_canvas, frame, (960, 540))

                time.sleep(0.01)

            except Exception as e:
                self.log(f"⚠️ 에러 발생: {e}")
                traceback.print_exc()
                time.sleep(1)

if __name__ == "__main__":
    root = tk.Tk()
    app = LineageBotGUI(root)
    root.mainloop()
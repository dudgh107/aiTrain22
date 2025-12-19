import tkinter as tk
from tkinter import ttk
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
        
        # 1. 창 크기 설정
        win_w = 1700
        win_h = 700
        
        # 2. 현재 모니터의 화면 높이 구하기
        screen_h = self.root.winfo_screenheight()

        # 3. 좌측 하단 좌표 계산
        # x=0, y=(전체높이 - 창높이 - 작업표시줄여유분)
        # 작업표시줄 높이를 고려해 약 50~60px 정도 띄웁니다.
        x_pos = 0
        y_pos = screen_h - win_h - 60
        
        # 4. 크기와 위치 동시 적용 (WxH+X+Y)
        self.root.geometry(f"{win_w}x{win_h}+{x_pos}+{y_pos}")
      
        #self.root.geometry("1700x700")

        self.left_frame = tk.Frame(root, width=960, height=540, bg="black")
        self.left_frame.pack(side="left", fill="both", expand=True)
        
        self.main_canvas = tk.Label(self.left_frame, text="게임 대기중...", fg="white", bg="black")
        self.main_canvas.pack(expand=True, fill="both")
        
        self.sidebar = tk.Frame(self.root, bg="#f0f0f0", width=600)
        self.sidebar.pack(side="right", fill="both", expand=True)

        self.top_panel = tk.Frame(self.sidebar, bg="#f0f0f0")
        self.top_panel.pack(side="top", fill="both", expand=True, padx=5, pady=5)

        self.panel_left = tk.Frame(self.top_panel, bg="#f0f0f0")
        self.panel_left.pack(side="left", fill="both", expand=True, padx=5)

        self.panel_right = tk.Frame(self.top_panel, bg="#f0f0f0")
        self.panel_right.pack(side="right", fill="both", expand=True, padx=5)

        self.lbl_location_status = tk.Label(self.panel_left, text="[ 위치 인식 상태 ]", font=("맑은 고딕", 12, "bold"), bg="#f0f0f0")
        self.lbl_location_status.pack(pady=10)

        #self.loc_canvas = tk.Canvas(self.panel_left, width=250, height=60, bg="#ddd")
        self.loc_canvas = tk.Label(self.panel_left, text="No Data", bg="darkgray")
        self.loc_canvas.pack(pady=5)

        self.stats_frame = tk.LabelFrame(self.panel_left, text="[ 사냥 통계 ]", font=("맑은 고딕", 11, "bold"), padx=10, pady=10)
        self.stats_frame.pack(fill="x", pady=20)

        self.create_stat_row(self.stats_frame, "🏠 마을귀환", "cnt_restart", "blue")
        self.create_stat_row(self.stats_frame, "☠️  사 망", "cnt_die", "red")
        self.create_stat_row(self.stats_frame, "⚡ 인식텔", "cnt_teleport", "purple")

        self.lbl_status = tk.Label(self.panel_left, text="현재 상태: 대기중 💤", font=("맑은 고딕", 11), fg="green", bg="#f0f0f0")
        self.lbl_status.pack(pady=20)

        self.control_frame = tk.LabelFrame(self.panel_right, text="[ 봇 제어 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.control_frame.pack(fill="x", pady=10)

        self.btn_start = tk.Button(self.control_frame, text="▶ AI 시작", bg="#28a745", fg="white", font=("맑은 고딕", 12, "bold"), command=self.start_bot)
        self.btn_start.pack(fill="x", pady=5)

        self.btn_stop = tk.Button(self.control_frame, text="⏹ 중지", bg="#dc3545", fg="white", font=("맑은 고딕", 12, "bold"), command=self.stop_bot)
        self.btn_stop.pack(fill="x", pady=5)

        self.btn_test = tk.Button(self.control_frame, text="🛠 F7 클릭 테스트", bg="orange", fg="white", command=self.manual_f7)
        self.btn_test.pack(fill="x", pady=5)

        self.window_select_frame = tk.LabelFrame(self.panel_right, text="[ 클라이언트 선택 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.window_select_frame.pack(fill="x", pady=10)

        self.btn_refresh = tk.Button(self.window_select_frame, text="🔄 목록 갱신", command=self.refresh_window_buttons)
        self.btn_refresh.pack(side="top", fill="x", pady=2)

        self.log_group = tk.LabelFrame(self.sidebar, text="[ 시스템 로그 ]", font=("맑은 고딕", 11, "bold"), padx=5, pady=5)
        self.log_group.pack(side="bottom", fill="both", expand=True, padx=5, pady=5)

        self.log_text = scrolledtext.ScrolledText(self.log_group, height=10, state='normal')
        self.log_text.pack(fill="both", expand=True)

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
        for widget in self.window_select_frame.winfo_children():
            if widget != self.btn_refresh:
                widget.destroy()
        try:
            windows = gw.getWindowsWithTitle("Lineage")
        except:
            windows = []
            self.log(f">> 윈도우 가져오면서 오류발생")
        if not windows:
            lbl = tk.Label(self.window_select_frame, text="실행된 리니지 창 없음")
            lbl.pack(side="left", padx=5)
        for i, win in enumerate(windows, 1):
            btn_text = f"Client>> {i}"
            btn = tk.Button(self.window_select_frame, text=btn_text, bg="lightblue",
                            command=lambda w=win: self.activate_specific_window(w))
            btn.pack(side="left", padx=2)
        self.log(f"검색된 리니지 창: {len(windows)}개")
    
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
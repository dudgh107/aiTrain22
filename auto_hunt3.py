import tkinter as tk
from tkinter import ttk, scrolledtext
from PIL import Image, ImageTk
import cv2
import numpy as np
import pydirectinput
import pygetwindow as gw
import win32gui
import win32con
import time
import os
import threading
from PIL import ImageGrab
from ultralytics import YOLO
import logging

# ================= 사용자 설정 구간 =================
WINDOW_TITLE = "Lineage"           
TEMPLATE_PATH = 'mapImage/dumgeon/mine.png' 
MODEL_PATH = 'runs/detect/lineage_v11/weights/best.pt' 
TARGET_CLASS = ["halpas doll", "reddopel"] 
CONF_THRESHOLD = 0.7 
LOCATION_CONFIDENCE = 0.8 
ATTACK_COOLDOWN = 1.5 

# [보내주신 좌표 기준값]
BASE_OFFSET_X = 1159
BASE_OFFSET_Y = 235
BASE_WIDTH = 128
BASE_HEIGHT = 25
# ===================================================

# 로깅 설정
logging.basicConfig(
    filename='detection_log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

class LineageBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Auto Hunter (보정 기능 추가)")
        self.root.geometry("1200x800")
        
        # --- 상태 변수 ---
        self.is_running = False
        self.bot_thread = None
        self.last_attack_time = 0
        self.model = None
        self.last_loc_state = None
        
        # [위치 보정 변수]
        self.offset_x = BASE_OFFSET_X
        self.offset_y = BASE_OFFSET_Y
        
        # --- UI 레이아웃 ---
        # 1. 왼쪽: 메인 화면
        self.left_frame = tk.Frame(root, width=960, height=540, bg="black")
        self.left_frame.pack(side="left", fill="both", expand=True)
        
        self.main_canvas = tk.Label(self.left_frame, text="게임 대기중...", fg="white", bg="black")
        self.main_canvas.pack(expand=True, fill="both")

        # 2. 오른쪽: 컨트롤 패널
        self.right_frame = tk.Frame(root, width=260, bg="#f0f0f0")
        self.right_frame.pack(side="right", fill="y", ipadx=10)

        # 2-1. 위치 인식 및 보정 컨트롤
        tk.Label(self.right_frame, text="[위치 인식 영역 & 보정]", font=("Arial", 11, "bold")).pack(pady=(15, 5))
        
        # 이미지 영역
        self.loc_canvas = tk.Label(self.right_frame, text="No Data", bg="darkgray", width=235, height=25)
        self.loc_canvas.pack(pady=5)
        
        self.lbl_location_status = tk.Label(self.right_frame, text="상태: 대기중", fg="gray")
        self.lbl_location_status.pack()

        # [보정 버튼 그룹]
        calib_frame = tk.Frame(self.right_frame)
        calib_frame.pack(pady=5)
        
        tk.Button(calib_frame, text="▲", command=lambda: self.adjust_offset(0, -2), width=3).grid(row=0, column=1)
        tk.Button(calib_frame, text="◀", command=lambda: self.adjust_offset(-2, 0), width=3).grid(row=1, column=0)
        tk.Label(calib_frame, text="이동", font=("Arial", 8)).grid(row=1, column=1)
        tk.Button(calib_frame, text="▶", command=lambda: self.adjust_offset(2, 0), width=3).grid(row=1, column=2)
        tk.Button(calib_frame, text="▼", command=lambda: self.adjust_offset(0, 2), width=3).grid(row=2, column=1)
        
        self.lbl_offset = tk.Label(self.right_frame, text=f"현재 좌표: X+{self.offset_x} / Y+{self.offset_y}", font=("Arial", 8))
        self.lbl_offset.pack(pady=2)

        # 2-2. 메인 버튼
        self.btn_start = tk.Button(self.right_frame, text="▶ AI 인식 시작", bg="#4CAF50", fg="white", 
                                   font=("Arial", 12, "bold"), command=self.start_bot)
        self.btn_start.pack(pady=20, fill="x", padx=15)

        self.btn_stop = tk.Button(self.right_frame, text="⏹ 중지", bg="#f44336", fg="white", 
                                  font=("Arial", 12, "bold"), command=self.stop_bot, state="disabled")
        self.btn_stop.pack(pady=5, fill="x", padx=15)

        # 2-3. 로그창
        tk.Label(self.right_frame, text="[시스템 로그]").pack(pady=(20, 5))
        self.log_text = scrolledtext.ScrolledText(self.right_frame, height=15, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 초기 실행
        self.root.after(100, self.load_model)

    def log(self, msg):
        try:
            self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            self.log_text.see(tk.END)
        except:
            pass

    def adjust_offset(self, dx, dy):
        """버튼으로 좌표 미세 조정"""
        self.offset_x += dx
        self.offset_y += dy
        self.lbl_offset.config(text=f"현재 좌표: X+{self.offset_x} / Y+{self.offset_y}")
        self.log(f"좌표 변경됨: X={self.offset_x}, Y={self.offset_y}")

    def load_model(self):
        if not os.path.exists(MODEL_PATH):
            self.log(f"오류: 모델 파일 없음 ({MODEL_PATH})")
            return
        try:
            self.log("AI 모델 로딩 중...")
            self.model = YOLO(MODEL_PATH)
            self.log("AI 모델 준비 완료.")
        except Exception as e:
            self.log(f"모델 로딩 실패: {e}")

    def bring_window_to_front(self, hwnd):
        try:
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
        except:
            pass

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
        if not self.model:
            self.log("모델 로드 안됨.")
            return
        self.is_running = True
        self.last_loc_state = None
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.log("자동 사냥 시작")
        
        self.bot_thread = threading.Thread(target=self.run_logic)
        self.bot_thread.daemon = True 
        self.bot_thread.start()

    def stop_bot(self):
        self.is_running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.log("사냥 중지")

    def check_location(self, game_window):
        try:
            win_x, win_y = game_window.left, game_window.top
            
            # [수정됨] 실시간 조정된 offset 변수 사용
            roi_x1 = win_x + self.offset_x
            roi_y1 = win_y + self.offset_y
            roi_x2 = roi_x1 + BASE_WIDTH
            roi_y2 = roi_y1 + BASE_HEIGHT
            
            screen = ImageGrab.grab(bbox=(roi_x1, roi_y1, roi_x2, roi_y2))
            roi = np.array(screen)
            roi_bgr = cv2.cvtColor(roi, cv2.COLOR_RGB2BGR) 
            
            if not os.path.exists(TEMPLATE_PATH):
                return False, roi_bgr
            
            template = cv2.imread(TEMPLATE_PATH)
            if template is None:
                return False, roi_bgr

            res = cv2.matchTemplate(roi_bgr, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(res)
            
            return (max_val >= LOCATION_CONFIDENCE), roi_bgr
            
        except Exception as e:
            return False, None

    def run_logic(self):
        while self.is_running:
            try:
                windows = gw.getWindowsWithTitle(WINDOW_TITLE)
                if not windows:
                    self.log("게임 창 찾는 중...")
                    time.sleep(2)
                    continue
                game_window = windows[0]
                hwnd = game_window._hWnd 

                # 1. 위치 체크
                is_dungeon, loc_img = self.check_location(game_window)
                
                # 미니 이미지 업데이트 (확대 표시)
                if loc_img is not None:
                    self.root.after(0, self.update_image, self.loc_canvas, loc_img)
                
                # 상태 로그
                if is_dungeon:
                    if self.last_loc_state != "dungeon":
                        self.log("✅ 사냥터 확인됨")
                        self.root.after(0, lambda: self.lbl_location_status.config(text="위치: 사냥터 (정상)", fg="green"))
                        self.last_loc_state = "dungeon"
                else:
                    if self.last_loc_state != "village":
                        self.log("⛔ 위치 인식 실패 (이동/마을)")
                        self.root.after(0, lambda: self.lbl_location_status.config(text="위치: 대기중/오류", fg="red"))
                        self.last_loc_state = "village"
                    
                    # 위치 인식 실패 시에도 화면은 계속 보여주도록 continue 제거함 (보정 위해)
                    # 단, 공격은 안 하게 막아야 함
                    
                # 2. 메인 화면 인식
                win_x, win_y = game_window.left, game_window.top
                win_w, win_h = game_window.width, game_window.height
                screen = ImageGrab.grab(bbox=(win_x, win_y, win_x + win_w, win_y + win_h))
                frame = np.array(screen)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

                target_found = False
                
                # 사냥터일 때만 YOLO 감지 실행 (CPU 절약)
                if is_dungeon:
                    results = self.model(frame, verbose=False)
                    for result in results:
                        for box in result.boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            name = self.model.names[cls_id]
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            cv2.putText(frame, f"{name} {conf:.2f}", (x1, y1-10), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

                            if name in TARGET_CLASS and conf >= CONF_THRESHOLD:
                                target_found = True

                self.root.after(0, self.update_image, self.main_canvas, frame, (960, 540))

                # 3. 공격 실행 (사냥터 + 타겟 발견 시)
                current_time = time.time()
                if is_dungeon and target_found:
                    if (current_time - self.last_attack_time > ATTACK_COOLDOWN):
                        self.log("🔥 [공격] F7 입력!")
                        self.bring_window_to_front(hwnd)
                        time.sleep(0.01)
                        pydirectinput.press('f7')
                        self.last_attack_time = current_time

            except Exception as e:
                self.log(f"에러: {e}")
                time.sleep(1)

if __name__ == "__main__":
    root = tk.Tk()
    app = LineageBotGUI(root)
    root.mainloop()
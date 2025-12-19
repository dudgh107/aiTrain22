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
TEMPLATE_PATH = 'mapImage/dumgeon/oman8.png' 
MODEL_PATH = 'runs/detect/lineage_v11/weights/best.pt' 
TARGET_CLASS = ["halpas doll", "reddopel"] 
CONF_THRESHOLD = 0.7 
LOCATION_CONFIDENCE = 0.8 
ATTACK_COOLDOWN = 1.5 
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
        self.root.title("Lineage AI Auto Hunter")
        self.root.geometry("1200x750") # 세로 길이 조금 늘림
        
        # --- 상태 변수 ---
        self.is_running = False
        self.bot_thread = None
        self.last_attack_time = 0
        self.model = None
        self.last_loc_state = None # 위치 상태 기록용 (로그 도배 방지)
        
        # --- UI 레이아웃 설정 ---
        # 1. 왼쪽: 메인 모니터링 화면
        self.left_frame = tk.Frame(root, width=960, height=540, bg="black")
        self.left_frame.pack(side="left", fill="both", expand=True)
        
        self.main_canvas = tk.Label(self.left_frame, text="게임 대기중...", fg="white", bg="black")
        self.main_canvas.pack(expand=True, fill="both")

        # 2. 오른쪽: 컨트롤 패널
        self.right_frame = tk.Frame(root, width=240, bg="#f0f0f0")
        self.right_frame.pack(side="right", fill="y", ipadx=10)

        # 2-1. 위치 확인용 미니 이미지 (크기 키움)
        tk.Label(self.right_frame, text="[위치 인식 영역]", font=("Arial", 11, "bold")).pack(pady=(15, 5))
        
        # 이미지가 들어갈 공간을 미리 넉넉하게 잡음
        self.loc_canvas = tk.Label(self.right_frame, text="No Data", bg="darkgray", width=40, height=5)
        self.loc_canvas.pack(pady=5)
        
        self.lbl_location_status = tk.Label(self.right_frame, text="상태: 대기중", fg="gray", font=("Arial", 10))
        self.lbl_location_status.pack(pady=5)

        # 2-2. 버튼
        self.btn_start = tk.Button(self.right_frame, text="▶ 자동사냥 시작", bg="#4CAF50", fg="white", 
                                   font=("Arial", 12, "bold"), command=self.start_bot)
        self.btn_start.pack(pady=20, fill="x", padx=15)

        self.btn_stop = tk.Button(self.right_frame, text="⏹ 중지", bg="#f44336", fg="white", 
                                  font=("Arial", 12, "bold"), command=self.stop_bot, state="disabled")
        self.btn_stop.pack(pady=5, fill="x", padx=15)

        # 2-3. 로그창
        tk.Label(self.right_frame, text="[시스템 로그]", font=("Arial", 10)).pack(pady=(20, 5))
        self.log_text = scrolledtext.ScrolledText(self.right_frame, height=20, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 모델 로드
        self.log("시스템 초기화 중...")
        # 빠른 실행을 위해 모델 로드는 메인 스레드에서 하거나, 필요시 스레드로 분리 가능
        self.root.after(100, self.load_model) 

    def log(self, msg):
        """로그창에 메시지 출력"""
        try:
            self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            self.log_text.see(tk.END)
        except:
            pass

    def load_model(self):
        if not os.path.exists(MODEL_PATH):
            self.log(f"오류: 모델 파일 없음 ({MODEL_PATH})")
            return
        
        try:
            self.log("AI 모델 로딩 시작...")
            self.model = YOLO(MODEL_PATH)
            self.log("AI 모델 로딩 완료! 준비됨.")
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
        """OpenCV 이미지를 Tkinter용으로 변환하여 업데이트"""
        if cv2_img is None: return
        
        try:
            # BGR -> RGB 변환
            rgb_img = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb_img)
            
            if size:
                pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)
            
            tk_img = ImageTk.PhotoImage(image=pil_img)
            widget.configure(image=tk_img, text="") # 텍스트 지우고 이미지 표시
            widget.image = tk_img # 참조 유지 필수
        except Exception as e:
            print(f"이미지 업데이트 오류: {e}")

    def start_bot(self):
        if not self.model:
            self.log("모델이 로드되지 않았습니다.")
            return

        self.is_running = True
        self.last_loc_state = None # 상태 초기화
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.log("=== 자동 사냥 시작 ===")
        
        self.bot_thread = threading.Thread(target=self.run_logic)
        self.bot_thread.daemon = True 
        self.bot_thread.start()

    def stop_bot(self):
        self.is_running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.log("=== 사냥 중지 요청됨 ===")

    def check_location(self, game_window):
        try:
            win_x, win_y = game_window.left, game_window.top
            
            # ROI 좌표 설정 (해상도에 따라 조정 필요)
            roi_x1 = win_x + 1165 
            roi_y1 = win_y + 235
            roi_x2 = roi_x1 + 128
            roi_y2 = roi_y1 + 25
            
            screen = ImageGrab.grab(bbox=(roi_x1, roi_y1, roi_x2, roi_y2))
            roi = np.array(screen)
            roi_bgr = cv2.cvtColor(roi, cv2.COLOR_RGB2BGR) 
            
            if not os.path.exists(TEMPLATE_PATH):
                self.log("템플릿 이미지 파일이 없습니다.")
                return False, roi_bgr
                
            template = cv2.imread(TEMPLATE_PATH)
            if template is None:
                return False, roi_bgr

            res = cv2.matchTemplate(roi_bgr, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(res)
            
            return (max_val >= LOCATION_CONFIDENCE), roi_bgr
            
        except Exception as e:
            print(f"위치 체크 에러: {e}")
            return False, None

    def run_logic(self):
        while self.is_running:
            try:
                # 1. 게임 창 찾기
                windows = gw.getWindowsWithTitle(WINDOW_TITLE)
                if not windows:
                    self.log("게임 창 찾는 중...")
                    time.sleep(2)
                    continue
                    
                game_window = windows[0]
                hwnd = game_window._hWnd 

                # 2. 사냥터 확인 & UI 업데이트
                is_dungeon, loc_img = self.check_location(game_window)
                
                # [UI 수정] 위치 이미지 크기 2.5배 확대 (320x62)
                if loc_img is not None:
                    self.root.after(0, self.update_image, self.loc_canvas, loc_img, (320, 62))
                
                # [로그 로직 수정] 상태가 변할 때만 로그 출력
                if is_dungeon:
                    if self.last_loc_state != "dungeon":
                        self.log("✅ 사냥터 진입 확인!")
                        self.root.after(0, lambda: self.lbl_location_status.config(text="위치: 사냥터 (정상)", fg="green"))
                        self.last_loc_state = "dungeon"
                else:
                    if self.last_loc_state != "village":
                        self.log("⛔ 사냥터 아님 (대기 중...)")
                        self.root.after(0, lambda: self.lbl_location_status.config(text="위치: 마을/이동중", fg="red"))
                        self.last_loc_state = "village"
                    
                    # 사냥터 아니면 1초 대기 후 다시 체크 (CPU 절약)
                    time.sleep(1)
                    continue

                # 3. 전체 화면 캡처 및 AI 인식
                win_x, win_y = game_window.left, game_window.top
                win_w, win_h = game_window.width, game_window.height
                
                screen = ImageGrab.grab(bbox=(win_x, win_y, win_x + win_w, win_y + win_h))
                frame = np.array(screen)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

                results = self.model(frame, verbose=False)
                target_found = False

                for result in results:
                    for box in result.boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        name = self.model.names[cls_id]
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        
                        # 화면에 그리기
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.putText(frame, f"{name} {conf:.2f}", (x1, y1-10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

                        if name in TARGET_CLASS and conf >= CONF_THRESHOLD:
                            target_found = True
                            
                # 메인 화면 UI 업데이트
                self.root.after(0, self.update_image, self.main_canvas, frame, (960, 540))

                # 4. 공격 실행
                current_time = time.time()
                if target_found:
                    if (current_time - self.last_attack_time > ATTACK_COOLDOWN):
                        self.log(f"🔥 [공격] {name} 발견! F7 입력")
                        self.bring_window_to_front(hwnd)
                        time.sleep(0.01)
                        pydirectinput.press('f7')
                        self.last_attack_time = current_time
                
            except Exception as e:
                self.log(f"에러 발생: {e}")
                time.sleep(1)

if __name__ == "__main__":
    root = tk.Tk()
    app = LineageBotGUI(root)
    root.mainloop()
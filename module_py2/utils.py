# utils.py
import win32gui
import win32con
import serial   # <--- 이게 빠져서 에러가 난 것입니다!
import time     # <--- 시간 지연(sleep)을 위해 이것도 꼭 필요합니다!
import os
import cv2
from datetime import datetime  # <--- ★ 이 줄이 꼭 있어야 합니다! ★
import config as config
import numpy as np
import easyocr

reader = easyocr.Reader(['ko', 'en'], gpu=True)

def move_and_show_window(hwnd, x, y, w, h):
    """
    윈도우를 활성화하고 지정된 좌표(x, y)와 크기(w, h)로 이동시킵니다.
    """
    try:
        # 1. 최소화 되어 있다면 복구
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.1) # 애니메이션 대기

        # 2. 위치 및 크기 변경 + 맨 앞으로 (HWND_TOP)
        # 중요: 좌표값은 반드시 정수(int)여야 에러가 안 납니다.
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, int(x), int(y), int(w), int(h), win32con.SWP_SHOWWINDOW)
        
        # 3. 포커스 주기
        win32gui.SetForegroundWindow(hwnd)
        
    except Exception as e:
        print(f"❌ 창 이동 실패 (Handle: {hwnd}): {e}")

def get_character_name(full_screen_img, anchor_path):
    """
    화면에서 아이콘(앵커)을 찾아 그 옆의 캐릭터 이름을 읽어옵니다.
    """
    # 1. 화면 이미지를 그레이스케일로 변환
    gray_screen = cv2.cvtColor(full_screen_img, cv2.COLOR_BGR2GRAY)
    
    # 2. 앵커 이미지(직업 아이콘) 로드
    template = cv2.imread(anchor_path, cv2.IMREAD_GRAYSCALE)
    if template is None:
        print("앵커 이미지를 찾을 수 없습니다.")
        return None

    h, w = template.shape # 아이콘의 높이와 너비

    # 3. 템플릿 매칭으로 아이콘 위치 찾기
    res = cv2.matchTemplate(gray_screen, template, cv2.TM_CCOEFF_NORMED)
    threshold = 0.8 # 일치율 80% 이상
    loc = np.where(res >= threshold)
    
    # 찾은 위치가 있다면
    if len(loc[0]) > 0:
        # 가장 정확도가 높은(또는 첫 번째) 위치 가져오기
        pt = (loc[1][0], loc[0][0]) # (x, y)
        
        # 4. 이름이 있는 영역(ROI) 계산 (좌표는 테스트하며 미세조정 필요)
        # 아이콘 위치(pt)를 기준으로 오른쪽으로 이동해서 글자 영역만 자름
        # 예: 아이콘 오른쪽 끝(pt[0]+w)부터 약 100픽셀 너비, 높이는 아이콘과 비슷하게
        roi_x = pt[0] + w + 5  # 아이콘에서 5픽셀 띄움
        roi_y = pt[1] - 5      # 글자가 아이콘보다 살짝 위에 있을 수 있으므로 여유 둠
        roi_w = 120            # 이름 길이만큼 (넉넉하게)
        roi_h = h + 10         # 높이
        
        # 화면 밖으로 나가는 것 방지
        if roi_x + roi_w > full_screen_img.shape[1]: return None
        
        # 이미지 자르기 (ROI)
        roi_img = full_screen_img[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w]
        
        # [전처리] OCR 인식률 높이기 (흑백 이진화)
        gray_roi = cv2.cvtColor(roi_img, cv2.COLOR_BGR2GRAY)
        # 글자가 흰색이고 배경이 어두우므로 이진화(Threshold) 처리
        _, binary_roi = cv2.threshold(gray_roi, 150, 255, cv2.THRESH_BINARY)
        
        # 5. EasyOCR로 글자 읽기
        result = reader.readtext(binary_roi, detail=0) # detail=0은 텍스트만 리턴
        
        if result:
            # 찾은 텍스트들 중 가장 긴 것 or 첫 번째 반환
            print(f"인식된 이름: {result[0]}")
            return result[0]
            
    return None
  
def minimize_window(hwnd):
    """핸들(hwnd)을 받아 해당 창을 강제로 최소화합니다."""
    try:
        # SW_MINIMIZE = 6
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
    except Exception as e:
        print(f"최소화 실패: {e}")

def bring_window_to_front(hwnd):
    """
    [좌표 이동 추가] 윈도우를 강제로 활성화하고, 화면 좌측 상단(0, 0)으로 이동시킵니다.
    """
    try:
        # 0. 최소화 되어 있다면 복구
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.05)
        
        # 1. [핵심 변경] 강제로 '항상 위' + '(0, 0)으로 이동'
        # win32con.SWP_NOMOVE 플래그를 제거했습니다. (이제 움직입니다!)
        # 파라미터 순서: (hwnd, 순서, x, y, width, height, 옵션)
        # x=0, y=0 으로 설정하여 좌측 상단에 붙입니다.
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, 
                              win32con.SWP_NOSIZE) 
        
        time.sleep(0.05)
        
        # 2. '항상 위' 속성 해제 (위치는 이미 옮겨졌으니 그대로 유지)
        win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 0, 0, 0, 0, 
                              win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
        
        # 3. 포커스 주기
        win32gui.SetForegroundWindow(hwnd)
        
        # print(f"DEBUG: 창 이동 및 활성화 성공 (Handle: {hwnd})")

    except Exception as e:
        print(f"❌ 창 활성화 실패: {e}")
        # 실패 시 예비 동작
        try:
            import ctypes
            ctypes.windll.user32.SwitchToThisWindow(hwnd, True)
        except:
            pass      
        
# [추가된 클래스] 아두이노 제어기
class ArduinoController:
    def __init__(self):
        self.ser = None
        try:
            self.ser = serial.Serial(config.SERIAL_PORT, config.BAUD_RATE)
            time.sleep(2) # 아두이노 리셋 대기
            print(f"아두이노 연결 성공: {config.SERIAL_PORT}")
        except Exception as e:
            print(f"아두이노 연결 실패: {e}")

    def send_f7(self):
        """아두이노로 F7 신호 전송"""
        if self.ser:
            try:
                time.sleep(0.1) 
                self.ser.write(b'7') # 아두이노에 '7'을 보냄
            except Exception as e:
                print(f"전송 실패: {e}")
    
    def close(self):
        if self.ser:
            self.ser.close()      
# ==========================================
# [신규 추가] 이미지 저장 전담 클래스 (모듈화)
# ==========================================
class ImageSaver:
    def __init__(self):
        self.last_save_time = 0
        # 초기화 시 폴더 자동 생성
        os.makedirs(config.SAVE_DIR_ORG, exist_ok=True)
        os.makedirs(config.SAVE_DIR_BOX, exist_ok=True)

    def save_data(self, clean_frame, plotted_frame):
        """
        조건(쿨타임)을 체크하고 이미지를 저장하는 함수
        :param clean_frame: 박스 없는 원본
        :param plotted_frame: 박스 그려진 결과물
        :return: 저장 성공 여부 (True/False)
        """
        current_time = time.time()
        
        # 쿨타임 체크
        if current_time - self.last_save_time < config.SAVE_INTERVAL:
            return False

        try:
            # 파일명 생성
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"{timestamp}.jpg"

            # 1. 원본 저장
            org_path = os.path.join(config.SAVE_DIR_ORG, filename)
            cv2.imwrite(org_path, clean_frame)

            # 2. 결과 저장
            box_path = os.path.join(config.SAVE_DIR_BOX, f"result_{filename}")
            cv2.imwrite(box_path, plotted_frame)

            print(f"📸 [데이터수집] {filename} 저장완료")
            
            # 시간 갱신
            self.last_save_time = current_time
            return True
            
        except Exception as e:
            print(f"❌ 저장 실패: {e}")
            return False              
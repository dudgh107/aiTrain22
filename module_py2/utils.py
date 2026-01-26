import win32gui
import win32con
import win32api
import serial
import time
import os
import cv2
from datetime import datetime
import config as config
import sys  # [추가] 프로그램 종료를 위해 필요

# ==========================================
# [중요] 아두이노 키보드 매핑 (Arduino Leonardo/Micro 기준)
# 아두이노 라이브러리(Keyboard.h)에 정의된 16진수 코드입니다.
# ==========================================
ARDUINO_KEY_MAP = {
    'ENTER': b'\xB0',  # 엔터 (Decimal 176)
    'ESC': b'\xB1',  # ESC
    'BACKSPACE': b'\xB2',
    'TAB': b'\xB3',
    'F1': b'\xC2',
    'F2': b'\xC3',
    'F3': b'\xC4',
    'F4': b'\xC5',
    'F5': b'\xC6',  # F5 (새로 추가됨)
    'F6': b'\xC7',
    'F7': b'\xC8',  # F7 (기존 기능)
    'F8': b'\xC9',
    'F9': b'\xCA',
    'F10': b'\xCB',
    'F11': b'\xCC',
    'F12': b'\xCD',
    'HOME': b'\xD2',
    'END': b'\xD5',
    'DELETE': b'\xD4'
}


# ... (기존 move_and_show_window, minimize_window, click_at 함수들은 그대로 두세요) ...
def move_and_show_window(hwnd, x, y, w, h):
    """윈도우 이동 및 활성화"""
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.1)
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, int(x), int(y), int(w), int(h), win32con.SWP_SHOWWINDOW)
        win32gui.SetForegroundWindow(hwnd)
    except Exception as e:
        print(f"❌ 창 이동 실패 (Handle: {hwnd}): {e}")


def minimize_window(hwnd):
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
    except Exception as e:
        print(f"최소화 실패: {e}")


def bring_window_to_front(hwnd):
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.05)
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, win32con.SWP_NOSIZE | win32con.SWP_NOMOVE)
        time.sleep(0.05)
        win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 0, 0, 0, 0, win32con.SWP_NOSIZE | win32con.SWP_NOMOVE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception as e:
        print(f"창 활성화 실패: {e}")


def click_at(x, y, delay=0.2):
    """마우스 클릭"""
    try:
        win32api.SetCursorPos((int(x), int(y)))
        time.sleep(0.1)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, int(x), int(y), 0, 0)
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, int(x), int(y), 0, 0)
        time.sleep(delay)
    except Exception as e:
        print(f"클릭 실패: {e}")


# ==========================================
# 이미지 저장 클래스 (기존 유지)
# ==========================================
class ImageSaver:
    def __init__(self):
        self.last_save_time = 0
        os.makedirs(config.SAVE_DIR_ORG, exist_ok=True)
        os.makedirs(config.SAVE_DIR_BOX, exist_ok=True)

    def save_data(self, clean_frame, plotted_frame):
        current_time = time.time()
        if current_time - self.last_save_time < config.SAVE_INTERVAL:
            return False
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"{timestamp}.jpg"
            cv2.imwrite(os.path.join(config.SAVE_DIR_ORG, filename), clean_frame)
            #cv2.imwrite(os.path.join(config.SAVE_DIR_BOX, f"result_{filename}"), plotted_frame)
            self.last_save_time = current_time
            return True
        except Exception as e:
            print(f"저장 실패: {e}")
            return False


# ==========================================
# [수정됨] 아두이노 제어 클래스
# ==========================================
class ArduinoController:
    def __init__(self):
        self.ser = None
        try:
            self.ser = serial.Serial(config.SERIAL_PORT, config.BAUD_RATE)
            time.sleep(2)
            print(f"아두이노 연결 성공: {config.SERIAL_PORT}")
        except Exception as e:
            print(f"아두이노 연결 실패: {e}")
            print(f"👉 config.py의 포트({config.SERIAL_PORT})가 맞는지 확인하세요.")
            print("⛔ 필수 장치가 없으므로 프로그램을 종료합니다.")

            # [핵심] 프로그램 강제 종료
            sys.exit(1)

    # 1. [기본] 특수키 전송 함수 (F5, F7, ENTER 등)
    def send_key(self, key_name):
        if self.ser and key_name in ARDUINO_KEY_MAP:
            try:
                # 딕셔너리에서 코드를 찾아 전송 (예: F7 -> \xC8)
                self.ser.write(ARDUINO_KEY_MAP[key_name])
            except Exception as e:
                print(f"키 전송 실패({key_name}): {e}")
        else:
            print(f"알 수 없는 키 또는 연결 끊김: {key_name}")

    # 2. [기본] 일반 문자열 타이핑 (/target, hello 등)
    def type_string(self, text):
        if self.ser:
            try:
                # 일반 문자는 그대로 인코딩해서 전송
                self.ser.write(text.encode())
            except Exception as e:
                print(f"타이핑 실패: {e}")

    # ==========================================================
    # [호환성 유지] 기존 코드(main.py, bot_logic.py)를 위한 함수들
    # ==========================================================

    def send_f7(self):
        """기존 코드 호환용: 내부적으로 send_key('F7')을 호출함"""
        self.send_key('F7')

    def send_enter(self):
        """기존 코드 호환용"""
        self.send_key('ENTER')

    def close(self):
        if self.ser:
            self.ser.close()

    def send_hotkey(self, modifiers, key):
        """
        [NEW] 아두이노 하드웨어 단축키 전송 (펌웨어 수정 버전)
        modifiers: ['ctrl', 'shift', 'alt']
        key: 'q', 'a' 등 일반 키
        """
        try:
            # 1. 특수키 매핑 (Arduino Keyboard.h 기준)
            mod_map = {
                'ctrl': b'\x80',  # Left Ctrl
                'shift': b'\x81',  # Left Shift
                'alt': b'\x82',  # Left Alt
                'gui': b'\x83',  # Windows Key
            }

            # 아두이노에 보낼 '모두 떼기' 명령어 (위 아두이노 코드와 일치해야 함)
            CMD_RELEASE_ALL = b'\xED'

            # 2. 특수키들 먼저 전송 -> 아두이노가 press() 상태로 유지함
            for mod in modifiers:
                lower_mod = mod.lower()
                if lower_mod in mod_map:
                    self.ser.write(mod_map[lower_mod])
                    time.sleep(0.05)  # 아두이노가 인식할 틈 주기

            # 3. 실제 키 전송 (Ctrl이 눌린 상태에서 q가 입력됨)
            if key:
                if key in ARDUINO_KEY_MAP:
                    self.send_key(key)  # F1, Enter 등
                else:
                    self.ser.write(key.encode())  # 일반 문자 q

            # 4. 약간 대기 (캡처 프로그램 인식 시간)
            time.sleep(0.1)

            # 5. [중요] 모든 키 떼기 신호 전송
            # 이걸 안 보내면 Ctrl이 계속 눌려있게 됨!
            self.ser.write(CMD_RELEASE_ALL)

        except Exception as e:
            print(f"아두이노 단축키 전송 실패: {e}")
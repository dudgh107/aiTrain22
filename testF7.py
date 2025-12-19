import win32gui
import win32api
import win32con
import time

# 게임 창 제목을 정확히 입력하세요
WINDOW_TITLE = "Lineage" 

# 키 매핑 (Virtual Key Codes)
VK_1 = 0x31  # 숫자 1
VK_F7 = 0x76 # F7 키

def get_window_handle():
    hwnd = win32gui.FindWindow(None, WINDOW_TITLE)
    if hwnd == 0:
        print(f"❌ 게임 창 '{WINDOW_TITLE}'을 못 찾겠습니다.")
        return None
    return hwnd

def send_key_message(hwnd, key_code):
    """
    운영체제 입력 큐를 거치지 않고,
    창에게 직접 키 입력 메시지를 보냅니다.
    """
    # 1. 키 누름 (WM_KEYDOWN)
    # 3번째 인자: 가상 키 코드
    # 4번째 인자: 키 상태 정보 (0으로 둬도 보통 됨)
    win32api.PostMessage(hwnd, win32con.WM_KEYDOWN, key_code, 0)
    
    # 2. 게임이 인식할 딜레이 (약간 길게 줌)
    time.sleep(0.1)
    
    # 3. 키 뗌 (WM_KEYUP)
    win32api.PostMessage(hwnd, win32con.WM_KEYUP, key_code, 0)
    
    print(f"📩 메시지 전송 완료: KeyCode {hex(key_code)}")

if __name__ == "__main__":
    print("=== 윈도우 메시지(PostMessage) 테스트 ===")
    
    hwnd = get_window_handle()
    
    if hwnd:
        print(f"✅ 게임 창 핸들 확보: {hwnd}")
        print("3초 뒤에 숫자 1을 쏘아 보냅니다. (창 활성화 안 해도 됨)")
        
        time.sleep(3)
        
        # 숫자 1 전송 시도
        print(">>> [숫자 1] 전송!")
        send_key_message(hwnd, VK_1)
        
        time.sleep(2)
        
        # F7 전송 시도
        print(">>> [F7] 전송!")
        send_key_message(hwnd, VK_F7)
        
        print("테스트 끝. 게임 화면을 확인하세요.")
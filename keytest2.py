import ctypes
import os
import time

# ============================================================================
# DD 라이브러리 래퍼 클래스 (수정하지 마세요)
# ============================================================================
class DD:
    def __init__(self, dll_path):
        """DD 라이브러리 로드 및 초기화"""
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"[오류] '{dll_path}' 파일을 찾을 수 없습니다. 같은 폴더에 넣어주세요.")

        # DLL 로드
        try:
            self.dd_dll = ctypes.windll.LoadLibrary(dll_path)
        except Exception as e:
            raise Exception(f"[오류] DLL 로드 실패: {e}")

        # 초기화 (성공 시 1 반환)
        st = self.dd_dll.DD_btn(0)
        if st == 1:
            print("✅ DD 드라이버 로드 성공! (가상 키보드 준비됨)")
        else:
            print("❌ DD 드라이버 초기화 실패 (관리자 권한 필요)")

    def str_to_dd_code(self, key):
        """키 이름을 DD 코드 번호로 변환"""
        key = key.lower()
        key_map = {
            'f1': 101, 'f2': 102, 'f3': 103, 'f4': 104,
            'f5': 105, 'f6': 106, 'f7': 107, 'f8': 108,
            'f9': 109, 'f10': 110, 'f11': 111, 'f12': 112,
            '1': 201, '2': 202, '3': 203, '4': 204,
            'q': 301, 'w': 302, 'e': 303, 'r': 304,
            'esc': 100, 'tab': 300, 'shift': 500, 'ctrl': 501, 'alt': 502,
            'space': 603, 'enter': 313
        }
        return key_map.get(key, None)

    def press(self, key):
        """키를 눌렀다 떼는 함수"""
        code = self.str_to_dd_code(key)
        if code is None:
            print(f"[경고] 지원하지 않는 키: {key}")
            return

        # 1. 누름 (1)
        self.dd_dll.DD_key(code, 1)
        # 2. 게임 인식 딜레이
        time.sleep(0.1) 
        # 3. 뗌 (2)
        self.dd_dll.DD_key(code, 2)
        print(f"👉 [DD 입력] {key} 입력 완료")

# ============================================================================
# 실행 테스트
# ============================================================================
if __name__ == "__main__":
    # DLL 파일명 (다운로드 받은 파일명과 일치해야 함)
    DLL_PATH = r"D:\Develop\ai\aiTrain2\DD64.dll"  # 경로 확인 필수!

    try:
        print("=== DD 가상 키보드 테스트 ===")
        driver = DD(DLL_PATH)

        print("3초 뒤 F7과 숫자 1을 입력합니다. 게임 창을 띄우세요!")
        for i in range(3, 0, -1):
            print(f"{i}...")
            time.sleep(1)

        # F7 입력
        driver.press('f7')
        
        time.sleep(1)
        
        # 숫자 1 입력
        driver.press('1')

    except Exception as e:
        print(f"\n🚫 에러 발생: {e}")
        print("팁: 구글에 'dd64.dll' 검색 후 다운받아 프로젝트 폴더에 넣으세요.")
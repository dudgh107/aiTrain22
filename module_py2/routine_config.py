import os
import json

# 이미지 파일들이 있는 폴더 경로 (미리 설정)
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)
# 이미지 및 모델 경로
BASE_IMG_PATH = os.path.join(BASE_DIR, 'mapImage', 'anchor')

# JSON 파일 경로 설정
JSON_FILE_PATH = os.path.join(CURRENT_FILE_PATH, 'routines.json')
JSON_FILE_PATH = os.path.join(BASE_DIR, 'config', 'routines.json')

# ========================================================
# [루틴 정의] 여기서 명령 순서를 마음대로 조립하세요!
# ========================================================
# 사용 가능한 명령어 타입:
# 1. "cmd"    : 채팅창 열고 명령어 입력 (/엔터 -> 입력 -> 엔터)
# 2. "wait"   : 기다리기 (초 단위)
# 3. "check"  : 화면에 특정 이미지가 떴는지 확인 (없으면 실패 처리)
# 4. "click"  : 특정 좌표(창 기준 상대좌표) 클릭
# ========================================================

def load_routines_from_json():
    """
    JSON 파일에서 루틴 목록을 새로 읽어옵니다.
    호출할 때마다 파일을 다시 읽으므로, 프로그램 실행 중 수정 사항이 반영됩니다.
    """
    if not os.path.exists(JSON_FILE_PATH):
        print(f"❌ 설정 파일 없음: {JSON_FILE_PATH}")
        return {}

    try:
        # 한글 깨짐 방지를 위해 encoding='utf-8' 필수
        with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"❌ JSON 로딩 실패: {e}")
        return {}


# 호환성을 위해 빈 딕셔너리로 초기화 (실제 사용시에는 함수 호출로 대체)
ROUTINES = {}
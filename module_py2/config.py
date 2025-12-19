# config.py
import os

# 1. 현재 파일(config.py)의 위치: .../aiTrain2/module_py
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))

# 2. 프로젝트 루트(한 단계 위): .../aiTrain2  <-- [핵심 수정]
BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)

# 게임 및 윈도우 설정
#WINDOW_TITLE = "Lineage"
WINDOW_TITLE = "Lineage"

# 이미지 및 모델 경로 설정 (이제 BASE_DIR이 aiTrain2를 가리키므로 정상 작동)
# mapImage 폴더가 module_py 안에 없고, aiTrain2 바로 아래에 있다고 가정합니다.
#TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'dungeon', 'darkdrogon1.png')
TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'dungeon', 'oman8.png')
#TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'viliage', 'adenVilage.png')
MODEL_PATH = os.path.join(BASE_DIR, 'runs', 'detect', 'lineage_v11_4', 'weights', 'best.pt')

# 사냥 설정
TARGET_CLASS = ["halpas doll", "reddopel", "dopel"]
CONF_THRESHOLD = 0.7
LOCATION_CONFIDENCE = 0.8
ATTACK_COOLDOWN = 0.1

# 좌표 기준값
BASE_OFFSET_X = 1159
BASE_OFFSET_Y = 235
BASE_WIDTH = 128
BASE_HEIGHT = 25

# 아두이노 포트 설정 (본인 포트번호 확인)
SERIAL_PORT = 'COM6' 
BAUD_RATE = 9600

MAIN_WINDOW_WIDTH = 1280 
MAIN_WINDOW_HEIGHT = 720

START_X = 0
START_Y = 0

# ==========================================
# 데이터 수집(자동 저장) 설정 [추가됨]
# ==========================================
# 저장 루트 폴더: .../aiTrain2/captured_data
DATA_SAVE_ROOT = os.path.join(BASE_DIR, 'captured_data')

# 1. 원본 이미지 저장 경로
SAVE_DIR_ORG = os.path.join(DATA_SAVE_ROOT, 'original')

# 2. 박스 쳐진 결과 이미지 저장 경로
SAVE_DIR_BOX = os.path.join(DATA_SAVE_ROOT, 'boxed')

# 저장 쿨타임 (초 단위) - 연속 촬영 방지
SAVE_INTERVAL = 0.1

# [내 캐릭터 인식 제외 설정]
# 화면 중앙 기준 이 반경(픽셀) 안에 있는 인식은 무시함
PLAYER_IGNORE_RADIUS = 60

# ==========================================
# [테스트용 코드] 이 파일을 직접 실행하면 경로가 맞는지 검사합니다.
# ==========================================
if __name__ == "__main__":
    print("-" * 50)
    print(f"📂 현재 파일 위치: {CURRENT_FILE_PATH}")
    print(f"📂 프로젝트 루트: {BASE_DIR}")
    print("-" * 50)
    
    print(f"검사할 이미지 경로: {TEMPLATE_PATH}")
    if os.path.exists(TEMPLATE_PATH):
        print("✅ 이미지 파일 찾기 성공!")
    else:
        print("❌ 이미지 파일이 없습니다! 경로를 다시 확인하세요.")
        
    print("-" * 50)
    print(f"검사할 모델 경로: {MODEL_PATH}")
    if os.path.exists(MODEL_PATH):
        print("✅ 모델 파일 찾기 성공!")
    else:
        print("❌ 모델 파일이 없습니다! 경로를 다시 확인하세요.")
    print("-" * 50)
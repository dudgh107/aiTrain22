import os

# 1. 경로 설정
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)

# 2. 게임 설정
WINDOW_TITLE = "Lineage"

# 이미지 및 모델 경로
#TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'dungeon', 'oman8.png')
TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'dungeon', 'mine.png') #광산 텔사냥용
MODEL_PATH = os.path.join(BASE_DIR, 'runs', 'detect', 'lineage_v11_4', 'weights', 'best.pt')

# 사냥 설정
#TARGET_CLASS = ["halpas doll", "reddopel", "dopel"]
TARGET_CLASS = ["monster"]
CONF_THRESHOLD = 0.5
LOCATION_CONFIDENCE = 0.8
ATTACK_COOLDOWN = 0.1

# 좌표 기준값 (인식 오프셋)
BASE_OFFSET_X = 1159
BASE_OFFSET_Y = 235
BASE_WIDTH = 128
BASE_HEIGHT = 25

# 아두이노 설정
SERIAL_PORT = 'COM7'
BAUD_RATE = 9600

# ==========================================
# [윈도우 배치 및 크기 설정]
# ==========================================
# 메인 창 크기 (이 너비만큼 띄우고 보조창이 붙음)
MAIN_WINDOW_WIDTH = 1280 
MAIN_WINDOW_HEIGHT = 720

# 보조 창 크기
SUB_WINDOW_WIDTH = 800
SUB_WINDOW_HEIGHT = 600

# 윈도우 시작 위치 (좌측 상단)
START_X = 0
START_Y = 0

# ==========================================
# 데이터 수집 설정
# ==========================================
DATA_SAVE_ROOT = os.path.join(BASE_DIR, 'captured_data')
SAVE_DIR_ORG = os.path.join(DATA_SAVE_ROOT, 'original')
SAVE_DIR_BOX = os.path.join(DATA_SAVE_ROOT, 'boxed')
SAVE_INTERVAL = 0.1
PLAYER_IGNORE_RADIUS = 60

# ==========================================
# [스케줄러 설정]
# ==========================================
# 루틴을 실행할 시간 (24시간 포맷)
SCHEDULE_TIMES = ["09:10", "12:10", "21:10"]

SCHEDULE_LIST = [
    {"time": "09:10", "routine": "OPEN_MAIL", "target": "ALL"},   # 9시 10분에는 우편함 열기
    {"time": "12:10", "routine": "OPEN_MAIL", "target": "ALL"},  # 12시 10분에는 다른 루틴 실행 (예시)
    {"time": "21:10", "routine": "OPEN_MAIL", "target": "ALL"},   # 21시 10분에는 다시 우편함
    {"time": "17:00", "routine": "SANG_A_TOP", "target": ["사이술","사이술사","아크환술"]},
    {"time": "19:40", "routine": "DRAGON_VIL", "target": ["사이술","사이술사","아크환술"]},
]
# 스케줄에 실행할 루틴 이름 (routine_config.py에 정의된 이름)
#SCHEDULE_ROUTINE_NAME = "OPEN_MAIL"

CHARACTER_MAP = {
    "너굴잉.png": "너굴잉",
    "사이술.png": "사이술",
    "사이술사.png": "사이술사",
    "설화검.png": "설화검",
    "아크환술.png": "아크환술",
    "절라커.png": "절라커"
}

#1. 전투 중인지 판단할 이미지 (예: 화면 중앙의 칼 표시, 타겟팅 링 등)
# 이 이미지가 화면 중앙에 있으면 "싸우는 중"으로 판단하고 대기 행동을 안 합니다.
COMBAT_MARKER_IMG = 'attack.png'

# 2. 순차적으로 클릭할 이미지 10개 (파일명은 실제 가지고 계신 것으로 수정하세요)
IDLE_SEQUENCE_IMAGES = [
    "tell002.png", "tell003.png", "tell004.png", "tell005.png", "tell006.png",
    "tell007.png", "tell007_1.png", "tell007_001.png", "tell008.png", "tell009.png","tell010.png"
]

# 3. 체크 주기 (초) - 2초마다 실행
IDLE_CHECK_INTERVAL = 2.0
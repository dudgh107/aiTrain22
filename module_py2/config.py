import os

# 1. 경로 설정
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)

# 2. 게임 설정
WINDOW_TITLE = "Lineage"

# 이미지 및 모델 경로
TEMPLATE_PATH = os.path.join(BASE_DIR, 'mapImage', 'dungeon', 'oman8.png')
MODEL_PATH = os.path.join(BASE_DIR, 'runs', 'detect', 'lineage_v11_4', 'weights', 'best.pt')

# 사냥 설정
TARGET_CLASS = ["halpas doll", "reddopel", "dopel"]
CONF_THRESHOLD = 0.7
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
    {"time": "02:00", "routine": "SANG_A_TOP", "target": "SUB"},
    {"time": "04:40", "routine": "DRAGON_VIL", "target": "SUB"},
]
# 스케줄에 실행할 루틴 이름 (routine_config.py에 정의된 이름)
#SCHEDULE_ROUTINE_NAME = "OPEN_MAIL"
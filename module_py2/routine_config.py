import os

# 이미지 파일들이 있는 폴더 경로 (미리 설정)
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_FILE_PATH)
# 이미지 및 모델 경로
BASE_IMG_PATH = os.path.join(BASE_DIR, 'mapImage', 'anchor')

# ========================================================
# [루틴 정의] 여기서 명령 순서를 마음대로 조립하세요!
# ========================================================
# 사용 가능한 명령어 타입:
# 1. "cmd"    : 채팅창 열고 명령어 입력 (/엔터 -> 입력 -> 엔터)
# 2. "wait"   : 기다리기 (초 단위)
# 3. "check"  : 화면에 특정 이미지가 떴는지 확인 (없으면 실패 처리)
# 4. "click"  : 특정 좌표(창 기준 상대좌표) 클릭
# ========================================================

ROUTINES = {
"OPEN_MAIL": [

    {
        "type": "check",
        "value": "menu.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "click",
        "x": 20,
        "y": 20,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 0.5},
    {
        "type": "check",
        "value": "mail_icon.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "click",
        "x": 20,
        "y": 20,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 0.5},
    {
        "type": "check",
        "value": "mail_pic.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    # 2. 앵커 기준 클릭 (이미지 기준 x+50, y+100 위치 클릭)
    # -> 창이 어디에 있든 팝업창 제목 기준으로 버튼을 누릅니다.
    {
        "type": "click",
        "x": 350,
        "y": 563,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 1.5},
    {"type": "key", "value": "ESC"},
    {"type": "wait", "value": 1.5},
    {"type": "key", "value": "ESC"}
    ],
"SANG_A_TOP": [
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "auto_play_button.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },

    # 2. 앵커 기준 클릭 (이미지 기준 x+50, y+100 위치 클릭)
    # -> 창이 어디에 있든 팝업창 제목 기준으로 버튼을 누릅니다.
    {
        "type": "click",
        "x": 10,
        "y": 5,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 1.5},
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "sang_a_top.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
{
        "type": "click",
        "x": 10,
        "y": 3,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 1.5},
    {"type": "key", "value": "F8"}
    ],
    "DRAGON_VIL": [
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "auto_play_button.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    # 2. 앵커 기준 클릭 (이미지 기준 x+50, y+100 위치 클릭)
    # -> 창이 어디에 있든 팝업창 제목 기준으로 버튼을 누릅니다.
    {
        "type": "click",
        "x": 10,
        "y": 5,
        "from_anchor": True,  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 1.5},
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "drangon_vil.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "click",
        "x": 10,
        "y": 3,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 1.5},
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "auto_start.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "click",
        "x": 5,
        "y": 5,
        "from_anchor": True  # [핵심] 앵커 기준으로 클릭해라!
    }
    ],
    "MAIN_TELL": [
    # 1. 앵커 이미지 찾기 (찾으면 그 위치를 기억함)
    {
        "type": "check",
        "value": "playing.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "check",
        "value": "auto_play_button.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {"type": "wait", "value": 0.5},
    {
        "type": "click",
        "x": 10,
        "y": 5,
        "from_anchor": True,  # [핵심] 앵커 기준으로 클릭해라!
    },
    {
        "type": "check",
        "value": "main_tell.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    # 2. 앵커 기준 클릭 (이미지 기준 x+50, y+100 위치 클릭)
    # -> 창이 어디에 있든 팝업창 제목 기준으로 버튼을 누릅니다.
    {
        "type": "click",
        "x": 10,
        "y": 5,
        "from_anchor": True,  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 0.5},
    {
        "type": "check",
        "value": "auto_stop.png",  # 팝업창의 제목 같은 고정된 이미지
        "stop_on_fail": True,
        "fail_action": "ESC"
    },
    {
        "type": "click",
        "x": 10,
        "y": 5,
        "from_anchor": True,  # [핵심] 앵커 기준으로 클릭해라!
    },
    {"type": "wait", "value": 0.5},
    {"type": "key", "value": "F8"},
    {"type": "wait", "value": 0.5},
    {"type": "key", "value": "ESC"}
    ]
}
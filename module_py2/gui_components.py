import tkinter as tk
from tkinter import scrolledtext, ttk
import config
import threading
import routine_config  # [★ 추가] 루틴 목록 불러오기 위해 필요


class LineageGUIBuilder:
    def __init__(self, master):
        self.master = master  # LineageBotGUI 인스턴스 (self)
        self.root = master.root

    def init_main_layout(self):
        """기본적인 왼쪽 화면과 오른쪽 사이드바 구조 생성"""
        # 1. 창 크기 및 위치 설정
        win_w = getattr(config, 'MAIN_WINDOW_WIDTH', 1280)
        win_h = getattr(config, 'MAIN_WINDOW_HEIGHT', 720)
        screen_h = self.root.winfo_screenheight()
        x_pos = 0
        y_pos = screen_h - win_h - 40
        self.root.geometry(f"{win_w}x{win_h}+{x_pos}+{y_pos}")

        self.master.font_title = ("맑은 고딕", 9, "bold")
        self.master.font_std = ("맑은 고딕", 9)

        # 2. 왼쪽 패널 (메인 모니터링)
        self.master.left_frame = tk.Frame(self.root, width=800, bg="black")
        self.master.left_frame.pack(side="left", fill="both", expand=True)

        self.master.main_canvas = tk.Label(self.master.left_frame, text="게임 대기중...", fg="white", bg="black")
        self.master.main_canvas.pack(expand=True, fill="both")

        # 3. 오른쪽 사이드바
        self.master.sidebar = tk.Frame(self.root, width=400, bg="#f0f0f0")
        self.master.sidebar.pack(side="right", fill="both", expand=False)

        # 탭 시스템
        self.master.notebook = ttk.Notebook(self.master.sidebar)
        self.master.notebook.pack(side="top", fill="both", expand=True, padx=5, pady=5)

        # =================================================================
        # [수정된 부분] 여기서 '모니터링' 탭을 만들고 UI를 채워야 합니다!
        # =================================================================
        main_tab = tk.Frame(self.master.notebook, bg="#f0f0f0")
        self.master.notebook.add(main_tab, text=" 모니터링 ")

        # 이 함수를 호출해야 scrollable_frame이 만들어집니다.
        self.build_main_tab_ui(main_tab)

    def build_main_tab_ui(self, parent):
        """메인 탭 UI: 버튼, 통계, 그리고 [스크롤 가능한] 클라이언트 목록"""

        # 1. 위치 상태 정보
        self.master.top_info_frame = tk.Frame(parent, bg="#f0f0f0")
        self.master.top_info_frame.pack(side="top", fill="x", padx=5, pady=5)

        self.master.lbl_location_status = tk.Label(self.master.top_info_frame, text="[ 위치 상태: 대기중 ]",
                                                   font=self.master.font_title, fg="blue", bg="#f0f0f0")
        self.master.lbl_location_status.pack(side="top", pady=2)

        self.master.loc_canvas = tk.Label(self.master.top_info_frame, text="No Image", bg="darkgray")
        self.master.loc_canvas.pack(side="top", pady=5)

        # 2. [제어 및 통계] 패널
        self.master.control_frame = tk.LabelFrame(parent, text="[ 제어 및 현황 ]", font=self.master.font_title)
        self.master.control_frame.pack(side="top", fill="x", padx=5, pady=2)

        # --- 왼쪽: 버튼 영역 ---
        btn_area = tk.Frame(self.master.control_frame)
        btn_area.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        self.master.btn_start = tk.Button(btn_area, text="▶ 시작", bg="#28a745", fg="white",
                                          font=self.master.font_std, command=self.master.start_bot)
        self.master.btn_start.pack(fill="x", pady=2)

        self.master.btn_stop = tk.Button(btn_area, text="⏹ 중지", bg="#dc3545", fg="white",
                                         font=self.master.font_std, command=self.master.stop_bot, state="disabled")
        self.master.btn_stop.pack(fill="x", pady=2)

        self.master.btn_test = tk.Button(btn_area, text="F7 테스트", bg="orange", fg="white",
                                         font=self.master.font_std, command=self.master.manual_f7)
        self.master.btn_test.pack(fill="x", pady=2)

        # ========================================================
        # [NEW] 루틴 선택 콤보박스 추가
        # ========================================================
        # 1. 구분선
        tk.Frame(btn_area, height=1, bg="lightgray").pack(fill="x", pady=5)

        # 2. 라벨
        tk.Label(btn_area, text="[테스트 루틴 선택]", font=("맑은 고딕", 8)).pack(anchor="w")

        # 3. JSON에서 루틴 이름들 가져오기
        try:
            routines = routine_config.load_routines_from_json()
            routine_list = list(routines.keys())
        except:
            routine_list = []

        # 4. 콤보박스 생성
        self.master.routine_combo = ttk.Combobox(btn_area, values=routine_list, state="readonly")
        if routine_list:
            self.master.routine_combo.current(0)  # 첫번째 값 기본 선택
        self.master.routine_combo.pack(fill="x", pady=2)

        # 5. 실행 버튼 (기존 btn_test 재활용하되 변수명 변경)
        self.master.btn_routine_test = tk.Button(btn_area, text="⚡ 선택 루틴 실행", bg="#17a2b8", fg="white",
                                                 font=self.master.font_std, command=self.master.test_routine)
        self.master.btn_routine_test.pack(fill="x", pady=2)
        # ========================================================


        self.master.btn_test = tk.Button(btn_area, text="루틴 테스트", bg="orange", fg="white",
                                         font=self.master.font_std, command=self.master.test_routine)
        self.master.btn_test.pack(fill="x", pady=2)

        # ========================================================
        # [▼ 추가] 루틴 실행 안함 체크박스
        # ========================================================
        self.master.disable_routine_var = tk.BooleanVar(value=False)
        chk_disable = tk.Checkbutton(btn_area, text="🚫 루틴 실행안함",
                                     variable=self.master.disable_routine_var,
                                     bg="#f0f0f0", font=("맑은 고딕", 9, "bold"), fg="red")
        chk_disable.pack(fill="x", pady=5)

        # 구분선
        tk.Frame(self.master.control_frame, width=2, bg="lightgray").pack(side="left", fill="y", padx=5, pady=5)

        # --- 오른쪽: 통계 영역 ---
        stat_area = tk.Frame(self.master.control_frame)
        stat_area.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        # [1] 가동 시간
        tk.Label(stat_area, text="가동 시간", font=("맑은 고딕", 8, "bold"), fg="gray").pack(anchor="w")
        self.master.lbl_run_time = tk.Label(stat_area, text="00:00:00", font=("Consolas", 12, "bold"), fg="blue")
        self.master.lbl_run_time.pack(anchor="e", pady=(0, 5))

        # [2] 인식텔 횟수
        tk.Label(stat_area, text="인식텔", font=("맑은 고딕", 8, "bold"), fg="gray").pack(anchor="w")
        self.master.lbl_tel_count = tk.Label(stat_area, text="0 회", font=("Consolas", 12, "bold"), fg="red")
        self.master.lbl_tel_count.pack(anchor="e")

        # 3. [클라이언트 관리] (스크롤바 포함)
        client_group = tk.LabelFrame(parent, text="[ 클라이언트 관리 ]", font=self.master.font_title)
        client_group.pack(side="top", fill="x", expand=False, padx=5, pady=5)

        self.master.btn_refresh = tk.Button(client_group, text="🔄 목록 새로고침", command=self.master.refresh_window_buttons)
        self.master.btn_refresh.pack(side="top", fill="x", padx=5, pady=2)

        # [2] [NEW] ID 스캔 버튼 (누르면 스레드로 실행)
        # 람다를 써서 스레드로 실행해야 버튼 누르고 안 멈춤
        self.master.btn_scan = tk.Button(client_group, text="🕵️ ID 스캔",
                                         bg="#6f42c1", fg="white",  # 보라색 포인트
                                         command=lambda: threading.Thread(target=self.master.scan_all_names,
                                                                          daemon=True).start())
        self.master.btn_scan.pack(side="left", fill="x", expand=True, padx=1)

        # 스크롤바 + 캔버스로 리스트 영역 만들기
        list_canvas = tk.Canvas(client_group, bg="white", height=100)
        scrollbar = tk.Scrollbar(client_group, orient="vertical", command=list_canvas.yview)

        # 버튼들이 들어갈 진짜 프레임
        scroll_frame = tk.Frame(list_canvas, bg="white")

        scroll_frame.bind(
            "<Configure>",
            lambda e: list_canvas.configure(scrollregion=list_canvas.bbox("all"))
        )
        list_canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        list_canvas.configure(yscrollcommand=scrollbar.set)

        list_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ★★★ main.py가 찾던 변수 연결 ★★★
        self.master.scrollable_frame = scroll_frame

        # 4. 로그
        log_frame = tk.LabelFrame(parent, text="[ 메인 시스템 로그 ]", font=self.master.font_title)
        log_frame.pack(side="top", fill="both", padx=5, pady=5)
        self.master.main_log_widget = scrolledtext.ScrolledText(log_frame, height=50, font=("Consolas", 9))
        self.master.main_log_widget.pack(fill="both", expand=True)

    def build_aux_tab_ui(self, parent, idx, win_obj):
        """보조 탭 UI: 로그창 + 루틴 테스트 버튼"""

        # 1. 상단: 루틴 제어 패널
        ctrl_frame = tk.LabelFrame(parent, text="[ 루틴 테스트 ]", font=self.master.font_title)
        ctrl_frame.pack(side="top", fill="x", padx=5, pady=5)

        # "우편함 루틴 실행" 버튼
        btn_mail = tk.Button(ctrl_frame, text="📩 우편함 루틴 실행", bg="#17a2b8", fg="white",
                             font=self.master.font_std,
                             command=lambda: self.master.routine_manager.start_routine(win_obj, "OPEN_MAIL"))
        btn_mail.pack(side="left", padx=5, pady=5)

        # "상아탑" 버튼
        btn_mail = tk.Button(ctrl_frame, text="📩 상아탑 루틴 실행", bg="#17a2b8", fg="white",
                             font=self.master.font_std,
                             command=lambda: self.master.routine_manager.start_routine(win_obj, "SANG_A_TOP"))
        btn_mail.pack(side="left", padx=5, pady=5)

        # "용의계곡" 버튼
        btn_mail = tk.Button(ctrl_frame, text="📩 main tell", bg="#17a2b8", fg="white",
                             font=self.master.font_std,
                             command=lambda: self.master.routine_manager.start_routine(win_obj, "MAIN_TELL"))
        btn_mail.pack(side="left", padx=5, pady=5)



        # 2. 하단: 로그 영역
        log_frame = tk.LabelFrame(parent, text=f"[ 클라이언트 {idx} 로그 ]")
        log_frame.pack(side="top", fill="both", expand=True, padx=5, pady=5)

        log_widget = scrolledtext.ScrolledText(log_frame, height=8, font=("Consolas", 9))
        log_widget.pack(fill="both", expand=True)

        # 로그 위젯 등록
        self.master.log_widgets[idx] = log_widget
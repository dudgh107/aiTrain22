import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill

# 1. 워크북 및 시트 생성
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "설거지 당번"

# 2. 데이터 정의
headers = ["순번", "성명", "서명 / 확인"]
names = [
    "성봉열", "김정실", "이복득", "김갑연",
    "박영이", "정인숙", "정한림", "문복순",
    "손종만", "박영숙", "윤옥순", "박남주"
]

# 3. 데이터 입력
# 제목
ws.merge_cells('A1:C1')
ws['A1'] = "설거지 당번"

# 헤더
ws.append(headers)

# 명단
for idx, name in enumerate(names, 1):
    ws.append([idx, name, ""])

# 4. 디자인 스타일 정의
# 폰트
title_font = Font(name='맑은 고딕', size=24, bold=True)
header_font = Font(name='맑은 고딕', size=14, bold=True)
main_font = Font(name='맑은 고딕', size=12)

# 테두리
thin_border = Side(style='thin')
medium_border = Side(style='medium')
border_all = Border(left=thin_border, right=thin_border, top=thin_border, bottom=thin_border)

# 배경색 (헤더)
header_fill = PatternFill(start_color="DDDDDD", end_color="DDDDDD", fill_type="solid")

# 5. 스타일 적용 루프
max_row = len(names) + 2

# 제목 스타일
cell_title = ws['A1']
cell_title.font = title_font
cell_title.alignment = Alignment(horizontal='center', vertical='center')

# 전체 셀 스타일 적용
for row in ws.iter_rows(min_row=2, max_row=max_row, min_col=1, max_col=3):
    for cell in row:
        cell.font = main_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border_all

        # 헤더 행(2행) 특별 처리
        if cell.row == 2:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = Border(top=medium_border, bottom=medium_border, left=thin_border, right=thin_border)

# 6. 레이아웃 조정
ws.column_dimensions['A'].width = 10
ws.column_dimensions['B'].width = 20
ws.column_dimensions['C'].width = 40

ws.row_dimensions[1].height = 60
ws.row_dimensions[2].height = 30
for i in range(3, max_row + 1):
    ws.row_dimensions[i].height = 40

# 7. 인쇄 설정 (수정된 부분)
# A4 용지 코드는 정수 9입니다.
ws.page_setup.paperSize = 9
ws.print_options.horizontalCentered = True
ws.page_margins.left = 0.7
ws.page_margins.right = 0.7

# 파일 저장
filename = "설거지_당번_A4_디자인.xlsx"
wb.save(filename)
print(f"'{filename}' 파일 생성이 완료되었습니다.")
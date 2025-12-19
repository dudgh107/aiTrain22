import serial
import time

# 1. 포트 설정 (장치관리자에서 확인한 포트 번호로 바꾸세요)
PORT = 'COM6'  # 예: COM3, COM5 등
BAUD = 9600

try:
    # 포트 열기
    ser = serial.Serial(PORT, BAUD)
    print(f"{PORT} 포트 연결 성공. 아두이노 부팅 대기 중...")
    
    # 2. [매우 중요] 아두이노 리셋 대기 (이게 없으면 씹힙니다)
    time.sleep(3) 
    print("준비 완료. 클릭 신호 전송!")

    # 3. 신호 전송 (바이트 단위로 'c' 전송)
    ser.write(b'c') 
    
    print("전송 완료.")
    
    ser.close()

except Exception as e:
    print(f"에러 발생: {e}")
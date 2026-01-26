import cv2
import numpy as np
import random
import os
import shutil
import yaml

# --- [설정 구간] ---
TOTAL_IMAGES = 2000       # 만들 이미지 총 개수 (이미지가 다양해졌으니 좀 더 늘려도 됨)
TRAIN_RATIO = 0.8         # 학습용 데이터 비율
OUTPUT_DIR = "lineage_dataset" # 결과물이 저장될 폴더
BG_DIR = "./backgrounds"  # 배경 이미지들이 들어있는 폴더
MOB_DIR = "./mobs"        # [변경됨] 몹 이미지 10개가 들어있는 폴더
CLASS_NAME = "monster"    # 클래스 이름

def create_dataset():
    # 1. 폴더 구조 초기화
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    
    for split in ['train', 'val']:
        os.makedirs(f"{OUTPUT_DIR}/{split}/images", exist_ok=True)
        os.makedirs(f"{OUTPUT_DIR}/{split}/labels", exist_ok=True)

    # 2. [변경됨] 몹 이미지 폴더에서 전부 로드하기
    mob_images_list = []
    mob_files = [f for f in os.listdir(MOB_DIR) if f.endswith('.png')]
    
    if not mob_files:
        print(f"에러: {MOB_DIR} 폴더에 png 파일이 없습니다.")
        return

    print(f"몹 이미지 로딩 중... (총 {len(mob_files)}개 발견)")
    
    for f in mob_files:
        path = os.path.join(MOB_DIR, f)
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        
        # 이미지가 제대로 읽혔고, 투명값(Alpha channel)이 있는지 확인
        if img is not None and img.shape[2] == 4:
            mob_images_list.append(img)
        else:
            print(f"경고: {f} 파일은 투명 배경(RGBA)이 아니거나 로드 실패.")

    if not mob_images_list:
        print("사용 가능한 몹 이미지가 하나도 없습니다.")
        return

    # 배경 이미지 목록 가져오기
    bg_files = [f for f in os.listdir(BG_DIR) if f.endswith(('.jpg', '.png'))]
    if not bg_files:
        print("에러: 배경 이미지가 없습니다.")
        return

    print(f"데이터 생성 시작... (목표: {TOTAL_IMAGES}장)")

    for i in range(TOTAL_IMAGES):
        # 3. 배경 랜덤 선택
        bg_file = random.choice(bg_files)
        bg_img = cv2.imread(os.path.join(BG_DIR, bg_file))
        bg_h, bg_w, _ = bg_img.shape

        # 4. [변경됨] 로드된 몹 리스트 중 랜덤으로 하나 뽑기
        mob_img = random.choice(mob_images_list)

        # 5. 합성 로직 (크기 랜덤, 위치 랜덤)
        scale = random.uniform(0.7, 1.3) # 크기 변형
        try:
            resized_mob = cv2.resize(mob_img, None, fx=scale, fy=scale)
        except:
            continue
            
        m_h, m_w, _ = resized_mob.shape
        
        # 몹이 배경보다 크면 패스
        if bg_w < m_w or bg_h < m_h: continue 
        
        x_pos = random.randint(0, bg_w - m_w)
        y_pos = random.randint(0, bg_h - m_h)
        
        # 투명 배경 합성 (Alpha Blending)
        alpha_s = resized_mob[:, :, 3] / 255.0
        alpha_l = 1.0 - alpha_s
        
        for c in range(0, 3):
            bg_img[y_pos:y_pos+m_h, x_pos:x_pos+m_w, c] = \
                (alpha_s * resized_mob[:, :, c] +
                 alpha_l * bg_img[y_pos:y_pos+m_h, x_pos:x_pos+m_w, c])

        # 6. YOLO 좌표 계산
        center_x = (x_pos + m_w / 2) / bg_w
        center_y = (y_pos + m_h / 2) / bg_h
        width = m_w / bg_w
        height = m_h / bg_h

        # 7. 저장
        split = 'train' if random.random() < TRAIN_RATIO else 'val'
        filename = f"syn_{i:05d}"
        
        cv2.imwrite(f"{OUTPUT_DIR}/{split}/images/{filename}.jpg", bg_img)
        
        with open(f"{OUTPUT_DIR}/{split}/labels/{filename}.txt", "w") as f:
            f.write(f"0 {center_x:.6f} {center_y:.6f} {width:.6f} {height:.6f}")

    # 8. 설정 파일 생성
    yaml_content = {
        'train': f"../{OUTPUT_DIR}/train/images",
        'val': f"../{OUTPUT_DIR}/val/images",
        'nc': 1,
        'names': [CLASS_NAME]
    }
    
    with open(f"{OUTPUT_DIR}/data.yaml", 'w') as f:
        yaml.dump(yaml_content, f, default_flow_style=False)
        
    print("완료! 학습 준비 끝.")

# 실행하려면 아래 주석 해제
# create_dataset()
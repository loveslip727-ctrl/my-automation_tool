import os
import time
from PIL import Image, ImageOps
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# --- [HEIC / AVIF / WebP 지원 추가] ---
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    print("✅ HEIC 지원 활성화")
except ImportError:
    print("⚠️ HEIC 미지원 (pip install pillow-heif 로 설치 가능)")

try:
    import pillow_avif
    print("✅ AVIF 지원 활성화")
except ImportError:
    print("⚠️ AVIF 미지원 (pip install pillow-avif-plugin 로 설치 가능)")

# --- [1단계: 경로 및 입력 설정] ---
user_id = input("🔐 센터 관리자 아이디를 입력하세요: ")
user_pw = input("🔑 비밀번호를 입력하세요: ")

base_path = r"C:\Users\user\Desktop"
origin_path = os.path.join(base_path, "original_photos")
result_path = os.path.join(base_path, "upload_ready")

if not os.path.exists(result_path): os.makedirs(result_path)

# --- [2단계: 사진 최적화 루틴 (세로 방지 포함)] ---
# ✅ 기존: .jpg .jpeg .png 만 처리
# ✅ 수정: .heic .avif .webp 도 추가
SUPPORTED_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.heic', '.heif', '.avif', '.webp')

def process_photos():
    files = [f for f in os.listdir(origin_path) if f.lower().endswith(SUPPORTED_EXTENSIONS)]
    files.sort()
    
    if not files:
        print(f"⚠️ 'original_photos' 폴더에 사진이 없습니다!")
        print(f"   지원 형식: {', '.join(SUPPORTED_EXTENSIONS)}")
        return False

    for i, filename in enumerate(files, start=1):
        # 저장은 항상 JPG 로 통일, 이름은 01.jpg 02.jpg ...
        new_name = f"{i:02d}.jpg"
        try:
            with Image.open(os.path.join(origin_path, filename)) as img:
                img = ImageOps.exif_transpose(img)  # 세로 사진 보정
                # RGBA (투명) 이미지는 JPG 저장 전 RGB 변환 필요
                if img.mode in ("RGBA", "P", "LA"):
                    img = img.convert("RGB")
                if img.width > 1200:
                    img = img.resize((1200, int(img.height * (1200/img.width))), Image.Resampling.LANCZOS)
                img.save(os.path.join(result_path, new_name), "JPEG", quality=85)
            print(f"✅ 처리 완료: {filename} → {new_name}")
        except Exception as e:
            print(f"❌ {filename} 처리 오류: {e}")
    return True

# --- [3단계: 클라이맥스 - 사진 자동 주입 함수] ---
def auto_inject_photos(driver):
    print("📸 사진 자동 주입을 시작합니다...")
    photo_files = [os.path.join(result_path, f) for f in sorted(os.listdir(result_path)) if f.endswith('.jpg')]
    
    # 그누보드 표준 파일 업로드 input 태그 탐색
    file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    
    for i, file_path in enumerate(photo_files):
        if i < len(file_inputs):
            file_inputs[i].send_keys(file_path)  # 마우스 클릭 없이 직접 경로 주입!
            print(f"   └─ {i+1}번 사진 꽂기 완료")
            time.sleep(0.3)
    print("🚀 모든 사진이 업로드 칸에 장전되었습니다!")

# --- [4단계: 브라우저 실행 및 자동화] ---
def run_automation():
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # 1. 로그인
        driver.get("http://silvericjg.or.kr/bbs/login.php")
        time.sleep(1)
        driver.find_element(By.NAME, "mb_id").send_keys(user_id)
        pw_field = driver.find_element(By.NAME, "mb_password")
        pw_field.send_keys(user_pw)
        pw_field.send_keys(Keys.ENTER)  # 엔터 키 로그인
        
        # 2. 디자인 주입 (초강력 매운맛)
        time.sleep(2)
        driver.execute_script("""
            var style = document.createElement('style');
            style.innerHTML = 'body { background: #1a1a1a !important; color: #eee !important; } #container { border-radius: 20px !important; box-shadow: 0 10px 30px rgba(0,0,0,0.5) !important; padding: 30px !important; } img { border-radius: 12px !important; transition: 0.3s; } img:hover { transform: scale(1.05); }';
            document.head.appendChild(style);
        """)

        # 3. 사용자 대기 및 사진 주입 실행
        print("\n💡 [사용자 조작 대기]")
        print("1. 게시판의 '글쓰기' 버튼을 직접 클릭해주세요.")
        print("2. 글쓰기 화면이 뜨면 터미널에서 'Enter'를 눌러주세요.")
        input("👉 글쓰기 화면이 떴나요? 엔터를 누르면 사진이 자동 주입됩니다.")
        
        auto_inject_photos(driver)
        print("\n✨ 이제 제목만 입력하고 '작성 완료'를 누르시면 업무 끝입니다!")

    except Exception as e:
        print(f"❌ 오류 발생: {e}")

if process_photos():
    run_automation()
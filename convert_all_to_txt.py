import os
import glob
import re
import pandas as pd
import pdfplumber
from bs4 import BeautifulSoup
import markdownify
import pytesseract
from PIL import Image
import chardet

# --- 설정 ---
# Tesseract 경로 (Windows 기본 설치 경로, 다를 경우 수정 필요)
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

OUTPUT_DIR = "_converted_text"

def ensure_output_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def clean_text(text):
    """토큰 절감을 위한 텍스트 정제 (공백 제거, 특수문자 정리)"""
    if not text:
        return ""
    # 여러 줄바꿈을 하나로
    text = re.sub(r'\n\s*\n', '\n\n', text)
    # 앞뒤 공백 제거
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)

def convert_hwp(path):
    """HWP -> TXT (pyhwp 사용)"""
    try:
        from hwp5.hwp5 import Hwp5File
        hwp = Hwp5File(path)
        text = hwp.GetText()
        return clean_text(text)
    except Exception as e:
        return f"[HWP 변환 오류: {e}]\n(한컴오피스 설치 여부 또는 라이브러리 호환성 확인 필요)"

def convert_excel(path):
    """Excel -> TXT (CSV 형식으로 평탄화)"""
    try:
        # 모든 시트 읽기
        xls = pd.ExcelFile(path, engine='openpyxl')
        full_text = []
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet_name)
            # NaN 값을 빈 문자열로 처리
            df = df.fillna('')
            # 데이터프레임을 문자열로 변환 (탭 구분)
            text = df.to_string(index=False)
            full_text.append(f"--- Sheet: {sheet_name} ---\n{text}")
        return clean_text("\n\n".join(full_text))
    except Exception as e:
        return f"[Excel 변환 오류: {e}]"

def convert_pdf(path):
    """PDF -> TXT"""
    try:
        full_text = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text.append(text)
        return clean_text("\n".join(full_text))
    except Exception as e:
        return f"[PDF 변환 오류: {e}]"

def convert_html(path):
    """HTML -> TXT"""
    try:
        # 인코딩 자동 감지
        with open(path, 'rb') as f:
            result = chardet.detect(f.read())
            encoding = result['encoding']
        
        with open(path, 'r', encoding=encoding, errors='ignore') as f:
            content = f.read()
            
        soup = BeautifulSoup(content, 'html.parser')
        # 불필요한 태그 제거
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        # 텍스트 추출
        text = soup.get_text(separator='\n')
        return clean_text(text)
    except Exception as e:
        return f"[HTML 변환 오류: {e}]"

def convert_image(path):
    """Image (JPG/PNG) -> TXT (OCR)"""
    try:
        image = Image.open(path)
        # 한글 인식 (kor), 영어도 함께 인식하도록 eng 추가 권장
        text = pytesseract.image_to_string(image, lang='kor+eng')
        return clean_text(text)
    except Exception as e:
        return f"[이미지 OCR 오류: {e}]\n(Tesseract-OCR 설치 및 경로 설정 확인 필요)"

def process_files():
    ensure_output_dir()
    
    # 지원 확장자 매핑
    handlers = {
        '*.hwp': convert_hwp,
        '*.xlsx': convert_excel,
        '*.xls': convert_excel,
        '*.xlsm': convert_excel,
        '*.pdf': convert_pdf,
        '*.html': convert_html,
        '*.htm': convert_html,
        '*.jpg': convert_image,
        '*.jpeg': convert_image,
        '*.png': convert_image,
    }

    processed_count = 0
    
    for pattern, func in handlers.items():
        files = glob.glob(pattern)
        for file_path in files:
            print(f"처리 중: {file_path} ...")
            try:
                # 변환 실행
                converted_text = func(file_path)
                
                # 출력 파일명 생성 (예: report.hwp -> report.txt)
                filename = os.path.basename(file_path)
                name_without_ext = os.path.splitext(filename)[0]
                output_path = os.path.join(OUTPUT_DIR, f"{name_without_ext}.txt")
                
                # 파일 저장
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(converted_text)
                
                print(f"  -> 완료: {output_path}")
                processed_count += 1
                
            except Exception as e:
                print(f"  -> 실패: {e}")

    print(f"\n✅ 총 {processed_count}개 파일 변환 완료! ('{OUTPUT_DIR}' 폴더 확인)")

if __name__ == "__main__":
    print("🚀 AI 최적화 텍스트 변환기를 시작합니다...")
    process_files()
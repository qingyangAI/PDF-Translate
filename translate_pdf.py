import os
import sys
import fitz  # PyMuPDF
from dotenv import load_dotenv
from zhipuai import ZhipuAI

# Load environment variables
load_dotenv()

API_KEY = os.getenv("API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "GLM-4.5-Air")

if not API_KEY:
    print("Error: API_KEY not found in .env file.")
    sys.exit(1)

client = ZhipuAI(api_key=API_KEY)

def translate_text(text):
    """
    Translates English text to Chinese using ChatGLM.
    """
    if not text.strip():
        return ""

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a professional translator. Translate the following English text into fluent, idiomatic Chinese. Maintain the original meaning and tone. Return ONLY the translated text. Do not include any introductory or concluding remarks."},
                {"role": "user", "content": text}
            ],
            stream=False
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error translating text: {e}")
        return "[Translation Error]"

def extract_and_translate(pdf_path):
    """
    Extracts text from PDF and translates it in batches.
    """
    doc = fitz.open(pdf_path)
    output_path = pdf_path.rsplit(".", 1)[0] + "_translated.md"
    
    # Batching configuration
    MAX_BATCH_SIZE = 2000  # Characters
    current_batch_text = []
    current_batch_length = 0
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Translation of {os.path.basename(pdf_path)}\n\n")
        
        total_pages = len(doc)
        print(f"Starting translation for {pdf_path} ({total_pages} pages)...")

        for page_num, page in enumerate(doc):
            print(f"Processing page {page_num + 1}/{total_pages}...")
            blocks = page.get_text("blocks")
            
            f.write(f"## Page {page_num + 1}\n\n")
            
            for block in blocks:
                # block format: (x0, y0, x1, y1, "lines in block", block_no, block_type)
                text = block[4].strip()
                if not text:
                    continue
                
                cleaned_text = " ".join(text.splitlines())
                
                # Add to batch
                current_batch_text.append(cleaned_text)
                current_batch_length += len(cleaned_text)
                
                # If batch is full, translate
                if current_batch_length >= MAX_BATCH_SIZE:
                    batch_content = "\n\n".join(current_batch_text)
                    translation = translate_text(batch_content)
                    
                    f.write(f"### Original\n{batch_content}\n\n")
                    f.write(f"### Translation\n{translation}\n\n")
                    f.write("---\n\n")
                    f.flush()
                    
                    # Reset batch
                    current_batch_text = []
                    current_batch_length = 0
            
            # Flush batch at end of page (optional, but keeps structure cleaner)
            if current_batch_text:
                batch_content = "\n\n".join(current_batch_text)
                translation = translate_text(batch_content)
                
                f.write(f"### Original\n{batch_content}\n\n")
                f.write(f"### Translation\n{translation}\n\n")
                f.write("---\n\n")
                f.flush()
                
                current_batch_text = []
                current_batch_length = 0
                
    print(f"Translation complete. Saved to {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python translate_pdf.py <path_to_pdf>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    if not os.path.exists(pdf_path):
        print(f"Error: File {pdf_path} not found.")
        sys.exit(1)
        
    extract_and_translate(pdf_path)

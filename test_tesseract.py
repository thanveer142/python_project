from pathlib import Path
from utils.pdf_utils import find_tesseract_path, extract_pdf_content
import traceback
import logging

logging.basicConfig(level=logging.DEBUG, format='%(name)s - %(levelname)s - %(message)s')

print("Testing Tesseract path detection...")
tes_path = find_tesseract_path()
print(f"Found Tesseract: {tes_path}")

print("\nAttempting PDF extraction...")
path = Path("input/sample.pdf")
try:
    data = extract_pdf_content(path)
    print(f"Success! Extracted {len(data['pages'])} pages")
except Exception as e:
    traceback.print_exc()

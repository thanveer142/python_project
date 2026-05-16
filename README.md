# Custodian PDF Statement Extractor

A local, offline document processing system for extracting transaction data from custodian PDF statements and generating standardized Excel outputs.

## Features
- Supports multiple PDF uploads
- Detects digital vs scanned PDFs
- Uses local OCR with `pytesseract` for scanned pages
- Dynamically detects headers using alias matching
- Produces one Excel output per PDF
- Output filename matches the input PDF filename
- Modular extraction architecture for future custodian-specific fallback logic

## Project Structure
- `app/` — Streamlit UI and application orchestration
- `extractors/` — Extraction engine and fallback registration
- `utils/` — PDF processing, text normalization, Excel export, validation
- `config/` — alias mappings and path settings
- `input/` — uploaded PDFs
- `output/` — generated Excel files

## Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Install local prerequisites:
   - `Tesseract OCR` for scanned PDFs
   - `Poppler` for PDF-to-image conversion

   On Windows, add both `tesseract.exe` and the `poppler/bin` directory to your `PATH`, or set `POPPLER_PATH`.

3. Run the Streamlit app:
   ```bash
   streamlit run main.py
   ```

## Notes
- No external AI or cloud services are used.
- Custodian-specific extractors can be added to `extractors/custodian_fallback.py` and registered later.

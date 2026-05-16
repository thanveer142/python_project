import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def _path_exists(path: str | Path) -> bool:
    try:
        return Path(path).exists()
    except OSError:
        logger.debug("Unable to access path while probing dependencies: %s", path)
        return False


def find_poppler_path() -> str | None:
    """Locate Poppler bin directory from common Windows install locations."""
    poppler_path = os.environ.get("POPPLER_PATH")
    if poppler_path and _path_exists(poppler_path):
        return poppler_path

    common_paths = [
        r"C:\Users\ASUS\Downloads\Release-25.12.0-0\poppler-25.12.0\Library\bin",
        r"C:\Program Files\poppler\Library\bin",
        r"C:\Program Files (x86)\poppler\Library\bin",
    ]

    for path in common_paths:
        if _path_exists(path):
            return path

    return None


def find_tesseract_path() -> str | None:
    """Locate Tesseract executable from common Windows install locations."""
    tesseract_path = os.environ.get("PYTESSERACT_PATH")
    if tesseract_path:
        p = Path(tesseract_path)
        if _path_exists(p):
            logger.info("Found Tesseract from PYTESSERACT_PATH: %s", tesseract_path)
            return str(p)

    common_paths = [
        Path(r"C:\Users\ASUS\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ]

    for path in common_paths:
        if _path_exists(path):
            logger.info("Found Tesseract at: %s", path)
            return str(path)
        logger.debug("Tesseract not found at: %s", path)

    logger.warning("Tesseract executable not found in any common location")
    return None


def is_scanned_pdf(pdf_path: Path, text_threshold: int = 20) -> bool:
    """Detect whether a PDF is likely scanned by sampling text density."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError(
            "Missing dependency: pdfplumber. Install project dependencies with "
            "pip install -r requirements.txt."
        ) from exc

    pdf_path = Path(pdf_path)
    with pdfplumber.open(pdf_path) as pdf:
        pages = pdf.pages[:3]
        text_chars = sum(len(page.extract_text() or "") for page in pages)
        logger.debug("Sampled %s characters from %s pages", text_chars, len(pages))
        return text_chars < text_threshold


def extract_text_from_image_page(image) -> str:
    """Extract text from a PDF page image using local OCR."""
    try:
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "Missing dependency: pytesseract. Install project dependencies with "
            "pip install -r requirements.txt."
        ) from exc

    tesseract_path = find_tesseract_path()
    if not tesseract_path:
        raise RuntimeError(
            "Tesseract OCR not found. Please install Tesseract-OCR from "
            "https://github.com/UB-Mannheim/tesseract/wiki or set PYTESSERACT_PATH."
        )
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    try:
        ocr_config = config or os.environ.get("TESSERACT_CONFIG", "--psm 6")
        ocr_result = pytesseract.image_to_string(image, lang="eng", config=ocr_config)
        return ocr_result.strip()
    except Exception as exc:
        raise RuntimeError(f"OCR extraction failed: {exc}") from exc


def extract_pdf_content(pdf_path: Path, text_threshold: int = 20) -> dict:
    """Return structured page content from the PDF, including text and tables."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError(
            "Missing dependency: pdfplumber. Install project dependencies with "
            "pip install -r requirements.txt."
        ) from exc

    pdf_path = Path(pdf_path)
    results = {"pages": [], "is_scanned": False}

    try:
        with pdfplumber.open(pdf_path) as pdf:
            digital_text = "".join(page.extract_text() or "" for page in pdf.pages[:3])
            results["is_scanned"] = len(digital_text.strip()) < text_threshold
            logger.info(
                "PDF %s sampled %s text characters; scanned=%s",
                pdf_path,
                len(digital_text.strip()),
                results["is_scanned"],
            )

            for page_number, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text() or ""
                table_data = [table.extract() for table in page.find_tables()]
                cleaned_tables = []
                for table in table_data:
                    rows = []
                    for row in table or []:
                        values = [
                            cell.get("text", "").strip()
                            if isinstance(cell, dict)
                            else str(cell or "").strip()
                            for cell in row or []
                        ]
                        rows.append(values)
                    if any(cell for row in rows for cell in row):
                        cleaned_tables.append(rows)

                results["pages"].append(
                    {
                        "page_number": page_number,
                        "text": page_text,
                        "tables": cleaned_tables,
                    }
                )
    except Exception as exc:
        logger.exception("Error while extracting PDF content from %s", pdf_path)
        raise RuntimeError(f"Failed to open or parse PDF: {pdf_path}") from exc

    if results["is_scanned"]:
        logger.info("PDF %s appears to be scanned; using OCR", pdf_path)
        try:
            from pdf2image import convert_from_path
            from pdf2image.exceptions import PDFInfoNotInstalledError
        except ImportError as exc:
            raise RuntimeError(
                "Missing dependency: pdf2image. Install project dependencies with "
                "pip install -r requirements.txt."
            ) from exc

        try:
            poppler_path = find_poppler_path()
            images = convert_from_path(pdf_path, poppler_path=r"C:\Users\ASUS\Downloads\poppler-25.12.0\Library\bin")
            for page_number, image in enumerate(images, start=1):
                page_text = extract_text_from_image_page(image)
                logger.debug("OCR text from %s page %s: %s", pdf_path, page_number, page_text[:5000])

                if page_number <= len(results["pages"]):
                    results["pages"][page_number - 1]["text"] = page_text
                else:
                    results["pages"].append(
                        {"page_number": page_number, "text": page_text, "tables": []}
                    )
        except PDFInfoNotInstalledError as exc:
            logger.exception("Poppler not installed or not found for %s", pdf_path)
            raise RuntimeError(
                "Scanned PDF processing failed because Poppler is not installed or not found. "
                "Install Poppler and add it to PATH, or set the POPPLER_PATH environment variable."
            ) from exc
        except Exception as exc:
            logger.exception("OCR extraction failed for %s", pdf_path)
            raise RuntimeError(
                f"Scanned PDF processing failed: {exc}. "
                "Please ensure Tesseract and Poppler are installed."
            ) from exc

    return results

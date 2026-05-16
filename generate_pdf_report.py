#!/usr/bin/env python3
"""
Simple PDF Report Generator for the Document Processing System
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

def create_pdf_report():
    doc = SimpleDocTemplate("PROJECT_REPORT.pdf", pagesize=letter)
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1  # Center
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=20,
        textColor=colors.darkblue
    )

    subheading_style = ParagraphStyle(
        'CustomSubHeading',
        parent=styles['Heading3'],
        fontSize=12,
        spaceAfter=15,
        textColor=colors.darkgreen
    )

    code_style = ParagraphStyle(
        'Code',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=9,
        leftIndent=20,
        spaceAfter=10
    )

    story = []

    # Title
    story.append(Paragraph("Enterprise-Grade PI-Safe Document Processing System", title_style))
    story.append(Paragraph("Detailed Project Report", styles['Heading2']))
    story.append(Spacer(1, 12))

    # Overview
    story.append(Paragraph("Project Overview", heading_style))
    overview_text = """
    This project implements a local, offline document processing system for extracting transaction data
    from custodian PDF statements into standardized Excel files. The system is designed to run entirely
    on-premise with no external APIs, cloud services, or AI dependencies, ensuring PI-safe operations.
    """
    story.append(Paragraph(overview_text, styles['Normal']))
    story.append(Spacer(1, 12))

    # Libraries
    story.append(Paragraph("Libraries Used", heading_style))

    libraries_data = [
        ["Library", "Version", "Purpose", "Why Used"],
        ["Streamlit", ">=1.25", "Web UI Framework", "Provides interactive web interface for PDF upload and Excel download without external dependencies"],
        ["Pandas", ">=2.0", "Data Manipulation", "Essential for handling tabular transaction data, normalization, and Excel export"],
        ["PDFPlumber", ">=0.10", "PDF Text/Table Extraction", "Primary tool for extracting text and tabular data from digital PDFs"],
        ["PDF2Image", ">=1.16", "PDF to Image Conversion", "Converts PDF pages to images for OCR processing of scanned PDFs"],
        ["PyTesseract", ">=0.3", "OCR Engine Wrapper", "Performs optical character recognition on scanned PDF images"],
        ["OpenPyXL", ">=3.0", "Excel File Creation", "Creates and writes Excel files with multiple sheets and formatting"]
    ]

    libraries_table = Table(libraries_data, colWidths=[1.2*inch, 0.8*inch, 1.5*inch, 3*inch])
    libraries_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(libraries_table)
    story.append(Spacer(1, 12))

    # Architecture
    story.append(Paragraph("System Architecture", heading_style))
    story.append(Paragraph("The system follows a modular architecture with clear separation of concerns:", styles['Normal']))

    modules = [
        "main.py - Application entry point",
        "app/streamlit_app.py - Web interface and orchestration",
        "config/ - Settings and column mappings",
        "utils/ - Core processing utilities (PDF, text, Excel, validation)",
        "extractors/ - Extraction engines and custodian fallbacks"
    ]

    for module in modules:
        story.append(Paragraph(f"• {module}", styles['Normal']))

    story.append(Spacer(1, 12))

    # Key Features
    story.append(Paragraph("Key Features", heading_style))
    features = [
        "Multi-PDF upload support with batch processing",
        "Automatic detection of digital vs. scanned PDFs",
        "Local OCR processing using Tesseract for scanned documents",
        "Dynamic header detection using comprehensive alias mapping",
        "Standardized Excel output with transaction and metadata sheets",
        "Modular architecture supporting custodian-specific extractors",
        "Comprehensive error handling and user feedback",
        "PI-safe design with no external data transmission"
    ]

    for feature in features:
        story.append(Paragraph(f"• {feature}", styles['Normal']))

    story.append(Spacer(1, 12))

    # Code Examples
    story.append(Paragraph("Code Structure Examples", heading_style))

    # Main entry point
    story.append(Paragraph("Main Entry Point (main.py)", subheading_style))
    code_example = '''from app.streamlit_app import render

if __name__ == "__main__":
    render()'''
    story.append(Paragraph(code_example, code_style))

    # PDF Processing
    story.append(Paragraph("PDF Content Extraction (utils/pdf_utils.py)", subheading_style))
    pdf_code = '''def extract_pdf_content(pdf_path: Path, text_threshold: int = 20) -> dict:
    """Return structured page content from the PDF, including text and tables."""
    pdf_path = Path(pdf_path)
    results = {"pages": [], "is_scanned": False}

    with pdfplumber.open(pdf_path) as pdf:
        # Sample first 3 pages for scan detection
        digital_text = "".join(page.extract_text() or "" for page in pdf.pages[:3])
        results["is_scanned"] = len(digital_text.strip()) < text_threshold

        for page_number, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text() or ""
            table_data = [table.extract() for table in page.find_tables()]

            results["pages"].append({
                "page_number": page_number,
                "text": page_text,
                "tables": table_data,
            })

    # OCR processing for scanned PDFs
    if results["is_scanned"]:
        poppler_path = find_poppler_path()
        images = convert_from_path(pdf_path, poppler_path=poppler_path)

        for page_number, image in enumerate(images, start=1):
            page_text = extract_text_from_image_page(image)
            results["pages"][page_number - 1]["text"] = page_text

    return results'''
    story.append(Paragraph(pdf_code, code_style))

    # Data Transformation
    story.append(Paragraph("Data Normalization (utils/transform_utils.py)", subheading_style))
    transform_code = '''def normalize_date(value: str) -> str:
    """Convert various date formats to ISO format."""
    if not value or not isinstance(value, str):
        return ""
    cleaned = re.sub(r"\s*[-~]\s*", "-", value.strip())
    try:
        parsed = pd.to_datetime(cleaned, errors="coerce", dayfirst=False)
        if pd.isna(parsed):
            return ""
        return parsed.date().isoformat()
    except Exception:
        return ""

def normalize_amount(value: str) -> float | None:
    """Parse monetary values with currency symbols and parentheses."""
    if value is None:
        return None
    sanitized = str(value).replace("$", "").replace(",", "").strip()
    sanitized = sanitized.replace("(" , "-").replace(")", "")
    try:
        return float(sanitized)
    except ValueError:
        return None'''
    story.append(Paragraph(transform_code, code_style))

    # Security & Performance
    story.append(Paragraph("Security & Performance", heading_style))
    security_points = [
        "All processing occurs locally with no network calls",
        "PDF content never transmitted externally",
        "No logging of sensitive transaction data",
        "Temporary files automatically cleaned up",
        "No external AI or cloud service dependencies"
    ]

    story.append(Paragraph("Security Considerations:", subheading_style))
    for point in security_points:
        story.append(Paragraph(f"• {point}", styles['Normal']))

    story.append(Spacer(1, 12))

    performance_data = [
        ["PDF Type", "Processing Speed", "Notes"],
        ["Digital PDFs", "< 1 second per page", "Direct text/table extraction"],
        ["Scanned PDFs", "5-30 seconds per page", "OCR processing required"],
        ["Memory Usage", "Scales with PDF size", "Depends on page count and resolution"],
        ["CPU Usage", "High during OCR", "Tesseract OCR is computationally intensive"]
    ]

    story.append(Paragraph("Performance Characteristics:", subheading_style))
    perf_table = Table(performance_data, colWidths=[1.5*inch, 2*inch, 2.5*inch])
    perf_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(perf_table)

    # Build PDF
    doc.build(story)
    print("PDF report generated: PROJECT_REPORT.pdf")

if __name__ == "__main__":
    create_pdf_report()
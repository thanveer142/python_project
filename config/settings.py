from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

SUPPORTED_EXTENSIONS = [".pdf"]
DEFAULT_OUTPUT_EXTENSION = ".xlsx"

CANONICAL_COLUMNS = [
    "Date",
    "Value_Date",
    "Transaction_Type",
    "Description",
    "Security",
    "Debit",
    "Credit",
    "Amount",
    "Units",
    "Price",
    "Balance",
    "Reference",
    "Status",
    "Custodian",
    "Source_File",
    "Page_No",
]

import logging
import re

import pandas as pd
from config.settings import CANONICAL_COLUMNS

logger = logging.getLogger(__name__)


def normalize_date(value: str) -> str:
    if not value or not isinstance(value, str):
        return ""
    cleaned = re.sub(r"\s*[-~]\s*", "-", value.strip())
    try:
        parsed = pd.to_datetime(cleaned, errors="coerce", dayfirst=False)
        if pd.isna(parsed):
            return ""
        if parsed.year < 1900:
            return cleaned
        return parsed.date().isoformat()
    except Exception:
        return ""


def normalize_amount(value: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    sanitized = str(value).replace("$", "").replace(",", "").strip()
    sanitized = sanitized.replace("(" , "-").replace(")", "")
    try:
        return float(sanitized)
    except ValueError:
        return None


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    for col in ["Date", "Value_Date"]:
        if col in df.columns:
            df[col] = df[col].astype(str).map(normalize_date)

    numeric_columns = ["Debit", "Credit", "Amount", "Units", "Price", "Balance"]
    for amount_col in numeric_columns:
        if amount_col in df.columns:
            df[amount_col] = df[amount_col].astype(str).map(lambda value: normalize_amount(value) or 0.0)

    for text_col in ["Transaction_Type", "Description", "Security", "Reference", "Status", "Custodian", "Source_File"]:
        if text_col in df.columns:
            df[text_col] = df[text_col].astype(str).fillna("").str.strip()

    for column in CANONICAL_COLUMNS:
        if column not in df.columns:
            df[column] = "" if column not in numeric_columns else 0.0

    df = df[CANONICAL_COLUMNS]
    return df


def validate_transactions(df: pd.DataFrame) -> tuple[bool, list[str]]:
    errors = []
    if df.empty:
        errors.append("No transactions found.")
    if "Date" in df.columns and df["Date"].fillna("").astype(str).str.strip().eq("").all():
        errors.append("Date conversion failed for all rows.")
    if "Amount" in df.columns and not pd.api.types.is_numeric_dtype(df["Amount"]):
        errors.append("Amount values are not numeric.")
    return (len(errors) == 0, errors)

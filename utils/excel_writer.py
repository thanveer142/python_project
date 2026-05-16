from pathlib import Path

import pandas as pd
from config.settings import CANONICAL_COLUMNS, OUTPUT_DIR, DEFAULT_OUTPUT_EXTENSION

TRACE_COLUMNS = ["Source_File", "Page_No"]
NUMERIC_EMPTY_COLUMNS = ["Debit", "Credit", "Amount", "Units", "Price", "Balance"]


def build_output_path(pdf_path: Path) -> Path:
    output_name = pdf_path.stem + DEFAULT_OUTPUT_EXTENSION
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR / output_name


def write_transactions_to_excel(df: pd.DataFrame, pdf_path: Path) -> Path:
    output_path = build_output_path(pdf_path)
    transaction_df = select_transaction_columns(df)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        transaction_df.to_excel(writer, index=False, sheet_name="transactions")
        metadata = pd.DataFrame(
            [{
                "Source_File": pdf_path.name,
                "Pages": df["Page_No"].nunique() if "Page_No" in df.columns else 0
            }]
        )
        metadata.to_excel(writer, index=False, sheet_name="metadata")
    return output_path


def build_combined_output_path(output_name: str = "combined_transactions.xlsx") -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR / output_name


def write_combined_transactions_to_excel(
    df: pd.DataFrame,
    output_name: str = "combined_transactions.xlsx",
    include_trace_columns: bool = False,
) -> Path:
    output_path = build_combined_output_path(output_name)
    df = df.copy()
    for column in CANONICAL_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    df = df[CANONICAL_COLUMNS]
    transaction_df = select_transaction_columns(df, include_trace_columns=include_trace_columns)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        transaction_df.to_excel(writer, index=False, sheet_name="transactions")
        metadata = (
            df.groupby("Source_File", dropna=False)
            .agg(
                Rows=("Source_File", "size"),
                Pages=("Page_No", "nunique"),
            )
            .reset_index()
            if not df.empty and "Source_File" in df.columns
            else pd.DataFrame(columns=["Source_File", "Rows", "Pages"])
        )
        metadata.to_excel(writer, index=False, sheet_name="metadata")

    return output_path


def select_transaction_columns(
    df: pd.DataFrame,
    include_trace_columns: bool = False,
) -> pd.DataFrame:
    """Keep only columns that have extracted values for the transaction sheet."""
    selected_columns = []

    for column in CANONICAL_COLUMNS:
        if column not in df.columns:
            continue
        if column in TRACE_COLUMNS and not include_trace_columns:
            continue
        if _column_has_extracted_values(df[column], column):
            selected_columns.append(column)

    return df[selected_columns].copy()


def _column_has_extracted_values(series: pd.Series, column: str) -> bool:
    if series.empty:
        return False

    if column in NUMERIC_EMPTY_COLUMNS:
        numeric = pd.to_numeric(series, errors="coerce").fillna(0)
        return bool(numeric.ne(0).any())

    normalized = series.fillna("").astype(str).str.strip()
    return bool(normalized.ne("").any())

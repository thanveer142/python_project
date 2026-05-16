import re
from typing import Dict, List, Optional

from config.settings import CANONICAL_COLUMNS
from config.aliases import COLUMN_ALIASES


def normalize_header(header: str) -> str:
    header = header or ""
    normalized = re.sub(r"[^a-z0-9]+", " ", header.lower()).strip()
    return normalized


def find_column_key(header_text: str) -> Optional[str]:
    normalized_header = normalize_header(header_text)
    canonical_lookup = {
        normalize_header(column): column
        for column in CANONICAL_COLUMNS
    }

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if normalize_header(alias) == normalized_header:
                return canonical_lookup.get(normalize_header(canonical), canonical)
    return None


def find_header_positions(header_text: str) -> List[tuple[int, int, str]]:
    """Find canonical column headers and their character positions in a text line."""
    canonical_lookup = {
        normalize_header(column): column
        for column in CANONICAL_COLUMNS
    }
    candidates = []

    for canonical, aliases in COLUMN_ALIASES.items():
        column_key = canonical_lookup.get(normalize_header(canonical), canonical)
        header_names = [canonical, *aliases]
        for alias in header_names:
            normalized_alias = normalize_header(alias)
            if not normalized_alias:
                continue
            pattern = r"(?<![a-z0-9])" + re.escape(normalized_alias).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"
            for match in re.finditer(pattern, header_text.lower()):
                candidates.append((match.start(), match.end(), column_key))

    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    selected = []
    seen_columns = set()
    occupied_ranges = []
    for start, end, column_key in candidates:
        if column_key in seen_columns:
            continue
        if any(start < existing_end and end > existing_start for existing_start, existing_end in occupied_ranges):
            continue
        selected.append((start, end, column_key))
        seen_columns.add(column_key)
        occupied_ranges.append((start, end))

    return sorted(selected, key=lambda item: item[0])


def map_headers(header_row: List[str]) -> Dict[int, str]:
    """Map table/OCR headers to canonical transaction columns."""
    mapping = {}

    for index, header in enumerate(header_row):
        direct_match = find_column_key(str(header))
        if direct_match:
            mapping[index] = direct_match
            continue

        h = str(header).lower().strip()

        if any(word in h for word in [
            "date",
            "stmt",
        ]):
            mapping[index] = "Date"

        elif "value" in h:
            mapping[index] = "Value_Date"

        elif any(word in h for word in [
            "type",
            "activity"
        ]):
            mapping[index] = "Transaction_Type"

        elif any(word in h for word in [
            "desc",
            "transaction",
            "details",
            "narration"
        ]):
            mapping[index] = "Description"

        elif any(word in h for word in [
            "security",
            "symbol",
            "fund"
        ]):
            mapping[index] = "Security"

        elif any(word in h for word in [
            "debit",
            "withdrawal",
            "dr"
        ]):
            mapping[index] = "Debit"

        elif any(word in h for word in [
            "credit",
            "deposit",
            "cr"
        ]):
            mapping[index] = "Credit"

        elif any(word in h for word in [
            "amount",
            "amt",
            "total",
            "net"
        ]):
            mapping[index] = "Amount"

        elif any(word in h for word in [
            "unit",
            "share",
            "quantity"
        ]):
            mapping[index] = "Units"

        elif "price" in h:
            mapping[index] = "Price"

        elif any(word in h for word in [
            "balance",
            "closing"
        ]):
            mapping[index] = "Balance"

        elif any(word in h for word in [
            "reference",
            "ref",
            "confirmation",
            "check",
            "trade id",
        ]):
            mapping[index] = "Reference"

        elif "status" in h:
            mapping[index] = "Status"

    return mapping


def row_to_canonical(row: List[str], header_map: Dict[int, str]) -> Dict[str, str]:
    mapped = {}
    for index, value in enumerate(row):
        column_key = header_map.get(index)
        if column_key:
            mapped[column_key] = str(value or "").strip()
    return mapped


def split_rows_by_newline(text: str) -> List[List[str]]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    rows = []
    for line in lines:
        cells = re.split(r"\s{2,}|\t", line)
        rows.append([cell.strip() for cell in cells if cell.strip()])
    return rows

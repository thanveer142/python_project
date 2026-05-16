import logging
import re
from itertools import zip_longest
from pathlib import Path

import pandas as pd

from config.settings import CANONICAL_COLUMNS
from utils.pdf_utils import extract_pdf_content
from utils.text_utils import find_header_positions, map_headers, row_to_canonical, split_rows_by_newline
from utils.transform_utils import normalize_dataframe
from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class GenericExtractor(BaseExtractor):
    def __init__(self, pdf_path: Path):
        super().__init__(pdf_path)

    def extract(self) -> pd.DataFrame:
        content = extract_pdf_content(self.pdf_path)
        rows = []

        if not content or "pages" not in content:
            return pd.DataFrame(columns=CANONICAL_COLUMNS)

        for page in content["pages"]:
            page_rows = self._extract_page(page)
            for row in page_rows:
                row["Page_No"] = page["page_number"]
                row["Source_File"] = self.pdf_path.name
                rows.append(row)

        if not rows:
            logger.warning("No transaction rows extracted from %s", self.pdf_path)
            return pd.DataFrame(columns=CANONICAL_COLUMNS)

        df = pd.DataFrame(rows)
        df = normalize_dataframe(df)
        return df[CANONICAL_COLUMNS]

    def _extract_page(self, page: dict) -> list[dict]:
        table_rows = self._extract_from_tables(page.get("tables", []))
        if table_rows:
            return table_rows

        return self._extract_from_text(page.get("text", ""))

    def _extract_from_tables(self, tables: list) -> list[dict]:
        extracted = []
        for table in tables:
            if not table:
                continue
            header_index, header_map = self._find_header_map(table)
            if not header_map:
                continue
            for row in table[header_index + 1:]:
                candidate = row_to_canonical(row, header_map)
                if self._looks_like_transaction(candidate):
                    extracted.append(candidate)
        return extracted

    def _extract_from_text(self, text: str) -> list[dict]:
        if not text:
            return []

        portfolio_rows = self._extract_portfolio_transactions(text)
        if portfolio_rows:
            return portfolio_rows

        rows = split_rows_by_newline(text)
        header_index, header_map = self._find_header_map(rows)
        if header_map:
            extracted = []
            for row in rows[header_index + 1:]:
                candidate = row_to_canonical(row, header_map)
                if self._looks_like_transaction(candidate):
                    extracted.append(candidate)
            if extracted:
                return extracted

        positioned_rows = self._extract_from_positioned_text_table(text)
        if positioned_rows:
            return positioned_rows

        extracted = []
        text = self._normalize_text_noise(text).replace("~", "-")
        text = re.sub(r"\s+", " ", text)

        pattern = re.compile(
            r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s*-\s*\d{2})"
            r"\s+"
            r"(.+?)"
            r"\s+"
            r"(\d{6,})"
            r"\s+"
            r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s*-\s*\d{2})"
            r"\s+"
            r"([-()$\d,]+(?:\.\d{2})?)"
            r"\s+"
            r"([-()$\d,]+(?:\.\d{2})?)",
            re.IGNORECASE,
        )

        for match in pattern.findall(text):
            extracted.append(
                {
                    "Date": match[0],
                    "Description": match[1].strip(),
                    "Reference": match[2],
                    "Value_Date": match[3],
                    "Amount": match[4],
                    "Balance": match[5],
                }
            )

        return extracted

    def _extract_from_positioned_text_table(self, text: str) -> list[dict]:
        lines = [self._normalize_text_noise(line).replace("|", " ") for line in text.splitlines()]
        extracted = []
        index = 0

        while index < len(lines):
            header_positions = find_header_positions(lines[index])
            if not self._is_useful_position_header(header_positions):
                index += 1
                continue

            table_rows, next_index = self._read_positioned_rows(lines, index + 1, header_positions)
            extracted.extend(table_rows)
            index = max(next_index, index + 1)

        return extracted

    def _read_positioned_rows(
        self,
        lines: list[str],
        start_index: int,
        header_positions: list[tuple[int, int, str]],
    ) -> tuple[list[dict], int]:
        extracted = []
        non_data_count = 0
        boundaries = [
            (start, header_positions[next_index][0] if next_index < len(header_positions) else None, column_key)
            for next_index, (start, _end, column_key) in enumerate(header_positions, start=1)
        ]

        for index in range(start_index, len(lines)):
            line = lines[index].rstrip()
            stripped = line.strip()

            if not stripped:
                if extracted:
                    non_data_count += 1
                if non_data_count >= 2:
                    return extracted, index + 1
                continue

            if self._looks_like_summary_or_footer(stripped):
                if extracted:
                    return extracted, index + 1
                continue

            if self._is_useful_position_header(find_header_positions(line)):
                return extracted, index

            candidate = {}
            for start, end, column_key in boundaries:
                if start >= len(line):
                    value = ""
                else:
                    value = line[start:end].strip() if end is not None else line[start:].strip()
                if value:
                    candidate[column_key] = value

            if self._looks_like_transaction(candidate):
                extracted.append(candidate)
                non_data_count = 0
                continue

            if extracted and self._looks_like_continuation(stripped):
                self._append_continuation(extracted[-1], stripped)
                non_data_count = 0
                continue

            if extracted:
                non_data_count += 1
                if non_data_count >= 3:
                    return extracted, index + 1

        return extracted, len(lines)

    def _extract_portfolio_transactions(self, text: str) -> list[dict]:
        transaction_types = [
            "Client Contribution",
            "Dividend Reinvested",
            "Dividend to Cash",
            "Income Reinvested",
            "Interest Paid in Cash",
            "Management Fee",
            "Sell Exchange",
            "Buy Exchange",
            "Buy",
            "Sell",
        ]
        line_pattern = re.compile(
            r"^(?P<date>\d{1,2}/\d{1,2}/\d{4})\s+"
            r"(?P<body>.+?)\s+[=|]?\s*"
            r"(?P<reference>\d+_\d+)\s+"
            r"(?P<units>-?[\d,]+\.\d+)\s+"
            r"\$?(?P<price>[\d,]+\.\d{2})\s+"
            r"(?P<amount>\(?\$?-?[\d,]+\.\d{2}\)?)\s+"
            r"(?P<status>[A-Za-z ]+)$"
        )
        ticker_pattern = re.compile(r"^\([A-Z0-9_]+\)$")

        extracted = []
        for raw_line in text.splitlines():
            line = self._normalize_text_noise(raw_line)
            line = line.replace("|", " ")
            line = re.sub(r"\s+", " ", line).strip()
            if not line:
                continue

            if extracted and ticker_pattern.match(line):
                extracted[-1]["Description"] = f"{extracted[-1]['Description']} {line}"
                continue

            match = line_pattern.match(line)
            if not match:
                continue

            body = re.sub(r"^[^A-Za-z]+", "", match.group("body").strip())
            transaction_type, security = self._split_transaction_body(body, transaction_types)
            description = f"{transaction_type} - {security}" if security else transaction_type

            extracted.append(
                {
                    "Date": match.group("date"),
                    "Transaction_Type": transaction_type,
                    "Description": description,
                    "Security": security,
                    "Reference": match.group("reference"),
                    "Amount": match.group("amount"),
                    "Status": match.group("status").strip(),
                    "Units": match.group("units"),
                    "Price": match.group("price"),
                }
            )

        return extracted

    def _split_transaction_body(self, body: str, transaction_types: list[str]) -> tuple[str, str]:
        for transaction_type in transaction_types:
            if body.lower().startswith(transaction_type.lower()):
                return transaction_type, body[len(transaction_type):].strip()
        return body, ""

    def _find_header_map(self, rows: list[list[str]]) -> tuple[int, dict[int, str] | None]:
        for index, row in enumerate(rows):
            if len(row) < 2:
                continue
            mapping = map_headers(row)
            if len(mapping) >= 2:
                return index, mapping

            if index + 1 < len(rows):
                combined_row = [
                    f"{first or ''} {second or ''}".strip()
                    for first, second in zip_longest(row, rows[index + 1], fillvalue="")
                ]
                mapping = map_headers(combined_row)
                if len(mapping) >= 2:
                    return index + 1, mapping

        return -1, None

    def _looks_like_transaction(self, row: dict[str, str]) -> bool:
        populated = {key: value for key, value in row.items() if str(value or "").strip()}
        if len(populated) < 2:
            return False
        has_transaction_value = any(
            populated.get(column)
            for column in ["Amount", "Debit", "Credit", "Balance", "Reference"]
        )
        has_transaction_context = any(
            populated.get(column)
            for column in ["Date", "Description", "Transaction_Type", "Security"]
        )
        return has_transaction_value and has_transaction_context

    def _is_useful_position_header(self, header_positions: list[tuple[int, int, str]]) -> bool:
        columns = {column_key for _start, _end, column_key in header_positions}
        if len(columns) < 3:
            return False
        has_date = "Date" in columns or "Value_Date" in columns
        has_label = bool({"Description", "Transaction_Type", "Security"} & columns)
        has_amount = bool({"Amount", "Debit", "Credit", "Balance", "Units", "Price"} & columns)
        return has_date and has_label and has_amount

    def _looks_like_summary_or_footer(self, line: str) -> bool:
        normalized = line.lower()
        return any(
            phrase in normalized
            for phrase in [
                "sub total",
                "subtotal",
                "total debit",
                "total credit",
                "opening balance",
                "closing balance",
                "available balance",
                "bank stamp",
                "signature",
            ]
        )

    def _looks_like_continuation(self, line: str) -> bool:
        if re.match(r"^\(?[A-Z0-9_]{2,}\)?$", line):
            return True
        if re.search(r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", line):
            return False
        return len(line.split()) <= 8

    def _append_continuation(self, row: dict[str, str], text: str) -> None:
        target_column = "Security" if row.get("Security") else "Description"
        row[target_column] = f"{row.get(target_column, '').strip()} {text}".strip()

    def _normalize_text_noise(self, text: str) -> str:
        return (
            text.replace("\u2014", "-")
            .replace("\u2013", "-")
            .replace("\u00e2\u20ac\u201d", "-")
            .replace("\u00e2\u20ac\u201c", "-")
            .replace("\u00a0", " ")
        )

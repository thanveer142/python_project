from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook

from extractors.generic_extractor import GenericExtractor
from utils.excel_writer import write_combined_transactions_to_excel
from utils.text_utils import map_headers


class GenericExtractorTests(TestCase):
    def test_extract_accumulates_rows_from_all_pages(self):
        content = {
            "pages": [
                {
                    "page_number": 1,
                    "text": "",
                    "tables": [
                        [
                            ["Date", "Transaction Details", "Reference", "Amount", "Balance"],
                            ["2025-01-01", "Opening deposit", "100001", "1,000.00", "1,000.00"],
                        ]
                    ],
                },
                {
                    "page_number": 2,
                    "text": "",
                    "tables": [
                        [
                            ["Date", "Transaction Details", "Reference", "Amount", "Balance"],
                            ["2025-01-02", "Wire withdrawal", "100002", "-250.00", "750.00"],
                        ]
                    ],
                },
            ],
            "is_scanned": False,
        }

        with patch("extractors.generic_extractor.extract_pdf_content", return_value=content):
            df = GenericExtractor(Path("statement.pdf")).extract()

        self.assertEqual(len(df), 2)
        self.assertEqual(df["Description"].tolist(), ["Opening deposit", "Wire withdrawal"])
        self.assertEqual(df["Page_No"].tolist(), [1, 2])
        self.assertEqual(df["Source_File"].tolist(), ["statement.pdf", "statement.pdf"])

    def test_text_regex_extraction_handles_decimal_amounts(self):
        text = "Nov-01 Dividend Payment 123456 Nov-01 1,250.50 50,000.25"
        rows = GenericExtractor(Path("statement.pdf"))._extract_from_text(text)

        self.assertEqual(
            rows,
            [
                {
                    "Date": "Nov-01",
                    "Description": "Dividend Payment",
                    "Reference": "123456",
                    "Value_Date": "Nov-01",
                    "Amount": "1,250.50",
                    "Balance": "50,000.25",
                }
            ],
        )

    def test_transaction_details_header_maps_to_description(self):
        mapping = map_headers(["Transaction Date", "Transaction Details", "Amount", "Balance"])

        self.assertEqual(mapping[0], "Date")
        self.assertEqual(mapping[1], "Description")
        self.assertEqual(mapping[2], "Amount")
        self.assertEqual(mapping[3], "Balance")

    def test_portfolio_transaction_report_extracts_rows(self):
        text = """
Date Transaction Type Security Account Number Units Price Total Status
3/31/2026 Income Reinvested Custodial Cash (CUSTODIAL_CASH) 25966571_01 16.580 $1.00 $16.58 Complete
3/31/2026 Sell Exchange Custodial Cash (CUSTODIAL_CASH) 25966571_01 -223.620 $1.00 ($223.62) Complete
3/31/2026 Buy Exchange Vanguard Bd Index Fd Inc Lng Trm Idx 25966571_01 0.796 $10.39 $8.31 Complete
(VBLAX)
3/3/2026 _ Management Fee Custodial Cash (CUSTODIAL_CASH) 25966571_01 -71.390 $1.00 ($71.39) Complete
"""

        rows = GenericExtractor(Path("statement.pdf"))._extract_from_text(text)

        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["Date"], "3/31/2026")
        self.assertEqual(
            rows[0]["Description"],
            "Income Reinvested - Custodial Cash (CUSTODIAL_CASH)",
        )
        self.assertEqual(rows[1]["Amount"], "($223.62)")
        self.assertEqual(rows[2]["Description"], "Buy Exchange - Vanguard Bd Index Fd Inc Lng Trm Idx (VBLAX)")
        self.assertEqual(rows[3]["Transaction_Type"], "Management Fee")

    def test_positioned_text_table_uses_header_column_names(self):
        text = "\n".join(
            [
                f"{'Date':<14}{'Transaction Type':<22}{'Description':<26}{'Units':>10}{'Price':>10}{'Amount':>12}{'Status':>12}",
                f"{'2026-04-01':<14}{'Buy':<22}{'Fund ABC':<26}{'10.000':>10}{'$2.50':>10}{'$25.00':>12}{'Complete':>12}",
                f"{'2026-04-02':<14}{'Sell':<22}{'Fund XYZ':<26}{'-2.000':>10}{'$8.00':>10}{'($16.00)':>12}{'Complete':>12}",
            ]
        )

        rows = GenericExtractor(Path("statement.pdf"))._extract_from_text(text)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["Transaction_Type"], "Buy")
        self.assertEqual(rows[0]["Description"], "Fund ABC")
        self.assertEqual(rows[0]["Amount"], "$25.00")
        self.assertEqual(rows[1]["Units"], "-2.000")

    def test_combined_excel_writer_uses_single_transactions_sheet(self):
        df = pd.DataFrame(
            [
                {
                    "Date": "2026-04-01",
                    "Description": "Fund ABC",
                    "Amount": 25.0,
                    "Source_File": "one.pdf",
                    "Page_No": 1,
                },
                {
                    "Date": "2026-04-02",
                    "Description": "Fund XYZ",
                    "Amount": -16.0,
                    "Source_File": "two.pdf",
                    "Page_No": 1,
                },
            ]
        )

        with TemporaryDirectory() as temp_dir:
            with patch("utils.excel_writer.OUTPUT_DIR", Path(temp_dir)):
                output_path = write_combined_transactions_to_excel(df)

            workbook = load_workbook(output_path, data_only=True)
            self.assertEqual(workbook.sheetnames, ["transactions", "metadata"])
            self.assertEqual(workbook["transactions"].max_row, 3)
            self.assertEqual(workbook["metadata"].max_row, 3)
            headers = [cell.value for cell in workbook["transactions"][1]]
            self.assertEqual(headers, ["Date", "Description", "Amount"])

from pathlib import Path

import pandas as pd
import streamlit as st
import traceback

from config.settings import INPUT_DIR, OUTPUT_DIR
from extractors.generic_extractor import GenericExtractor
from utils.excel_writer import select_transaction_columns, write_combined_transactions_to_excel
from utils.transform_utils import validate_transactions


def render():
    st.set_page_config(page_title="PDF to Excel Extractor", layout="wide")
    st.title("PDF to Excel Extractor")
    st.caption("Combined workbook mode: all uploaded PDFs are appended into one Excel file.")
    st.markdown(
        """Upload one or more  transaction PDFs. The app extracts transaction data locally, converts it into a standardized Excel workbook, and makes it available for download."""
    )

    pdf_files = st.file_uploader(
        label="Upload PDFs for extraction",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if not pdf_files:
        st.info("Upload at least one PDF to begin extraction.")
        return

    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    extracted_frames = []

    for uploaded in pdf_files:

        pdf_path = Path(INPUT_DIR, uploaded.name).with_suffix(".pdf")
        pdf_path.write_bytes(uploaded.getvalue())

        with st.spinner(f"Processing {uploaded.name}"):
            try:
                extractor = GenericExtractor(pdf_path)
                df = extractor.extract()
                ok, errors = validate_transactions(df)
                if not ok:
                    st.warning(f"Validation warnings for {uploaded.name}: {errors}")
                if not df.empty:
                    extracted_frames.append(df)
                st.success(f"Extracted {len(df)} rows from {uploaded.name}")
            except Exception as exc:
                st.error(f"Failed to process {uploaded.name}: {exc}")
                st.code(traceback.format_exc())
                continue

    if extracted_frames:
        combined_df = pd.concat(extracted_frames, ignore_index=True)
        output_path = write_combined_transactions_to_excel(combined_df)
        preview_df = select_transaction_columns(combined_df)
        st.subheader("Combined extraction")
        st.success(f"Combined {len(combined_df)} rows from {len(extracted_frames)} PDF file(s).")
        st.caption(f"Export columns: {', '.join(preview_df.columns)}")
        st.dataframe(preview_df, use_container_width=True)
        st.download_button(
            label="Download combined Excel",
            data=output_path.read_bytes(),
            file_name=output_path.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    else:
        st.warning("No transaction rows were extracted from the uploaded PDFs.")

    st.markdown("---")
    st.caption("This application runs fully locally with no external AI or cloud services.")

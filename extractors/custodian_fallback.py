from pathlib import Path
from typing import Optional

import pandas as pd


class CustodianFallbackExtractor:
    """Registry for custodian-specific extractors used only when generic extraction fails."""

    def __init__(self):
        self._registry = {}

    def register(self, name: str, extractor_cls):
        self._registry[name.lower()] = extractor_cls

    def get(self, name: str) -> Optional[type]:
        return self._registry.get(name.lower())

    def extract(self, custodian_name: str, pdf_path: Path) -> Optional[pd.DataFrame]:
        extractor_cls = self.get(custodian_name)
        if extractor_cls is None:
            return None
        return extractor_cls(pdf_path).extract()

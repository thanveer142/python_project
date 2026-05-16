from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class BaseExtractor(ABC):
    def __init__(self, pdf_path: Path):
        self.pdf_path = Path(pdf_path)

    @abstractmethod
    def extract(self) -> pd.DataFrame:
        """Extract transaction data from the configured PDF."""
        raise NotImplementedError

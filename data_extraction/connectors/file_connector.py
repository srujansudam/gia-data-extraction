"""Manual Excel/CSV file connector."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


class ManualFileConnector:
    """Read configured manual files without requiring Excel to be installed."""

    def read(
        self,
        file_path: str | Path,
        *,
        sheet_name: str | int | None = None,
        header_row: int = 0,
    ) -> pd.DataFrame:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return pd.read_csv(path, header=header_row, dtype=object)
        if suffix == ".xlsx":
            return pd.read_excel(
                path,
                sheet_name=0 if sheet_name is None else sheet_name,
                header=header_row,
                dtype=object,
                engine="openpyxl",
            )
        if suffix == ".xls":
            return pd.read_excel(
                path,
                sheet_name=0 if sheet_name is None else sheet_name,
                header=header_row,
                dtype=object,
            )

        raise ValueError(f"Unsupported manual file extension: {suffix}")


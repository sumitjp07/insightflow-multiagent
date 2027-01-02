"""All size and format limits apply before a dataset enters the session store."""

import csv
from io import BytesIO, StringIO
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import numpy as np
import pandas as pd
from openpyxl import load_workbook

import config

MAX_ROWS = 10000
MAX_COLS = 60


def parse(name, data):
    if not data or len(data) > config.MAX_BYTES:
        raise ValueError("Provide a nonempty file of at most 5 MiB.")
    ext = Path(name).suffix.lower()
    if ext not in {".xlsx", ".csv"}:
        raise ValueError("Only UTF-8 CSV and XLSX are supported.")
    book = None
    try:
        if ext == ".xlsx":
            with ZipFile(BytesIO(data)) as archive:
                if (
                    len(archive.infolist()) > 150
                    or sum(x.file_size for x in archive.infolist()) > 20 * 1024**2
                ):
                    raise ValueError("Workbook exceeds expanded limit")
            book = load_workbook(BytesIO(data), read_only=True, data_only=True, keep_links=False)
            sheet = book.worksheets[0]
            if (sheet.max_row or 0) > MAX_ROWS + 1 or (sheet.max_column or 0) > MAX_COLS:
                raise ValueError("Workbook exceeds dimensions")
            rows = sheet.iter_rows(values_only=True)
        else:
            text = data.decode("utf-8-sig")
            if "\0" in text:
                raise ValueError("Binary content")
            rows = csv.reader(StringIO(text), strict=True)
        columns = [str(x).strip() if x is not None else "" for x in next(rows)]
        if (
            not 1 <= len(columns) <= MAX_COLS
            or len(set(columns)) != len(columns)
            or any(not x or len(x) > 80 for x in columns)
        ):
            raise ValueError("Invalid column names")
        records = []
        for row in rows:
            if not row:
                continue
            if (
                len(row) != len(columns)
                or len(records) >= MAX_ROWS
                or any(len(str(v)) > 4096 for v in row)
            ):
                raise ValueError("Invalid row")
            records.append(row)
        if not records:
            raise ValueError("Missing data")
        frame = pd.DataFrame(records, columns=columns).replace("", np.nan)
        for key in columns:
            series = frame[key]
            if pd.api.types.is_datetime64_any_dtype(series):
                frame[key] = series.astype(str)
                continue
            numbers = pd.to_numeric(series, errors="coerce")
            if numbers.notna().any() and numbers.count() == series.count():
                if not np.isfinite(numbers.dropna()).all() or numbers.abs().max() > 1e14:
                    raise ValueError("Numeric value out of bounds")
                frame[key] = numbers
        if not len(frame.select_dtypes(include="number").columns):
            raise ValueError("No numeric column")
        return frame
    except Exception as exc:
        raise ValueError(
            "Check the format, unique headers, numeric data and 10,000 row / 60 column limits."
        ) from exc
    finally:
        if book is not None:
            book.close()


def save_uploaded_bytes(filename, content, save_dir="uploads"):
    """Compatibility helper for local callers. The API uses SQLite instead."""
    try:
        parse(filename, content)
        folder = Path(save_dir)
        folder.mkdir(exist_ok=True, parents=True)
        path = folder / (uuid4().hex + Path(filename).suffix.lower())
        path.write_bytes(content)
        return {"success": True, "file_path": str(path)}
    except (OSError, ValueError):
        return {"success": False, "error": "Invalid upload"}

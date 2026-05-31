"""CSV loading utilities for bank and credit-card statements."""

from __future__ import annotations

import csv
from pathlib import Path

from .models import LoadResult, ParseIssue, RawTransactionRow

REQUIRED_HEADERS = ("Date", "Description", "Amount")


def load_csv(path: Path) -> LoadResult:
    """Load source transactions from a statement CSV."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        all_rows = list(reader)

    header_index = _find_header_index(all_rows)
    headers = all_rows[header_index]

    date_idx = _find_column_index(headers, "Date")
    description_idx = _find_column_index(headers, "Description")
    amount_idx = _find_column_index(headers, "Amount")

    parsed_rows: list[RawTransactionRow] = []
    skipped: list[ParseIssue] = []

    for source_row_number, row in enumerate(all_rows[header_index + 1 :], start=header_index + 2):
        if not any(cell.strip() for cell in row):
            continue

        date_text = _safe_get(row, date_idx).strip()
        description = _safe_get(row, description_idx).strip()
        amount_text = _safe_get(row, amount_idx).strip()

        if not amount_text:
            skipped.append(
                ParseIssue(source_row_number, "Skipped row with blank amount")
            )
            continue

        parsed_rows.append(
            RawTransactionRow(
                source_row_number=source_row_number,
                date_text=date_text,
                description=description,
                amount_text=amount_text,
            )
        )

    return LoadResult(rows=parsed_rows, skipped=skipped)


def _find_header_index(rows: list[list[str]]) -> int:
    for idx, row in enumerate(rows):
        normalized = {cell.strip() for cell in row if cell.strip()}
        if all(required in normalized for required in REQUIRED_HEADERS):
            return idx
    raise ValueError(
        "Could not find a transaction header row containing Date, Description, and Amount"
    )


def _find_column_index(headers: list[str], name: str) -> int:
    for idx, header in enumerate(headers):
        if header.strip() == name:
            return idx
    raise ValueError(f"Missing required column: {name}")


def _safe_get(row: list[str], idx: int) -> str:
    if idx >= len(row):
        return ""
    return row[idx]

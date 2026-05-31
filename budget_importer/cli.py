"""Command-line interface for the budget importer."""

from __future__ import annotations

import argparse
from pathlib import Path

from .categorizer import load_rules
from .csv_loader import load_csv
from .normalizer import normalize_transactions

SHEET_HEADERS = [
    "Date",
    "Merchant / Description",
    "Category",
    "Payment Method",
    "Need/Want",
    "Amount",
    "Notes",
    "Duplicate?",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="budget_importer",
        description="Normalize a bank or credit-card CSV into budget sheet rows.",
    )
    parser.add_argument("csv_path", help="Path to the downloaded CSV file")
    args = parser.parse_args(argv)

    csv_path = Path(args.csv_path).expanduser()
    if not csv_path.exists():
        parser.error(f"CSV file not found: {csv_path}")

    rules_path = Path(__file__).resolve().parent.parent / "rules.yaml"
    if not rules_path.exists():
        parser.error(f"rules.yaml not found: {rules_path}")

    try:
        ruleset = load_rules(rules_path)
        load_result = load_csv(csv_path)
        transactions, issues = normalize_transactions(load_result, ruleset)
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1

    _print_table(transactions)
    _print_summary(load_result.rows, transactions, issues)
    return 0


def _print_table(transactions) -> None:
    rows = [txn.as_sheet_row() + [_duplicate_marker(txn.duplicate_raw_id)] for txn in transactions]
    widths = [len(header) for header in SHEET_HEADERS]

    for row in rows:
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))

    print(_format_row(SHEET_HEADERS, widths))
    print(_format_row(["-" * width for width in widths], widths))
    for row in rows:
        print(_format_row(row, widths))


def _print_summary(source_rows, transactions, issues) -> None:
    duplicate_count = sum(1 for txn in transactions if txn.duplicate_raw_id)
    print()
    print("Summary")
    print(f"  Parsed source rows: {len(source_rows)}")
    print(f"  Normalized rows: {len(transactions)}")
    print(f"  Skipped/invalid rows: {len(issues)}")
    print(f"  Duplicate raw IDs: {duplicate_count}")

    if issues:
        print()
        print("Skipped/invalid rows")
        for issue in issues:
            print(f"  Row {issue.source_row_number}: {issue.message}")


def _format_row(values: list[str], widths: list[int]) -> str:
    return " | ".join(value.ljust(width) for value, width in zip(values, widths))


def _duplicate_marker(is_duplicate: bool) -> str:
    return "yes" if is_duplicate else ""

"""Normalization pipeline for source transactions."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation

from .categorizer import apply_rules
from .ids import build_raw_id
from .models import (
    LoadResult,
    NormalizedTransaction,
    ParseIssue,
    RawTransactionRow,
    RuleSet,
)


def normalize_transactions(
    load_result: LoadResult, ruleset: RuleSet
) -> tuple[list[NormalizedTransaction], list[ParseIssue]]:
    """Normalize loaded rows into the target transaction schema."""
    normalized: list[NormalizedTransaction] = []
    issues = list(load_result.skipped)

    for row in load_result.rows:
        try:
            maybe_transaction, skip_reason = _normalize_row(row, ruleset)
        except ValueError as exc:
            issues.append(ParseIssue(row.source_row_number, str(exc)))
            continue

        if maybe_transaction is None:
            issues.append(ParseIssue(row.source_row_number, skip_reason))
            continue

        normalized.append(maybe_transaction)

    _mark_duplicates(normalized)
    return normalized, issues


def _normalize_row(
    row: RawTransactionRow, ruleset: RuleSet
) -> tuple[NormalizedTransaction | None, str | None]:
    description = " ".join(row.description.split())
    if not description:
        raise ValueError("Missing description")

    if description.casefold().startswith("beginning balance"):
        return None, "Skipped non-transaction statement row"

    try:
        parsed_date = datetime.strptime(row.date_text.strip(), "%m/%d/%Y").date()
    except ValueError as exc:
        raise ValueError(f"Invalid date {row.date_text!r}") from exc

    amount = _parse_amount(row.amount_text)
    raw_id = build_raw_id(parsed_date, description, amount)

    base_transaction = NormalizedTransaction(
        raw_id=raw_id,
        date=parsed_date,
        merchant_description=description,
        category=ruleset.defaults.category,
        payment_method=ruleset.defaults.payment_method,
        need_want=ruleset.defaults.need_want,
        amount=amount,
        notes=ruleset.defaults.notes,
        source_row_number=row.source_row_number,
    )
    transaction, skip_reason = apply_rules(base_transaction, ruleset)
    return transaction, skip_reason


def _parse_amount(value: str) -> Decimal:
    cleaned = value.strip().replace(",", "")
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = f"-{cleaned[1:-1]}"

    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount {value!r}") from exc


def _mark_duplicates(transactions: list[NormalizedTransaction]) -> None:
    counts: dict[str, int] = {}
    for transaction in transactions:
        counts[transaction.raw_id] = counts.get(transaction.raw_id, 0) + 1

    for transaction in transactions:
        if counts[transaction.raw_id] > 1:
            transaction.duplicate_raw_id = True

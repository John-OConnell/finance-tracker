"""Core data models for the budget importer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class RawTransactionRow:
    """A parsed row from the source CSV before normalization."""

    source_row_number: int
    date_text: str
    description: str
    amount_text: str


@dataclass(frozen=True)
class Rule:
    """A simple first-match categorization rule."""

    contains: str
    action: str = "categorize"
    category: str | None = None
    payment_method: str | None = None
    need_want: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class Defaults:
    """Default values used when no rule overrides a field."""

    category: str = "Uncategorized"
    payment_method: str = "Unknown"
    need_want: str = ""
    notes: str = ""


@dataclass(frozen=True)
class RuleSet:
    """Loaded categorization defaults and ordered rules."""

    defaults: Defaults = field(default_factory=Defaults)
    rules: tuple[Rule, ...] = ()


@dataclass
class NormalizedTransaction:
    """Normalized transaction in the future Google Sheet shape."""

    raw_id: str
    date: date
    merchant_description: str
    category: str
    payment_method: str
    need_want: str
    amount: Decimal
    notes: str
    source_row_number: int
    duplicate_raw_id: bool = False

    def as_sheet_row(self) -> list[str]:
        """Render the normalized transaction in sheet column order."""
        return [
            self.date.strftime("%m/%d/%Y"),
            self.merchant_description,
            self.category,
            self.payment_method,
            self.need_want,
            format(self.amount, "f"),
            self.notes,
        ]


@dataclass(frozen=True)
class ParseIssue:
    """A row-level parse issue that caused a skip or failure."""

    source_row_number: int
    message: str


@dataclass(frozen=True)
class LoadResult:
    """CSV loading result with parsed rows and skipped-row issues."""

    rows: list[RawTransactionRow]
    skipped: list[ParseIssue]

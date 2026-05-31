"""Deterministic ID generation for source transactions."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from decimal import Decimal


_WHITESPACE_RE = re.compile(r"\s+")


def normalize_description(description: str) -> str:
    """Normalize description text for stable hashing."""
    collapsed = _WHITESPACE_RE.sub(" ", description.strip())
    return collapsed.casefold()


def build_raw_id(txn_date: date, description: str, amount: Decimal) -> str:
    """Build a deterministic ID from stable source attributes."""
    normalized_amount = format(amount.normalize(), "f")
    payload = "|".join(
        [txn_date.isoformat(), normalize_description(description), normalized_amount]
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return digest[:16]

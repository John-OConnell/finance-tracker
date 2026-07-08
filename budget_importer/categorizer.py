"""Rule loading and transaction categorization."""

from __future__ import annotations

from pathlib import Path
import yaml

from .models import Defaults, NormalizedTransaction, Rule, RuleSet


VALID_ACTIONS = {"categorize", "skip"}


def load_rules(path: Path) -> RuleSet:
    """Load ordered categorization rules from rules.yaml."""
    data = _load_yaml(path)

    defaults_data = data.get("defaults", {}) if isinstance(data, dict) else {}
    rules_data = data.get("rules", []) if isinstance(data, dict) else []

    defaults = Defaults(
        category=str(defaults_data.get("category", "Uncategorized")),
        payment_method=str(defaults_data.get("payment_method", "Unknown")),
        need_want=str(defaults_data.get("need_want", "")),
        notes=str(defaults_data.get("notes", "")),
    )

    rules: list[Rule] = []
    for item in rules_data:
        if not isinstance(item, dict):
            continue
        contains = str(item.get("contains", "")).strip()
        if not contains:
            continue
        action = str(item.get("action", "categorize")).strip() or "categorize"
        if action not in VALID_ACTIONS:
            raise ValueError(
                f"Unsupported rule action {action!r} for contains={contains!r}"
            )
        rules.append(
            Rule(
                contains=contains,
                action=action,
                category=_optional_text(item.get("category")),
                payment_method=_optional_text(item.get("payment_method")),
                need_want=_optional_text(item.get("need_want")),
                notes=_optional_text(item.get("notes")),
            )
        )

    return RuleSet(defaults=defaults, rules=tuple(rules))


def apply_rules(
    transaction: NormalizedTransaction, ruleset: RuleSet
) -> tuple[NormalizedTransaction | None, str | None]:
    """Apply the first matching rule to a normalized transaction."""
    updated = NormalizedTransaction(
        raw_id=transaction.raw_id,
        date=transaction.date,
        merchant_description=transaction.merchant_description,
        category=ruleset.defaults.category,
        payment_method=ruleset.defaults.payment_method,
        need_want=ruleset.defaults.need_want,
        amount=transaction.amount,
        notes=ruleset.defaults.notes,
        source_row_number=transaction.source_row_number,
        duplicate_raw_id=transaction.duplicate_raw_id,
    )

    haystack = transaction.merchant_description.casefold()
    for rule in ruleset.rules:
        if rule.contains.casefold() not in haystack:
            continue
        if rule.action == "skip":
            return None, rule.notes or "Skipped by rule"
        if rule.category is not None:
            updated.category = rule.category
        if rule.payment_method is not None:
            updated.payment_method = rule.payment_method
        if rule.need_want is not None:
            updated.need_want = rule.need_want
        if rule.notes is not None:
            updated.notes = rule.notes
        break

    return updated, None


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("rules.yaml must contain a top-level mapping")
    return data

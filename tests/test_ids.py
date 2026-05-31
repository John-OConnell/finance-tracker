from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from budget_importer.ids import build_raw_id
from budget_importer.models import Defaults, LoadResult, RawTransactionRow, RuleSet
from budget_importer.normalizer import normalize_transactions


class RawIdTests(unittest.TestCase):
    def test_same_core_fields_produce_same_id(self) -> None:
        left = build_raw_id(date(2026, 4, 7), "WWW.SWEETGREEN.COM", Decimal("-17.07"))
        right = build_raw_id(
            date(2026, 4, 7), "  www.sweetgreen.com  ", Decimal("-17.07")
        )
        self.assertEqual(left, right)

    def test_different_core_fields_change_id(self) -> None:
        first = build_raw_id(date(2026, 4, 7), "SHOP", Decimal("-17.07"))
        second = build_raw_id(date(2026, 4, 8), "SHOP", Decimal("-17.07"))
        self.assertNotEqual(first, second)

    def test_duplicate_rows_are_flagged(self) -> None:
        load_result = LoadResult(
            rows=[
                RawTransactionRow(2, "04/10/2026", "LOCAL SHOP", "-12.34"),
                RawTransactionRow(3, "04/10/2026", "LOCAL SHOP", "-12.34"),
            ],
            skipped=[],
        )
        ruleset = RuleSet(defaults=Defaults(), rules=())
        transactions, issues = normalize_transactions(load_result, ruleset)

        self.assertEqual(len(issues), 0)
        self.assertEqual(len(transactions), 2)
        self.assertTrue(all(txn.duplicate_raw_id for txn in transactions))


if __name__ == "__main__":
    unittest.main()

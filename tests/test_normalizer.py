from __future__ import annotations

import tempfile
import textwrap
import unittest
from decimal import Decimal
from pathlib import Path

from budget_importer.categorizer import load_rules
from budget_importer.csv_loader import load_csv
from budget_importer.normalizer import normalize_transactions


class NormalizerTests(unittest.TestCase):
    def test_statement_preamble_and_balance_column_are_ignored(self) -> None:
        csv_text = textwrap.dedent(
            """\
            Description,,Summary Amt.
            Beginning balance as of 04/01/2026,,"7,530.50"

            Date,Description,Amount,Running Bal.
            04/01/2026,Beginning balance as of 04/01/2026,,"7,530.50"
            04/01/2026,CHASE CREDIT CRD DES:EPAY,-4114.13,"3,416.37"
            04/01/2026,BARCLAYS BANK DE DES:COLLECTION,-100.00,"3,316.37"
            04/07/2026,WWW.SWEETGREEN.COM 04/06 PURCHASE,-17.07,"1,707.87"
            04/13/2026,COMCAST-XFINITY DES:CABLE SVCS,-40.94,"1,548.63"
            04/15/2026,MERLIN LABS DES:PAYROLL,3909.30,"5,457.93"
            04/30/2026,"Zelle payment from Tanner for dinner",80.00,"9,243.99"
            """
        )

        rules_path = _write_temp_file(
            textwrap.dedent(
                """\
                defaults:
                  category: Uncategorized
                  payment_method: Unknown
                  need_want: ""
                  notes: ""
                rules:
                  - contains: CHASE CREDIT CRD DES:EPAY
                    action: skip
                  - contains: MERLIN LABS DES:PAYROLL
                    action: skip
                  - contains: BARCLAYS BANK DE DES:COLLECTION
                    action: categorize
                    category: Savings / Investing
                    payment_method: Checking Account
                    need_want: Savings/Investing
                    notes: Transfer to savings
                  - contains: SWEETGREEN
                    action: categorize
                    category: Dining
                    payment_method: Debit Card
                    need_want: Want
                  - contains: COMCAST
                    action: categorize
                    category: Utilities
                    payment_method: Checking Account
                    need_want: Need
                """
            )
        )
        csv_path = _write_temp_file(csv_text)

        ruleset = load_rules(rules_path)
        load_result = load_csv(csv_path)
        transactions, issues = normalize_transactions(load_result, ruleset)

        self.assertEqual(len(transactions), 4)
        self.assertEqual(transactions[0].as_sheet_row(), [
            "04/01/2026",
            "BARCLAYS BANK DE DES:COLLECTION",
            "Savings / Investing",
            "Checking Account",
            "Savings/Investing",
            "-100.00",
            "Transfer to savings",
        ])
        self.assertEqual(transactions[1].as_sheet_row(), [
            "04/07/2026",
            "WWW.SWEETGREEN.COM 04/06 PURCHASE",
            "Dining",
            "Debit Card",
            "Want",
            "-17.07",
            "",
        ])
        self.assertEqual(transactions[2].category, "Utilities")
        self.assertEqual(transactions[3].amount, Decimal("80.00"))
        self.assertTrue(any("blank amount" in issue.message for issue in issues))
        self.assertEqual(
            sum(1 for issue in issues if "Skipped by rule" in issue.message),
            2,
        )

    def test_unmatched_rows_use_defaults(self) -> None:
        csv_text = textwrap.dedent(
            """\
            Date,Description,Amount
            04/10/2026,LOCAL SHOP,-12.34
            """
        )
        rules_path = _write_temp_file(
            textwrap.dedent(
                """\
                defaults:
                  category: Uncategorized
                  payment_method: Unknown
                  need_want: ""
                  notes: ""
                rules: []
                """
            )
        )
        csv_path = _write_temp_file(csv_text)

        ruleset = load_rules(rules_path)
        load_result = load_csv(csv_path)
        transactions, issues = normalize_transactions(load_result, ruleset)

        self.assertEqual(len(issues), 0)
        self.assertEqual(transactions[0].category, "Uncategorized")
        self.assertEqual(transactions[0].payment_method, "Unknown")


def _write_temp_file(contents: str) -> Path:
    handle = tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", newline="")
    with handle:
        handle.write(contents)
    return Path(handle.name)


if __name__ == "__main__":
    unittest.main()

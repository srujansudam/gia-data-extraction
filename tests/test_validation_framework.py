from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from data_extraction.validation import validate_records, write_rejected_records


class ValidationFrameworkTests(unittest.TestCase):
    def test_required_columns_validation(self):
        result = validate_records(
            "credit_cards",
            [{"transaction_reference": "CARD001"}],
        )

        codes = {error.code for error in result.errors}
        self.assertIn("missing_required_column", codes)
        self.assertEqual(len(result.valid_records), 0)
        self.assertEqual(len(result.rejected_records), 1)

    def test_duplicate_business_key_detection(self):
        result = validate_records(
            "customer_data",
            [
                {"customer_code": "CUST001"},
                {"customer_code": "CUST001"},
            ],
        )

        self.assertEqual(len(result.valid_records), 1)
        self.assertEqual(len(result.rejected_records), 1)
        self.assertEqual(result.errors[0].code, "duplicate_business_key")

    def test_date_and_numeric_fields_are_parsed(self):
        frame = pd.DataFrame(
            [
                {
                    "transaction_id": "10",
                    "customer_code": "CUST001",
                    "base_currency": "EUR",
                    "transaction_type": "buy",
                    "amount": "1,250.50",
                    "transaction_currency": "USD",
                    "exchange_rate": "1.10",
                    "transaction_date": "2026-05-20T10:00:00",
                }
            ]
        )

        result = validate_records("exchange_rate", frame)

        self.assertEqual(len(result.valid_records), 1)
        self.assertEqual(result.valid_records[0]["transaction_id"], 10)
        self.assertEqual(result.valid_records[0]["amount"], 1250.5)

    def test_unexpected_columns_are_ignored_by_default(self):
        result = validate_records(
            "customer_data",
            [{"customer_code": "CUST001", "source_only_column": "ignored"}],
        )

        self.assertEqual(len(result.valid_records), 1)
        self.assertNotIn("source_only_column", result.valid_records[0])

    def test_unexpected_columns_can_be_logged(self):
        with self.assertLogs("data_extraction.validation.records", level="WARNING"):
            result = validate_records(
                "customer_data",
                [{"customer_code": "CUST001", "source_only_column": "ignored"}],
                unexpected_columns="log",
            )

        self.assertEqual(len(result.valid_records), 1)
        self.assertNotIn("source_only_column", result.valid_records[0])

    def test_rejected_records_can_be_written_as_jsonl(self):
        result = validate_records("customer_data", [{"customer_code": None}])

        with TemporaryDirectory() as temp_dir:
            path = write_rejected_records(
                "customer_data",
                result.rejected_records,
                temp_dir,
            )

            self.assertIsNotNone(path)
            self.assertTrue(Path(path).exists())
            self.assertIn("missing_business_key", Path(path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

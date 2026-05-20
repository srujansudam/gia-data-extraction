import unittest
from contextlib import redirect_stderr
from io import StringIO

from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.run_extraction import parse_args


class RunExtractionCliTests(unittest.TestCase):
    def test_daily_mode_requires_run_date(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--mode", "daily"])

    def test_backfill_mode_requires_date_range(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--mode", "backfill", "--from-date", "2024-01-01"])

    def test_daily_mode_accepts_table_subset(self):
        args = parse_args(
            [
                "--mode",
                "daily",
                "--run-date",
                "2026-05-20",
                "--tables",
                "customer_data,account_data",
                "--dry-run",
            ]
        )

        self.assertEqual(args.tables, ("customer_data", "account_data"))
        self.assertTrue(args.dry_run)

    def test_default_tables_use_dependency_load_order(self):
        args = parse_args(["--mode", "daily", "--run-date", "2026-05-20"])

        self.assertEqual(args.tables, EXTRACTION_LOAD_ORDER)

    def test_rejects_unknown_table(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(
                    [
                        "--mode",
                        "daily",
                        "--run-date",
                        "2026-05-20",
                        "--tables",
                        "scenario",
                    ]
                )

    def test_manual_files_mode_requires_config(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--mode", "manual-files", "--dry-run"])

    def test_manual_files_mode_accepts_config_without_dates(self):
        args = parse_args(
            [
                "--mode",
                "manual-files",
                "--config",
                "config/manual_sources.example.json",
                "--dry-run",
            ]
        )

        self.assertEqual(args.tables, ())
        self.assertTrue(args.dry_run)


if __name__ == "__main__":
    unittest.main()

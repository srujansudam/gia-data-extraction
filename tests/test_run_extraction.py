import unittest
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.run_extraction import main, parse_args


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

    def test_daily_mode_accepts_jobs_config_sources_and_fail_fast(self):
        args = parse_args(
            [
                "--mode",
                "daily",
                "--run-date",
                "2026-05-20",
                "--jobs-config",
                "config/extraction_jobs.example.json",
                "--sources",
                "orion",
                "--fail-fast",
                "false",
                "--dry-run",
            ]
        )

        self.assertEqual(args.jobs_config, "config/extraction_jobs.example.json")
        self.assertEqual(args.sources, ("orion",))
        self.assertFalse(args.fail_fast)

    def test_daily_jobs_config_dry_run_writes_summary(self):
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            sql_path = temp_path / "users.sql"
            sql_path.write_text("select user_code from dual", encoding="utf-8")
            summary_dir = temp_path / "summaries"
            app_config_path = temp_path / "app_config.json"
            jobs_config_path = temp_path / "jobs.json"
            app_config_path.write_text(
                json.dumps(
                    {
                        "db_path": str(temp_path / "target.db"),
                        "run_summary_dir": str(summary_dir),
                        "rejected_records_dir": str(temp_path / "rejected"),
                    }
                ),
                encoding="utf-8",
            )
            jobs_config_path.write_text(
                json.dumps(
                    {
                        "jobs": [
                            {
                                "job_name": "mock_users",
                                "enabled": True,
                                "source_name": "mock",
                                "source_type": "mock",
                                "source_group": "manual_files",
                                "target_table": "users",
                                "sql_template_path": str(sql_path),
                                "mock_records": [{"user_code": "USR001"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            exit_code = main(
                [
                    "--mode",
                    "daily",
                    "--run-date",
                    "2026-05-20",
                    "--config",
                    str(app_config_path),
                    "--jobs-config",
                    str(jobs_config_path),
                    "--dry-run",
                ]
            )

            summaries = list(summary_dir.glob("*.json"))
            self.assertEqual(exit_code, 0)
            self.assertEqual(len(summaries), 1)
            payload = json.loads(summaries[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["jobs_succeeded"], 1)
            self.assertTrue(payload["dry_run"])

    def test_admin_export_logs_accepts_config_after_subcommand(self):
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "target.db"
            output_path = temp_path / "logs_export.csv"
            app_config_path = temp_path / "app_config.json"
            app_config_path.write_text(
                json.dumps({"db_path": str(db_path), "db_encryption_enabled": False}),
                encoding="utf-8",
            )
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "CREATE TABLE logs (id INTEGER PRIMARY KEY, date_time TEXT, level TEXT, message TEXT, username TEXT)"
                )
                connection.execute(
                    "INSERT INTO logs (date_time, level, message, username) VALUES (?, ?, ?, ?)",
                    ("2026-05-20 10:00:00", "INFO", "startup", "system"),
                )
                connection.commit()
            finally:
                connection.close()

            exit_code = main(
                [
                    "admin",
                    "export-logs",
                    "--config",
                    str(app_config_path),
                    "--from-date",
                    "2026-05-20",
                    "--to-date",
                    "2026-05-20",
                    "--output",
                    str(output_path),
                ]
            )

            self.assertEqual(exit_code, 0)
            self.assertIn("startup", output_path.read_text(encoding="utf-8"))

    def test_admin_apply_retention_dry_run(self):
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "target.db"
            app_config_path = temp_path / "app_config.json"
            retention_config_path = temp_path / "retention.json"
            app_config_path.write_text(
                json.dumps({"db_path": str(db_path), "db_encryption_enabled": False}),
                encoding="utf-8",
            )
            retention_config_path.write_text(
                json.dumps(
                    {
                        "enabled": True,
                        "retention_days": 730,
                        "table_rules": [
                            {
                                "table_name": "transaction_data",
                                "date_column": "transaction_date_time",
                                "enabled": True,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "CREATE TABLE transaction_data (id INTEGER PRIMARY KEY, transaction_date_time TEXT)"
                )
                connection.execute(
                    "CREATE TABLE logs (id INTEGER PRIMARY KEY, date_time TEXT, level TEXT, message TEXT, username TEXT)"
                )
                connection.execute(
                    "INSERT INTO transaction_data (transaction_date_time) VALUES (?)",
                    ("2024-05-19 10:00:00",),
                )
                connection.commit()
            finally:
                connection.close()

            exit_code = main(
                [
                    "admin",
                    "apply-retention",
                    "--config",
                    str(app_config_path),
                    "--retention-config",
                    str(retention_config_path),
                    "--as-of-date",
                    "2026-05-20",
                    "--dry-run",
                ]
            )

            connection = sqlite3.connect(db_path)
            try:
                remaining = connection.execute(
                    "SELECT COUNT(*) FROM transaction_data"
                ).fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(exit_code, 0)
            self.assertEqual(remaining, 1)

    def test_daily_jobs_config_dry_run_writes_retention_summary_when_enabled(self):
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            db_path = temp_path / "target.db"
            sql_path = temp_path / "users.sql"
            sql_path.write_text("select user_code from dual", encoding="utf-8")
            summary_dir = temp_path / "summaries"
            app_config_path = temp_path / "app_config.json"
            jobs_config_path = temp_path / "jobs.json"
            retention_config_path = temp_path / "retention.json"
            app_config_path.write_text(
                json.dumps(
                    {
                        "db_path": str(db_path),
                        "run_summary_dir": str(summary_dir),
                        "rejected_records_dir": str(temp_path / "rejected"),
                    }
                ),
                encoding="utf-8",
            )
            jobs_config_path.write_text(
                json.dumps(
                    {
                        "jobs": [
                            {
                                "job_name": "mock_users",
                                "enabled": True,
                                "source_name": "mock",
                                "source_type": "mock",
                                "source_group": "manual_files",
                                "target_table": "users",
                                "sql_template_path": str(sql_path),
                                "mock_records": [{"user_code": "USR001"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            retention_config_path.write_text(
                json.dumps(
                    {
                        "enabled": True,
                        "retention_days": 730,
                        "run_after_successful_extraction": True,
                        "table_rules": [
                            {
                                "table_name": "transaction_data",
                                "date_column": "transaction_date_time",
                                "enabled": True,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "CREATE TABLE transaction_data (id INTEGER PRIMARY KEY, transaction_date_time TEXT)"
                )
                connection.execute(
                    "CREATE TABLE logs (id INTEGER PRIMARY KEY, date_time TEXT, level TEXT, message TEXT, username TEXT)"
                )
                connection.execute(
                    "INSERT INTO transaction_data (transaction_date_time) VALUES (?)",
                    ("2024-05-19 10:00:00",),
                )
                connection.commit()
            finally:
                connection.close()

            exit_code = main(
                [
                    "--mode",
                    "daily",
                    "--run-date",
                    "2026-05-20",
                    "--config",
                    str(app_config_path),
                    "--jobs-config",
                    str(jobs_config_path),
                    "--retention-config",
                    str(retention_config_path),
                    "--dry-run",
                ]
            )

            summaries = list(summary_dir.glob("*.json"))
            self.assertEqual(exit_code, 0)
            self.assertEqual(len(summaries), 1)
            payload = json.loads(summaries[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["retention_result"]["rows_would_delete"], 1)


if __name__ == "__main__":
    unittest.main()

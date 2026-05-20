from datetime import date, datetime, timedelta
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from data_extraction.config.settings import ExtractionConfig
from data_extraction.credentials import EnvironmentCredentialProvider
from data_extraction.extraction.run_context import RunContext
from data_extraction.extraction.summary import build_run_summary
from data_extraction.retention import (
    FileRetentionRule,
    RetentionPolicyConfig,
    TableRetentionRule,
    apply_retention_policy,
    calculate_cutoff_date,
    load_retention_policy_config,
)


class RetentionTests(unittest.TestCase):
    def test_retention_config_parses(self):
        config = load_retention_policy_config("config/retention_policy.example.json")

        self.assertFalse(config.enabled)
        self.assertEqual(config.retention_days, 730)
        self.assertIn("transaction_data", {rule.table_name for rule in config.table_rules})

    def test_cutoff_date_calculation(self):
        self.assertEqual(
            calculate_cutoff_date(date(2026, 5, 20), 730),
            date(2024, 5, 20),
        )

    def test_dry_run_counts_rows_but_does_not_delete(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            self._insert_transaction(db_path, "2024-05-19 10:00:00")
            self._insert_transaction(db_path, "2024-05-20 10:00:00")

            result = apply_retention_policy(
                self._table_policy("transaction_data", "transaction_date_time"),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
                dry_run=True,
            )

            self.assertEqual(result.rows_would_delete, 1)
            self.assertEqual(result.rows_deleted, 0)
            self.assertEqual(self._count_rows(db_path, "transaction_data"), 2)

    def test_non_dry_run_deletes_only_records_older_than_cutoff(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            self._insert_transaction(db_path, "2024-05-19 10:00:00")
            self._insert_transaction(db_path, "2024-05-20 00:00:00")

            result = apply_retention_policy(
                self._table_policy("transaction_data", "transaction_date_time"),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
            )

            self.assertEqual(result.rows_deleted, 1)
            self.assertEqual(self._count_rows(db_path, "transaction_data"), 1)

    def test_tables_without_configured_rules_are_untouched(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "INSERT INTO credit_cards (date) VALUES (?)",
                    ("2024-05-19 10:00:00",),
                )
                connection.commit()
            finally:
                connection.close()

            apply_retention_policy(
                self._table_policy("transaction_data", "transaction_date_time"),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
            )

            self.assertEqual(self._count_rows(db_path, "credit_cards"), 1)

    def test_master_reference_table_is_not_purged_by_default(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "INSERT INTO customer_data (creation_date) VALUES (?)",
                    ("2020-01-01 00:00:00",),
                )
                connection.commit()
            finally:
                connection.close()

            result = apply_retention_policy(
                RetentionPolicyConfig(
                    enabled=True,
                    table_rules=(
                        TableRetentionRule("customer_data", "creation_date"),
                    ),
                ),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
            )

            self.assertEqual(self._count_rows(db_path, "customer_data"), 1)
            self.assertIn("master/reference", result.errors[0])

    def test_dormant_account_retention_respects_date(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "INSERT INTO dormant_account (date) VALUES (?)",
                    ("2024-05-19 00:00:00",),
                )
                connection.execute(
                    "INSERT INTO dormant_account (date) VALUES (?)",
                    ("2024-05-20 00:00:00",),
                )
                connection.commit()
            finally:
                connection.close()

            result = apply_retention_policy(
                self._table_policy("dormant_account", "date"),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
            )

            self.assertEqual(result.rows_deleted, 1)
            self.assertEqual(self._count_rows(db_path, "dormant_account"), 1)

    def test_logs_retention_respects_date_time(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            self._create_retention_db(db_path)
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "INSERT INTO logs (date_time, level, message) VALUES (?, ?, ?)",
                    ("2024-05-19 00:00:00", "INFO", "old"),
                )
                connection.execute(
                    "INSERT INTO logs (date_time, level, message) VALUES (?, ?, ?)",
                    ("2024-05-20 00:00:00", "INFO", "keep"),
                )
                connection.commit()
            finally:
                connection.close()

            result = apply_retention_policy(
                self._table_policy("logs", "date_time"),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
            )

            self.assertEqual(result.rows_deleted, 1)
            messages = self._fetch_log_messages(db_path)
            self.assertIn("keep", messages)
            self.assertNotIn("old", messages)

    def test_file_level_retention_dry_run(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            files_dir = Path(temp_dir) / "run_summaries"
            files_dir.mkdir()
            old_file = files_dir / "old.json"
            old_file.write_text("{}", encoding="utf-8")
            old_timestamp = datetime(2024, 5, 19, 0, 0).timestamp()
            os.utime(old_file, (old_timestamp, old_timestamp))
            self._create_retention_db(db_path)

            result = apply_retention_policy(
                RetentionPolicyConfig(
                    enabled=True,
                    file_rules=(FileRetentionRule(str(files_dir), "*.json", enabled=True),),
                ),
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                as_of_date=date(2026, 5, 20),
                dry_run=True,
            )

            self.assertEqual(result.files_would_delete, 1)
            self.assertEqual(result.files_deleted, 0)
            self.assertTrue(old_file.exists())

    def test_retention_summary_output(self):
        result = apply_retention_policy(
            RetentionPolicyConfig(enabled=False, retention_days=730),
            ExtractionConfig(db_path="unused.db"),
            EnvironmentCredentialProvider({}),
            as_of_date=date(2026, 5, 20),
            dry_run=True,
        )

        payload = result.to_dict()
        self.assertEqual(payload["cutoff_date"], "2024-05-20")
        self.assertEqual(payload["rows_would_delete"], 0)
        self.assertEqual(payload["skipped_reason"], "retention policy disabled")

    def test_run_summary_includes_retention_result(self):
        context = RunContext(
            mode="daily",
            run_date=date(2026, 5, 20),
            dry_run=True,
        )

        summary = build_run_summary(
            context,
            [],
            (),
            retention_result={"enabled": True, "rows_would_delete": 2},
        )

        self.assertEqual(summary.retention_result["rows_would_delete"], 2)

    def test_target_schema_has_no_working_tree_diff(self):
        import subprocess

        result = subprocess.run(
            ["git", "diff", "--", "data_extraction/models/target_schema.py"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def _table_policy(self, table_name: str, date_column: str) -> RetentionPolicyConfig:
        return RetentionPolicyConfig(
            enabled=True,
            table_rules=(TableRetentionRule(table_name, date_column),),
        )

    def _create_retention_db(self, db_path: Path) -> None:
        connection = sqlite3.connect(db_path)
        try:
            connection.execute(
                "CREATE TABLE transaction_data (id INTEGER PRIMARY KEY, transaction_date_time TEXT)"
            )
            connection.execute(
                "CREATE TABLE dormant_account (id INTEGER PRIMARY KEY, date TEXT)"
            )
            connection.execute(
                "CREATE TABLE credit_cards (id INTEGER PRIMARY KEY, date TEXT)"
            )
            connection.execute(
                "CREATE TABLE customer_data (id INTEGER PRIMARY KEY, creation_date TEXT)"
            )
            connection.execute(
                "CREATE TABLE logs (id INTEGER PRIMARY KEY, date_time TEXT, level TEXT, message TEXT, username TEXT)"
            )
            connection.commit()
        finally:
            connection.close()

    def _insert_transaction(self, db_path: Path, transaction_date_time: str) -> None:
        connection = sqlite3.connect(db_path)
        try:
            connection.execute(
                "INSERT INTO transaction_data (transaction_date_time) VALUES (?)",
                (transaction_date_time,),
            )
            connection.commit()
        finally:
            connection.close()

    def _count_rows(self, db_path: Path, table_name: str) -> int:
        connection = sqlite3.connect(db_path)
        try:
            return connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        finally:
            connection.close()

    def _fetch_log_messages(self, db_path: Path) -> list[str]:
        connection = sqlite3.connect(db_path)
        try:
            return [
                row[0]
                for row in connection.execute("SELECT message FROM logs ORDER BY id").fetchall()
            ]
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()

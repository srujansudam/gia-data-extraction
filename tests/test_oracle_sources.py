from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from data_extraction.config.oracle_sources import (
    OracleConnectionConfig,
    load_oracle_sources_config,
)
from data_extraction.connectors import OracleConnector, OracleQueryResult
from data_extraction.connectors import oracle_connector
from data_extraction.credentials import EnvironmentCredentialProvider
from data_extraction.extraction import (
    SourceExtractionJob,
    build_date_window_parameters,
)
from data_extraction.loaders.result import LoadResult
from data_extraction.sql import bind_sql_template, load_sql_template


class OracleSourcesTests(unittest.TestCase):
    def test_oracle_connector_mock_execution_returns_records(self):
        connector = OracleConnector(
            OracleConnectionConfig(
                alias="orion",
                dsn="host.example.invalid/service",
                username_secret="ORION_USER",
                password_secret="ORION_PASSWORD",
            ),
            EnvironmentCredentialProvider({}),
            dry_run=True,
            mock_records=[{"customer_code": "CUST001"}],
        )

        result = connector.execute_query(
            "select :from_date as from_date from dual",
            {"from_date": "2026-05-20"},
        )

        self.assertIsInstance(result, OracleQueryResult)
        self.assertEqual(result.records, [{"customer_code": "CUST001"}])

    def test_oracle_connector_mock_execution_can_return_dataframe(self):
        connector = OracleConnector(
            OracleConnectionConfig(
                alias="flexcube",
                dsn="host.example.invalid/service",
                username_secret="FLEX_USER",
                password_secret="FLEX_PASSWORD",
            ),
            EnvironmentCredentialProvider({}),
            dry_run=True,
            mock_records=[{"transaction_id": 1}],
        )

        frame = connector.execute_query("select 1 from dual", as_dataframe=True)

        self.assertEqual(frame.to_dict(orient="records"), [{"transaction_id": 1}])

    def test_sql_template_loading_and_bind_parameters(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "customer_data.sql"
            sql_path.write_text(
                "select * from customer where created_at >= :from_date",
                encoding="utf-8",
            )

            sql = load_sql_template(sql_path)
            bound_sql, params = bind_sql_template(
                sql,
                {"from_date": "2026-05-20"},
            )

            self.assertEqual(bound_sql, sql)
            self.assertIn(":from_date", bound_sql)
            self.assertEqual(params, {"from_date": "2026-05-20"})

    def test_date_window_parameter_generation_for_daily(self):
        params = build_date_window_parameters(mode="daily", run_date="2026-05-20")

        self.assertEqual(params["from_date"], "2026-05-20")
        self.assertEqual(params["to_date"], "2026-05-20")
        self.assertEqual(params["run_date"], "2026-05-20")
        self.assertEqual(params["from_datetime"], datetime(2026, 5, 20, 0, 0))
        self.assertEqual(params["to_datetime"], datetime(2026, 5, 21, 0, 0))

    def test_date_window_parameter_generation_for_backfill_with_override(self):
        params = build_date_window_parameters(
            mode="backfill",
            from_date="2024-05-20",
            to_date="2026-05-20",
            parameter_overrides={"branch_code": "001"},
        )

        self.assertEqual(params["from_date"], "2024-05-20")
        self.assertEqual(params["to_date"], "2026-05-20")
        self.assertEqual(params["branch_code"], "001")

    def test_source_job_dry_run_sends_records_to_load_table(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "users.sql"
            sql_path.write_text("select user_code from users where 1 = :enabled", encoding="utf-8")
            connector = OracleConnector(
                OracleConnectionConfig(
                    alias="orion",
                    dsn="host.example.invalid/service",
                    username_secret="ORION_USER",
                    password_secret="ORION_PASSWORD",
                ),
                EnvironmentCredentialProvider({}),
                dry_run=True,
                mock_records=[{"user_code": "USR001"}],
            )
            captured = {}

            def fake_load_table(table_name, records, db_session, run_context=None, dry_run=False):
                captured["table_name"] = table_name
                captured["records"] = records
                captured["dry_run"] = dry_run
                return LoadResult(
                    table_name=table_name,
                    attempted_count=len(records),
                    valid_count=len(records),
                    inserted_count=0,
                    updated_count=0,
                    rejected_count=0,
                    dry_run=dry_run,
                )

            job = SourceExtractionJob(
                target_table="users",
                source_connector=connector,
                sql_template_path=str(sql_path),
                parameters={"enabled": 1},
            )

            result = job.run(
                db_session=None,
                dry_run=True,
                load_table_fn=fake_load_table,
            )

            self.assertEqual(result.extracted_count, 1)
            self.assertEqual(captured["table_name"], "users")
            self.assertEqual(captured["records"], [{"user_code": "USR001"}])
            self.assertTrue(captured["dry_run"])

    def test_source_job_applies_transform_before_load(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "users.sql"
            sql_path.write_text("select flexcube_number from source_users", encoding="utf-8")
            connector = OracleConnector(
                OracleConnectionConfig(
                    alias="orion",
                    dsn="host.example.invalid/service",
                    username_secret="ORION_USER",
                    password_secret="ORION_PASSWORD",
                ),
                EnvironmentCredentialProvider({}),
                dry_run=True,
                mock_records=[{"flexcube_number": "USR001"}],
            )
            captured = {}

            def transform(records):
                return [{"user_code": record["flexcube_number"]} for record in records]

            def fake_load_table(table_name, records, db_session, run_context=None, dry_run=False):
                captured["records"] = records
                return LoadResult(
                    table_name=table_name,
                    attempted_count=len(records),
                    valid_count=len(records),
                    inserted_count=0,
                    updated_count=0,
                    rejected_count=0,
                    dry_run=dry_run,
                )

            SourceExtractionJob(
                target_table="users",
                source_connector=connector,
                sql_template_path=str(sql_path),
                parameters={},
                transform=transform,
            ).run(None, dry_run=True, load_table_fn=fake_load_table)

            self.assertEqual(captured["records"], [{"user_code": "USR001"}])

    def test_oracle_sources_config_uses_fake_placeholder_connections(self):
        config = load_oracle_sources_config("config/oracle_sources.example.json")

        self.assertIn("orion_dev_placeholder", config.connections)
        self.assertTrue(config.connections["orion_dev_placeholder"].thin_mode)
        self.assertIn("client_vm_thick_mode_placeholder", config.connections)
        self.assertFalse(config.connections["client_vm_thick_mode_placeholder"].thin_mode)
        self.assertFalse(any(source.enabled for source in config.sources))

    def test_thick_mode_initializes_oracle_client_before_connection(self):
        oracle_connector.reset_oracle_client_initialization_for_tests()
        calls = []

        class FakeOracleDb:
            def init_oracle_client(self, **kwargs):
                calls.append(("init", kwargs))

            def connect(self, **kwargs):
                calls.append(("connect", kwargs))
                return FakeConnection()

        class FakeConnection:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def cursor(self):
                return FakeCursor()

        class FakeCursor:
            description = (("USER_CODE",),)

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def execute(self, sql, parameters):
                calls.append(("execute", sql, parameters))

            def __iter__(self):
                return iter([("USR001",)])

        connector = OracleConnector(
            OracleConnectionConfig(
                alias="client_vm",
                dsn="tns_alias_placeholder",
                username_secret="ORACLE_USER",
                password_secret="ORACLE_PASSWORD",
                thin_mode=False,
                oracle_client_lib_dir="C:/placeholder/oracle/client/bin",
                oracle_client_config_dir="C:/placeholder/oracle/network/admin",
            ),
            EnvironmentCredentialProvider(
                {
                    "ORACLE_USER": "user",
                    "ORACLE_PASSWORD": "password",
                }
            ),
        )

        with patch(
            "data_extraction.connectors.oracle_connector.importlib.import_module",
            return_value=FakeOracleDb(),
        ):
            result = connector.execute_query(
                "select user_code from dual",
                {},
                as_dataframe=False,
            )

        self.assertEqual(
            calls[0],
            (
                "init",
                {
                    "lib_dir": "C:/placeholder/oracle/client/bin",
                    "config_dir": "C:/placeholder/oracle/network/admin",
                },
            ),
        )
        self.assertEqual(calls[1][0], "connect")
        self.assertEqual(result.records, [{"user_code": "USR001"}])
        oracle_connector.reset_oracle_client_initialization_for_tests()


if __name__ == "__main__":
    unittest.main()

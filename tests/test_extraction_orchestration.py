from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.config.extraction_jobs import (
    ExtractionJobConfig,
    load_extraction_jobs_config,
)
from data_extraction.extraction import (
    RunContext,
    build_date_window_parameters,
    build_execution_plan,
    run_orchestrated_jobs,
)
from data_extraction.loaders.result import LoadResult
from data_extraction.models import target_schema


class ExtractionOrchestrationTests(unittest.TestCase):
    def test_run_context_creation(self):
        context = RunContext(
            mode="daily",
            run_date=date(2026, 5, 20),
            dry_run=True,
            selected_tables=("customer_data",),
            selected_sources=("orion",),
            config_paths=("config/extraction_jobs.example.json",),
            rejected_records_dir="rejected_records/test",
            run_summary_dir="logs/test",
        )

        self.assertEqual(context.mode, "daily")
        self.assertEqual(context.run_date, date(2026, 5, 20))
        self.assertTrue(context.dry_run)
        self.assertTrue(context.run_id)

    def test_daily_date_window_generation(self):
        params = build_date_window_parameters(mode="daily", run_date=date(2026, 5, 20))

        self.assertEqual(params["from_date"], "2026-05-20")
        self.assertEqual(params["to_date"], "2026-05-20")

    def test_backfill_date_window_generation(self):
        params = build_date_window_parameters(
            mode="backfill",
            from_date=date(2024, 5, 20),
            to_date=date(2026, 5, 20),
        )

        self.assertEqual(params["from_date"], "2024-05-20")
        self.assertEqual(params["to_date"], "2026-05-20")

    def test_extraction_job_config_parsing(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "query.sql"
            sql_path.write_text("select 1 from dual", encoding="utf-8")
            config_path = Path(temp_dir) / "jobs.json"
            config_path.write_text(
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

            config = load_extraction_jobs_config(config_path)

            self.assertEqual(config.jobs[0].job_name, "mock_users")
            self.assertEqual(config.jobs[0].mock_records, ({"user_code": "USR001"},))

    def test_planner_filters_disabled_tables_and_sources(self):
        jobs = (
            self._job("orion_customer", "orion", "customer_data", enabled=True),
            self._job("orion_account", "orion", "account_data", enabled=False),
            self._job("flex_enquiry", "flexcube", "enquiry", enabled=True),
        )

        plan = build_execution_plan(
            jobs,
            mode="daily",
            selected_tables=("customer_data", "account_data"),
            selected_sources=("orion",),
        )

        self.assertEqual([job.job_name for job in plan.jobs], ["orion_customer"])
        self.assertIn("orion_account", plan.skipped_jobs)
        self.assertIn("flex_enquiry", plan.skipped_jobs)

    def test_planner_sorts_by_load_order_and_dependencies(self):
        jobs = (
            self._job("transaction", "orion", "transaction_data", depends_on=("account",)),
            self._job("account", "orion", "account_data", depends_on=("customer",)),
            self._job("customer", "orion", "customer_data"),
        )

        plan = build_execution_plan(jobs, mode="daily")

        self.assertEqual(
            [job.job_name for job in plan.jobs],
            ["customer", "account", "transaction"],
        )

    def test_planner_groups_execution_plan(self):
        jobs = (
            self._job("customer", "orion", "customer_data"),
            self._job("enquiry", "flexcube", "enquiry"),
        )

        plan = build_execution_plan(jobs, mode="daily")

        self.assertEqual(tuple(plan.grouped_jobs), ("orion", "flexcube"))
        self.assertEqual(plan.grouped_jobs["orion"][0].job_name, "customer")

    def test_mock_job_execution_calls_load_table(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "users.sql"
            sql_path.write_text("select user_code from dual", encoding="utf-8")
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

            context = RunContext(
                mode="daily",
                run_date=date(2026, 5, 20),
                dry_run=True,
                run_summary_dir=temp_dir,
            )
            summary = run_orchestrated_jobs(
                (
                    self._job(
                        "mock_users",
                        "manual_files",
                        "users",
                        sql_template_path=str(sql_path),
                        mock_records=({"user_code": "USR001"},),
                    ),
                ),
                context,
                load_table_fn=fake_load_table,
            )

            self.assertEqual(captured["table_name"], "users")
            self.assertEqual(captured["records"], [{"user_code": "USR001"}])
            self.assertTrue(captured["dry_run"])
            self.assertEqual(summary.jobs_succeeded, 1)

    def test_dry_run_job_execution_does_not_write_to_db(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "users.sql"
            sql_path.write_text("select user_code from dual", encoding="utf-8")
            engine = create_engine("sqlite:///:memory:")
            target_schema.Base.metadata.create_all(engine)
            session = sessionmaker(bind=engine)()
            try:
                context = RunContext(
                    mode="daily",
                    run_date=date(2026, 5, 20),
                    dry_run=True,
                    run_summary_dir=temp_dir,
                )
                summary = run_orchestrated_jobs(
                    (
                        self._job(
                            "mock_users",
                            "manual_files",
                            "users",
                            sql_template_path=str(sql_path),
                            mock_records=({"user_code": "USR001"},),
                        ),
                    ),
                    context,
                    db_session=session,
                )

                self.assertEqual(summary.rows_attempted, 1)
                self.assertEqual(session.query(target_schema.User).count(), 0)
            finally:
                session.close()
                engine.dispose()

    def test_run_summary_file_is_written(self):
        with TemporaryDirectory() as temp_dir:
            sql_path = Path(temp_dir) / "users.sql"
            sql_path.write_text("select user_code from dual", encoding="utf-8")
            context = RunContext(
                mode="daily",
                run_date=date(2026, 5, 20),
                dry_run=True,
                run_summary_dir=temp_dir,
            )

            run_orchestrated_jobs(
                (
                    self._job(
                        "mock_users",
                        "manual_files",
                        "users",
                        sql_template_path=str(sql_path),
                        mock_records=({"user_code": "USR001"},),
                    ),
                ),
                context,
            )

            payload = json.loads(context.summary_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["run_id"], context.run_id)
            self.assertEqual(payload["jobs_succeeded"], 1)

    def test_failure_is_captured_in_summary(self):
        with TemporaryDirectory() as temp_dir:
            context = RunContext(
                mode="daily",
                run_date=date(2026, 5, 20),
                dry_run=True,
                run_summary_dir=temp_dir,
                fail_fast=False,
            )
            jobs = (
                self._job(
                    "missing_sql",
                    "orion",
                    "customer_data",
                    sql_template_path=str(Path(temp_dir) / "missing.sql"),
                ),
                self._job("second", "orion", "account_data"),
            )

            summary = run_orchestrated_jobs(jobs, context)

            self.assertEqual(summary.jobs_planned, 2)
            self.assertEqual(summary.jobs_failed, 1)
            self.assertEqual(summary.jobs_succeeded, 1)
            self.assertEqual(summary.job_summaries[0].status, "failed")

    def _job(
        self,
        name,
        source_group,
        target_table,
        *,
        enabled=True,
        depends_on=(),
        sql_template_path=None,
        mock_records=(),
    ):
        return ExtractionJobConfig(
            job_name=name,
            enabled=enabled,
            source_name=source_group,
            source_type="mock",
            source_group=source_group,
            target_table=target_table,
            sql_template_path=sql_template_path,
            parameters={},
            date_parameter_mapping={},
            depends_on=tuple(depends_on),
            allow_backfill=True,
            allow_daily=True,
            mock_records=tuple(mock_records),
        )


if __name__ == "__main__":
    unittest.main()


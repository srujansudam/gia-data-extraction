import json
import logging
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.admin import export_logs
from data_extraction.config.settings import ExtractionConfig, load_config
from data_extraction.credentials.factory import build_credential_provider
from data_extraction.credentials.providers import (
    EnvironmentCredentialProvider,
    PasswordsafeCommandCredentialProvider,
)
from data_extraction.extraction.run_context import RunContext
from data_extraction.extraction.summary import build_run_summary, write_run_summary
from data_extraction.loaders import get_db_encryption_key
from data_extraction.logging import log_event
from data_extraction.models import target_schema


class DeploymentReadinessTests(unittest.TestCase):
    def test_env_credential_provider_still_works(self):
        provider = EnvironmentCredentialProvider({"SECRET_REF": "secret-value"})

        self.assertEqual(provider.get_secret("SECRET_REF"), "secret-value")

    def test_passwordsafe_command_provider_calls_command_and_returns_stdout(self):
        completed = Mock(returncode=0, stdout="secret-from-command\n", stderr="")
        with patch("data_extraction.credentials.providers.subprocess.run", return_value=completed) as run:
            provider = PasswordsafeCommandCredentialProvider(
                command="get-secret",
                timeout_seconds=12,
                reference_argument_template="--ref={secret_ref}",
            )

            self.assertEqual(provider.get_secret("GIA_SQLCIPHER_DB_KEY"), "secret-from-command")

        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], ["get-secret", "--ref=GIA_SQLCIPHER_DB_KEY"])
        self.assertEqual(run.call_args.kwargs["timeout"], 12)

    def test_passwordsafe_command_provider_does_not_include_stdout_secret_in_error(self):
        completed = Mock(returncode=1, stdout="do-not-leak-this", stderr="lookup failed")
        with patch("data_extraction.credentials.providers.subprocess.run", return_value=completed):
            provider = PasswordsafeCommandCredentialProvider(command="get-secret")

            with self.assertRaisesRegex(RuntimeError, "lookup failed") as raised:
                provider.get_secret("GIA_ORION_PASSWORD")

        self.assertNotIn("do-not-leak-this", str(raised.exception))

    def test_hris_token_reference_config_parses(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "settings.json"
            config_path.write_text(
                json.dumps({"hris": {"api_token_ref": "GIA_HRIS_API_TOKEN"}}),
                encoding="utf-8",
            )

            config = load_config(config_path, environ={})

            self.assertEqual(config.hris_api_token_ref, "GIA_HRIS_API_TOKEN")

    def test_sqlcipher_key_reference_is_requested_through_provider(self):
        provider = EnvironmentCredentialProvider({"DB_KEY_REF": "db-secret"})
        config = ExtractionConfig(
            db_encryption_enabled=True,
            db_key_secret_ref="DB_KEY_REF",
        )

        self.assertEqual(get_db_encryption_key(config, provider), "db-secret")

    def test_plain_db_key_is_rejected_from_json_config(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "settings.json"
            config_path.write_text(json.dumps({"db_key": "plain-secret"}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "secret references only"):
                load_config(config_path, environ={})

    def test_nested_plain_secret_values_are_rejected(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "settings.json"
            config_path.write_text(
                json.dumps({"database": {"key": "plain-secret"}}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "database.key"):
                load_config(config_path, environ={})

    def test_file_logging_works_when_db_logging_unavailable(self):
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "app.log"
            logger = logging.getLogger("deployment_readiness_file")
            logger.handlers = []
            logger.setLevel(logging.INFO)
            handler = logging.FileHandler(log_path, encoding="utf-8")
            logger.addHandler(handler)
            try:
                log_event(
                    logger,
                    level="INFO",
                    event_type="STARTUP",
                    message="startup",
                    db_session=None,
                    run_id="run-1",
                )
            finally:
                handler.close()
                logger.handlers = []

            self.assertIn("STARTUP", log_path.read_text(encoding="utf-8"))

    def test_db_logging_writes_to_existing_logs_table(self):
        engine = create_engine("sqlite:///:memory:")
        target_schema.Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)()
        logger = logging.getLogger("deployment_readiness_db")
        try:
            log_event(
                logger,
                level="ERROR",
                event_type="JOB_FAILED",
                message="job failed",
                db_session=session,
                job_name="orion_customer_data",
            )

            row = session.query(target_schema.Log).one()
            self.assertEqual(row.level, "ERROR")
            self.assertIn("JOB_FAILED", row.message)
        finally:
            session.close()
            engine.dispose()

    def test_db_logging_failure_does_not_crash_file_logging(self):
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "app.log"
            logger = logging.getLogger("deployment_readiness_db_failure")
            logger.handlers = []
            logger.setLevel(logging.INFO)
            handler = logging.FileHandler(log_path, encoding="utf-8")
            logger.addHandler(handler)

            class BadSession:
                def add(self, item):
                    raise RuntimeError("db closed")

                def rollback(self):
                    pass

            try:
                log_event(
                    logger,
                    level="INFO",
                    event_type="DB_LOG_TEST",
                    message="db logging should fail safely",
                    db_session=BadSession(),
                )
            finally:
                handler.close()
                logger.handlers = []

            content = log_path.read_text(encoding="utf-8")
            self.assertIn("DB_LOG_TEST", content)
            self.assertIn("DB logging failed", content)

    def test_admin_log_export_writes_csv(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"
            output_path = Path(temp_dir) / "logs_export.csv"
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    "CREATE TABLE logs (id INTEGER PRIMARY KEY, date_time TEXT, level TEXT, message TEXT, username TEXT)"
                )
                connection.execute(
                    "INSERT INTO logs (date_time, level, message, username) VALUES (?, ?, ?, ?)",
                    ("2026-05-20 10:00:00", "INFO", '{"event_type":"STARTUP"}', "tester"),
                )
                connection.commit()
            finally:
                connection.close()

            export_logs(
                ExtractionConfig(db_path=str(db_path)),
                EnvironmentCredentialProvider({}),
                from_date="2026-05-20",
                to_date="2026-05-20",
                output_path=output_path,
            )

            self.assertIn("STARTUP", output_path.read_text(encoding="utf-8"))

    def test_run_summary_includes_operational_metadata(self):
        with TemporaryDirectory() as temp_dir:
            context = RunContext(
                mode="daily",
                dry_run=True,
                run_summary_dir=temp_dir,
                credential_provider_type="passwordsafe_command",
                db_encryption_configured=True,
                log_file_path="logs/app.log",
                db_logging_enabled=True,
                rejected_records_dir="rejected_records",
            )
            summary = build_run_summary(context, [], ())
            path = write_run_summary(summary, context.summary_path)
            payload = json.loads(path.read_text(encoding="utf-8"))

            self.assertEqual(payload["credential_provider_type"], "passwordsafe_command")
            self.assertTrue(payload["db_encryption_configured"])
            self.assertEqual(payload["log_file_path"], "logs/app.log")

    def test_client_vm_config_templates_parse_successfully(self):
        template_paths = [
            "config/client_vm/settings.template.json",
            "config/client_vm/credentials.template.json",
            "config/client_vm/oracle_sources.template.json",
            "config/client_vm/extraction_jobs.template.json",
            "config/client_vm/manual_sources.template.json",
        ]
        for template_path in template_paths:
            with self.subTest(template_path=template_path):
                json.loads(Path(template_path).read_text(encoding="utf-8"))

    def test_powershell_templates_exist_and_do_not_contain_real_secret_values(self):
        script_paths = list(Path("deployment/scripts").glob("*.ps1"))
        self.assertGreaterEqual(len(script_paths), 5)
        forbidden = ["real-password", "actual-secret", "client-hostname"]
        for script_path in script_paths:
            content = script_path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, content)

    def test_credential_provider_factory_builds_passwordsafe_command_provider(self):
        config = ExtractionConfig(
            credential_provider_type="passwordsafe_command",
            passwordsafe_command="get-secret",
            passwordsafe_timeout_seconds=7,
        )

        provider = build_credential_provider(config)

        self.assertIsInstance(provider, PasswordsafeCommandCredentialProvider)


if __name__ == "__main__":
    unittest.main()

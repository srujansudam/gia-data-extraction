import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.config.settings import ExtractionConfig
from data_extraction.config.manual_sources import (
    ManualFileSource,
    load_manual_sources_config,
)
from data_extraction.connectors import ManualFileConnector
from data_extraction.loaders.manual_file_ingestion import run_manual_file_ingestion
from data_extraction.models import target_schema
from data_extraction.transforms import ExcelToTableTransformer, normalize_column_name


class ManualFileIngestionTests(unittest.TestCase):
    def test_reads_csv(self):
        with TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "users.csv"
            csv_path.write_text("User Code,Location\nUSR001,Branch A\n", encoding="utf-8")

            frame = ManualFileConnector().read(csv_path)

            self.assertEqual(frame.to_dict(orient="records")[0]["User Code"], "USR001")

    def test_reads_xlsx(self):
        with TemporaryDirectory() as temp_dir:
            xlsx_path = Path(temp_dir) / "users.xlsx"
            pd.DataFrame([{"User Code": "USR001"}]).to_excel(xlsx_path, index=False)

            frame = ManualFileConnector().read(xlsx_path)

            self.assertEqual(frame.to_dict(orient="records")[0]["User Code"], "USR001")

    def test_column_normalization(self):
        self.assertEqual(normalize_column_name(" User Code! "), "user_code")
        self.assertEqual(normalize_column_name("Ruling Holder ID"), "ruling_holder_id")

    def test_manual_sources_config_accepts_utf8_bom(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "manual_sources.json"
            config_path.write_text(
                '\ufeff{"sources":[{"source_name":"users","target_table":"users","file_path":"users.csv"}]}',
                encoding="utf-8",
            )

            config = load_manual_sources_config(config_path)

            self.assertEqual(config.sources[0].source_name, "users")

    def test_disabled_manual_source_can_document_no_target_table(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "manual_sources.json"
            config_path.write_text(
                json.dumps(
                    {
                        "sources": [
                            {
                                "source_name": "lotus_poa_revocation",
                                "target_table": None,
                                "file_path": "poa_revocation.xlsx",
                                "load_enabled": False,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            config = load_manual_sources_config(config_path)

            self.assertIsNone(config.sources[0].target_table)
            self.assertFalse(config.sources[0].load_enabled)

    def test_transform_applies_mapping_defaults_and_blank_to_none(self):
        frame = pd.DataFrame(
            [
                {
                    " User Code ": " USR001 ",
                    "Departure Date": "20/05/2026",
                    "Unused Source Column": "ignored",
                    "Location": "",
                }
            ]
        )
        source = ManualFileSource(
            source_name="manual_users",
            target_table="users",
            file_path="unused.csv",
            column_mappings={
                "User Code": "user_code",
                "Departure Date": "departure_date",
                "Location": "location",
            },
            default_values={"departure_details": "manual export"},
            date_format_hints={"departure_date": "%d/%m/%Y"},
        )

        records = ExcelToTableTransformer().transform(frame, source)

        self.assertEqual(records[0]["user_code"], "USR001")
        self.assertIsNone(records[0]["location"])
        self.assertEqual(records[0]["departure_details"], "manual export")
        self.assertNotIn("Unused Source Column", records[0])

    def test_unmapped_columns_can_be_logged(self):
        frame = pd.DataFrame([{"User Code": "USR001", "Extra": "ignored"}])
        source = ManualFileSource(
            source_name="manual_users",
            target_table="users",
            file_path="unused.csv",
            column_mappings={"User Code": "user_code"},
            unexpected_columns="log",
        )

        with self.assertLogs("data_extraction.transforms.excel_to_table", level="WARNING"):
            records = ExcelToTableTransformer().transform(frame, source)

        self.assertEqual(records, [{"user_code": "USR001"}])

    def test_manual_file_dry_run_does_not_write_to_db(self):
        with TemporaryDirectory() as temp_dir:
            config_path, db_path, session = self._manual_users_fixture(temp_dir)
            try:
                result = run_manual_file_ingestion(
                    config_path,
                    ExtractionConfig(db_path=str(db_path), rejected_records_dir=temp_dir),
                    dry_run=True,
                    db_session=session,
                )[0]

                self.assertEqual(result.valid_count, 1)
                self.assertEqual(result.inserted_count, 0)
                self.assertEqual(session.query(target_schema.User).count(), 0)
            finally:
                session.close()

    def test_manual_file_load_writes_valid_rows(self):
        with TemporaryDirectory() as temp_dir:
            config_path, db_path, session = self._manual_users_fixture(temp_dir)
            try:
                result = run_manual_file_ingestion(
                    config_path,
                    ExtractionConfig(db_path=str(db_path), rejected_records_dir=temp_dir),
                    dry_run=False,
                    db_session=session,
                )[0]

                self.assertEqual(result.inserted_count, 1)
                self.assertEqual(session.query(target_schema.User).count(), 1)
                self.assertEqual(session.query(target_schema.User).one().user_code, "USR001")
            finally:
                session.close()

    def test_manual_file_rejected_records_include_source_metadata(self):
        with TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "bad_allowed_third_party.csv"
            csv_path.write_text("Customer Code,Reason\nCUST001,missing account\n", encoding="utf-8")
            config_path = Path(temp_dir) / "manual_sources.json"
            rejected_dir = Path(temp_dir) / "rejected"
            config_path.write_text(
                json.dumps(
                    {
                        "rejected_records_dir": str(rejected_dir),
                        "sources": [
                            {
                                "source_name": "bad_allowed_third_party",
                                "target_table": "allowed_third_party",
                                "file_path": str(csv_path),
                                "column_mappings": {
                                    "Customer Code": "customer_code",
                                    "Reason": "reason",
                                },
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            result = run_manual_file_ingestion(
                config_path,
                ExtractionConfig(db_path=str(Path(temp_dir) / "target.db")),
                dry_run=True,
            )[0]

            self.assertEqual(result.rejected_count, 1)
            payload = Path(result.rejected_records_path).read_text(encoding="utf-8")
            self.assertIn("bad_allowed_third_party", payload)
            self.assertIn("allowed_third_party", payload)
            self.assertIn(str(csv_path).replace("\\", "\\\\"), payload)

    def _manual_users_fixture(self, temp_dir):
        csv_path = Path(temp_dir) / "users.csv"
        csv_path.write_text("User Code,Location\nUSR001,Branch A\n", encoding="utf-8")
        config_path = Path(temp_dir) / "manual_sources.json"
        db_path = Path(temp_dir) / "target.db"
        config_path.write_text(
            json.dumps(
                {
                    "sources": [
                        {
                            "source_name": "manual_users",
                            "target_table": "users",
                            "file_path": str(csv_path),
                            "column_mappings": {
                                "User Code": "user_code",
                                "Location": "location",
                            },
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        engine = create_engine("sqlite:///:memory:")
        target_schema.Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)()
        return config_path, db_path, session


if __name__ == "__main__":
    unittest.main()

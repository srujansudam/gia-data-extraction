import json
from pathlib import Path
import unittest

from data_extraction.config.extraction_jobs import load_extraction_jobs_config
from data_extraction.models.table_registry import EXTRACTION_TABLE_REGISTRY


EXPECTED_SQL_TEMPLATES = (
    "data_extraction/sql/orion/customer_data.sql",
    "data_extraction/sql/orion/account_data.sql",
    "data_extraction/sql/orion/transaction_data.sql",
    "data_extraction/sql/orion/loans.sql",
    "data_extraction/sql/orion/eom_book_balance.sql",
    "data_extraction/sql/orion/related_parties.sql",
    "data_extraction/sql/orion/third_party_access.sql",
    "data_extraction/sql/flexcube/dormant_account.sql",
    "data_extraction/sql/flexcube/credit_cards.sql",
    "data_extraction/sql/flexcube/exchange_rate.sql",
    "data_extraction/sql/flexcube/enquiry.sql",
)


APP_SIDE_TABLES = {
    "scenario",
    "triggers",
    "trigger_transaction_association",
    "trigger_user_association",
    "trigger_change_log",
    "logs",
}


class SourceToTargetMappingTests(unittest.TestCase):
    def test_expected_sql_template_files_exist(self):
        for template_path in EXPECTED_SQL_TEMPLATES:
            self.assertTrue(Path(template_path).exists(), template_path)

    def test_source_to_target_mapping_metadata_parses(self):
        payload = self._load_mapping_payload()

        self.assertIn("mappings", payload)
        self.assertGreaterEqual(len(payload["mappings"]), 15)

    def test_mapping_expected_columns_are_valid_target_columns(self):
        for mapping in self._load_mapping_payload()["mappings"]:
            table_name = mapping["target_table"]
            self.assertIn(table_name, EXTRACTION_TABLE_REGISTRY)
            spec = EXTRACTION_TABLE_REGISTRY[table_name]
            valid_columns = set(spec.expected_columns)

            for column in mapping["expected_output_columns"]:
                self.assertIn(column, valid_columns, f"{table_name}.{column}")
            for column in mapping["required_output_columns"]:
                self.assertIn(column, valid_columns, f"{table_name}.{column}")

    def test_mappings_do_not_reference_app_side_tables(self):
        mapping_tables = {
            mapping["target_table"]
            for mapping in self._load_mapping_payload()["mappings"]
        }

        self.assertFalse(mapping_tables & APP_SIDE_TABLES)

    def test_extraction_jobs_reference_existing_sql_templates(self):
        config = load_extraction_jobs_config("config/extraction_jobs.example.json")

        for job in config.jobs:
            if job.source_type == "oracle":
                self.assertIsNotNone(job.sql_template_path, job.job_name)
                self.assertTrue(Path(job.sql_template_path).exists(), job.sql_template_path)

    def test_sql_templates_are_placeholder_safe(self):
        for template_path in EXPECTED_SQL_TEMPLATES:
            sql = Path(template_path).read_text(encoding="utf-8")
            self.assertIn("NOT production SQL", sql)
            self.assertIn("WHERE 1 = 0", sql)

    def _load_mapping_payload(self):
        return json.loads(
            Path("config/source_to_target_mappings.example.json").read_text(
                encoding="utf-8"
            )
        )


if __name__ == "__main__":
    unittest.main()


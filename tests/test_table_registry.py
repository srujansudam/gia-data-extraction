import unittest

from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.models.table_registry import EXTRACTION_TABLE_REGISTRY


class TableRegistryTests(unittest.TestCase):
    def test_registry_contains_only_extraction_owned_tables(self):
        self.assertEqual(tuple(EXTRACTION_TABLE_REGISTRY), EXTRACTION_LOAD_ORDER)

        app_side_tables = {
            "scenario",
            "triggers",
            "trigger_transaction_association",
            "trigger_user_association",
            "trigger_change_log",
            "logs",
        }
        self.assertFalse(app_side_tables & set(EXTRACTION_TABLE_REGISTRY))

    def test_registry_marks_tables_extraction_owned(self):
        for spec in EXTRACTION_TABLE_REGISTRY.values():
            self.assertTrue(spec.extraction_owned)
            self.assertTrue(spec.expected_columns)


if __name__ == "__main__":
    unittest.main()


from datetime import datetime
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.loaders import load_table
from data_extraction.models import target_schema


class TableLoaderTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        target_schema.Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_upsert_strategy_inserts_then_updates_by_business_key(self):
        with TemporaryDirectory() as temp_dir:
            first = load_table(
                "customer_data",
                [{"customer_code": "CUST001", "phone_number": "111"}],
                self.session,
                run_context={"rejected_records_dir": temp_dir},
            )
            second = load_table(
                "customer_data",
                [{"customer_code": "CUST001", "phone_number": "222"}],
                self.session,
                run_context={"rejected_records_dir": temp_dir},
            )

        customer = (
            self.session.query(target_schema.CustomerData)
            .filter_by(customer_code="CUST001")
            .one()
        )
        self.assertEqual(first.inserted_count, 1)
        self.assertEqual(second.updated_count, 1)
        self.assertEqual(customer.phone_number, "222")

    def test_dry_run_does_not_write_to_database(self):
        result = load_table(
            "customer_data",
            [{"customer_code": "CUST001"}],
            self.session,
            dry_run=True,
        )

        count = self.session.query(target_schema.CustomerData).count()
        self.assertTrue(result.dry_run)
        self.assertEqual(result.valid_count, 1)
        self.assertEqual(result.inserted_count, 0)
        self.assertEqual(count, 0)

    def test_load_result_counts_rejected_records(self):
        with TemporaryDirectory() as temp_dir:
            result = load_table(
                "credit_cards",
                [{"transaction_reference": "CARD001"}],
                self.session,
                run_context={"rejected_records_dir": temp_dir},
            )

            self.assertEqual(result.attempted_count, 1)
            self.assertEqual(result.valid_count, 0)
            self.assertEqual(result.inserted_count, 0)
            self.assertEqual(result.rejected_count, 1)
            self.assertIsNotNone(result.rejected_records_path)

    def test_dormant_account_snapshot_delete_reload_allows_history(self):
        first_result = load_table(
            "dormant_account",
            [
                {"account_number": "ACC001", "date": "2026-05-20", "dormant": True},
                {"account_number": "ACC002", "date": "2026-05-20", "dormant": True},
            ],
            self.session,
        )
        rerun_result = load_table(
            "dormant_account",
            [{"account_number": "ACC001", "date": "2026-05-20", "dormant": False}],
            self.session,
        )
        history_result = load_table(
            "dormant_account",
            [{"account_number": "ACC001", "date": "2026-05-21", "dormant": True}],
            self.session,
        )

        rows = self.session.query(target_schema.DormantAccount).order_by(
            target_schema.DormantAccount.date
        ).all()

        self.assertEqual(first_result.inserted_count, 2)
        self.assertEqual(rerun_result.inserted_count, 1)
        self.assertEqual(history_result.inserted_count, 1)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].account_number, "ACC001")
        self.assertEqual(rows[0].date, datetime(2026, 5, 20))
        self.assertFalse(rows[0].dormant)
        self.assertEqual(rows[1].account_number, "ACC001")
        self.assertEqual(rows[1].date, datetime(2026, 5, 21))


if __name__ == "__main__":
    unittest.main()

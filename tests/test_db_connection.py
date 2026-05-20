import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from unittest.mock import patch

from data_extraction.loaders.db_connection import connect_to_target_db


class DbConnectionTests(unittest.TestCase):
    def test_connect_to_target_db_uses_sqlite_without_key(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"

            connection = connect_to_target_db(db_path)
            try:
                self.assertIsInstance(connection, sqlite3.Connection)
                connection.execute("CREATE TABLE smoke_test (id INTEGER PRIMARY KEY)")
            finally:
                connection.close()

    def test_connect_to_target_db_requires_sqlcipher_when_key_provided(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "target.db"

            with patch(
                "data_extraction.loaders.db_connection.importlib.import_module",
                side_effect=ImportError,
            ):
                with self.assertRaisesRegex(RuntimeError, "pysqlcipher3"):
                    connect_to_target_db(db_path, encryption_key="secret")


if __name__ == "__main__":
    unittest.main()


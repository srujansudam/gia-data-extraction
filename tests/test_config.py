import json
import unittest

from data_extraction.config.settings import ExtractionConfig, load_config


class ConfigTests(unittest.TestCase):
    def test_load_config_defaults(self):
        self.assertEqual(load_config(environ={}), ExtractionConfig())

    def test_load_config_json_with_environment_override(self):
        with self.subTest("environment values override JSON"):
            from tempfile import TemporaryDirectory
            from pathlib import Path

            with TemporaryDirectory() as temp_dir:
                config_path = Path(temp_dir) / "config.json"
                config_path.write_text(
                    json.dumps({"db_path": "from-json.db", "log_level": "WARNING"}),
                    encoding="utf-8",
                )

                config = load_config(
                    config_path,
                    environ={"GIA_DB_PATH": "from-env.db"},
                )

                self.assertEqual(config.db_path, "from-env.db")
                self.assertEqual(config.log_level, "WARNING")

    def test_load_config_rejects_unknown_fields(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            config_path.write_text(json.dumps({"secret": "do-not-store"}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Unknown config field"):
                load_config(config_path, environ={})


if __name__ == "__main__":
    unittest.main()


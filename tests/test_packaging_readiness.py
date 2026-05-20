import subprocess
import sys
import importlib.util
import re
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


class PackagingReadinessTests(unittest.TestCase):
    def test_packaging_files_exist(self):
        expected_paths = [
            "requirements-packaging.txt",
            "packaging/pyinstaller/build_windows.ps1",
            "packaging/pyinstaller/gia-data-extraction.spec",
            "packaging/pyinstaller/gia_data_extraction_entry.py",
            "deployment/scripts/smoke_test_packaged_app.ps1",
        ]

        for relative_path in expected_paths:
            with self.subTest(relative_path=relative_path):
                self.assertTrue((REPO_ROOT / relative_path).exists())

    def test_spec_references_required_data_folders(self):
        spec = (REPO_ROOT / "packaging/pyinstaller/gia-data-extraction.spec").read_text(
            encoding="utf-8"
        )

        for required_fragment in [
            'glob("config/*.example.json")',
            '"config/client_vm", "config/client_vm"',
            '"data_extraction/sql", "data_extraction/sql"',
            '"docs", "docs"',
            '"deployment/scripts", "deployment/scripts"',
            'PACKAGE_NAME = "GiaDataExtraction"',
            'EXE_NAME = "gia-data-extraction"',
        ]:
            with self.subTest(required_fragment=required_fragment):
                self.assertIn(required_fragment, spec)

        self.assertNotIn("instantclient", spec.lower())

    def test_build_script_and_spec_agree_on_output_names(self):
        spec = (REPO_ROOT / "packaging/pyinstaller/gia-data-extraction.spec").read_text(
            encoding="utf-8"
        )
        build_script = (REPO_ROOT / "packaging/pyinstaller/build_windows.ps1").read_text(
            encoding="utf-8"
        )

        spec_package_name = re.search(r'PACKAGE_NAME\s*=\s*"([^"]+)"', spec)
        spec_exe_name = re.search(r'EXE_NAME\s*=\s*"([^"]+)"', spec)
        script_package_name = re.search(r'\$PackageName\s*=\s*"([^"]+)"', build_script)
        script_exe_name = re.search(r'\$ExeName\s*=\s*"([^"]+)"', build_script)

        self.assertIsNotNone(spec_package_name)
        self.assertIsNotNone(spec_exe_name)
        self.assertIsNotNone(script_package_name)
        self.assertIsNotNone(script_exe_name)
        self.assertEqual(script_package_name.group(1), spec_package_name.group(1))
        self.assertEqual(script_exe_name.group(1), f"{spec_exe_name.group(1)}.exe")
        self.assertIn("Join-Path $ResolvedDistPath $PackageName", build_script)

    def test_packaging_dependency_is_build_only(self):
        runtime_requirements = (REPO_ROOT / "requirements.txt").read_text(
            encoding="utf-8"
        )
        packaging_requirements = (REPO_ROOT / "requirements-packaging.txt").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("pyinstaller", runtime_requirements.lower())
        self.assertIn("pyinstaller", packaging_requirements.lower())

    def test_runtime_entry_point_imports(self):
        entrypoint_path = REPO_ROOT / "packaging/pyinstaller/gia_data_extraction_entry.py"
        spec = importlib.util.spec_from_file_location(
            "gia_data_extraction_entry",
            entrypoint_path,
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        self.assertTrue(callable(module.main))

    def test_cli_help_path_works_in_development_mode(self):
        result = subprocess.run(
            [sys.executable, "-m", "data_extraction.run_extraction", "--help"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Run GIA data extraction", result.stdout)

    def test_deployment_scripts_do_not_contain_real_secrets_or_client_paths(self):
        scripts = list((REPO_ROOT / "deployment/scripts").glob("*.ps1"))
        self.assertTrue(scripts)

        forbidden_fragments = [
            "password123",
            "actual-password",
            "actual-secret",
            "real-hostname",
            "real-service-name",
            "real-tns-alias",
            "C:\\Oracle\\",
        ]
        for script_path in scripts:
            content = script_path.read_text(encoding="utf-8", errors="ignore")
            for fragment in forbidden_fragments:
                with self.subTest(script=script_path.name, fragment=fragment):
                    self.assertNotIn(fragment, content)

    def test_target_schema_has_no_working_tree_diff(self):
        result = subprocess.run(
            ["git", "diff", "--", "data_extraction/models/target_schema.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()

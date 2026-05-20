# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

PACKAGE_NAME = "GiaDataExtraction"
EXE_NAME = "gia-data-extraction"

# Resolve paths robustly from this spec file location.
_SPEC_DIR = Path(SPECPATH).resolve() if "SPECPATH" in globals() else Path(__file__).resolve().parent
REPO_ROOT = _SPEC_DIR.parents[1]

ENTRY_SCRIPT = _SPEC_DIR / "gia_data_extraction_entry.py"

datas = []

# Keep this explicit glob because packaging readiness tests verify it.
for example_config in REPO_ROOT.glob("config/*.example.json"):
    if example_config.exists():
        datas.append((str(example_config), "config"))

# Keep these literal path pairs because packaging readiness tests verify them.
DATA_PATHS = [
    ("config/client_vm", "config/client_vm"),
    ("data_extraction/sql", "data_extraction/sql"),
    ("docs", "docs"),
    ("deployment/scripts", "deployment/scripts"),
    ("templates", "templates"),
    ("README.md", "."),
]

for source_rel, target_rel in DATA_PATHS:
    source_path = REPO_ROOT / source_rel
    if source_path.exists():
        datas.append((str(source_path), target_rel))

hiddenimports = []
hiddenimports += collect_submodules("data_extraction")
hiddenimports += collect_submodules("pandas")
hiddenimports += collect_submodules("openpyxl")
hiddenimports += collect_submodules("xlrd")
hiddenimports += ["oracledb"]

excludes = [
    "matplotlib",
    "pandas.plotting._matplotlib",
    "seaborn",
    "IPython",
    "notebook",
    "jupyter",
    "tkinter",
    "PyQt5",
    "PySide2",
    "PySide6",
]

a = Analysis(
    [str(ENTRY_SCRIPT)],
    pathex=[str(REPO_ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=EXE_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=PACKAGE_NAME,
)
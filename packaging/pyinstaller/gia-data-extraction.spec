# -*- mode: python ; coding: utf-8 -*-
"""Folder-based PyInstaller build for GIA Data Extraction.

This spec intentionally does not bundle Oracle Client 19c. Client IT installs
and maintains Oracle Client on the VM; the packaged app must be validated there
for thick-mode discovery.
"""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata
from glob import glob


block_cipher = None
PACKAGE_NAME = "GiaDataExtraction"
EXE_NAME = "gia-data-extraction"

datas = [(path, "config") for path in glob("config/*.example.json")]
datas += [
    ("config/client_vm", "config/client_vm"),
    ("data_extraction/sql", "data_extraction/sql"),
    ("docs", "docs"),
    ("deployment/scripts", "deployment/scripts"),
]

datas += collect_data_files("openpyxl")
datas += collect_data_files("xlrd")
datas += copy_metadata("pandas")
datas += copy_metadata("SQLAlchemy")
datas += copy_metadata("openpyxl")
datas += copy_metadata("xlrd")
datas += copy_metadata("oracledb")

hiddenimports = []
hiddenimports += collect_submodules("pandas")
hiddenimports += collect_submodules("openpyxl")
hiddenimports += collect_submodules("xlrd")
hiddenimports += collect_submodules("sqlalchemy")
hiddenimports += collect_submodules("oracledb")

a = Analysis(
    ["packaging/pyinstaller/gia_data_extraction_entry.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tests"],
    noarchive=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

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
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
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

# PyInstaller Packaging

This folder contains the Windows packaging setup for the GIA Data Extraction
layer. The client VM should run the packaged executable/folder and should not
require Python, pytest, or development libraries.

## Build Prerequisites

On the development/build machine:

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py -m pip install -r requirements-packaging.txt
```

If `python` is available instead of `py`, the same commands can use `python`.

## Build Command

From the repository root:

```powershell
.\packaging\pyinstaller\build_windows.ps1
```

The script runs PyInstaller with:

```powershell
pyinstaller --clean --noconfirm --distpath dist --workpath build packaging/pyinstaller/gia-data-extraction.spec
```

## Output Layout

The build produces a folder-based distribution:

```text
dist/GiaDataExtraction/
  gia-data-extraction.exe
  config/
  data_extraction/sql/
  docs/
  deployment/scripts/
  logs/
  logs/run_summaries/
  rejected_records/
  data/
  exports/manual_files/
```

## Included Data

The spec includes:

- config templates
- SQL templates
- documentation
- deployment PowerShell scripts
- package data/metadata needed by pandas, openpyxl, xlrd, SQLAlchemy, and oracledb

## Not Bundled

Do not bundle:

- Oracle Client 19c
- Passwordsafe itself
- real config values
- real credentials
- client data
- pytest or development-only dependencies

Oracle Client 19c is installed and maintained by client IT on the VM. Windows
packaging must validate that the packaged executable can locate the installed
Oracle Client 19c when thick mode is configured.

SQLCipher native dependency packaging must also be validated on Windows.

## Smoke Test

After building:

```powershell
.\dist\GiaDataExtraction\gia-data-extraction.exe --help
.\deployment\scripts\smoke_test_packaged_app.ps1 -InstallDir .\dist\GiaDataExtraction
```

Manual-file and admin-export checks are opt-in because they require safe sample
files or a configured local test DB:

```powershell
.\deployment\scripts\smoke_test_packaged_app.ps1 -InstallDir .\dist\GiaDataExtraction -RunManualFiles -RunAdminExport
```

## Client VM Validation Still Required

- Oracle Client 19c thick-mode discovery
- SQLCipher native loading
- Passwordsafe command retrieval
- ORION/Flexcube connectivity
- HRIS token retrieval

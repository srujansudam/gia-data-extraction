# GIA Data Extraction Layer

Independent extraction layer for the Internal Fraud Data Analytics solution.

This repo extracts data from ORION, Flexcube, HRIS, and Excel exports, transforms it to the agreed EY target schema, and loads it into a SQLite/SQLCipher database consumed by the analytics tool.

This repo does not contain:
- fraud scenario logic
- trigger generation
- UI
- Power BI reports
- real credentials
- real client data

## Target schema

The target schema is defined in:

data_extraction/models/target_schema.py

## Key rule

dormant_account is historical. Do not upsert by account_number.

## Development setup

Local development expects Python, pytest, and development dependencies to be installed on the development machine.

Windows setup:

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py -m pip install -r requirements-dev.txt
py -m pytest
```

If Python is available as `python` instead of `py`, use the same commands with `python`.

## Client VM deployment

The client VM should not require Python, pytest, or development libraries.

Production deployment should eventually be a packaged executable or packaged folder, for example:

```powershell
gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD
```

or:

```powershell
dist\gia-data-extraction\gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD
```

The packaged build should bundle the Python runtime, runtime libraries, SQL files, config templates, and documentation/runbook. SQLCipher and Oracle driver packaging will need Windows validation before production release.

## Manual file ingestion

Manual Excel/CSV ingestion is documented in:

```text
docs/manual_file_ingestion.md
```

Example config is provided under `config/`, and header-only templates are documented under `docs/` and committed as `.csv.template` files under `templates/manual_files/`. Real source files and client data must never be committed.

## Orchestrated extraction runs

Extraction orchestration is documented in:

```text
docs/extraction_orchestration.md
```

Dry-run examples:

```powershell
python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD --jobs-config config/extraction_jobs.example.json --dry-run
```

```powershell
python -m data_extraction.run_extraction --mode backfill --from-date YYYY-MM-DD --to-date YYYY-MM-DD --jobs-config config/extraction_jobs.example.json --tables customer_data,account_data --dry-run
```

```powershell
python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD --jobs-config config/extraction_jobs.example.json --sources orion --dry-run
```

## Retention policy

The local Internal Audit SQLite/SQLCipher database is intended to retain data for up to 2 years. Retention cleanup is config-driven and disabled by default in the example policy:

```text
config/retention_policy.example.json
```

Dry-run retention:

```powershell
python -m data_extraction.run_extraction admin apply-retention --retention-config config/retention_policy.example.json --as-of-date YYYY-MM-DD --dry-run
```

Apply retention:

```powershell
python -m data_extraction.run_extraction admin apply-retention --retention-config config/retention_policy.example.json --as-of-date YYYY-MM-DD
```

Retention only evaluates tables explicitly listed with reliable date columns. Transaction/history tables such as `transaction_data`, `dormant_account`, `credit_cards`, `exchange_rate`, `enquiry`, `eom_book_balance`, and `logs` are eligible. Master/reference/current-state tables such as `customer_data`, `account_data`, `users`, `loans`, and manual reference tables are not purged by default.

`VACUUM` is optional and disabled by default because it can be expensive on large or encrypted databases.

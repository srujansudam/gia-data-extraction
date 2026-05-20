# GIA Data Extraction Layer

## Project purpose

This is an independent data extraction layer for the Internal Fraud Data Analytics solution.

It must not implement the fraud analytics app, scenario logic, trigger generation, UI, or Power BI reporting.

Its only responsibility is to extract source data from ORION, Flexcube, HRIS, and Excel exports, transform it to the existing EY target data model, and load it into the target SQLite/SQLCipher database.

## Architecture context

The wider solution has separate layers:
1. Data Extraction
2. Data Processing
3. Audit Analytics App
4. Reporting and Visualizations

This repo is only for layer 1, Data Extraction.

The target database is SQLite on the client VM, secured/encrypted at rest. The source systems are:
- Flexcube Oracle
- ORION Oracle
- HRIS through API secret
- Lotus Notes/manual data through Excel for now

Lotus Notes must be modular because it may later change to Java CORBA or a new database.

## Hard constraints

- Do not redesign the data model.
- Do not add new target tables unless explicitly instructed.
- Do not rename target columns.
- The target schema is defined in data_extraction/models/target_schema.py.
- The extraction output must match the existing analytics tool schema exactly.
- Build only the extraction layer.
- Do not implement scenario logic.
- Do not generate triggers.
- Do not build UI.
- Do not integrate Power BI.
- Do not store real credentials in config files.
- Production credentials will come from Passwordsafe inside the VM.
- Use placeholder/environment-variable credential provider abstractions for now.
- No real client data should be committed.
- No Excel exports, CSVs, SQLite DBs, logs, rejected records, or secrets should be committed.
- The client VM should not require Python installation.
- The client VM should not require pytest or development libraries.
- Final deployment should be a packaged executable or packaged distributable folder.
- Runtime dependencies should be bundle-friendly.
- Keep SQLCipher/pysqlcipher modular because Windows DLL packaging may need validation.
- Prefer Oracle connectivity that is easier to package, ideally python-oracledb thin mode later.
- Avoid requiring Oracle Instant Client unless absolutely necessary.

## Target database

Target DB:
- SQLite
- SQLCipher/pysqlcipher support required for encryption at rest
- DB encryption key must not be stored in config files
- Use a separate DB connection factory instead of relying on any old DatabaseHandler class

## Extraction modes

The extraction layer must support:
- Initial 2-year backfill
- Daily incremental extraction

CLI should eventually support:

python -m data_extraction.run_extraction --mode backfill --from-date YYYY-MM-DD --to-date YYYY-MM-DD

python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD

python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD --tables customer_data,account_data

python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD --dry-run

Production deployment should eventually support packaged execution without a Python install, for example:

gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD

or:

dist/gia-data-extraction/gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD

The packaged build should eventually bundle the Python runtime, runtime libraries, required database/driver dependencies where feasible, SQL files, config templates, and documentation/runbook.

## Dormant account rule

dormant_account is a history/snapshot table.

Do not upsert dormant_account by account_number.

The same account_number must be allowed across multiple dates.

For reruns on the same snapshot date, either:
- delete and reload that snapshot date, or
- deduplicate by account_number + snapshot date

## Load order

Use dependency-aware load order:

1. customer_data
2. account_data
3. users
4. office_accounts
5. allowed_third_party
6. third_party_access
7. related_parties
8. loans
9. legal_rulings
10. dormant_account
11. transaction_data
12. credit_cards
13. exchange_rate
14. enquiry
15. eom_book_balance

## Expected package structure

data_extraction/
  models/
  connectors/
  credentials/
  transforms/
  loaders/
  validation/
  config/
  sql/
  run_extraction.py

tests/

docs/

## Implementation expectations

- Build modular connector abstractions for Oracle, HRIS API, and Excel.
- Keep Lotus Notes Excel-based for now.
- Keep Oracle queries separate in SQL files or isolated query functions.
- Source SQL should alias columns exactly to target schema column names.
- Validate required columns before loading.
- Add row count logging.
- Add rejected-record logging.
- Add dry-run mode.
- Add tests using mocked pandas DataFrames.
- Tests must not require real Oracle, HRIS, Passwordsafe, or real client data.

## First implementation phase only

For the first Codex task, implement only:
- repo scaffold
- config loader
- logging setup
- credential provider abstraction
- SQLCipher-compatible DB connection factory
- CLI runner skeleton
- basic tests

Do not implement real source queries yet.

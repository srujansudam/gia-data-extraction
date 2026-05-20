# Extraction Orchestration

Phase 5 adds orchestration for one scheduled extraction batch per run. A run coordinates multiple source-grouped, table-level jobs and loads into the local SQLite/SQLCipher target database.

This repo still does not implement scenario logic, trigger generation, final production SQL, HRIS, Java CORBA, or real source connectivity.

## One Scheduled Run

The intended production pattern is one scheduled extraction run per day. Inside that single run, the orchestrator plans and executes table-level jobs grouped by source system.

Example daily structure:

- ORION group: `customer_data`, `account_data`, `transaction_data`, `loans`, `eom_book_balance`, `related_parties`, `third_party_access`
- Flexcube group: `dormant_account`, `credit_cards`, `exchange_rate`, `enquiry`
- Manual files group: `users`, `office_accounts`, `allowed_third_party`, `legal_rulings`, `related_parties` if configured

Scenarios should later run only against the local target database, not against ORION, Flexcube, HRIS, or manual source files.

## Jobs Config

Example config:

```text
config/extraction_jobs.example.json
```

Each job can define:

- `job_name`
- `enabled`
- `source_name`
- `source_type`
- `source_group`
- `target_table`
- `sql_template_path`
- `manual_source_name`
- `parameters`
- `date_parameter_mapping`
- `depends_on`
- `chunking`
- `allow_backfill`
- `allow_daily`

The load strategy is not configured here. It comes from the Phase 2 table registry.

For SQL-backed jobs, `target_table` is the EY target table. It is not a source table name. SQL templates must output aliases matching EY target columns so the downstream validation and loading framework can treat all sources consistently.

## Planning

The planner filters jobs by:

- `enabled`
- run mode
- selected tables
- selected sources or source groups

It then sorts jobs by dependency-aware target load order and declared dependencies, and groups jobs by `source_group` for reporting.

## Daily And Backfill Modes

Daily mode uses:

- `run_date`
- `from_date` equal to `run_date`
- `to_date` equal to `run_date`
- datetime boundaries from start of `run_date` to start of the next day

Backfill mode uses configured `from_date` and `to_date`. Chunking config is parsed for future use, but actual chunk splitting is not implemented yet.

Manual file mode does not require a source date window unless a future config explicitly needs one.

## Selection

Run only selected tables:

```powershell
python -m data_extraction.run_extraction --mode backfill --from-date YYYY-MM-DD --to-date YYYY-MM-DD --jobs-config config/extraction_jobs.example.json --tables customer_data,account_data --dry-run
```

Run only selected source group:

```powershell
python -m data_extraction.run_extraction --mode daily --run-date YYYY-MM-DD --jobs-config config/extraction_jobs.example.json --sources orion --dry-run
```

## Run Summaries

Each orchestrated run writes a JSON summary under:

```text
logs/run_summaries/
```

The summary includes run ID, mode, timestamps, planned/succeeded/failed job counts, row counts, skipped jobs, and dry-run status.

## Failure Handling

Failures are captured in the run summary. The default is fail-fast. Use `--fail-fast false` to continue after a failed job.

No retry logic is implemented yet.

## Future Connectivity

ORION and Flexcube jobs will later use the Oracle connector and SQL templates. HRIS remains future work. Final SQL validation requires client connectivity, source schema confirmation, and performance testing.

Before any ORION or Flexcube job is enabled, its source-to-target mapping and SQL aliases must be validated with client IT.

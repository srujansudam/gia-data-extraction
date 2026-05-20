# Manual File Ingestion

Manual file ingestion reads configured Excel or CSV exports, maps source columns to the existing EY target schema, validates records with the shared validation framework, and loads valid rows through `load_table`.

This phase is for manual/Lotus Notes style files only. It does not connect to ORION, Flexcube, HRIS, Java CORBA, or any real source SQL.

## Supported Files

- `.csv`
- `.xlsx`
- `.xls` when the required pandas Excel engine is available

Excel does not need to be installed on the machine.

## Config

Manual source config is JSON. The example lives at:

```text
config/manual_sources.example.json
```

Each source entry supports:

- `source_name`
- `target_table`
- `file_path`
- `sheet_name`
- `header_row`
- `column_mappings`
- `default_values`
- `date_format_hints`
- `load_enabled`
- `unexpected_columns`

Use fake paths in templates and documentation. Real source files, client data, exports, rejected records, and logs must not be committed.

Header-only templates are documented in:

```text
docs/manual_file_templates.md
```

Header-only `.csv.template` files also live under:

```text
templates/manual_files/
```

The repository still ignores arbitrary `*.csv` files. To create a usable input file, copy a `.csv.template` file outside the repo or to an ignored local input folder and save it as `.csv`.

## Lotus Notes Exports

The following Lotus Notes Excel exports may be available. Phase 3.1 documents them without creating new target tables.

### BOV Employees

Configured as `lotus_bov_employees` and enabled because there is a clear partial mapping to the existing `users` table:

- `Flexcube Number` -> `user_code`
- `Location` -> `location`

The fields `User Name`, `OBPM Number`, and `Staff Number` are currently unmapped because the target `users` table does not have matching columns.

### Succession & Legal Rulings

Configured as `lotus_succession_legal_rulings` but disabled. It can map:

- `Deceased Customer Code` -> `deceased_customer_code`

It remains incomplete because the target `legal_rulings` table also requires `deceased_account_number` and `ruling_holder_ID`. Do not enable this source until those mappings are confirmed.

### POA Revocation

Documented as `lotus_poa_revocation` and disabled. There is currently no matching EY target table, so no fields are loaded.

### Discrepancies Management

Documented as `lotus_discrepancies_management` and disabled. There is currently no matching EY target table, so no fields are loaded.

### Garnishee Orders

Documented as `lotus_garnishee_orders` and disabled. There is currently no matching EY target table, so no fields are loaded.

Unmapped Lotus Notes fields should be ignored or logged. They must not be forced into the target database.

## Dry Run

```powershell
python -m data_extraction.run_extraction --mode manual-files --config config/manual_sources.example.json --dry-run
```

If Python is available as `py`, the same command can use `py -m`.

Dry-run reads configured files, applies mappings/defaults, validates rows, and writes rejected records if any are invalid. It does not write valid rows to the database.

## Actual Load

```powershell
python -m data_extraction.run_extraction --mode manual-files --config config/manual_sources.example.json
```

Actual loading uses the target database path from extraction config defaults/environment for now and routes all rows through the Phase 2 `load_table` API.

## Rejected Records

Rejected rows are written through the shared rejected-record framework. The manual file path, source name, and target table are included in rejected-record metadata where available.

Default example output:

```text
rejected_records/manual_files/<target_table>_rejected.jsonl
```

Tests use temporary files and directories only.

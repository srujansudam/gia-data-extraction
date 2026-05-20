# Oracle Source Skeleton

Phase 4 adds a reusable Oracle source connector and SQL template framework for future ORION and Flexcube extraction jobs.

This phase does not connect to real ORION or Flexcube, does not include production SQL, and does not use real credentials.

## Connector Approach

The Oracle connector accepts connection settings from JSON config and retrieves credentials through the existing credential provider abstraction. SQL execution uses bind parameters, not string interpolation.

The connector can run in dry-run/mock mode and return configured mock records without importing or connecting to Oracle.

## Thin And Thick Mode

The Oracle driver is `python-oracledb`, installed as the `oracledb` Python package.

The connector supports both:

- thin mode: `thin_mode: true`
- thick mode: `thin_mode: false`

Client IT has confirmed that Oracle Client 19c will be installed on the client VM. Oracle Client 19c is installed and maintained by client IT; it should not be packaged into the extraction executable or distributable folder.

When thick mode is configured, the connector calls `oracledb.init_oracle_client(...)` before creating any Oracle connection. Optional config fields can point python-oracledb at the installed client:

- `oracle_client_lib_dir`
- `oracle_client_config_dir`

Do not hardcode Oracle Client paths in source code or committed config. Use deployment-specific local config or environment-specific files that are not committed.

## Config

Example placeholder config:

```text
config/oracle_sources.example.json
```

The config uses fake hostnames and environment/Passwordsafe-style secret names only. Do not store real usernames, passwords, hostnames, service names, or client details in config files.

Production config may set `thin_mode` to `false` for the client VM. The example includes a disabled thick-mode placeholder with null Oracle Client directories.

## SQL Templates

Placeholder SQL templates live under:

```text
data_extraction/sql/orion/
data_extraction/sql/flexcube/
```

Templates must alias columns exactly to the target schema column names before production use. Current templates are intentionally empty/minimal placeholders and return no rows.

SQL templates output EY target columns, not source schema columns. Source table names and fields may differ substantially from the EY model, and joins across multiple source tables/views may be required. The SQL output aliases are part of the source-to-target contract consumed by validation and `load_table`.

Likely future ownership:

- ORION: `customer_data`, `account_data`, `transaction_data`, `loans`, `eom_book_balance`, `related_parties`, `third_party_access`
- Flexcube: `dormant_account`, `credit_cards`, `exchange_rate`, `enquiry`

The final mapping should remain configurable.

Source-to-target mapping notes live at:

```text
docs/source_to_target_mapping.md
config/source_to_target_mappings.example.json
```

## Date Parameters

Extraction jobs support generated bind parameters for:

- daily mode: `run_date`, `from_date`, `to_date`, `from_datetime`, `to_datetime`
- backfill mode: `from_date`, `to_date`, `from_datetime`, `to_datetime`

Table-specific parameter overrides can be layered on top of the generated window.

## Production Validation

Final SQL validation requires client connectivity, real source schema confirmation, performance testing, and Windows packaging validation. Production SQL must be validated with client IT before enabling jobs. Windows packaging must validate that the packaged executable can locate and use the client-managed Oracle Client 19c installation. None of those validations are part of Phase 4.

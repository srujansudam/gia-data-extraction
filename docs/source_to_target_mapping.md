# Source To Target Mapping

The local SQLite/SQLCipher database uses the EY target data model only. Do not create local mirror tables for ORION, Flexcube, HRIS, Lotus Notes, or any other source system.

Each extraction job should:

1. Query one or more source tables, views, or files.
2. Transform/map source fields.
3. Output records whose keys exactly match EY target table columns.
4. Load those records into the existing target table through `load_table`.

The `target_table` in job config always means the EY target table, not a source table.

## Mapping Status

- `placeholder`: expected target contract is known, but source tables/fields are not confirmed.
- `partial`: some mapping is known, but required fields or business rules need confirmation.
- `confirmed`: source-to-target mapping has been validated with client IT and business owners.

No ORION or Flexcube mappings are confirmed yet.

## ORION Likely Mappings

| EY target table | Target columns | Likely source | Status | Confirmation needed |
|---|---|---|---|---|
| `customer_data` | `customer_code`, `phone_number`, `creation_date`, `identification_number`, `customer_name`, `customer_address`, `age`, `deceased_date`, `dormant` | ORION customer master/views | placeholder | Source object, customer identifier, dormant/deceased fields |
| `account_data` | `account_number`, `account_currency`, `acc_designation`, `customer_code` | ORION account master/customer link | placeholder | Account source, customer linkage, currency/designation fields |
| `transaction_data` | transaction reference/serial/date/channel/user/amount/account/description fields | ORION transaction tables plus joins | placeholder | Incremental date field, unique key, amount sign convention, user/initiator source |
| `loans` | `account_number`, `customer_code`, `product_lvl_6`, `product_lvl_7` | ORION loan/account product data | placeholder | Loan source, product hierarchy, customer linkage |
| `eom_book_balance` | `eom_date`, `customer_code`, `account_number`, `product_lvl_7`, `book_balance` | ORION EOM balance snapshots | placeholder | EOM source, date definition, balance calculation |
| `related_parties` | `user_code`, `customer_code` | ORION relationship source or manual file | placeholder | Authoritative relationship source |
| `third_party_access` | `customer_code`, `account_code` | ORION third-party authority/access source | placeholder | Authority source, active filtering, account/customer linkage |

## Flexcube Likely Mappings

| EY target table | Target columns | Likely source | Status | Confirmation needed |
|---|---|---|---|---|
| `dormant_account` | `account_number`, `date`, `dormant` | Flexcube dormancy/account status source | placeholder | Snapshot date, dormant flag mapping |
| `credit_cards` | `transaction_reference`, `user_code`, `date`, `customer_code`, `branch_code`, `amount`, `credit_card_number` | Flexcube card transaction/application data | placeholder | Card source, transaction reference uniqueness, user/customer linkage |
| `exchange_rate` | `transaction_id`, `customer_code`, `base_currency`, `transaction_type`, `branch`, `amount`, `transaction_currency`, `exchange_rate`, `middle_rate`, `transaction_date` | Flexcube FX transaction/rate tables | placeholder | Buy/sell mapping, rate fields, unique transaction ID |
| `enquiry` | `user_code`, `function_id`, `start_time`, `action_time`, `terminal_id`, `branch_code`, `description`, `action`, `pkvals`, `breadcrumbs`, `error_msg` | Flexcube enquiry/audit logs | placeholder | Audit source, unique key fields, action definitions |

## Manual File Likely Mappings

| EY target table | Likely files | Status | Notes |
|---|---|---|---|
| `users` | manual users, Lotus BOV Employees | partial | BOV Employees maps `Flexcube Number` -> `user_code`, `Location` -> `location`; name/OBPM/staff number are unmapped |
| `office_accounts` | manual office accounts | partial | Header-only template exists |
| `allowed_third_party` | manual allowed third party | partial | Header-only template exists |
| `legal_rulings` | manual legal rulings, Lotus Succession & Legal rulings | partial | Lotus Succession only maps `Deceased Customer Code`; required `deceased_account_number` and `ruling_holder_ID` need confirmation |
| `related_parties` | manual related parties | partial | May overlap with ORION if authoritative relationship source is confirmed |

## Disabled Lotus Notes Sources Without Current Target Mapping

These source files are documented but not loaded because there is no matching EY target table:

- POA Revocation
- Discrepancies Management
- Garnishee Orders

Unmapped source fields must be ignored or logged. They must not be forced into the target database.

## Machine-Readable Metadata

The example metadata lives at:

```text
config/source_to_target_mappings.example.json
```

It defines expected output columns and required confirmations per EY target table. Production jobs should not be enabled until their mapping status is confirmed or explicitly accepted as partial for manual-file use.


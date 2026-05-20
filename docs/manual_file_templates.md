# Manual File Header Templates

These are header-only templates for manual files. Matching `.csv.template` files are committed under `templates/manual_files/`.

The repository intentionally ignores arbitrary `.csv` files to prevent accidental client data commits. Keep committed templates header-only.

## users

```csv
User Code,Customer Code,ID Card Number,Account Number,Departure Date,Departure Details,Location
```

## office_accounts

```csv
Office Account Number,Customer Code
```

## allowed_third_party

```csv
Customer Code,Account Code,Reason
```

## legal_rulings

```csv
Deceased Customer Code,Deceased Account Number,Ruling Holder ID
```

## related_parties

```csv
User Code,Customer Code
```

## third_party_access

```csv
Customer Code,Account Code
```

## lotus_poa_revocation

```csv
Date of Circulation,Reference Number,Instructions Received From,Given By,ID / Passport Number (Given By),Customer Code (Given By),Given To,Details of POA
```

Status: disabled. No current EY target table mapping.

## lotus_discrepancies_management

```csv
Date,Amount,Net Amount,Classification,Gravity,Fraud Suspicion,Authorisation
```

Status: disabled. No current EY target table mapping.

## lotus_garnishee_orders

```csv
Debtor's Name,ID Card Number,Address,Amount,Vide,Garnishee Order Number,Reference Number,Date Issued,Creditor's Details,Valid To,Judicial Letter,Reply to Judicial Letter,Status,Currency Indicator (LM / EUR)
```

Status: disabled. No current EY target table mapping.

## lotus_bov_employees

```csv
User Name,OBPM Number,Flexcube Number,Location,Staff Number
```

Status: enabled in the example config with `Flexcube Number` mapped to `user_code` and `Location` mapped to `location`.

## lotus_succession_legal_rulings

```csv
ID Card No,Ref No,Deceased Customer Code,Date of Death,Notary,Address
```

Status: disabled. `Deceased Customer Code` can map to `deceased_customer_code`, but `deceased_account_number` and `ruling_holder_ID` are still required by the target schema and need confirmed mappings.

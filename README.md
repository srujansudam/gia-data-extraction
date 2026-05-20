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
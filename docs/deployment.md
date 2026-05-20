# Deployment Runbook

Production deployment should be a packaged executable or packaged distributable folder. The client VM should not require Python, pytest, or development libraries.

Conceptual package layout:

```text
GiaDataExtraction/
  gia-data-extraction.exe
  config/
  sql/
  docs/
  scripts/
  logs/
  rejected_records/
  data/
```

Oracle Client 19c will be installed and maintained by client IT on the VM. Do not package Oracle Client 19c into the executable. SQLCipher native dependency packaging must be validated on Windows.

## VM Deployment Checklist

1. Copy the packaged `GiaDataExtraction/` folder to the client VM.
2. Run `deployment/scripts/setup_client_vm_folders.ps1` after replacing placeholder paths.
3. Confirm Oracle Client 19c is installed by client IT.
4. Configure Oracle thick mode paths or TNS config in local VM config if required.
5. Configure Passwordsafe command/script access.
6. Add secret references only, never secret values:
   - SQLCipher DB encryption key
   - ORION service account username
   - ORION service account password
   - Flexcube service account username
   - Flexcube service account password
   - HRIS API token
7. Configure SQLCipher DB path and key reference.
8. Configure HRIS token reference. HRIS connector implementation is future work.
9. Configure ORION/Flexcube source aliases and jobs after client IT validates SQL mappings.
10. Run `deployment/scripts/validate_runtime_config.ps1`.
11. Run a manual-files dry-run if manual files are configured.
12. Run a daily extraction dry-run.
13. Check file logs first.
14. Check DB logs if the target DB opens.
15. Export admin logs:

```powershell
gia-data-extraction.exe admin export-logs --from-date YYYY-MM-DD --to-date YYYY-MM-DD --output logs_export.csv
```

16. Scheduling will be configured later after connectivity, SQL, and packaging validation.

## Expected Commands

Daily dry-run:

```powershell
gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD --config config/settings.json --jobs-config config/extraction_jobs.json --dry-run
```

Daily load:

```powershell
gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD --config config/settings.json --jobs-config config/extraction_jobs.json
```

Admin log export:

```powershell
gia-data-extraction.exe admin export-logs --config config/settings.json --from-date YYYY-MM-DD --to-date YYYY-MM-DD --output logs/logs_export.csv
```

## Configuration Templates

Client VM templates are under:

```text
config/client_vm/
```

PowerShell script templates are under:

```text
deployment/scripts/
```

All templates use placeholders only. Do not commit real credentials, hostnames, TNS aliases, service names, Oracle Client paths, or client data.

## Packaging Notes

Packaging guidance lives under:

```text
packaging/pyinstaller/
```

The packaged executable must be tested on Windows to confirm:

- it can locate Oracle Client 19c in thick mode
- SQLCipher native dependencies are available
- config, SQL templates, docs, and scripts are included
- pytest and development dependencies are not required


# PyInstaller Packaging Placeholder

The final production package should not require Python on the client VM.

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

Oracle Client 19c is installed and maintained by client IT on the VM. Do not package Oracle Client 19c into the executable. Windows packaging must validate that the packaged executable can locate the installed Oracle Client 19c when thick mode is configured.

SQLCipher native dependency packaging must also be validated on Windows.

Dev dependencies such as pytest must not be required on the client VM.


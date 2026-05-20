# Deployment Placeholder

Final production deployment should be a packaged executable or packaged distributable folder. The client VM should not require Python, pytest, or development libraries to be installed.

Expected future invocation examples:

```powershell
gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD
```

```powershell
dist\gia-data-extraction\gia-data-extraction.exe --mode daily --run-date YYYY-MM-DD
```

Packaging will likely use PyInstaller or an equivalent tool later. The final package should include:

- executable entry point
- bundled Python runtime
- runtime Python libraries
- required database and driver dependencies where feasible
- SQL files
- config templates
- documentation/runbook

SQLCipher and Oracle driver packaging need Windows validation before production deployment. Keep SQLCipher/pysqlcipher modular because DLL packaging may need extra handling. Prefer Oracle connectivity that is easier to package, ideally `python-oracledb` thin mode later, and avoid requiring Oracle Instant Client unless absolutely necessary.

No packaging build is implemented in Phase 1.1.


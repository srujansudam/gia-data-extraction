# Packaging

Packaging scripts live under `packaging/pyinstaller/`.

Do not assume Python is installed on the client VM. The final deployment should
produce a packaged executable or distributable folder that bundles the Python
runtime, runtime dependencies, SQL files, config templates, scripts, and runbook.

Use `requirements-packaging.txt` for build-only dependencies. Do not install
PyInstaller or pytest on the client VM.

Oracle Client 19c is not bundled. SQLCipher and Oracle driver packaging must be
validated on Windows before production use.

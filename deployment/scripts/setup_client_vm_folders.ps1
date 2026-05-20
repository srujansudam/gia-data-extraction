param(
    [string]$InstallDir = "<INSTALL_DIR>"
)

$folders = @(
    "config",
    "logs",
    "logs/run_summaries",
    "rejected_records",
    "data",
    "manual_input"
)

foreach ($folder in $folders) {
    New-Item -ItemType Directory -Force -Path (Join-Path $InstallDir $folder) | Out-Null
}

Write-Host "Created/verified GIA Data Extraction folders under $InstallDir"


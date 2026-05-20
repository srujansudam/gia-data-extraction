param(
    [string]$InstallDir = ".",
    [string]$SettingsPath = "",
    [string]$JobsConfigPath = "config/extraction_jobs.example.json",
    [string]$ManualSourcesConfigPath = "config/manual_sources.example.json",
    [string]$LogExportPath = "logs/logs_export_smoke.csv",
    [switch]$RunManualFiles,
    [switch]$RunAdminExport
)

$ErrorActionPreference = "Stop"

$ExePath = Join-Path $InstallDir "gia-data-extraction.exe"
if (-not (Test-Path $ExePath)) {
    throw "Executable not found: $ExePath"
}

Write-Host "Running executable help smoke test..."
& $ExePath --help

if ($SettingsPath -and (Test-Path $SettingsPath)) {
    Write-Host "Running config validation..."
    & (Join-Path $InstallDir "deployment/scripts/validate_runtime_config.ps1") -SettingsPath $SettingsPath
}

Write-Host "Running daily dry-run smoke test..."
& $ExePath --mode daily --run-date 2026-05-20 --jobs-config $JobsConfigPath --dry-run

if ($RunManualFiles) {
    Write-Host "Running manual-files dry-run smoke test. Use only with sample/template inputs."
    & $ExePath --mode manual-files --config $ManualSourcesConfigPath --dry-run
}

if ($RunAdminExport) {
    Write-Host "Running admin log export smoke test. This requires a configured local test DB."
    & $ExePath admin export-logs --from-date 2026-05-20 --to-date 2026-05-20 --output $LogExportPath
}

Write-Host "Packaged application smoke test completed."

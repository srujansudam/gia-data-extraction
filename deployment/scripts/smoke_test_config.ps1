param(
    [string]$ExePath = "<INSTALL_DIR>/gia-data-extraction.exe",
    [string]$SettingsPath = "<INSTALL_DIR>/config/settings.json",
    [string]$JobsConfigPath = "<INSTALL_DIR>/config/extraction_jobs.json"
)

& $ExePath --mode daily --run-date 2099-01-01 --config $SettingsPath --jobs-config $JobsConfigPath --dry-run
Write-Host "Dry-run smoke test completed. Check logs and run_summaries."


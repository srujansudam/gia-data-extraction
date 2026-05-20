param(
    [string]$ExePath = "<INSTALL_DIR>/gia-data-extraction.exe",
    [string]$SettingsPath = "<INSTALL_DIR>/config/settings.json",
    [string]$FromDate,
    [string]$ToDate,
    [string]$Output = "<INSTALL_DIR>/logs/logs_export.csv"
)

& $ExePath admin export-logs --config $SettingsPath --from-date $FromDate --to-date $ToDate --output $Output
Write-Host "Exported logs to $Output"


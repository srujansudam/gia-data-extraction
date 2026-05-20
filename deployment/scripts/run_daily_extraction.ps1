param(
    [string]$ExePath = "<INSTALL_DIR>/gia-data-extraction.exe",
    [string]$SettingsPath = "<INSTALL_DIR>/config/settings.json",
    [string]$JobsConfigPath = "<INSTALL_DIR>/config/extraction_jobs.json",
    [string]$RunDate = (Get-Date -Format "yyyy-MM-dd")
)

& $ExePath --mode daily --run-date $RunDate --config $SettingsPath --jobs-config $JobsConfigPath


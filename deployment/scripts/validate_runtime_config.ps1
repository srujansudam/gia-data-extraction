param(
    [string]$InstallDir = "<INSTALL_DIR>",
    [string]$SettingsPath = "<INSTALL_DIR>/config/settings.json"
)

if (-not (Test-Path $SettingsPath)) {
    throw "Missing settings config: $SettingsPath"
}

Write-Host "Settings config found: $SettingsPath"
Write-Host "If Oracle thick mode is enabled, confirm Oracle Client 19c lib/config directories exist in local VM config."
Write-Host "Do not print secret values in this script."


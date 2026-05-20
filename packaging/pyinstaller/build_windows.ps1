param(
    [string]$SpecPath = "packaging/pyinstaller/gia-data-extraction.spec",
    [string]$DistPath = "dist",
    [string]$BuildPath = "build"
)

$ErrorActionPreference = "Stop"

Write-Host "Cleaning previous PyInstaller build output..."
if (Test-Path $BuildPath) {
    Remove-Item -Recurse -Force $BuildPath
}
if (Test-Path (Join-Path $DistPath "GiaDataExtraction")) {
    Remove-Item -Recurse -Force (Join-Path $DistPath "GiaDataExtraction")
}

Write-Host "Building folder distribution with PyInstaller..."
pyinstaller --clean --noconfirm --distpath $DistPath --workpath $BuildPath $SpecPath

$PackageDir = Join-Path $DistPath "GiaDataExtraction"
if (-not (Test-Path $PackageDir)) {
    throw "Expected package folder was not created: $PackageDir"
}

$runtimeFolders = @(
    "logs",
    "logs/run_summaries",
    "rejected_records",
    "data",
    "exports/manual_files"
)

foreach ($folder in $runtimeFolders) {
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir $folder) | Out-Null
}

Write-Host "Package created at $PackageDir"
Write-Host "Oracle Client 19c is not bundled. Validate thick mode on the client VM."

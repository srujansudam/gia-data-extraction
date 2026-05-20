param(
    [string]$SpecPath = "packaging/pyinstaller/gia-data-extraction.spec",
    [string]$DistPath = "dist",
    [string]$BuildPath = "build"
)

$ErrorActionPreference = "Stop"

$PackageName = "GiaDataExtraction"
$ExeName = "gia-data-extraction.exe"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$ResolvedSpecPath = Join-Path $RepoRoot $SpecPath
$ResolvedDistPath = Join-Path $RepoRoot $DistPath
$ResolvedBuildPath = Join-Path $RepoRoot $BuildPath
$PackageDir = Join-Path $ResolvedDistPath $PackageName
$ExePath = Join-Path $PackageDir $ExeName

if (-not (Test-Path $ResolvedSpecPath)) {
    throw "PyInstaller spec file not found: $ResolvedSpecPath"
}

Write-Host "Cleaning previous PyInstaller build output..."
if (Test-Path $ResolvedBuildPath) {
    Remove-Item -Recurse -Force $ResolvedBuildPath
}
if (Test-Path $PackageDir) {
    Remove-Item -Recurse -Force $PackageDir
}

Write-Host "Building folder distribution with PyInstaller..."
Push-Location $RepoRoot
try {
    pyinstaller --clean --noconfirm --distpath $ResolvedDistPath --workpath $ResolvedBuildPath $ResolvedSpecPath
}
finally {
    Pop-Location
}

if (-not (Test-Path $PackageDir)) {
    throw "Expected package folder was not created: $PackageDir"
}
if (-not (Test-Path $ExePath)) {
    throw "Expected executable was not created: $ExePath"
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
Write-Host "Executable created at $ExePath"
Write-Host "Oracle Client 19c is not bundled. Validate thick mode on the client VM."

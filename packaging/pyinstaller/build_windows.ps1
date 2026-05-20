$ErrorActionPreference = "Stop"

$PackageName = "GiaDataExtraction"
$ExeName = "gia-data-extraction.exe"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir "..\..")
$SpecFile = Join-Path $ScriptDir "gia-data-extraction.spec"

$DistDir = Join-Path $RepoRoot "dist"
$BuildDir = Join-Path $RepoRoot "build"

Write-Host "Repo root: $RepoRoot"
Write-Host "Spec file: $SpecFile"

Push-Location $RepoRoot

try {
    Write-Host "Cleaning previous PyInstaller build output..."
    Remove-Item $DistDir -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item $BuildDir -Recurse -Force -ErrorAction SilentlyContinue

    New-Item -ItemType Directory -Force -Path $DistDir | Out-Null
    New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null

    $ResolvedDistPath = (Resolve-Path $DistDir).Path
    $ResolvedBuildPath = (Resolve-Path $BuildDir).Path
    $PackageDir = Join-Path $ResolvedDistPath $PackageName
    $ExePath = Join-Path $PackageDir $ExeName

    Write-Host "Building folder distribution with PyInstaller..."
    python -m PyInstaller --clean --noconfirm --distpath $ResolvedDistPath --workpath $ResolvedBuildPath $SpecFile

    if (-not (Test-Path $PackageDir)) {
        Write-Host "Contents of dist folder:"
        Get-ChildItem $ResolvedDistPath -Force -ErrorAction SilentlyContinue
        throw "Expected package folder was not created: $PackageDir"
    }

    if (-not (Test-Path $ExePath)) {
        Write-Host "Contents of package folder:"
        Get-ChildItem $PackageDir -Force -ErrorAction SilentlyContinue
        throw "Expected executable was not created: $ExePath"
    }

    Write-Host "Creating runtime folders..."
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "logs") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "logs\run_summaries") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "rejected_records") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "data") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "exports\manual_files") | Out-Null

    Write-Host "Copying external editable package assets..."

    $AssetCopies = @(
        @{ Source = Join-Path $RepoRoot "config"; Target = Join-Path $PackageDir "config" },
        @{ Source = Join-Path $RepoRoot "docs"; Target = Join-Path $PackageDir "docs" },
        @{ Source = Join-Path $RepoRoot "deployment"; Target = Join-Path $PackageDir "deployment" },
        @{ Source = Join-Path $RepoRoot "templates"; Target = Join-Path $PackageDir "templates" },
        @{ Source = Join-Path $RepoRoot "data_extraction\sql"; Target = Join-Path $PackageDir "data_extraction\sql" }
    )

    foreach ($Asset in $AssetCopies) {
        if (Test-Path $Asset.Source) {
            $Parent = Split-Path -Parent $Asset.Target
            New-Item -ItemType Directory -Force -Path $Parent | Out-Null
            Copy-Item $Asset.Source $Asset.Target -Recurse -Force
            Write-Host "Copied $($Asset.Source) -> $($Asset.Target)"
        }
    }

    Write-Host ""
    Write-Host "Build completed successfully."
    Write-Host "Package folder: $PackageDir"
    Write-Host "Executable: $ExePath"
}
finally {
    Pop-Location
}
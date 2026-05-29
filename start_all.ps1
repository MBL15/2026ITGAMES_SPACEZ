Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "ERROR: .venv not found. Run: .\install.ps1"
    exit 1
}
if (-not (Test-Path ".env")) {
    Write-Host "ERROR: .env not found. Run: copy .env.example .env"
    exit 1
}

Write-Host "Checking credentials..."
& $py scripts\preflight.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Starting bot + web..."
& $py run_all.py

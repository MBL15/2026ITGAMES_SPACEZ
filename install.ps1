Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== TrueConf bot: install ==="

if (Get-Command py -ErrorAction SilentlyContinue) {
    try { py -3.12 -m venv .venv } catch { py -3 -m venv .venv }
} else {
    python -m venv .venv
}

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Failed to create .venv" }

& $py -m pip install -U pip
& $py -m pip install -r requirements.txt

if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }

Write-Host "Done. Run: .\start_all.ps1"

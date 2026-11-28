# Installation complète (à lancer une seule fois) : environnement Python, modèles de traduction, site web.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw "uv introuvable (https://docs.astral.sh/uv/)" }
if (-not (Test-Path ".venv")) { uv venv .venv --python 3.12 }
uv pip install -p .venv\Scripts\python.exe -r requirements.txt
Push-Location web; npm install --no-audit --no-fund; npm run build; Pop-Location
& .venv\Scripts\python.exe -m collector.run --trigger installation
Write-Host "Installation terminée. Lancez Lancer_PhD_Immuno.bat" -ForegroundColor Green

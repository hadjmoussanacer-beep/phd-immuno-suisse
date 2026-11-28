# Publie le projet sur GitHub (dépôt PUBLIC) et active la collecte horaire + GitHub Pages.
# Prérequis : GitHub CLI installé (winget install GitHub.cli) et connecté (gh auth login).
param([string]$Repo = "phd-immuno-suisse")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") + ";" + $env:Path
$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }
if (-not (Test-Path $gh)) { throw "GitHub CLI introuvable : winget install GitHub.cli puis gh auth login" }
& $gh auth status | Out-Null
& $gh auth setup-git | Out-Null
$user = (& $gh api user --jq .login).Trim()
Write-Host "Compte GitHub : $user"

if (-not (Test-Path ".git")) { git init -q -b main }
git add -A
git -c user.name="$user" -c user.email="$user@users.noreply.github.com" commit -qm "PhD Immuno Suisse : plateforme de veille" 2>$null
$ErrorActionPreference = "Continue"
& $gh repo view "$user/$Repo" --json name 2>$null | Out-Null
$exists = ($LASTEXITCODE -eq 0)
if (-not $exists) {
  & $gh repo create "$user/$Repo" --public --description "Veille automatisée des doctorats en immunologie en Suisse" --source . --remote origin --push
} else {
  if (-not (git remote | Select-String origin)) { git remote add origin "https://github.com/$user/$Repo.git" }
  git push -u origin main
}

# Base existante -> branche data (conserve l'historique et les dates de première détection)
$tmp = Join-Path $env:TEMP "phd-data-$(Get-Random)"
New-Item -ItemType Directory $tmp | Out-Null
Copy-Item data\phd_immuno.sqlite $tmp
Push-Location $tmp
git init -q -b data; git add phd_immuno.sqlite
git -c user.name="$user" -c user.email="$user@users.noreply.github.com" commit -qm "Base initiale"
git push -fq "https://github.com/$user/$Repo.git" data:data
Pop-Location
Remove-Item -Recurse -Force $tmp

# GitHub Pages alimenté par GitHub Actions
& $gh api -X POST "repos/$user/$Repo/pages" -f build_type=workflow 2>$null
& $gh api -X PUT "repos/$user/$Repo/pages" -f build_type=workflow 2>$null
& $gh variable set SITE_URL --repo "$user/$Repo" --body "https://$user.github.io/$Repo/"
& $gh workflow run collecte.yml --repo "$user/$Repo"
Write-Host "`nDépôt : https://github.com/$user/$Repo" -ForegroundColor Green
Write-Host "Site  : https://$user.github.io/$Repo/  (disponible après la première exécution, ~10 min)" -ForegroundColor Green
Write-Host "Étape suivante : scripts\Configurer_En_Ligne.ps1 (Supabase : comptes, synchronisation, notifications push)"

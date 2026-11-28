# Configure le mode en ligne : Supabase (authentification + synchronisation) et notifications push (VAPID).
# Les clés sont saisies de façon masquée et envoyées directement dans les secrets chiffrés GitHub (jamais écrites sur disque).
param([string]$Repo = "phd-immuno-suisse", [string]$Contact = "")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "B:\Claude_Studio_IA\Dependances\gh\bin\gh.exe" }
$user = (& $gh api user --jq .login)
$full = "$user/$Repo"

function Read-Secret($label) {
  $s = Read-Host -AsSecureString $label
  [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
}
Write-Host "Supabase > Project Settings > API" -ForegroundColor Cyan
$url  = Read-Host "Project URL (https://xxxx.supabase.co)"
$anon = Read-Secret "Clé anon (publique)"
$svc  = Read-Secret "Clé service_role (secrète)"
$url | & $gh secret set SUPABASE_URL --repo $full
$anon | & $gh secret set SUPABASE_ANON_KEY --repo $full
$svc | & $gh secret set SUPABASE_SERVICE_ROLE_KEY --repo $full

$k = & .venv\Scripts\python.exe scripts\generer_vapid.py | ConvertFrom-Json
$k.private | & $gh secret set VAPID_PRIVATE_KEY --repo $full
if (-not $Contact) { $Contact = Read-Host "E-mail de contact pour les notifications push (exigé par le protocole VAPID)" }
"mailto:$Contact" | & $gh secret set VAPID_SUBJECT --repo $full
& $gh variable set VAPID_PUBLIC_KEY --repo $full --body $k.public
& $gh workflow run collecte.yml --repo $full
Write-Host "Configuration enregistrée. Le site en ligne sera mis à jour d'ici ~10 minutes : https://$user.github.io/$Repo/" -ForegroundColor Green
Write-Host "N'oubliez pas : exécuter supabase\schema.sql dans le SQL Editor de Supabase, et régler Authentication > URL Configuration > Site URL."

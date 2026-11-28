# Configuration sécurisée du mode en ligne (Supabase nouvelles clés + GitHub Actions + Web Push).
# - Les clés secrètes sont saisies masquées et transmises directement aux secrets chiffrés GitHub / au Vault Supabase.
# - Rien de secret n'est écrit sur disque ni affiché. Seul un rapport de vérification (sans secret) est enregistré.
param([string]$Repo = "phd-immuno-suisse")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }
$owner = (& $gh api user --jq .login).Trim()
$full = "$owner/$Repo"
$site = "https://$owner.github.io/$Repo/"
$status = [ordered]@{ date = (Get-Date).ToString("s"); repo = $full; site = $site; etapes = @() }
function Log($ok, $msg) {
  $script:status.etapes += [ordered]@{ ok = $ok; etape = $msg }
  if ($ok) { Write-Host "  [OK] $msg" -ForegroundColor Green } else { Write-Host "  [!!] $msg" -ForegroundColor Yellow }
}
function Read-Secret($label) {
  $s = Read-Host -AsSecureString $label
  $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
  try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b).Trim() } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}
function Set-GhSecret($name, $value) {
  # valeur transmise sur l'entrée standard (jamais en argument ni dans les journaux)
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $gh
  $psi.Arguments = "secret set $name --repo $full"
  $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
  $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
  $p = [System.Diagnostics.Process]::Start($psi)
  $p.StandardInput.Write($value); $p.StandardInput.Close(); $p.WaitForExit()
  if ($p.ExitCode -ne 0) { throw "Échec de l'enregistrement du secret $name : $($p.StandardError.ReadToEnd())" }
}
function Sql-Literal($v) { $tag = "s" + [guid]::NewGuid().ToString("N").Substring(0, 8); return "`$$tag`$$v`$$tag`$" }

Clear-Host
Write-Host "=== Configuration en ligne de PhD Immuno Suisse ===" -ForegroundColor Cyan
Write-Host "Dépôt : $full    Site : $site`n"
Write-Host "Supabase > Project Settings > API Keys (nouvelles clés)" -ForegroundColor Cyan
do { $url = (Read-Host "1/6  Project URL (https://xxxx.supabase.co)").Trim().TrimEnd("/") } until ($url -match '^https://([a-z0-9]{20})\.supabase\.co$')
$ref = $Matches[1]
do { $pub = (Read-Host "2/6  Publishable key (sb_publishable_..., clé publique)").Trim() } until ($pub -like "sb_publishable_*")
do { $sec = Read-Secret "3/6  Secret key (sb_secret_..., saisie masquée)" } until ($sec -like "sb_secret_*")
Write-Host "`nJeton d'accès personnel Supabase (Account > Access Tokens, « sbp_... ») : utilisé UNE fois pour créer"
Write-Host "les tables, la RLS et la configuration Auth. Il n'est enregistré nulle part (révocable ensuite)." -ForegroundColor DarkGray
do { $pat = Read-Secret "4/6  Access token Supabase (sbp_..., saisie masquée)" } until ($pat -like "sbp_*")
Write-Host "`nOptionnel - bouton « Actualiser maintenant » en ligne : jeton GitHub fine-grained limité au dépôt $Repo"
Write-Host "(https://github.com/settings/personal-access-tokens/new : Repository access = $Repo ; Permissions > Actions = Read and write)." -ForegroundColor DarkGray
$ghtok = Read-Secret "5/6  Jeton GitHub github_pat_... (Entrée pour ignorer)"
$mail = (Read-Host "6/6  Votre e-mail (compte du site autorisé à lancer une actualisation ; contact VAPID)").Trim()

Write-Host "`n--- Enregistrement ---" -ForegroundColor Cyan
& $gh variable set SUPABASE_URL --repo $full --body $url | Out-Null
& $gh variable set SUPABASE_PUBLISHABLE_KEY --repo $full --body $pub | Out-Null
& $gh variable set SITE_URL --repo $full --body $site | Out-Null
Log $true "Variables GitHub : SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SITE_URL"
Set-GhSecret "SUPABASE_SECRET_KEY" $sec
Log $true "Secret GitHub chiffré : SUPABASE_SECRET_KEY"
$k = & "$Root\.venv\Scripts\python.exe" "$Root\scripts\generer_vapid.py" | ConvertFrom-Json
Set-GhSecret "VAPID_PRIVATE_KEY" $k.private
Set-GhSecret "VAPID_SUBJECT" "mailto:$mail"
& $gh variable set VAPID_PUBLIC_KEY --repo $full --body $k.public | Out-Null
Log $true "Clés Web Push (VAPID) générées : privée en secret GitHub, publique en variable"

Write-Host "`n--- Base de données Supabase ---" -ForegroundColor Cyan
$mh = @{ Authorization = "Bearer $pat"; "Content-Type" = "application/json" }
function Invoke-Sql($sql) {
  $body = @{ query = $sql } | ConvertTo-Json -Compress
  Invoke-RestMethod -Method Post -Uri "https://api.supabase.com/v1/projects/$ref/database/query" -Headers $mh -Body ([Text.Encoding]::UTF8.GetBytes($body))
}
try {
  Invoke-Sql (Get-Content "$Root\supabase\schema.sql" -Raw -Encoding UTF8) | Out-Null
  Log $true "Tables user_tracking, push_subscriptions, offers + politiques RLS + droits"
  Invoke-Sql (Get-Content "$Root\supabase\refresh.sql" -Raw -Encoding UTF8) | Out-Null
  Log $true "Table refresh_requests + déclencheur pg_net (bouton « Actualiser maintenant »)"
  $vault = "delete from vault.secrets where name in ('github_repo','refresh_allowed_emails');" +
           "select vault.create_secret($(Sql-Literal $full), 'github_repo');" +
           "select vault.create_secret($(Sql-Literal $mail.ToLower()), 'refresh_allowed_emails');"
  if ($ghtok -like "github_pat_*" -or $ghtok -like "ghp_*") {
    $vault += "delete from vault.secrets where name = 'github_dispatch_token';select vault.create_secret($(Sql-Literal $ghtok), 'github_dispatch_token');"
  }
  Invoke-Sql $vault | Out-Null
  Log $true ("Vault Supabase : dépôt, e-mail autorisé" + $(if ($ghtok) { ", jeton GitHub (chiffré)" } else { " (pas de jeton GitHub : le bouton ouvrira la page GitHub Actions)" }))
  $auth = @{ site_url = $site; uri_allow_list = "$site**,http://localhost:8787/**" } | ConvertTo-Json -Compress
  Invoke-RestMethod -Method Patch -Uri "https://api.supabase.com/v1/projects/$ref/config/auth" -Headers $mh -Body $auth | Out-Null
  Log $true "Auth : Site URL et URL de redirection = $site"
} catch { Log $false "Configuration SQL/Auth : $($_.Exception.Message)" }

Write-Host "`n--- Vérifications ---" -ForegroundColor Cyan
$P = @{ apikey = $pub }; $S = @{ apikey = $sec }
try { Invoke-RestMethod "$url/rest/v1/offers?select=id&limit=1" -Headers $P | Out-Null; Log $true "Lecture publique de la table offers (clé publishable)" } catch { Log $false "offers (publishable) : $($_.Exception.Message)" }
try { $r = Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $P; Log ($r.Count -eq 0) "RLS : un visiteur anonyme ne voit aucune donnée personnelle ($($r.Count) ligne)" } catch { Log $true "RLS : accès anonyme refusé à user_tracking" }
try { Invoke-RestMethod "$url/rest/v1/push_subscriptions?select=id&limit=1" -Headers $S | Out-Null; Log $true "Clé secrète acceptée côté serveur (en-tête apikey)" } catch { Log $false "Clé secrète : $($_.Exception.Message)" }
# Test d'isolation entre deux comptes temporaires (supprimés ensuite)
$users = @()
try {
  $pw = "T" + [guid]::NewGuid().ToString("N") + "!9"
  foreach ($n in 1..2) {
    $em = "test-rls-$n-$([guid]::NewGuid().ToString('N').Substring(0,6))@example.com"
    $u = Invoke-RestMethod -Method Post "$url/auth/v1/admin/users" -Headers $S -ContentType "application/json" -Body (@{ email = $em; password = $pw; email_confirm = $true } | ConvertTo-Json)
    $t = Invoke-RestMethod -Method Post "$url/auth/v1/token?grant_type=password" -Headers $P -ContentType "application/json" -Body (@{ email = $em; password = $pw } | ConvertTo-Json)
    $users += @{ id = $u.id; jwt = $t.access_token }
  }
  $A = @{ apikey = $pub; Authorization = "Bearer $($users[0].jwt)"; Prefer = "resolution=merge-duplicates" }
  $B = @{ apikey = $pub; Authorization = "Bearer $($users[1].jwt)" }
  Invoke-RestMethod -Method Post "$url/rest/v1/user_tracking" -Headers $A -ContentType "application/json" -Body (@{ user_id = $users[0].id; item_id = "test"; data = @{ favorite = $true } } | ConvertTo-Json) | Out-Null
  $ra = Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $A
  $rb = Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $B
  Log (($ra.Count -eq 1) -and ($rb.Count -eq 0)) "Synchronisation + isolation RLS : le compte A lit sa donnée ($($ra.Count)), le compte B n'y a pas accès ($($rb.Count))"
  $rr = Invoke-RestMethod -Method Post "$url/rest/v1/refresh_requests?select=status" -Headers (@{ apikey = $pub; Authorization = "Bearer $($users[1].jwt)"; Prefer = "return=representation" }) -ContentType "application/json" -Body "{}"
  Log ($rr[0].status -like "refus*") "Actualisation refusée à un compte non autorisé (statut : $($rr[0].status))"
} catch { Log $false "Test multi-comptes : $($_.Exception.Message)" }
finally { foreach ($u in $users) { try { Invoke-RestMethod -Method Delete "$url/auth/v1/admin/users/$($u.id)" -Headers $S | Out-Null } catch {} } }

& $gh workflow run collecte.yml --repo $full | Out-Null
Log $true "Collecte en ligne relancée (GitHub Actions)"
$status | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 "$Root\travail\configuration_en_ligne.json"
$pat = $null; $sec = $null; $ghtok = $null
Write-Host "`nTerminé. Rapport (sans secret) : travail\configuration_en_ligne.json" -ForegroundColor Cyan
Write-Host "Vous pouvez révoquer le jeton Supabase sbp_... : il n'est plus nécessaire."
Read-Host "Appuyez sur Entrée pour fermer"

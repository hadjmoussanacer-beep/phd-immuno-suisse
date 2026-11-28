# Configuration sécurisée du mode en ligne (Supabase nouvelles clés + GitHub Actions + Web Push).
# - Les clés secrètes sont saisies masquées et transmises directement aux secrets chiffrés GitHub / au Vault Supabase.
# - Rien de secret n'est écrit sur disque ni affiché. Un journal SANS secret est conservé dans travail\.
param([string]$Repo = "phd-immuno-suisse")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
New-Item -ItemType Directory -Force "$Root\travail" | Out-Null
Start-Transcript -Path "$Root\travail\configuration_en_ligne.log" -Force | Out-Null
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }
$status = [ordered]@{ date = (Get-Date).ToString("s"); etapes = New-Object System.Collections.ArrayList }
function Log($ok, $msg) {
  [void]$script:status.etapes.Add([ordered]@{ ok = $ok; etape = $msg })
  if ($ok) { Write-Host "  [OK] $msg" -ForegroundColor Green } else { Write-Host "  [!!] $msg" -ForegroundColor Yellow }
}
function Read-Secret($label) {
  $s = Read-Host -AsSecureString $label
  $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
  try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b).Trim() } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}
function Set-GhSecret($name, $value) {
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $gh; $psi.Arguments = "secret set $name --repo $full"
  $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
  $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
  $p = [System.Diagnostics.Process]::Start($psi)
  $p.StandardInput.Write($value); $p.StandardInput.Close(); $p.WaitForExit()
  if ($p.ExitCode -ne 0) { throw "Échec de l'enregistrement du secret $name" }
}
function Sql-Literal($v) { $tag = "s" + [guid]::NewGuid().ToString("N").Substring(0, 8); return "`$$tag`$$v`$$tag`$" }

try {
  $owner = (& $gh api user --jq .login).Trim()
  $full = "$owner/$Repo"; $site = "https://$owner.github.io/$Repo/"
  $status.repo = $full; $status.site = $site
  Clear-Host
  Write-Host "=== Configuration en ligne de PhD Immuno Suisse ===" -ForegroundColor Cyan
  Write-Host "Dépôt : $full    Site : $site`n"

  # --- 1. Clés Supabase (déjà enregistrées ?) ----------------------------------------------------
  $vars = @{}
  (& $gh variable list --repo $full --json name,value | ConvertFrom-Json) | ForEach-Object { $vars[$_.name] = $_.value }
  $url = $vars["SUPABASE_URL"]; $pub = $vars["SUPABASE_PUBLISHABLE_KEY"]
  $redo = "n"
  if ($url -and $pub) {
    Write-Host "Clés Supabase déjà enregistrées dans GitHub : $url" -ForegroundColor DarkGray
    $redo = (Read-Host "Les ressaisir ? (o/N)").Trim().ToLower()
  }
  if (-not ($url -and $pub) -or $redo -eq "o") {
    do { $url = (Read-Host "Project URL (https://xxxx.supabase.co)").Trim().TrimEnd("/") } until ($url -match '^https://[a-z0-9]{20}\.supabase\.co$')
    do { $pub = (Read-Host "Publishable key (sb_publishable_..., clé publique)").Trim() } until ($pub -like "sb_publishable_*")
    do { $sec = Read-Secret "Secret key (sb_secret_..., saisie masquée)" } until ($sec -like "sb_secret_*")
    & $gh variable set SUPABASE_URL --repo $full --body $url | Out-Null
    & $gh variable set SUPABASE_PUBLISHABLE_KEY --repo $full --body $pub | Out-Null
    & $gh variable set SITE_URL --repo $full --body $site | Out-Null
    Set-GhSecret "SUPABASE_SECRET_KEY" $sec
    Log $true "Clés Supabase enregistrées (secret chiffré GitHub : SUPABASE_SECRET_KEY)"
  } else {
    $sec = Read-Secret "Secret key (sb_secret_..., masquée) - pour les tests d'isolation ; Entrée pour ignorer"
  }
  $null = $url -match '^https://([a-z0-9]{20})\.supabase\.co$'; $ref = $Matches[1]
  $mail = (Read-Host "Votre e-mail (seul compte autorisé à lancer « Actualiser maintenant » ; contact VAPID)").Trim()
  if (-not $vars["VAPID_PUBLIC_KEY"]) {
    $k = & "$Root\.venv\Scripts\python.exe" "$Root\scripts\generer_vapid.py" | ConvertFrom-Json
    Set-GhSecret "VAPID_PRIVATE_KEY" $k.private
    & $gh variable set VAPID_PUBLIC_KEY --repo $full --body $k.public | Out-Null
  }
  Set-GhSecret "VAPID_SUBJECT" "mailto:$mail"
  Log $true "Clés Web Push (VAPID) en place"

  # --- 2. Base de données : tables, RLS, déclencheur, Vault ---------------------------------------
  Write-Host "`n--- Base de données Supabase ---" -ForegroundColor Cyan
  Write-Host "Jeton d'accès personnel Supabase (supabase.com > avatar > Account preferences > Access Tokens > Generate)." -ForegroundColor DarkGray
  Write-Host "Utilisé une seule fois, jamais enregistré. Entrée = méthode manuelle (copier-coller dans l'éditeur SQL)." -ForegroundColor DarkGray
  $pat = Read-Secret "Jeton sbp_... (masqué)"
  Write-Host "`nFacultatif - bouton « Actualiser maintenant » en ligne : jeton GitHub fine-grained limité au dépôt $Repo" -ForegroundColor DarkGray
  Write-Host "(https://github.com/settings/personal-access-tokens/new : Repository access = Only select = $Repo ; Permissions > Actions = Read and write)" -ForegroundColor DarkGray
  $ghtok = Read-Secret "Jeton github_pat_... (masqué ; Entrée pour ignorer)"
  $sqlVault = "delete from vault.secrets where name in ('github_repo','refresh_allowed_emails');" +
              "select vault.create_secret($(Sql-Literal $full), 'github_repo');" +
              "select vault.create_secret($(Sql-Literal $mail.ToLower()), 'refresh_allowed_emails');"
  if ($ghtok -like "github_pat_*") {
    $sqlVault += "delete from vault.secrets where name = 'github_dispatch_token';select vault.create_secret($(Sql-Literal $ghtok), 'github_dispatch_token');"
  }
  $sqlAll = (Get-Content "$Root\supabase\schema.sql" -Raw -Encoding UTF8) + "`n" + (Get-Content "$Root\supabase\refresh.sql" -Raw -Encoding UTF8) + "`n" + $sqlVault
  if ($pat -like "sbp_*") {
    $mh = @{ Authorization = "Bearer $pat" }
    $body = @{ query = $sqlAll } | ConvertTo-Json -Compress
    Invoke-RestMethod -Method Post -Uri "https://api.supabase.com/v1/projects/$ref/database/query" -Headers $mh -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body)) | Out-Null
    Log $true "Tables, politiques RLS, droits, déclencheur pg_net et secrets Vault créés"
    $auth = @{ site_url = $site; uri_allow_list = "$site**,http://localhost:8787/**" } | ConvertTo-Json -Compress
    Invoke-RestMethod -Method Patch -Uri "https://api.supabase.com/v1/projects/$ref/config/auth" -Headers $mh -ContentType "application/json" -Body $auth | Out-Null
    Log $true "Auth : Site URL / redirections = $site"
  } else {
    Set-Clipboard -Value $sqlAll
    Start-Process "https://supabase.com/dashboard/project/$ref/sql/new"
    Write-Host "`nLe script SQL complet est dans le presse-papiers. Dans l'éditeur SQL qui vient de s'ouvrir :" -ForegroundColor Cyan
    Write-Host "  Ctrl+V puis « Run ». Puis Authentication > URL Configuration : Site URL = $site"
    Read-Host "Appuyez sur Entrée une fois le SQL exécuté"
    Set-Clipboard -Value " "
    Log $true "SQL exécuté manuellement dans l'éditeur Supabase (presse-papiers vidé)"
  }
  $pat = $null; $ghtok = $null; $sqlVault = $null; $sqlAll = $null

  # --- 3. Vérifications ----------------------------------------------------------------------------
  Write-Host "`n--- Vérifications ---" -ForegroundColor Cyan
  $P = @{ apikey = $pub }
  try { Invoke-RestMethod "$url/rest/v1/offers?select=id&limit=1" -Headers $P | Out-Null; Log $true "Table offers lisible publiquement (clé publishable)" } catch { Log $false "offers : $($_.Exception.Message)" }
  try { $r = @(Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $P); Log ($r.Count -eq 0) "RLS : un visiteur anonyme ne voit aucune donnée personnelle" } catch { Log $true "RLS : accès anonyme refusé à user_tracking" }
  if ($sec -like "sb_secret_*") {
    $S = @{ apikey = $sec }
    try { Invoke-RestMethod "$url/rest/v1/push_subscriptions?select=id&limit=1" -Headers $S | Out-Null; Log $true "Clé secrète acceptée côté serveur (en-tête apikey)" } catch { Log $false "Clé secrète : $($_.Exception.Message)" }
    $users = @()
    try {
      $pw = "T" + [guid]::NewGuid().ToString("N") + "!9"
      foreach ($n in 1..2) {
        $em = "test-rls-$n-$([guid]::NewGuid().ToString('N').Substring(0,6))@example.com"
        $u = Invoke-RestMethod -Method Post "$url/auth/v1/admin/users" -Headers $S -ContentType "application/json" -Body (@{ email = $em; password = $pw; email_confirm = $true } | ConvertTo-Json)
        $t = Invoke-RestMethod -Method Post "$url/auth/v1/token?grant_type=password" -Headers $P -ContentType "application/json" -Body (@{ email = $em; password = $pw } | ConvertTo-Json)
        $users += @{ id = $u.id; jwt = $t.access_token }
      }
      $A = @{ apikey = $pub; Authorization = "Bearer $($users[0].jwt)" }
      $B = @{ apikey = $pub; Authorization = "Bearer $($users[1].jwt)" }
      Invoke-RestMethod -Method Post "$url/rest/v1/user_tracking" -Headers $A -ContentType "application/json" -Body (@{ user_id = $users[0].id; item_id = "test"; data = @{ favorite = $true } } | ConvertTo-Json) | Out-Null
      $ra = @(Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $A)
      $rb = @(Invoke-RestMethod "$url/rest/v1/user_tracking?select=item_id" -Headers $B)
      Log (($ra.Count -eq 1) -and ($rb.Count -eq 0)) "Synchronisation + isolation RLS : compte A voit sa donnée ($($ra.Count)), compte B rien ($($rb.Count))"
      $B["Prefer"] = "return=representation"
      $rr = @(Invoke-RestMethod -Method Post "$url/rest/v1/refresh_requests?select=status" -Headers $B -ContentType "application/json" -Body "{}")
      Log ($rr[0].status -like "refus*") "Actualisation refusée à un compte non autorisé (statut : $($rr[0].status))"
    } catch { Log $false "Test multi-comptes : $($_.Exception.Message)" }
    finally { foreach ($u in $users) { try { Invoke-RestMethod -Method Delete "$url/auth/v1/admin/users/$($u.id)" -Headers $S | Out-Null } catch {} } }
  }
  $sec = $null
  & $gh workflow run collecte.yml --repo $full | Out-Null
  Log $true "Collecte en ligne relancée (GitHub Actions)"
} catch {
  Log $false "Erreur : $($_.Exception.Message)"
} finally {
  $status | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 "$Root\travail\configuration_en_ligne.json"
  Stop-Transcript | Out-Null
  Write-Host "`nRapport (sans secret) : travail\configuration_en_ligne.json" -ForegroundColor Cyan
  Read-Host "Appuyez sur Entrée pour fermer"
}

# Installe les tâches planifiées Windows de PhD Immuno Suisse (utilisateur courant, sans droits administrateur) :
#  1. PhD-Immuno-Collecte : collecte toutes les heures (+ à l'ouverture de session) ; rattrapage si le PC était éteint.
#  2. PhD-Immuno-Serveur  : démarre le site local http://localhost:8787 à l'ouverture de session.
# Désinstallation : scripts\Desinstaller_Taches_Windows.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py   = Join-Path $Root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $Py)) { throw "Environnement Python introuvable : $Py (lancer d'abord scripts\Installer.ps1)" }
$User = "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)
$principal = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Limited

# 1) collecte horaire
# si le dépôt GitHub est configuré, la collecte du PC alimente aussi la base en ligne (branche data)
$remote = (git -C $Root remote get-url origin 2>$null)
$sync = ""
if ($remote -match "github\.com[/:]([^/]+/[^/.]+)") { $sync = " --sync-github $($Matches[1])" }
$a1 = New-ScheduledTaskAction -Execute $Py -Argument "-m collector.run --trigger planifie$sync" -WorkingDirectory $Root
$t1 = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 1)
$t1b = New-ScheduledTaskTrigger -AtLogOn -User $User
$t1b.Delay = "PT3M"
Register-ScheduledTask -TaskName "PhD-Immuno-Collecte" -Description "Veille horaire des doctorats en immunologie en Suisse" `
  -Action $a1 -Trigger @($t1, $t1b) -Settings $settings -Principal $principal -Force | Out-Null

# 2) serveur web local au démarrage de session
$a2 = New-ScheduledTaskAction -Execute $Py -Argument "server.py --port 8787" -WorkingDirectory $Root
$t2 = New-ScheduledTaskTrigger -AtLogOn -User $User
$s2 = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "PhD-Immuno-Serveur" -Description "Site local PhD Immuno Suisse (http://localhost:8787)" `
  -Action $a2 -Trigger $t2 -Settings $s2 -Principal $principal -Force | Out-Null

Start-ScheduledTask -TaskName "PhD-Immuno-Serveur"
Write-Host "Tâches installées :" -ForegroundColor Green
Get-ScheduledTask -TaskName "PhD-Immuno-*" | Select-Object TaskName, State | Format-Table -AutoSize

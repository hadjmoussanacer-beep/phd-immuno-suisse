Get-ScheduledTask -TaskName "PhD-Immuno-*" -ErrorAction SilentlyContinue | ForEach-Object {
  Stop-ScheduledTask -TaskName $_.TaskName -ErrorAction SilentlyContinue
  Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false
  Write-Host "Supprimée : $($_.TaskName)"
}

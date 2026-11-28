@echo off
chcp 65001 >nul
title PhD Immuno Suisse
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Environnement non installe : lancement de scripts\Installer.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Installer.ps1 || pause
)
if not exist "web\dist\index.html" ( pushd web & call npm run build & popd )
rem Demarre le serveur local s'il ne tourne pas deja
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8787/api/status -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
  start "" /min ".venv\Scripts\pythonw.exe" server.py --port 8787
  timeout /t 2 /nobreak >nul
)
start "" http://localhost:8787/
echo Site ouvert : http://localhost:8787/
echo Pour l'actualisation automatique au demarrage de Windows : scripts\Installer_Taches_Windows.ps1
timeout /t 4 >nul

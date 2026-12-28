@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".\report14.py" (
  cd /d ".." || exit /b 1
) else (
  cd /d "..\..\work\P14-20261228-1615" || exit /b 1
)
set "SR_PROJECT=%CD%"
for %%D in ("..\..") do set "KLROOT=%%~fD"
set "SR_LAB=%KLROOT%\scratch\P14-20261228-1615"
set "SR_EVIDENCE=%KLROOT%\evidence\P14-20261228-1615"
set "TEMP=%SR_LAB%"
set "TMP=%SR_LAB%"
set "WRANGLER_SEND_METRICS=false"
set "WRANGLER_LOG_PATH=%SR_LAB%\wrangler.log"
set "XDG_CONFIG_HOME=%SR_LAB%\xdg"
set "npm_config_cache=%SR_LAB%\npm"
set "npm_config_update_notifier=false"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%SR_PROJECT%;%SR_PROJECT%\tools;%KLROOT%\private\P11-Publisher\sdk;%KLROOT%\private\P12-20261228-1511\KhietLabs Shift Review\runtime\lib"
set "NODE_PATH=%KLROOT%\scratch\P13-20261228-1532\cf\node_modules"
python.exe -B tools\report14.py --open
pause

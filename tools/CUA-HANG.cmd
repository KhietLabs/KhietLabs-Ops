@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
set "SR_PROJECT=%CD%"
set "SR_PRIVATE=%CD%\.private"
set "SR_LAB=%SR_PRIVATE%\scratch"
set "SR_EVIDENCE=%SR_PRIVATE%\evidence"
if not exist "%SR_LAB%" mkdir "%SR_LAB%"
if not exist "%SR_EVIDENCE%" mkdir "%SR_EVIDENCE%"
set "TEMP=%SR_LAB%"
set "TMP=%SR_LAB%"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%;%CD%\tools;%SR_PRIVATE%\sdk;%SR_PRIVATE%\runtime\lib"
chcp 65001 >nul
set "NODE_PATH=%SR_PRIVATE%\cloudflare\cf\node_modules"
if exist "%SR_PRIVATE%\runtime\python.exe" (
  "%SR_PRIVATE%\runtime\python.exe" -B tools\owner20.py
) else (
  python.exe -B tools\owner20.py
)
if errorlevel 1 pause

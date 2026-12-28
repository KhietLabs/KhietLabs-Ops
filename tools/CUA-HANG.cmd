@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
for %%i in ("%CD%\..\..") do set "KL_ROOT=%%~fi"
for %%i in ("%CD%") do set "KL_NAME=%%~nxi"
set "SR_PROJECT=%CD%"
set "SR_LAB=%KL_ROOT%\scratch\%KL_NAME%"
set "SR_EVIDENCE=%KL_ROOT%\evidence\%KL_NAME%"
if not exist "%SR_LAB%" exit /b 1
set "TEMP=%SR_LAB%"
set "TMP=%SR_LAB%"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%;%CD%\tools;%KL_ROOT%\private\P11-Publisher\sdk;%KL_ROOT%\private\P12-20261228-1511\KhietLabs Shift Review\runtime\lib"
chcp 65001 >nul
set "NODE_PATH=%KL_ROOT%\scratch\P13-20261228-1532\cf\node_modules"
python.exe -B tools\owner20.py
if errorlevel 1 pause

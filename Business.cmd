@echo off
setlocal
cd /d "%~dp0" || exit /b 1
echo KhietLabs Ops Business 11.0 - Windows x64
echo Verifying release signature and package files...
"runtime\python.exe" -B -m shiftops.verify_install
if errorlevel 1 goto failed
echo Press Ctrl+C here to stop. Keep local data private.
if exist "local\fleet.json" (
  "runtime\python.exe" -B -m shiftops.server --business organization.json --store local\business.db --fleet local\fleet.json
) else (
  "runtime\python.exe" -B -m shiftops.server --business organization.json --store local\business.db
)
if errorlevel 1 goto failed
exit /b 0
:failed
echo If already running, use local\MO-KHIETLABS.html. Check HUONG-DAN.md for recovery steps.
pause
exit /b 1

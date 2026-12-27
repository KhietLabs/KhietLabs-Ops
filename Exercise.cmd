@echo off
setlocal
cd /d "%~dp0"
echo KhietLabs Ops P8 - three simulated stations on loopback. Press Ctrl+C to stop.
if exist "runtime\python.exe" (
  "runtime\python.exe" -B -m shiftops.server --lab-network --store local\exercise.db
) else (
  python -B -m shiftops.server --lab-network --store local\exercise.db
)
if errorlevel 1 pause
endlocal

@echo off
setlocal
cd /d "%~dp0"
title KhietLabs Ops - Shift Review
echo KhietLabs Ops - Shift Review
echo Local session. Press Ctrl+C in this window to stop.
if exist "runtime\python.exe" (
  "runtime\python.exe" -B -m shiftops.server
) else (
  python -B -m shiftops.server
)
if errorlevel 1 pause
endlocal

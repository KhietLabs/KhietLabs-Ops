@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist local\sources.json (
  echo Configure local\sources.json from examples\sources.json. See docs\P5.md.
  exit /b 2
)
runtime\python.exe -B -m shiftops.capture
exit /b %ERRORLEVEL%

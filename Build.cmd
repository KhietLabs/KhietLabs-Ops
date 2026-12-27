@echo off
setlocal
cd /d "%~dp0ui"
call npm.cmd ci --no-fund --no-audit --ignore-scripts --prefer-offline
if errorlevel 1 exit /b 1
call npm.cmd run build
exit /b %errorlevel%

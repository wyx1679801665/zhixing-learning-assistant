@echo off
cd /d "%~dp0"
if not exist "%~dp0scripts\start.ps1" goto failed
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" -OpenBrowser
if errorlevel 1 goto failed
echo Completed. See RUNNING.md for the next step.
pause
exit /b 0
:failed
echo Failed. Keep the error message above for troubleshooting.
pause
exit /b 1

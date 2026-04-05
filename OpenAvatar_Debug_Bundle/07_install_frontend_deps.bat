@echo off
setlocal
cd /d "%~dp0"
call "%~dp0scripts\run_pwsh.bat" -File "%~dp0scripts\DebugBundle.ps1" -Action install-frontend
set "EXITCODE=%ERRORLEVEL%"
echo.
pause
exit /b %EXITCODE%

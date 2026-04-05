@echo off
setlocal
set "PWSH_EXE=%ProgramFiles%\PowerShell\7\pwsh.exe"
if exist "%PWSH_EXE%" goto run
set "PWSH_EXE=pwsh"

:run
"%PWSH_EXE%" -NoLogo -NoProfile -ExecutionPolicy Bypass %*
exit /b %ERRORLEVEL%

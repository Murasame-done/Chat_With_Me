@echo off
setlocal
cd /d "%~dp0"

set "OPENAVATAR_SSH_PASSWORD=%OPENAVATAR_SSH_PASSWORD%"
if not defined OPENAVATAR_SSH_PASSWORD set "OPENAVATAR_SSH_PASSWORD=Ss54vzZn+EOG"

set "PWSH_EXE=%ProgramFiles%\PowerShell\7\pwsh.exe"
if not exist "%PWSH_EXE%" set "PWSH_EXE=pwsh"

echo [OpenAvatar] Starting AutoDL services and local debug tunnel...
echo [OpenAvatar] Repo: %CD%
echo.

"%PWSH_EXE%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0ops\local\start-local-debug.ps1" -SshPassword "%OPENAVATAR_SSH_PASSWORD%" -SyncRemoteOps -RestartRemote
set "EXITCODE=%ERRORLEVEL%"

if not "%EXITCODE%"=="0" (
  echo.
  echo [OpenAvatar] Start failed with exit code %EXITCODE%.
  echo [OpenAvatar] You can inspect:
  echo   - ops\runtime\frontend_dev.err.log
  echo   - ops\runtime\ssh_tunnel.err.log
  echo   - pwsh -File .\ops\local\tail-remote-logs.ps1 -SshPassword "%OPENAVATAR_SSH_PASSWORD%" -Lines 80
  echo.
  pause
  exit /b %EXITCODE%
)

echo.
echo [OpenAvatar] Startup completed.
echo   Frontend:   http://127.0.0.1:5173/#/avatars
echo   Management: http://127.0.0.1:18000/health
echo   RAG:        http://127.0.0.1:19000/api/v1/health/ready
echo   RTC:        http://127.0.0.1:8282/openavatarchat/initconfig
echo.
echo [OpenAvatar] Common follow-up commands:
echo   pwsh -File .\ops\local\status.ps1 -SshPassword "%OPENAVATAR_SSH_PASSWORD%"
echo   pwsh -File .\ops\local\tail-remote-logs.ps1 -SshPassword "%OPENAVATAR_SSH_PASSWORD%" -Lines 80
echo   pwsh -File .\ops\local\stop-local-debug.ps1
echo   pwsh -File .\ops\local\stop-remote.ps1 -SshPassword "%OPENAVATAR_SSH_PASSWORD%"
echo.
pause
endlocal

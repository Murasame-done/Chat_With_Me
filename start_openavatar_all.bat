@echo off
setlocal
cd /d "%~dp0"

if "%OPENAVATAR_SSH_PASSWORD%"=="" (
  echo [OpenAvatar] Missing OPENAVATAR_SSH_PASSWORD.
  echo [OpenAvatar] Set it first, for example:
  echo   set OPENAVATAR_SSH_PASSWORD=your-password
  echo.
  pause
  exit /b 1
)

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
pause

@echo off
setlocal
cd /d "%~dp0"
set /p AVATAR_ID=请输入要切换到 RTC 的 avatar_id:
if "%AVATAR_ID%"=="" (
  echo 未输入 avatar_id，已取消。
  echo.
  pause
  exit /b 1
)
call "%~dp0scripts\run_pwsh.bat" -File "%~dp0scripts\DebugBundle.ps1" -Action prepare-rtc -AvatarId "%AVATAR_ID%"
set "EXITCODE=%ERRORLEVEL%"
echo.
pause
exit /b %EXITCODE%

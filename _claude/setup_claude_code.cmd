@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_claude_code.ps1"
echo.
echo Done. Log: %~dp0setup_claude_code.log
pause

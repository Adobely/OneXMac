@echo off
setlocal DisableDelayedExpansion
title OneXMac - Apple Recovery
if not exist "%~dp0runtime\python.exe" (
  echo Extract the whole ZIP to a folder on your PC before running this file.
  pause
  exit /b 1
)
"%~dp0runtime\python.exe" -I -B -u "%~dp0runtime\prepare.py"
if errorlevel 1 (
  echo Recovery is NOT ready. Do not copy partial files.
  pause
  exit /b 1
)
pause
exit /b 0

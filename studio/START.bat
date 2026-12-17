@echo off
setlocal
cd /d "%~dp0"
title Breeze Studio - Vietnamese TTS
if not exist "runtime\python.exe" (
  echo Missing runtime. Extract the full Windows ZIP first.
  pause
  exit /b 1
)
"runtime\python.exe" -B -X utf8 "app.py" %*
if errorlevel 1 (
  echo Startup failed. See README.md. If the port is busy try START.bat --port 8890
  pause
)

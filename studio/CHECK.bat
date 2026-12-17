@echo off
setlocal
cd /d "%~dp0"
title Breeze Studio - Offline check
"runtime\python.exe" -B -X utf8 "verify.py" %*
pause

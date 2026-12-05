@echo off
cd /d "%~dp0"
"%~dp0.runtime\python\python.exe" "%~dp0studio\main.py" %*
if errorlevel 1 pause

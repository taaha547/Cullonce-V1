@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Project Python environment is missing. See START_HERE.txt.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m cull_workbench
if errorlevel 1 pause

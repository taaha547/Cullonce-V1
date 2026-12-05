@echo off
cd /d "%~dp0"
"%~dp0.runtime\python\python.exe" -u "%~dp0m1\run_proof.py" --read-only --offline --project m1-offline
pause

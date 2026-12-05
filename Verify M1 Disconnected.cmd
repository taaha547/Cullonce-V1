@echo off
cd /d "%~dp0"
echo This check needs Wi-Fi/Ethernet disconnected, but leaves Windows loopback available.
echo Disconnect networking yourself before continuing. No network settings will be changed by this script.
echo It will analyse two fixture photographs, cancel after a saved result, and resume.
echo Allow time for CPU analysis. Reconnect when the test finishes.
pause
"%~dp0.runtime\python\python.exe" -u "%~dp0m1\check_partial_resume.py" --project m1-disconnected
echo Test exit code: %errorlevel%
echo You can reconnect networking now. Preserve the result for review.
pause

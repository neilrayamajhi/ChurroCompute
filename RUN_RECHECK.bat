@echo off
setlocal
cd /d "%~dp0"
where uv 1>NUL 2>NUL
if errorlevel 1 (
  echo uv is not installed. Install it from https://docs.astral.sh/uv/ and run this again.
  pause
  exit /b 1
)
if not exist results mkdir results
echo Churro recheck started. This can take about an hour. Leave this window open.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "uv run --no-project --python 3.12 --with-editable . python tools/recheck.py %* 2>&1 | Tee-Object -FilePath results/recheck_log.txt"
echo.
echo Done. Results are in the results folder (SCOREBOARD.md). You can close this window.
pause

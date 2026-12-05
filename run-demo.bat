@echo off
cd /d "%~dp0"
py -m atlas benchmarks
if errorlevel 1 (
  echo Demo failed. Ensure Python 3.10 or later is installed.
  pause
  exit /b 1
)
start "" "output\benchmarks\index.html"
pause

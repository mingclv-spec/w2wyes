@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 bridge.py
) else (
  python bridge.py
)
if errorlevel 1 pause

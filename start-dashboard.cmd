@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Follow Quick start in README.md to create the Python environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" scripts\open_dashboard.py
if errorlevel 1 pause

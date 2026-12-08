@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First-time setup is required.
  call setup_windows.bat
  if errorlevel 1 exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Setup did not create the project Python environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" run.py
if errorlevel 1 (
  echo.
  echo LU-HRMS closed with an error. Check the message above.
  pause
)

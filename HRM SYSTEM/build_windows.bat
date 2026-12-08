@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  call setup_windows.bat
  if errorlevel 1 exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Setup did not create the project Python environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6.0,<7"
if errorlevel 1 goto failed
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean LU_HRMS.spec
if errorlevel 1 goto failed
echo.
echo Build completed. Your Windows application is in:
echo %CD%\dist\LU-HRMS.exe
pause
exit /b 0
:failed
echo.
echo Build failed. Review the error above and ensure all dependencies installed correctly.
pause
exit /b 1

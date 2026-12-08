@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo ==================================================
echo LU-HRMS - Windows setup
echo ==================================================
echo.

rem Reuse a working project environment where possible.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" --version >nul 2>nul
  if not errorlevel 1 goto install_dependencies
  echo An incomplete or invalid virtual environment was found. Recreating it...
  rmdir /s /q ".venv"
)

rem Check real interpreters first. This deliberately avoids blindly trusting
rem the Microsoft Store execution-alias stub that prints "Python was not found".
set "PY_KIND="
set "PY_VERSION="

call :check_py 3.14
if defined PY_KIND goto create_venv
call :check_py 3.13
if defined PY_KIND goto create_venv
call :check_py 3.12
if defined PY_KIND goto create_venv
call :check_py 3.11
if defined PY_KIND goto create_venv

call :check_known_paths
if defined PY_KIND goto create_venv

rem No usable Python runtime was found. Try installing the official Python
rem install manager through WinGet, then install a supported CPython 3.12 runtime.
echo No working Python 3.11-3.14 runtime was detected.
echo.
where.exe winget >nul 2>nul
if errorlevel 1 goto manual_python

echo Installing the official Python install manager with WinGet...
winget install 9NQ7512CXL7T -e --accept-package-agreements --accept-source-agreements --disable-interactivity
if errorlevel 1 goto manual_python

echo.
echo Installing the Python 3.12 runtime...
where.exe pymanager >nul 2>nul
if not errorlevel 1 (
  pymanager install 3.12
  if errorlevel 1 goto restart_shell
  pymanager exec -V:3.12 -m venv .venv
  if errorlevel 1 goto restart_shell
  goto venv_ready
)

where.exe py >nul 2>nul
if not errorlevel 1 (
  py install 3.12
  if errorlevel 1 goto restart_shell
  py -3.12 -m venv .venv
  if errorlevel 1 goto restart_shell
  goto venv_ready
)

goto restart_shell

:check_py
where.exe py >nul 2>nul
if errorlevel 1 exit /b 0
py -%1 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) and sys.version_info < (3,15) else 1)" >nul 2>nul
if errorlevel 1 exit /b 0
set "PY_KIND=PY"
set "PY_VERSION=%1"
exit /b 0

:check_known_paths
for %%V in (314 313 312 311) do (
  if exist "%LocalAppData%\Programs\Python\Python%%V\python.exe" (
    "%LocalAppData%\Programs\Python\Python%%V\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) and sys.version_info < (3,15) else 1)" >nul 2>nul
    if not errorlevel 1 (
      set "PY_KIND=DIRECT"
      set "PY_VERSION=%%V"
      exit /b 0
    )
  )
  if exist "%ProgramFiles%\Python%%V\python.exe" (
    "%ProgramFiles%\Python%%V\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) and sys.version_info < (3,15) else 1)" >nul 2>nul
    if not errorlevel 1 (
      set "PY_KIND=PROGRAMFILES"
      set "PY_VERSION=%%V"
      exit /b 0
    )
  )
)
exit /b 0

:create_venv
echo Found a working Python %PY_VERSION% runtime.
if "%PY_KIND%"=="PY" (
  py -%PY_VERSION% -m venv .venv
) else if "%PY_KIND%"=="DIRECT" (
  "%LocalAppData%\Programs\Python\Python%PY_VERSION%\python.exe" -m venv .venv
) else if "%PY_KIND%"=="PROGRAMFILES" (
  "%ProgramFiles%\Python%PY_VERSION%\python.exe" -m venv .venv
)
if errorlevel 1 goto setup_failed

goto venv_ready

:venv_ready
if not exist ".venv\Scripts\python.exe" goto setup_failed

:install_dependencies
echo.
echo Installing LU-HRMS dependencies. An internet connection is required.
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto dependency_failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto dependency_failed

echo.
echo ==================================================
echo SETUP COMPLETED SUCCESSFULLY
echo Next: double-click run_windows.bat
echo ==================================================
pause
exit /b 0

:manual_python
echo.
echo Automatic Python installation was not available or was blocked.
echo Install the official Python install manager from:
echo https://www.python.org/downloads/
echo Then open a NEW Command Prompt and run setup_windows.bat again.
start "" "https://www.python.org/downloads/"
pause
exit /b 1

:restart_shell
echo.
echo The Python install manager was installed, but its commands are not yet available
 echo in this Command Prompt, or Python 3.12 could not be installed.
echo Close this window, open a NEW Command Prompt, and double-click setup_windows.bat again.
echo If the problem continues, run: py install 3.12
pause
exit /b 1

:dependency_failed
echo.
echo Python is installed, but dependency installation failed.
echo Check your internet connection, then run setup_windows.bat again.
pause
exit /b 1

:setup_failed
echo.
echo Setup could not create the virtual environment.
echo Install Python 3.12 from https://www.python.org/downloads/ and retry.
pause
exit /b 1

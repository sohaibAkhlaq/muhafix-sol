@echo off
rem Muhafiz.sol - double-click (or run "run.bat") to set up and start the app on Windows.
rem First run creates the environment (a few minutes); later runs start in seconds.
rem If Windows blocks the Python libraries (Smart App Control), the app is started inside WSL instead.
setlocal EnableExtensions
cd /d "%~dp0"
set "PORT=8501"
title Muhafiz.sol

rem ---- 1. Python 3.12 or newer
set "PYEXE="
where py >nul 2>&1 && (py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1 && set "PYEXE=py -3")
if not defined PYEXE (
  where python >nul 2>&1 && (python -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1 && set "PYEXE=python")
)
if not defined PYEXE goto :try_wsl

rem ---- 2. Environment (created once)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the Python environment in .venv ^(first run only^).
  %PYEXE% -m venv .venv || goto :try_wsl
)

rem ---- 3. Packages (installed once)
if not exist ".venv\.installed" (
  echo Installing the required packages ^(first run only, a few minutes^).
  ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :try_wsl
  echo done> ".venv\.installed"
)

rem ---- 4. Can Windows load the libraries? (Smart App Control can block them)
".venv\Scripts\python.exe" -c "import pandas, sklearn, scipy" >nul 2>&1
if errorlevel 1 (
  echo Windows blocked the Python libraries ^(for example Smart App Control^). Switching to WSL.
  goto :try_wsl
)

echo.
echo Muhafiz.sol is starting at http://localhost:%PORT%  ^(close this window or press Ctrl+C to stop^)
start "" "http://localhost:%PORT%"
".venv\Scripts\python.exe" -m streamlit run app\app.py --server.port %PORT% --server.headless true
goto :eof

:try_wsl
where wsl >nul 2>&1
if errorlevel 1 (
  echo.
  echo Could not start the app: Python 3.12+ was not usable on Windows and WSL is not installed.
  echo Install Python 3.12 or newer from python.org, or install WSL ^(wsl --install^), then run this again.
  pause
  exit /b 1
)
for /f "usebackq delims=" %%P in (`wsl wslpath -a "%CD%"`) do set "WSLDIR=%%P"
echo Starting inside WSL at http://localhost:%PORT%  ^(close this window or press Ctrl+C to stop^)
start "" "http://localhost:%PORT%"
wsl bash -lc "cd '%WSLDIR%' && PORT=%PORT% bash run.sh"
pause

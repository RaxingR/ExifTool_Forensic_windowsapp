@echo off
setlocal EnableExtensions
cd /d "%~dp0"
rem Development helper: runs the app from source inside a local virtual environment.
set "PY="
where py >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY set "PY=python"
if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv .venv
    if errorlevel 1 goto :fail
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :fail
)
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b 0
:fail
echo Setup failed. Make sure 64-bit Python 3.11 or newer is installed and on PATH.
pause
exit /b 1

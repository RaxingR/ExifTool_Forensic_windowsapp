@echo off
setlocal EnableExtensions
title Build - ExifTool Forensic Studio
cd /d "%~dp0"

set "APP_NAME=ExifToolForensicStudio"
set "ROOT=%~dp0"
set "EXIFTOOL_DIR=C:\Users\PC\Desktop\exiftool-13.65_64"
if not "%~1"=="" set "EXIFTOOL_DIR=%~1"
set "DIST_APP=%ROOT%dist\%APP_NAME%"
set "FAIL_MSG="
set "PY="
set "ET_EXE="

echo ============================================================
echo  EXIFTOOL FORENSIC STUDIO - Windows build
echo ============================================================
echo.

rem ---------------------------------------------------------- 1. Python
echo [1/9] Checking Python installation...
where py >nul 2>&1
if not errorlevel 1 py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY where python >nul 2>&1
if not defined PY if not errorlevel 1 python -c "import sys" >nul 2>&1
if not defined PY if not errorlevel 1 set "PY=python"
if not defined PY set "FAIL_MSG=Python was not found. Install 64-bit Python 3.11 or newer from python.org and tick Add python.exe to PATH." & goto :fail
%PY% -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 11) else 1)"
if errorlevel 1 set "FAIL_MSG=Python 3.11 or newer is required." & goto :fail
%PY% -c "import struct, sys; sys.exit(0 if struct.calcsize('P') * 8 == 64 else 1)"
if errorlevel 1 set "FAIL_MSG=A 64-bit Python is required. Install the 64-bit build of Python." & goto :fail
%PY% --version
%PY% -c "import sys; print('NOTE: PySide6 supports Python 3.11 to 3.13 best.') if sys.version_info[:2] > (3, 13) else None"

rem -------------------------------------------------- 2. Dependencies
echo.
echo [2/9] Installing dependencies into a local virtual environment...
if not exist "%ROOT%.venv\Scripts\python.exe" %PY% -m venv "%ROOT%.venv"
if not exist "%ROOT%.venv\Scripts\python.exe" set "FAIL_MSG=Could not create the virtual environment." & goto :fail
set "VPY=%ROOT%.venv\Scripts\python.exe"
"%VPY%" -m pip install --upgrade pip
if errorlevel 1 set "FAIL_MSG=pip upgrade failed. Check your internet connection." & goto :fail
"%VPY%" -m pip install -r "%ROOT%requirements.txt"
if errorlevel 1 set "FAIL_MSG=Installing requirements failed. Check your internet connection and Python version." & goto :fail

rem ------------------------------------------------------ 3. ExifTool
echo.
echo [3/9] Checking ExifTool availability in %EXIFTOOL_DIR% ...
if exist "%EXIFTOOL_DIR%\exiftool.exe" set "ET_EXE=%EXIFTOOL_DIR%\exiftool.exe"
if not defined ET_EXE if exist "%EXIFTOOL_DIR%\exiftool(-k).exe" set "ET_EXE=%EXIFTOOL_DIR%\exiftool(-k).exe"
if not defined ET_EXE set "FAIL_MSG=exiftool.exe was not found in %EXIFTOOL_DIR%. Pass the folder as the first argument: build_windows.bat C:\path\to\exiftool" & goto :fail
if not exist "%EXIFTOOL_DIR%\exiftool_files\" set "FAIL_MSG=The exiftool_files folder is missing next to exiftool.exe in %EXIFTOOL_DIR%. ExifTool needs it." & goto :fail
echo     Found: %ET_EXE%
echo     Found: %EXIFTOOL_DIR%\exiftool_files

rem ------------------------------------------------ 4. Clean old output
echo.
echo [4/9] Removing stale build and dist folders...
if exist "%ROOT%build" rmdir /s /q "%ROOT%build"
if exist "%ROOT%dist" rmdir /s /q "%ROOT%dist"
if exist "%ROOT%build" set "FAIL_MSG=Could not delete the build folder. Close any running copy of the app and retry." & goto :fail
if exist "%ROOT%dist" set "FAIL_MSG=Could not delete the dist folder. Close any running copy of the app and retry." & goto :fail

rem ------------------------------------------------------ 5. Build
echo.
echo [5/9] Building the application with PyInstaller - onedir, windowed...
"%VPY%" -m PyInstaller --noconfirm --clean --windowed --onedir --name %APP_NAME% --icon "%ROOT%assets\icons\app.ico" --add-data "%ROOT%assets;assets" --distpath "%ROOT%dist" --workpath "%ROOT%build" --specpath "%ROOT%build" --exclude-module tkinter "%ROOT%main.py"
if errorlevel 1 set "FAIL_MSG=PyInstaller failed. Read the messages above." & goto :fail
if not exist "%DIST_APP%\%APP_NAME%.exe" set "FAIL_MSG=The executable was not produced in %DIST_APP%." & goto :fail

rem ------------------------------------------------ 6. exiftool.exe
echo.
echo [6/9] Copying exiftool.exe next to the application...
copy /y "%ET_EXE%" "%DIST_APP%\exiftool.exe" >nul
if errorlevel 1 set "FAIL_MSG=Could not copy exiftool.exe." & goto :fail

rem --------------------------------------------- 7. exiftool_files
echo.
echo [7/9] Copying the complete exiftool_files folder...
xcopy "%EXIFTOOL_DIR%\exiftool_files" "%DIST_APP%\exiftool_files\" /e /i /y /q >nul
if errorlevel 1 set "FAIL_MSG=Could not copy the exiftool_files folder." & goto :fail

rem ------------------------------------------------------ 8. Verify
echo.
echo [8/9] Verifying the output...
if not exist "%DIST_APP%\%APP_NAME%.exe" set "FAIL_MSG=Missing %APP_NAME%.exe" & goto :fail
if not exist "%DIST_APP%\exiftool.exe" set "FAIL_MSG=Missing exiftool.exe" & goto :fail
if not exist "%DIST_APP%\exiftool_files\" set "FAIL_MSG=Missing exiftool_files folder" & goto :fail
if not exist "%DIST_APP%\_internal\" set "FAIL_MSG=Missing _internal folder - PyInstaller 6 or newer is required." & goto :fail
set "ET_VER="
"%DIST_APP%\exiftool.exe" -ver > "%TEMP%\efs_exiftool_ver.txt" 2>&1
if errorlevel 1 set "FAIL_MSG=The bundled exiftool.exe did not run. Check the exiftool_files folder." & goto :fail
set /p ET_VER=<"%TEMP%\efs_exiftool_ver.txt"
del "%TEMP%\efs_exiftool_ver.txt" >nul 2>&1
echo     ExifTool engine in the package reports version %ET_VER%
echo     OK: ExifToolForensicStudio.exe, exiftool.exe, exiftool_files, _internal

rem ---------------------------------------------------- 9. Finished
echo.
echo [9/9] Build complete.
echo.
echo ------------------------------------------------------------
echo  Application folder:
echo    %DIST_APP%
echo.
echo  Launch ONLY this file by double-clicking it:
echo    %DIST_APP%\%APP_NAME%.exe
echo.
echo  Do not run anything from the build folder, and do not move the
echo  exe out of its folder: _internal and exiftool_files must stay beside it.
echo ------------------------------------------------------------
echo.
choice /c YN /m "Launch the application from the dist folder now"
if errorlevel 2 goto :done
start "" "%DIST_APP%\%APP_NAME%.exe"
:done
echo.
pause
exit /b 0

:fail
echo.
echo ************************************************************
echo  BUILD FAILED
echo  %FAIL_MSG%
echo ************************************************************
echo.
pause
exit /b 1

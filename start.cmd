@echo off
setlocal
cd /d "%~dp0"
title CinemaFlow
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import flask,pymysql,waitress,cryptography,PIL" 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
set "PYTHONUTF8=1"

if not defined CINEMAFLOW_DB_USER set "CINEMAFLOW_DB_USER=root"
if "%~1"=="" if not defined CINEMAFLOW_DB_PASSWORD (
    ".venv\Scripts\python.exe" -c "import tkinter" 2>nul
    if not errorlevel 1 (
        ".venv\Scripts\pythonw.exe" local_start.pyw
        if errorlevel 1 goto failed
        exit /b 0
    )
)
echo Web: http://127.0.0.1:5088/
echo Enter the MySQL password when prompted. Input is hidden.
".venv\Scripts\python.exe" run.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. See the error above.
pause
exit /b 1

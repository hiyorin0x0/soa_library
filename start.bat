@echo off
setlocal
cd /d "%~dp0"
set "PY=venv\Scripts\python.exe"
if not exist "%PY%" (
    python -m venv venv
    if errorlevel 1 goto failed
)
"%PY%" -c "from app import create_app; create_app('testing')" >nul 2>&1
if errorlevel 1 (
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
echo http://127.0.0.1:5000/login
"%PY%" run.py all
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python, dependencies and ports 5000-5004.
pause
exit /b 1

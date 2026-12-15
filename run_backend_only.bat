@echo off
setlocal EnableExtensions
cd /d "%~dp0backend"

set "PYTHON_EXE="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.12 -c "exit()" >nul 2>nul && set "PYTHON_EXE=py -3.12"
  if "%PYTHON_EXE%"=="" py -3.11 -c "exit()" >nul 2>nul && set "PYTHON_EXE=py -3.11"
)
if "%PYTHON_EXE%"=="" set "PYTHON_EXE=python"

where python >nul 2>nul
if errorlevel 1 (
  where py >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Python not found.
    pause
    exit /b 1
  )
)

if not exist .env copy /Y .env.example .env >nul
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if sys.version_info[:2] <= (3,13) else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [INFO] Recreating .venv with supported Python...
    rmdir /s /q .venv
  )
)
if not exist .venv\Scripts\python.exe %PYTHON_EXE% -m venv .venv

.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements-local.txt
if errorlevel 1 (
  echo [ERROR] Backend install failed.
  echo Install Python 3.11 or 3.12, delete backend\.venv, then rerun.
  pause
  exit /b 1
)

.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo Installing ETHIOAGRI INTELLIGENCE backend dependencies...

set "PY="
where python >nul 2>nul && set "PY=python"
if "%PY%"=="" if exist "C:\Python315\python.exe" set "PY=C:\Python315\python.exe"
if "%PY%"=="" (
  echo [ERROR] Python not found. Install Python 3.11+.
  pause
  exit /b 1
)

%PY% -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :err
%PY% -m pip install -r requirements-local.txt
if errorlevel 1 goto :err

echo.
echo [OK] Backend dependencies installed.
pause
exit /b 0

:err
echo.
echo [ERROR] Dependency install failed.
pause
exit /b 1

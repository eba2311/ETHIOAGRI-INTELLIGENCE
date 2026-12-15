@echo off
setlocal EnableExtensions

cd /d "%~dp0"
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"

echo ===============================================
echo   ETHIOAGRI INTELLIGENCE - Local Runner
echo ===============================================
echo.

set "PYTHON_EXE="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.12 -c "exit()" >nul 2>nul && set "PYTHON_EXE=py -3.12"
  if "%PYTHON_EXE%"=="" py -3.11 -c "exit()" >nul 2>nul && set "PYTHON_EXE=py -3.11"
  if "%PYTHON_EXE%"=="" py -3.13 -c "exit()" >nul 2>nul && set "PYTHON_EXE=py -3.13"
)
if "%PYTHON_EXE%"=="" (
  where python >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Python was not found in PATH.
    echo Install Python 3.11 or 3.12 and retry.
    pause
    exit /b 1
  )
  set "PYTHON_EXE=python"
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm was not found in PATH.
  echo Install Node.js 18+ and retry.
  pause
  exit /b 1
)

echo [INFO] Using Python: %PYTHON_EXE%
%PYTHON_EXE% --version
%PYTHON_EXE% -c "import sys; print('[WARN] Python 3.15+ detected. Backend deps may fail to install. Recommended: Python 3.11/3.12.' if sys.version_info[:2] >= (3,15) else '')"
echo.

if not exist "%BACKEND%\.env" (
  echo [INFO] Creating backend\.env from .env.example...
  copy /Y "%BACKEND%\.env.example" "%BACKEND%\.env" >nul
)

echo [1/4] Setting up backend virtual environment...
if exist "%BACKEND%\.venv\Scripts\python.exe" (
  "%BACKEND%\.venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] <= (3,13) else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [INFO] Existing backend\.venv uses an unsupported Python version. Recreating...
    rmdir /s /q "%BACKEND%\.venv"
  )
)
if not exist "%BACKEND%\.venv\Scripts\python.exe" (
  %PYTHON_EXE% -m venv "%BACKEND%\.venv"
  if errorlevel 1 (
    echo [ERROR] Failed to create backend virtual environment.
    pause
    exit /b 1
  )
)

echo [2/4] Installing backend dependencies...
"%BACKEND%\.venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
"%BACKEND%\.venv\Scripts\python.exe" -m pip install --prefer-binary -r "%BACKEND%\requirements-local.txt"
if errorlevel 1 (
  echo [WARN] First install attempt failed. Retrying with --only-binary=:all: ...
  "%BACKEND%\.venv\Scripts\python.exe" -m pip install --only-binary=:all: -r "%BACKEND%\requirements-local.txt"
  if errorlevel 1 (
    echo [WARN] Backend dependency install failed.
    echo [WARN] Continuing to start frontend in demo mode (mock data)...
    set "BACKEND_FAILED=1"
  )
)

echo [3/4] Installing frontend dependencies (if needed)...
if not exist "%FRONTEND%\node_modules" (
  pushd "%FRONTEND%"
  call npm install
  if errorlevel 1 (
    popd
    echo [ERROR] Frontend dependency install failed.
    pause
    exit /b 1
  )
  popd
)

echo [INFO] If backend install failed before due to Python 3.15, delete backend\.venv and rerun.
echo [INFO] Recommended Python for this project: 3.11 or 3.12.

echo [4/4] Starting backend and frontend...
if not "%BACKEND_FAILED%"=="1" (
  start "ETHIOAGRI Backend" cmd /k "cd /d ""%BACKEND%"" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
) else (
  echo [INFO] Backend not started (dependency install failed). Frontend will use demo mock data.
)
start "ETHIOAGRI Frontend" cmd /k "cd /d ""%FRONTEND%"" && npm run dev -- --host 0.0.0.0 --port 3000"

timeout /t 3 >nul
start "" "http://localhost:3000"

echo.
echo ===============================================
echo   Started.
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000/docs (if backend started)
echo   Login:    admin@ethioagri.local / AdminPass123!
echo ===============================================
echo.
echo If a window closes immediately, check that window's error output.
pause

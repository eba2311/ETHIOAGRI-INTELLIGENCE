@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo ===============================================
echo   ETHIOAGRI INTELLIGENCE - Docker Runner
echo ===============================================
echo.

where docker >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Docker was not found in PATH.
  echo Install Docker Desktop and retry.
  pause
  exit /b 1
)

docker compose version >nul 2>nul
if errorlevel 1 (
  echo [INFO] Trying legacy docker-compose...
  docker-compose version >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Docker Compose is not available.
    pause
    exit /b 1
  )
  set "DC=docker-compose"
) else (
  set "DC=docker compose"
)

echo Starting containers...
%DC% up --build
if errorlevel 1 (
  echo.
  echo [ERROR] Docker startup failed.
  echo Common fixes:
  echo  - Start Docker Desktop
  echo  - Free ports 3000/8000/5432
  echo  - Run: %DC% down -v
  pause
  exit /b 1
)

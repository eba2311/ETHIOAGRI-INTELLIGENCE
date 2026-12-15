@echo off
setlocal EnableExtensions
cd /d "%~dp0frontend"

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm not found in PATH.
  pause
  exit /b 1
)

if not exist node_modules call npm install
if errorlevel 1 (
  echo [ERROR] Frontend install failed.
  pause
  exit /b 1
)

call npm run dev -- --host 0.0.0.0 --port 3000

@echo off
setlocal

cd /d "%~dp0backend"
start "EthioAgri Backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

cd /d "%~dp0frontend"
start "EthioAgri Frontend" cmd /k "npm run dev -- --host 127.0.0.1 --port 4173"

timeout /t 8 /nobreak >nul
start "" "http://127.0.0.1:4173"
endlocal

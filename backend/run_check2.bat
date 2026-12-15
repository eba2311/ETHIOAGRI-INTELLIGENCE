@echo off
cd /d "c:\Users\hp\Desktop\ETHIOAGRI INTELLIGENCE\backend"
C:\Python315\python.exe check_import.py > "%USERPROFILE%\check_log2.txt" 2>&1
echo Exit code: %ERRORLEVEL% >> "%USERPROFILE%\check_log2.txt"

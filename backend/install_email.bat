@echo off
C:\Python315\python.exe -m pip install email-validator > "%USERPROFILE%\email_install.txt" 2>&1
echo Done >> "%USERPROFILE%\email_install.txt"

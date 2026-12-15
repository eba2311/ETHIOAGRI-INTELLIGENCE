@echo off
C:\Python315\python.exe -m pip install PyJWT > "%USERPROFILE%\jwt_install.txt" 2>&1
echo Done >> "%USERPROFILE%\jwt_install.txt"

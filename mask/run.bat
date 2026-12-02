@echo off
chcp 65001 >nul
cd /d "%~dp0"
python mask.py
if errorlevel 9009 py mask.py
echo.
pause

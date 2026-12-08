@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw sync.py & exit /b)
where pyw >nul 2>nul && (start "" pyw sync.py & exit /b)
echo Python is not installed. Please install Python from python.org
pause

@echo off
echo ===================================================
echo   Starting Student Attendance Tracker
echo ===================================================
echo.

:: Check python is installed
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH. Please install Python.
    pause
    exit /b
)

:: Install required packages
echo Installing dependencies...
pip install fastapi uvicorn jinja2

:: Start default browser pointing to the app
echo.
echo Launching browser...
start "" "http://localhost:8000"

:: Start the FastAPI backend server
echo Starting server...
python main.py

pause

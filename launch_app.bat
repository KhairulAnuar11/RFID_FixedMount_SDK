@echo off
REM RFID SDK Application Launcher
REM Double-click this file to start the application

echo ============================================
echo RFID Reader SDK - Version 1.0.2
echo Copyright (C) 2025 Fixmount Project
echo ============================================
echo.
echo Starting application...
echo.

REM Change to src directory
cd /d "%~dp0src"

REM Run the Python application
python main.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Application failed to start
    echo ========================================
    echo.
    echo Possible reasons:
    echo   1. Python is not installed or not in PATH
    echo   2. Required packages are missing
    echo   3. Check error message above
    echo.
    pause
)

@echo off
REM Cashbook v3.32.0 Build Script for Windows
REM Run this script from the setup_files directory

echo ============================================================
echo   Cashbook v3.32.0 Build Script
echo   Building for Windows...
echo ============================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if PyInstaller is installed
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

REM Run the build script
echo Running build script...
python build_v3.32.0.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED!
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   BUILD COMPLETE!
echo   Check the dist folder for Cashbook.exe
echo ============================================================
pause

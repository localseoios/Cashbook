@echo off
echo ========================================
echo Cashbook Complete Build Script
echo ========================================
echo.

REM Change to the setup_files directory
cd /d "%~dp0"

REM Set the project root directory
set PROJECT_ROOT=%cd%\..

echo Project root: %PROJECT_ROOT%
echo Current directory: %cd%
echo.

REM Clean previous builds
echo Cleaning previous builds...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "%PROJECT_ROOT%\dist" rmdir /s /q "%PROJECT_ROOT%\dist"
echo Previous builds cleaned.
echo.

REM Check if PyInstaller is installed
echo Checking PyInstaller installation...
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
    if errorlevel 1 (
        echo Failed to install PyInstaller. Please install manually.
        pause
        exit /b 1
    )
) else (
    echo PyInstaller is installed.
)
echo.

REM Check if required packages are installed
echo Checking required packages...
python -c "import ttkbootstrap, PIL, matplotlib, reportlab" 2>nul
if errorlevel 1 (
    echo Some required packages are missing. Installing...
    pip install ttkbootstrap pillow matplotlib reportlab
    if errorlevel 1 (
        echo Failed to install required packages. Please check your Python environment.
        pause
        exit /b 1
    )
) else (
    echo Required packages are installed.
)
echo.

REM Create the executable using PyInstaller
echo Building executable with PyInstaller...
pyinstaller --clean cashbook.spec
if errorlevel 1 (
    echo Build failed! Check the output above for errors.
    pause
    exit /b 1
)
echo Build completed successfully!
echo.

REM Copy additional files to dist folder
echo Copying additional files to dist folder...

REM Create necessary directories in dist
if not exist "dist\resources" mkdir "dist\resources"
if not exist "dist\resources\icons" mkdir "dist\resources\icons"
if not exist "dist\reports" mkdir "dist\reports"
if not exist "dist\reports\cache" mkdir "dist\reports\cache"

REM Copy resource files
copy "%PROJECT_ROOT%\resources\*.*" "dist\resources\" /Y
copy "%PROJECT_ROOT%\resources\icons\*.*" "dist\resources\icons\" /Y

REM Copy database files (if they exist)
if exist "%PROJECT_ROOT%\users.db" copy "%PROJECT_ROOT%\users.db" "dist\" /Y
if exist "%PROJECT_ROOT%\settings.db" copy "%PROJECT_ROOT%\settings.db" "dist\" /Y

REM Create a README file for the distribution
echo Creating distribution README...
(
echo Cashbook Software - Standalone Distribution
echo ==========================================
echo.
echo This folder contains the complete Cashbook software.
echo.
echo To run the software:
echo 1. Double-click on Cashbook.exe
echo 2. Use the default login: admin / admin
echo.
echo Files included:
echo - Cashbook.exe: Main application
echo - resources/: Application resources ^(icons, logos^)
echo - reports/: Report output directory
echo - *.db: Database files ^(created automatically if missing^)
echo.
echo For support, please refer to the documentation.
echo.
echo Build date: %date% %time%
) > "dist\README.txt"

echo Additional files copied successfully!
echo.

REM Test the executable
echo Testing the executable...
echo Starting Cashbook.exe for 5 seconds to verify it launches...
start "" "dist\Cashbook.exe"
timeout /t 5 /nobreak >nul
taskkill /f /im "Cashbook.exe" 2>nul

echo.
echo ========================================
echo Build Complete!
echo ========================================
echo.
echo The executable and all required files are in the 'dist' folder.
echo You can now distribute the entire 'dist' folder.
echo.
echo Files created:
dir "dist" /b
echo.
echo To test the application, run: dist\Cashbook.exe
echo.
pause

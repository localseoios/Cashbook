@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1

python -m PyInstaller --clean --noconfirm cashbook.spec
if errorlevel 1 goto failed

if not exist "dist\Cashbook\Cashbook.exe" (
    echo ERROR: Cashbook.exe was not created.
    goto failed
)

set "ISCC_EXE=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC_EXE%" (
    echo ERROR: Inno Setup 6 was not found at "%ISCC_EXE%".
    echo Install Inno Setup 6, then run this script again.
    goto failed
)

"%ISCC_EXE%" cashbook_installer.iss
if errorlevel 1 goto failed

echo Windows app: %CD%\dist\Cashbook\Cashbook.exe
echo Installer: %CD%\Output\Cashbook_Setup.exe
popd
exit /b 0

:failed
popd
exit /b 1

@echo off
REM ============================================================
REM  build_installer.bat
REM  Compiles pos_installer.iss into POS_Setup.exe using Inno Setup.
REM  Run build_exe.bat FIRST - this script needs dist\POS\ to exist.
REM ============================================================

set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

if not exist %ISCC% (
    echo Inno Setup was not found at the default location.
    echo Download and install it for free from: https://jrsoftware.org/isdl.php
    echo Then re-run this script.
    pause
    exit /b 1
)

if not exist "dist\POS\POS.exe" (
    echo dist\POS\POS.exe was not found - run build_exe.bat first.
    pause
    exit /b 1
)

%ISCC% pos_installer.iss

echo.
echo ============================================================
echo Done. Your installer is at:
echo   installer_output\POS_Setup.exe
echo.
echo Give POS_Setup.exe to your client. They double-click it,
echo click through the install wizard, and get a Desktop/Start
echo Menu icon - no Python, no command line, no internet needed.
echo ============================================================
pause

@echo off
REM ============================================================
REM  build_exe.bat
REM  Builds a standalone Windows .exe (no Python needed to RUN it).
REM  Run this ONCE on a Windows PC that has Python installed.
REM ============================================================

echo Installing build requirements (one-time, needs internet)...
pip install -r requirements.txt
pip install pyinstaller

echo.
echo Building POS.exe with PyInstaller ...
pyinstaller pos.spec --noconfirm

echo.
echo ============================================================
echo Done. Standalone app folder: dist\POS\
echo   dist\POS\POS.exe  <- double-click to run, no Python needed
echo.
echo Next step: run build_installer.bat to wrap this into a single
echo POS_Setup.exe installer for your client.
echo ============================================================
pause

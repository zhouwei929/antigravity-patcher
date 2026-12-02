@echo off
chcp 65001 >nul
title Build AntigravityRepatch.exe
setlocal

rem ============================================================
rem  Build the standalone exe from repatch.py
rem  Output: dist\AntigravityRepatch.exe
rem  Prereq: python + pip install pyinstaller packaging
rem          and .\source (run fetch-source.py first)
rem ============================================================

cd /d "%~dp0"

if not exist "source\patcher" (
    echo [x] source folder missing. Run this first:
    echo     python fetch-source.py
    pause
    exit /b 2
)

echo [*] Checking build deps ...
python -m pip install --quiet pyinstaller packaging || goto :fail

echo [*] Building ...
python -m PyInstaller --onefile --noupx --clean --noconfirm ^
    --name AntigravityRepatch ^
    --icon "source\icon.ico" ^
    --paths source ^
    --collect-submodules patcher ^
    repatch.py || goto :fail

echo.
echo [OK] Done: %~dp0dist\AntigravityRepatch.exe
echo.
pause
exit /b 0

:fail
echo.
echo [x] Build failed, see the log above.
pause
exit /b 1

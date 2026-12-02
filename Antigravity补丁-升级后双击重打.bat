@echo off
chcp 65001 >nul
title Antigravity Patch Re-apply
setlocal

rem ============================================================
rem  Antigravity patch re-apply launcher
rem  Purpose : restore the region-lock patch after Antigravity
rem            auto-updates and overwrites language_server.exe
rem  Usage   : double click this file, no arguments needed
rem  Detail  : see repatch.py header and the txt note next to it
rem ============================================================

set "PYTHONIOENCODING=utf-8"

rem -- preferred interpreter (has the "packaging" dependency) --
set "PY=C:\Users\Administrator\.workbuddy\binaries\python\envs\default\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe"
if not exist "%PY%" set "PY=python"

set "SCRIPT=C:\Users\Administrator\antigravity-patcher\repatch.py"

if not exist "%SCRIPT%" (
    echo [x] Script not found:
    echo     %SCRIPT%
    echo     The antigravity-patcher folder was moved or deleted.
    echo.
    pause
    exit /b 2
)

"%PY%" "%SCRIPT%"
set "RC=%ERRORLEVEL%"

echo.
if not "%RC%"=="0" echo Exit code: %RC%
pause
endlocal

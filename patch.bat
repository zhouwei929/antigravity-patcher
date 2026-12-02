@echo off
chcp 65001 >nul
title Antigravity Patch Re-apply
setlocal enabledelayedexpansion

rem ============================================================
rem  Antigravity patch re-apply launcher (portable)
rem  Purpose : restore the region-lock patch after Antigravity
rem            auto-updates and overwrites language_server.exe
rem  Usage   : double click, no arguments needed
rem  Notes   : keep this file in the same folder as repatch.py
rem ============================================================

set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

rem -- locate repatch.py next to this script --
set "SCRIPT=%~dp0repatch.py"
if not exist "%SCRIPT%" (
    echo [x] repatch.py not found next to this launcher:
    echo     %SCRIPT%
    pause
    exit /b 2
)

rem -- locate the patch source folder --
if not exist "%~dp0source" (
    echo [x] source folder missing:
    echo     %~dp0source
    echo.
    echo     Run this once first:
    echo         python "%~dp0fetch-source.py"
    echo     or copy the upstream "source" directory here.
    pause
    exit /b 2
)

rem -- pick an interpreter that can import packaging --
set "PY="
for %%C in ("py -3" "python" "python3") do (
    if not defined PY (
        %%~C -c "import packaging" >nul 2>nul && set "PY=%%~C"
    )
)

if not defined PY (
    echo [!] No Python found, or packaging is not installed.
    echo.
    echo     Install Python 3 first, then run:
    echo         python -m pip install packaging
    echo.
    pause
    exit /b 3
)

rem -- run --
%PY% "%SCRIPT%"
set "RC=%ERRORLEVEL%"

echo.
if not "%RC%"=="0" echo Exit code: %RC%
pause
endlocal

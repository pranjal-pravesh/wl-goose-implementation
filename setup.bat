@echo off
REM GOOSE Setup Script Wrapper (Windows)

REM Get the directory where this batch file is located
set SCRIPT_DIR=%~dp0

REM Use python if available, otherwise try py
if exist "%SCRIPT_DIR%venv\Scripts\python.exe" (
    "%SCRIPT_DIR%venv\Scripts\python.exe" "%SCRIPT_DIR%setup.py" %*
) else (
    REM Try python first, then py launcher
    python "%SCRIPT_DIR%setup.py" %* 2>nul || py "%SCRIPT_DIR%setup.py" %*
)


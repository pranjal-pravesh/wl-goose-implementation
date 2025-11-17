@echo off
REM GOOSE Setup Script Wrapper (Windows)

REM Get the directory where this batch file is located
set SCRIPT_DIR=%~dp0

REM Run the Python setup script
python "%SCRIPT_DIR%setup.py" %*


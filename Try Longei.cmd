@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Prepare the training environment described in README.md first.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "training\desk.py" --longei

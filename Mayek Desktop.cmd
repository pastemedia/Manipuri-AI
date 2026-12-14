@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Local Python environment not found. Run "Set up Mayek.cmd" once online first.
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0training"
"%PY%" "%~dp0training\mayek_desktop.py" %*
if errorlevel 1 pause

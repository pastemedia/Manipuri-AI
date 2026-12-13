@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r training\requirements-document.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import tkinter, torch, ctranslate2, sentencepiece, sacremoses"
if errorlevel 1 goto failed
if exist "Translate practice.cmd" echo Open Translate practice.cmd for Fiction, Verb Lab and five other readers.
if exist "Translate lessons.cmd" echo For everyday practice, open Translate lessons.cmd.
echo Ready. Open Translate document.cmd or Teach Mayek.cmd.
pause
exit /b 0
:failed
echo Check Python 3.13 x64 with Tk, Microsoft Visual C++ x64 Runtime and the network. See START-HERE.txt.
pause
exit /b 1

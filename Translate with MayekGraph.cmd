@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Please run Set up Mayek.cmd first.
    pause
    exit /b 1
)
set "CTX="
if exist ".work\context\manifest.json" set "CTX=--context-pack .work\context"
".venv\Scripts\python.exe" -B -X utf8 "training\practice.py" --graph ".work\mayekgraph.sqlite" %CTX% --level auto %*
set "result=%errorlevel%"
pause
exit /b %result%

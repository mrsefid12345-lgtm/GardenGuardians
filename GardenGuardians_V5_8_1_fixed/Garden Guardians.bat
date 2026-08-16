@echo off
REM Windows: double-click this file to launch the game.
cd /d "%~dp0"
python -m pip show pygame >nul 2>&1
if errorlevel 1 (
    pip install -r requirements.txt
)
python main.py
pause

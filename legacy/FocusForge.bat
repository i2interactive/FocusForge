@echo off
REM Runs the original desktop version. Works from any folder.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Setting up a virtual environment...
  py -3 -m venv .venv || python -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --upgrade pip PySide6
)
".venv\Scripts\python.exe" focusforge.py
if errorlevel 1 pause

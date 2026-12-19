@echo off
setlocal
cd /d "%~dp0"
call prepare.cmd
if errorlevel 1 (
  echo Unable to prepare Python. See README.md in the project folder.
  pause
  exit /b 1
)
start "" "%PYDIR%\pythonw.exe" "%CD%\app.py"

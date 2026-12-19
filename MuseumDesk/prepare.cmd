@echo off
rem Called by Run Museum.cmd. The current directory is the MuseumDesk folder.
set "PYDIR=%CD%\.venv\Scripts"
if exist "%PYDIR%\python.exe" goto check
if exist "%CD%\..\.venv\Scripts\python.exe" (
  "%CD%\..\.venv\Scripts\python.exe" -c "import tkinter,pyodbc,reportlab" >nul 2>&1
  if not errorlevel 1 (
    set "PYDIR=%CD%\..\.venv\Scripts"
    exit /b 0
  )
)
echo Creating a Python environment in MuseumDesk...
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -m venv .venv
) else (
  python -m venv .venv
)
if errorlevel 1 exit /b 1
:check
"%PYDIR%\python.exe" -c "import tkinter,pyodbc,reportlab" >nul 2>&1
if not errorlevel 1 exit /b 0
echo Installing Python packages in the project environment...
"%PYDIR%\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 exit /b 1
"%PYDIR%\python.exe" -c "import tkinter,pyodbc,reportlab"
exit /b %errorlevel%

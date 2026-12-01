@echo off
cd /d "%~dp0xiaoxiaobai"
set "PYTHONPATH=%CD%\src"
if not exist ".venv\Scripts\python.exe" (
  echo Simulation environment is missing.
  echo See xiaoxiaobai/README.md for setup instructions.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u src\sim\sim_main.py --walk %*
if errorlevel 1 pause

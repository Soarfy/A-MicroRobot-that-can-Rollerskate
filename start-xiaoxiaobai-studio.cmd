@echo off
setlocal
cd /d "%~dp0xiaoxiaobai"
if not exist ".venv\Scripts\python.exe" (
  echo Simulation environment missing. Follow xiaoxiaobai/STUDIO.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio_main.py --open
pause

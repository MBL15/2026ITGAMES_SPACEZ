@echo off
cd /d "%~dp0"
setlocal

echo === TrueConf bot: install ===

where py >nul 2>&1
if %errorlevel%==0 (
  py -3.12 -m venv .venv 2>nul
  if errorlevel 1 py -3 -m venv .venv
) else (
  python -m venv .venv
)

if not exist ".venv\Scripts\python.exe" (
  echo ERROR: failed to create .venv
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install -U pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

if not exist ".env" copy /Y ".env.example" ".env"

echo.
echo Done. Edit .env then run: scripts\setup_env.py via start_all.bat
pause

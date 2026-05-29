@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" goto NO_VENV
if not exist ".env" goto NO_ENV
goto RUN

:NO_VENV
echo ERROR: .venv not found
echo Run: py -3.12 -m venv .venv
echo Run: .venv\Scripts\python.exe -m pip install -r requirements.txt
pause
exit /b 1

:NO_ENV
echo ERROR: .env not found
echo Run: copy .env.example .env
pause
exit /b 1

:RUN
echo Checking credentials...
".venv\Scripts\python.exe" scripts\preflight.py
if errorlevel 1 goto FAILED
echo.
echo Starting bot + web...
".venv\Scripts\python.exe" run_all.py
if errorlevel 1 goto FAILED
goto END

:FAILED
echo.
echo Fix .env then run: install.bat and scripts\setup_env.py
pause
exit /b 1

:END
pause

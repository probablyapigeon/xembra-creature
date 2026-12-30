@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" prepare_resources.py
if errorlevel 1 goto failed
echo Setup complete. Run Start Xembra United.cmd.
pause
exit /b 0
:failed
echo Setup failed. See the message above.
pause
exit /b 1

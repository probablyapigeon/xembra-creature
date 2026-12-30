@echo off
setlocal
title Xembra United
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
if not exist "%LOCALAPPDATA%\XembraUnited\commonsense.db" goto missing
".venv\Scripts\python.exe" -X utf8 xembra_creature.py
if errorlevel 1 pause
exit /b
:missing
echo Run Setup.cmd first.
pause
exit /b 1

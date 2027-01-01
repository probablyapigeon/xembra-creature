@echo off
cd /d "%~dp0"
setlocal
if not exist ".venv\Scripts\python.exe" goto missing
if not exist "%LOCALAPPDATA%\XembraUnited\commonsense.db" goto missing
set "XEMBRA_PAIR_SIDE=Dawn"
start "Xembra Dawn" powershell.exe -NoProfile -Command "$host.UI.RawUI.WindowTitle='Xembra - Dawn'; & .\.venv\Scripts\python.exe -X utf8 .\xembra_creature.py; if ($LASTEXITCODE) {Read-Host 'Press Enter to close'}"
set "XEMBRA_PAIR_SIDE=Dusk"
start "Xembra Dusk" powershell.exe -NoProfile -Command "$host.UI.RawUI.WindowTitle='Xembra - Dusk'; & .\.venv\Scripts\python.exe -X utf8 .\xembra_creature.py; if ($LASTEXITCODE) {Read-Host 'Press Enter to close'}"
endlocal
exit /b 0
:missing
echo Run Setup.cmd first.
pause
exit /b 1

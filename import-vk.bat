@echo off
cd /d "%~dp0"
python tools\import_vk.py %*
echo.
pause

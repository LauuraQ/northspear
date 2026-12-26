@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
python -X utf8 tools\pages.py
if errorlevel 1 goto failed
python -X utf8 tools\check_site.py
if errorlevel 1 goto failed
if /i not "%~1"=="--no-pause" pause
exit /b 0

:failed
echo Не удалось обновить сайт. Проверьте сообщения выше.
if /i not "%~1"=="--no-pause" pause
exit /b 1

@echo off
cd /d "%~dp0"
python update_sitemap.py
if errorlevel 1 echo Sitemap NOT updated.
pause

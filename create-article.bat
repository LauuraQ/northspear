@echo off
cd /d "%~dp0"
python tools\article_editor.py
if errorlevel 1 pause

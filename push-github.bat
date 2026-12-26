@echo off
setlocal
cd /d "%~dp0"
where git >nul 2>&1
if errorlevel 1 (echo Git is not installed.&pause&exit /b 1)
if not exist .git (echo This folder is not a Git repository. Run git init and configure origin.&pause&exit /b 1)
git remote get-url origin >nul 2>&1
if errorlevel 1 (echo Git remote origin is not configured.&pause&exit /b 1)
echo Changes to be published:
git status --short
set /p CONFIRM=Commit and push these changes to GitHub? [y/N]: 
if /i not "%CONFIRM%"=="y" (echo Cancelled.&pause&exit /b 0)
git add -A
set /p MESSAGE=Commit message [Update website]: 
if "%MESSAGE%"=="" set "MESSAGE=Update website"
git diff --cached --quiet
if not errorlevel 1 (echo Nothing to commit.) else (git commit -m "%MESSAGE%" || (echo Commit failed.&pause&exit /b 1))
for /f "delims=" %%B in ('git branch --show-current') do set "BRANCH=%%B"
if "%BRANCH%"=="" (echo Could not determine branch.&pause&exit /b 1)
git push -u origin "%BRANCH%"
if errorlevel 1 echo Push failed. Check GitHub authentication and permissions.
pause

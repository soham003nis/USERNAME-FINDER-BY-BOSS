@echo off
title USERFINDER - MADE BY BOSS
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py userfinder.py %*) else (python userfinder.py %*)
if errorlevel 1 echo [!] If Python is missing, install it from python.org
pause

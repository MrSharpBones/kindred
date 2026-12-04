@echo off
rem Double-click to install Kindred (or to repair or update an existing install).
cd /d "%~dp0"
title Kindred installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set KINDRED_RESULT=%errorlevel%
echo.
pause
exit /b %KINDRED_RESULT%

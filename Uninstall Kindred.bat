@echo off
rem Double-click to remove Kindred's shortcuts and Python environment.
rem It asks before deleting your conversations and memories.
cd /d "%~dp0"
title Kindred uninstaller
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1" %*
echo.
pause

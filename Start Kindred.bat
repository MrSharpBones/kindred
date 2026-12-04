@echo off
rem Starts Kindred: LM Studio's server and model, speech recognition, then the app window.
rem Keep this window open while you talk; closing it closes Kindred.
cd /d "%~dp0"
title Kindred
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" server.py
) else (
    python server.py
)
if errorlevel 1 (
    echo.
    echo Kindred stopped with an error. If it's your first time, run "Install Kindred.bat".
    pause
)

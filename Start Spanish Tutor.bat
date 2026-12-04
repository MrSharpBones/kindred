@echo off
rem Starts LM Studio (server + Gemma), Whisper, and opens the app in its own window.
cd /d "%~dp0"
title Kindred
python server.py
if errorlevel 1 pause

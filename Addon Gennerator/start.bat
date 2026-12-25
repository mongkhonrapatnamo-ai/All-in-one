@echo off
rem Addon Generator launcher - keep this file ASCII only (Thai text breaks cmd parsing)
chcp 65001 >nul
title Addon Generator
cd /d "%~dp0"
set "OLLAMA_MODELS=%~dp0AI"
python agent\launcher.py %*
echo.
pause

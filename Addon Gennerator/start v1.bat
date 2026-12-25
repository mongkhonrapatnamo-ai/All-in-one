@echo off
rem Addon Generator v1 (old page) - keep this file ASCII only (Thai text breaks cmd parsing)
chcp 65001 >nul
title Addon Generator v1
cd /d "%~dp0"
set "OLLAMA_MODELS=%~dp0AI"
python agent\launcher.py --v1 %*
echo.
pause

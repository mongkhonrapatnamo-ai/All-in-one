@echo off
rem Addon Generator v2 one-click installer - keep this file ASCII only (Thai text breaks cmd parsing)
rem Installs Python, the Python packages, Node.js, Ollama and the AI models, then starts the app.
rem All the work is in install.ps1 (options: -SkipModels -NoShortcut -NoLaunch)
chcp 65001 >nul
title Addon Generator v2 - install
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
pause

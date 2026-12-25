@echo off
rem ==== Auto Clothes V3: open the web (double-click this file) ====
chcp 65001 >nul
title Auto Clothes V3 (close this window = close program)
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo   Python not found. Install from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)
python "%~dp0app\server.py"
if errorlevel 1 (
    echo.
    echo   Program stopped with an error - read the message above, or logs\addonweb.log
    pause
)

@echo off
chcp 65001 >nul
title Wardrobe Studio (desktop)
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo   ไม่พบ Python ในเครื่อง - ติดตั้งจาก https://www.python.org/downloads/ แล้วติ๊ก "Add python.exe to PATH"
    pause
    exit /b 1
)
python "%~dp0tools\wardrobe_studio.py" --console
if errorlevel 1 pause

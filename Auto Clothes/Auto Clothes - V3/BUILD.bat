@echo off
rem ==== Auto Clothes V3: build the add-on once, without opening the web ====
chcp 65001 >nul
title Auto Clothes V3 build
cd /d "%~dp0"
python "%~dp0app\build_once.py"
echo.
pause

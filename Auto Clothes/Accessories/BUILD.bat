@echo off
rem ==== AddonWeb: build the add-on once, without opening the web ====
chcp 65001 >nul
title AddonWeb build
cd /d "%~dp0"
python "%~dp0app\build_once.py"
echo.
pause

@echo off
chcp 65001 >nul
title สร้างไฟล์แอดออนตู้เสื้อผ้า
cd /d "%~dp0"
python "%~dp0tools\build.py"
echo.
pause

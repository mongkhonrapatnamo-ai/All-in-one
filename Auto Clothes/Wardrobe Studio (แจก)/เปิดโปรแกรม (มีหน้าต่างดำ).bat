@echo off
chcp 65001 >nul
title Wardrobe Studio
cd /d "%~dp0"
set "PY=%~dp0runtime\python.exe"
if not exist "%PY%" set "PY=python"
echo   กำลังเปิด Wardrobe Studio ... (ปิดหน้าต่างนี้ = ปิดโปรแกรม)
"%PY%" -E -s "%~dp0tools\wardrobe_web.py"
if errorlevel 1 (
    echo.
    echo   โปรแกรมปิดเพราะมีข้อผิดพลาด - ถ่ายรูปข้อความด้านบนส่งให้คนที่ให้โปรแกรมมาได้เลย
    pause
)

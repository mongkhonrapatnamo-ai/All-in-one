@echo off
chcp 65001 >nul
title Wardrobe Studio
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo   ไม่พบ Python ในเครื่อง
    echo   ติดตั้งจาก https://www.python.org/downloads/  แล้วติ๊ก "Add python.exe to PATH" ด้วยนะคะ
    echo.
    pause
    exit /b 1
)

echo   กำลังเปิด Wardrobe Studio ...
python "%~dp0wardrobe_studio.py" --console
if errorlevel 1 (
    echo.
    echo   โปรแกรมปิดเพราะมีข้อผิดพลาด - อ่านข้อความด้านบนได้เลย
    pause
)

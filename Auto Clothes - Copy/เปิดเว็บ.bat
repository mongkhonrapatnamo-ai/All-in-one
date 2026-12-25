@echo off
chcp 65001 >nul
title Wardrobe Studio (web)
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
echo   กำลังเปิด Wardrobe Studio โหมดเว็บ ... (ปิดหน้าต่างนี้ = ปิดโปรแกรม)
python "%~dp0tools\wardrobe_web.py"
if errorlevel 1 (
    echo.
    echo   โปรแกรมปิดเพราะมีข้อผิดพลาด - อ่านข้อความด้านบนได้เลย
    pause
)

@echo off
rem เปิดโปรแกรมแบบไม่มีหน้าต่าง cmd ค้าง
rem (ถ้าอยากให้ไม่มีแม้แต่แวบเดียว ให้ดับเบิลคลิก START.vbs แทน)
cd /d "%~dp0"

where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw "auto_addon_injector.py"
    exit /b
)

where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: ไม่พบ Python -- ดาวน์โหลดได้ที่ https://python.org
    echo        ตอนติดตั้งอย่าลืมติ๊ก "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

start "" python "auto_addon_injector.py"
exit /b

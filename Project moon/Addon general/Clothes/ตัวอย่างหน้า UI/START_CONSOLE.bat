@echo off
rem โหมดมี console -- ไว้ดู error ตอนโปรแกรมเปิดไม่ขึ้น
title Auto Addon Injector - console mode
cd /d "%~dp0"
set AAI_NO_RELAUNCH=1
python "auto_addon_injector.py"
echo.
echo ---- โปรแกรมปิดแล้ว (exit code %errorlevel%) ----
pause

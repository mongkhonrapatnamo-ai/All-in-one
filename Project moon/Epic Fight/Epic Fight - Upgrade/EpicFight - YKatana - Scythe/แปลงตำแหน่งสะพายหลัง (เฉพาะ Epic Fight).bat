@echo off
chcp 65001 >nul
rem เหมือน แปลงตำแหน่งสะพายหลัง.bat แต่ทำแค่แพ็ก Epic Fight (ไม่รวมเข้าตู้) — ไว้ลองตำแหน่งเร็ว ๆ
rem ลงตัวแล้วค่อยกด แปลงตำแหน่งสะพายหลัง.bat (ตัวเต็ม) ทีเดียว ตู้จะได้ของล่าสุด
cd /d "%~dp0..\tools"
echo ===== 1/2 อ่านตำแหน่งจาก offhand-back.bbmodel -^> แพ็ก Epic Fight =====
python offhand_rig.py --apply --write || goto :err
echo.
echo ===== 2/2 อัด .mcaddon แพ็ก Epic Fight =====
python pack_mcaddon.py || goto :err
echo.
echo เสร็จ - ยังไม่ได้รวมเข้าตู้ / ขึ้นเวอร์ชัน manifest เองก่อนเข้าเกม
pause
exit /b 0
:err
echo.
echo มีข้อผิดพลาด - ดูข้อความด้านบน
pause
exit /b 1

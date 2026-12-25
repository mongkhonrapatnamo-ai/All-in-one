@echo off
chcp 65001 >nul
rem ดับเบิลคลิกหลังจัดตำแหน่งใน offhand-back.bbmodel แล้วกด Ctrl+S ใน Blockbench
rem -> เขียนตำแหน่งสะพายหลังลงแพ็ก Epic Fight + รวมเข้าตู้เสื้อผ้า + อัด .mcaddon ทั้งสองอัน (tools\offhand_rig.py)
cd /d "%~dp0..\tools"
echo ===== 1/4 อ่านตำแหน่งจาก offhand-back.bbmodel -^> แพ็ก Epic Fight =====
python offhand_rig.py --apply --write || goto :err
echo.
echo ===== 2/4 รวมเข้าตู้เสื้อผ้า (EpicFight-Wardrobe) =====
python merge_into_wardrobe.py --write || goto :err
echo.
echo ===== 3/4 อัด .mcaddon ตู้เสื้อผ้า =====
python export_wardrobe.py || goto :err
echo.
echo ===== 4/4 อัด .mcaddon แพ็ก Epic Fight =====
python pack_mcaddon.py || goto :err
echo.
echo เสร็จ - ตู้ขึ้นเวอร์ชันเองแล้ว / แพ็ก Epic Fight ขึ้นเวอร์ชัน manifest เองตามปกติก่อนเข้าเกม
pause
exit /b 0
:err
echo.
echo มีข้อผิดพลาด - ดูข้อความด้านบน (ขั้นที่พังยังไม่ได้เขียนอะไร)
pause
exit /b 1

@echo off
chcp 65001 >nul
rem ดับเบิลคลิกไฟล์นี้หลังแก้ attack_timing.json -> ใส่เวลาตี/skip เข้าแอดออน + ตรวจ + แพ็ก .mcaddon ใหม่
cd /d "%~dp0tools"
echo ===== 1/3 ใส่เวลาตี + skip จาก attack_timing.json =====
python apply_attack_timing.py || goto :err
echo.
echo ===== 2/3 ตรวจความยาวท่าตี / การเปลี่ยนท่า =====
node atkcheck.js > "%TEMP%\mb_atkcheck.txt"
findstr /C:"!!" "%TEMP%\mb_atkcheck.txt" && echo ^^ ท่าที่ความยาวไม่ตรง (แก้ len ในตาราง หรือแก้คลิป) || echo ความยาวท่าตีตรงกับคลิปหมด
node sim.js | findstr /C:"every frame" /C:"SPEAR in" /C:"weightSum"
echo.
echo ===== 3/3 แพ็ก .mcaddon =====
python pack_mcaddon.py || goto :err
echo.
echo เสร็จ - ขึ้นเวอร์ชัน manifest ตามปกติ แล้วดับเบิลคลิก "EpicFight - YKatana - Scythe\EpicFight - YKatana - Scythe.mcaddon" เข้าเกม
pause
exit /b 0
:err
echo.
echo มีข้อผิดพลาด - ดูข้อความด้านบน (ยังไม่ได้แพ็กใหม่)
pause
exit /b 1

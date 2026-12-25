# Sci-Fi Bow (`mb:scifi_bow`) — สรุปสั้น (14 ธ.ค. 2026)

## ไฟล์ที่ใช้แก้ใน Blockbench (แก้แล้วกด Save แล้วรัน build)
- `_source\scifi_bow_item.bbmodel` = ตัวธนู ทุกชิ้นแยก group (grip, limb_up/dn, seg_*, plate_*, fin_*, light_*, tip_*, crystal_*, string_up/dn, nock_bolt)
  - ท่าของไอเท็ม: `first_person_hold`, `first_person_draw`, `pull` (สายธนู + ลูกพลังงาน), `back` (สะพายหลัง), `hide`, `no_bolt`
- `_source\scifi_bow_person.bbmodel` = ตัวคนแบบ vanilla (head, body, rightArm, leftArm, rightItem, …) + ธนูอยู่ใต้ rightItem
  - ท่า: `hold` (ถือ), `draw` (ง้าง), `release` (ปล่อย)
  - key ที่แขน = ท่าของผู้เล่น / key ที่ group `scifi_bow` = ตำแหน่งธนูในมุมบุคคลที่ 3
  - ถ้า key แขนไหนในท่าหนึ่ง ต้อง key แขนนั้นในทั้ง 3 ท่า (build จะเตือน)

สร้างแพ็กใหม่:
```
python _tools\build_scifi_bow.py pack
```
(build สำรอง BP/RP ไว้ใน `_backup` ทุกครั้ง และไม่แตะ manifest.json)

หมายเหตุ: อย่า export ท่าผู้เล่นจาก Blockbench ทับ `RP\animations\scifi_bow_player.animation.json` โดยตรง
ไฟล์นั้น build สร้างให้ (ใส่ระบบ "ปิดในมุมบุคคลที่ 1" + "แขนตามมุมกล้องตอนเล็ง") — ให้ Save bbmodel แล้วรัน build แทน

## การทำงานในเกม
- ไม่ต้องใช้ลูกธนู ยิงแล้วหักหิว 1 แต้ม (= ครึ่งน่อง) ใน Survival/Adventure, Creative ไม่หัก
- หิวไม่พอ = ง้างไม่ได้ ขึ้นข้อความเตือน
- ดาเมจ = ธนูปกติ (ยิงเต็มแรง 6) + 4 → เต็มแรง = 10 (ไม่มีคริติคอลสุ่มแบบธนูปกติ)
- เสียง: หยิบ/สลับมาถือ, ง้าง, ยิง, ยิงโดน (ความดัง ≤ 0.45)
- สะพายหลัง: ถ้ามีธนูในกระเป๋าแต่ไม่ได้ถือ และ "มือซ้าย (ช่องโล่) ว่าง" สคริปต์จะใส่ของโชว์ `mb:scifi_bow_back` ในมือซ้ายเพื่อให้ธนูโผล่บนหลัง
  ถือธนูเมื่อไหร่ของโชว์จะหายเอง ถ้ามือซ้ายมีของอยู่แล้ว (เช่นโล่) จะไม่โชว์บนหลัง
  ใส่ธนูจริงไว้มือซ้ายก็โชว์บนหลังเหมือนกัน

## ยังไม่ได้ทดสอบในเกม
ทุกอย่างทดสอบนอกเกมเท่านั้น (เช็ก JSON, Molang, จำลองสคริปต์, โหลดใน BDS โลกทดลอง)

# กฎที่เจอมากับมือ (ตัวตรวจบังคับให้แล้ว — จดไว้ให้คนอ่าน)

| กฎ | ตรวจที่ไหน | มาจาก |
|---|---|---|
| คอมโพเนนต์ entity ต้องมีใน schema ของ format_version นั้น (`minecraft:pushable` ไม่มีใน 1.26.30 → player.json พังทั้งไฟล์ → "event ไม่มีอยู่จริง") | validators/schema.py (schema ทางการ) | Auto Clothes / Ryuzaki |
| คอมโพเนนต์ไอเทมต้องมีจริง (AI ชอบแต่ง `minecraft:off_hand_equipped`) | validators/schema.py | bench2 |
| `menu_category.group` ต้องมี `minecraft:` นำหน้าตั้งแต่ format 1.21.20 | checks.py | matthias |
| attachable ที่ใช้ `controller.render.item_default` ต้องมี `enchanted` ทั้ง materials/textures | checks.py | Ryuzaki |
| `world.beforeEvents.chatSend` ไม่มีใน @minecraft/server 2.x (stable) | mock/server.mjs (อ่านจาก index.d.ts) | Ryuzaki |
| `isValid` ใน 2.x เป็น property ไม่ใช่ฟังก์ชัน | checks.py + mock | d.ts |
| `applyKnockback` ใน 2.x รับ 2 ค่า `({x,z}, แรงขึ้น)` | mock | d.ts |
| `itemUseOn` ไม่มีใน 2.x → ใช้ `playerInteractWithBlock` | mock | d.ts |
| คำสั่ง custom ในแพ็กเดียวกันต้อง namespace เดียวกัน | (ตัวสร้างไม่ได้ใช้ custom command) | Ryuzaki |
| ไฟล์ entity ของ `minecraft:player` ตัวบนสุดชนะ → ต้องรวม ไม่ใช่ซ้อน | README / คำเตือนตอนสร้างตู้เสื้อผ้า | Auto Clothes |
| attachable ไม่ระบุ binding จะยึดโครงของ render controller ตัวแรก | ตัวสร้างใส่ binding ให้ของถือที่ไม่ได้ rig | Auto Clothes |
| โมเดลที่แขวนบน bone vanilla ไม่ตามท่าของแพ็กที่ใช้โครงตัวเอง (Epic Fight = `P*`) | คำเตือน | Auto Clothes |
| อ่าน ContentLog ของเกมก่อนเดา: `%APPDATA%\Minecraft Bedrock\logs\ContentLog*.txt` | — | ทุกงาน |

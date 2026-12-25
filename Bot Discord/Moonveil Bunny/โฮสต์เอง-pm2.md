# รันบอทร้านบนเครื่องเซิร์ฟของเราเอง (Windows + pm2)

English version: [SELF-HOSTING-PM2.md](SELF-HOSTING-PM2.md)

> **วิธีที่ง่ายกว่า (2.7.4):** ชุด zip สำหรับเซิร์ฟไม่ต้องใช้ pm2 รัน `build_bundle.ps1` แล้วแตกไฟล์ `dist\MoonVeil-Bunny-<เวอร์ชัน>-server.zip` บนเครื่องเซิร์ฟ ดับเบิลคลิก `START-BOT.bat` ส่วน `AUTO-START-ON.bat` ตั้งให้เปิดเองพร้อม Windows · ดู "มีอะไรใหม่ในเวอร์ชัน 2.7.4" ใน [วิธีติดตั้ง.md](วิธีติดตั้ง.md) · เลือกใช้วิธีเดียว ห้ามใช้สองวิธีพร้อมกัน

ร้านไม่ใช้ Discloud แล้ว ไฟล์ `build_zip.ps1` และ `discloud.config` ไม่ต้องใช้ (เก็บไว้เผื่อย้ายกลับ)

**pm2** คอยเปิดบอทใหม่เองเมื่อบอทล่ม ส่วน **Task Scheduler** ของ Windows สั่ง pm2 ให้เปิดบอทตอนเครื่องบูต (คำสั่ง `pm2 startup` ใช้กับ Windows ไม่ได้)

## ก่อนเริ่ม
- **บอท 1 token รันได้ที่เดียว** ปิดตัวที่รันทดสอบอยู่บนเครื่องอื่นก่อน ไม่งั้นบอทตอบซ้ำและยอดเงินแยกเป็นสองไฟล์
- เครื่องเซิร์ฟต้องมี **Node.js 20 ขึ้นไป** (โหลดรุ่น LTS จาก nodejs.org) เช็คด้วย `node -v`
- ตั้ง Windows ไม่ให้ sleep / hibernate (Settings > System > Power)
- ถ้าเปิด Guard Bot อยู่ ต้อง `/guard whitelist-add` บอทร้านก่อน

## 1. ย้ายไฟล์ไปเครื่องเซิร์ฟ
คัดลอกโฟลเดอร์ `Moonveil Bunny` ไปไว้ เช่น `C:\Bots\Moonveil Bunny`
- **ไม่ต้อง** คัดลอก `node_modules` (ติดตั้งใหม่ในข้อ 2)
- **ไม่ต้อง** คัดลอก `data` และ `logs` จากเครื่องที่ใช้ทดสอบ เพราะเป็นข้อมูลทดสอบ (ยอดเงินปลอม)
- ย้าย `.env` ด้วย USB หรือแชร์ไฟล์ในบ้าน **ห้ามส่งทาง Discord หรือแชต**

## 2. ติดตั้ง (ทำครั้งเดียว)
เปิด PowerShell ในโฟลเดอร์บอท แล้วพิมพ์:
```powershell
npm ci --omit=dev
```
```powershell
npm install -g pm2
```
```powershell
npm run setup
```
`npm run setup` ใส่กุญแจเข้ารหัสข้อมูล (`DATA_KEY`) และรหัสผ่านแอดมินลง `.env` แล้ว**โชว์รหัสผ่านแอดมินบนจอครั้งเดียว** จดเก็บไว้ในที่ปลอดภัย
- ถ้า `.env` ที่ย้ายมามี `DATA_KEY` อยู่แล้ว สคริปต์จะไม่เปลี่ยน (เปลี่ยนแล้วข้อมูลเดิมจะเปิดไม่ได้)
- รันเสร็จแล้ว **คัดลอก `.env` ใหม่เก็บใน USB อีกครั้ง** เพราะตอนนี้มีกุญแจข้อมูลอยู่ในนั้นด้วย
- บอทจะไม่ยอมเปิดถ้ายังไม่ได้รันขั้นนี้

## 3. เปิดบอท
```powershell
pm2 start ecosystem.config.js
```
```powershell
pm2 logs moonveil-bunny --lines 20
```
ต้องเห็นบรรทัด `is online` และ `[CMD] Registered commands in ...` (กด Ctrl+C เพื่อออกจากหน้า log บอทยังทำงานต่อ) แล้วบันทึกรายการให้ pm2 จำไว้:
```powershell
pm2 save
```

## 4. ให้เปิดเองตอนเครื่องบูต
เปิด PowerShell แบบ **Run as administrator** ด้วย **บัญชี Windows เดียวกับที่ติดตั้ง pm2** ไปที่โฟลเดอร์บอท แล้วพิมพ์:
```powershell
powershell -ExecutionPolicy Bypass -File .\pm2-boot-task.ps1
```
สคริปต์สร้างงานชื่อ `Moonveil Bunny (pm2)` ใน Task Scheduler ที่สั่ง `pm2 resurrect` หลังบูต 45 วินาที ทำงานได้แม้ยังไม่มีใครล็อกอิน

**ทดสอบ:** รีสตาร์ตเครื่อง รอ 1-2 นาที แล้วพิมพ์ `pm2 status` ต้องเห็น `moonveil-bunny` เป็น `online`

## คำสั่งที่ใช้บ่อย
| ทำอะไร | คำสั่ง |
|---|---|
| ดูสถานะ | `pm2 status` |
| ดู log สด | `pm2 logs moonveil-bunny` |
| เปิดใหม่ | `pm2 restart moonveil-bunny` |
| หยุดบอท | `pm2 stop moonveil-bunny` |

ไฟล์ log อยู่ที่ `logs\out.log` และ `logs\error.log` ในโฟลเดอร์บอท ข้อความบนจอและใน log เป็นภาษาอังกฤษ (ข้อความใน Discord ยังเป็นไปตาม `/ภาษา`)

## อัปเดตบอทเป็นเวอร์ชันใหม่
1. ใน Discord สั่ง `/สำรองข้อมูล ส่งตอนนี้`
2. `pm2 stop moonveil-bunny`
3. คัดลอกไฟล์ใหม่ทับ **ยกเว้น** `.env` `data` `logs`
4. `npm ci --omit=dev`
5. **อัปเดตจากเวอร์ชันก่อน 2.4 (ทำครั้งเดียว):** รัน `npm run setup` จดรหัสผ่านแอดมินที่ขึ้นบนจอ แล้วคัดลอก `.env` ไปเก็บใน USB ถ้าข้ามข้อนี้ บอทจะไม่ยอมเปิด อัปเดตครั้งต่อ ๆ ไปไม่ต้องรันอีก
6. `pm2 restart moonveil-bunny`

ถ้าไฟล์ `ecosystem.config.js` เปลี่ยน ให้ใช้ `pm2 delete moonveil-bunny` แล้ว `pm2 start ecosystem.config.js` และ `pm2 save` แทนข้อ 6

## ย้อนกลับไปเวอร์ชันก่อน 2.4
เวอร์ชันก่อน 2.4 อ่านไฟล์ข้อมูลที่เข้ารหัสไม่ได้ ถ้าเอาโค้ดเก่ามาเปิดกับไฟล์เข้ารหัสเลย **ยอดเงินลูกค้าจะกลายเป็น 0 ทุกคน** ให้ทำตามลำดับนี้เท่านั้น
1. `pm2 stop moonveil-bunny`
2. ขณะที่โค้ด 2.4 ยังอยู่ รัน `npm run unseal` จะได้ไฟล์ `data\database.unsealed.json` ที่อ่านได้ (ใช้ `.env` ตัวเดิม)
3. เอาโค้ดเวอร์ชันเก่ากลับมา **ยกเว้น** `.env` `data` `logs` แล้ว `npm ci --omit=dev`
4. ย้าย `data\database.json` (ตัวเข้ารหัส) ไปเก็บที่อื่น แล้วเปลี่ยนชื่อ `data\database.unsealed.json` เป็น `data\database.json`
5. `pm2 restart moonveil-bunny`

ถ้าจะใช้สำเนาใน `data\backups` แทน: `npm run unseal -- data\backups\ชื่อไฟล์.sealed data\database.unsealed.json` ในข้อ 2
ไฟล์ที่ถอดรหัสแล้วอ่านได้ทุกคน (มียอดเงินและลิงก์ซอง) อย่าส่งต่อ และลบตัวที่ไม่ได้ใช้ทิ้ง

## ข้อมูลร้าน
- `data\database.json` คือยอดเงิน สินค้า ออเดอร์ทั้งหมด **ห้ามลบ** ไฟล์นี้เข้ารหัสไว้ เปิดอ่านด้วยโปรแกรมอื่นไม่ได้
- บอทส่งไฟล์สำรอง (เข้ารหัส) ลงห้องสำรองข้อมูลทุก 24 ชั่วโมงเอง และเก็บสำเนาในเครื่องที่ `data\backups` ทุกชั่วโมง (รายชั่วโมง 48 ไฟล์ล่าสุด สำเนาตอนเปิดบอทและก่อนกู้คืนเก็บแยกอย่างละ 10)
- ถ้าไฟล์ข้อมูลเสีย บอทจะหยุดและบอกวิธีกู้ใน log: คัดลอกไฟล์ล่าสุดใน `data\backups` ไปทับ `data\database.json` แล้ว `pm2 restart moonveil-bunny`
- ไฟล์สำรองแบบเก่า (ก่อน 2.4) ในห้องสำรองข้อมูลยังอ่านได้ พอมีไฟล์ `.sealed.json` อันแรกแล้ว ลบไฟล์ `.json` แบบเก่าทิ้ง และลบ `data\database.json.broken-*` ที่ไม่ใช้แล้ว
- ถ้าเคยมีข้อมูลจริงบน Discloud ให้ย้ายมาด้วย `/สำรองข้อมูล กู้คืน` แล้วแนบไฟล์สำรองล่าสุด (เจ้าของร้านเท่านั้น)

## ความปลอดภัยของ `.env`
- `.env` มี token บอท เบอร์รับซอง TrueMoney กุญแจเข้ารหัสข้อมูล และรหัสผ่านแอดมินที่แปลงแล้ว อย่าแชร์ อย่าอัปขึ้น GitHub อย่าส่งทาง Discord
- **เก็บสำเนา `.env` ไว้ใน USB** ถ้าเครื่องพังแล้วไม่มี `.env` ตัวเดิม ไฟล์สำรองทุกไฟล์จะเปิดไม่ได้
- เปลี่ยนรหัสผ่านแอดมิน (ทีมงานออก หรือรหัสหลุด): `npm run setup -- --new-password` แล้ว `pm2 restart moonveil-bunny`
- ตั้งรหัสผ่านเข้าเครื่องเซิร์ฟ และไม่ให้คนอื่นใช้บัญชีนี้
- ถ้า token หลุด: Developer Portal > Bot > **Reset Token** ใส่ token ใหม่ใน `.env` แล้ว `pm2 restart moonveil-bunny`

## ถ้าบอทไม่ขึ้น
- `pm2 status` ขึ้น `errored` = เปิดไม่ผ่านติดกัน 10 ครั้ง pm2 เลยหยุดลอง ดูสาเหตุด้วย `pm2 logs moonveil-bunny --lines 50`
- token ผิดหรือถูก Reset: แก้ `.env` แล้ว `pm2 restart moonveil-bunny`
- log ขึ้น `There is no DATA_KEY in .env yet` หรือ `The staff password is not set`: รัน `npm run setup` แล้ว `pm2 restart moonveil-bunny`
- log ขึ้น `DATA_KEY does not match it`: เอา `.env` ตัวเดิมที่เก็บไว้มาใส่ (ห้ามสร้างกุญแจใหม่ทับ)
- `Used disallowed intents`: เปิด intents ที่บอทใช้ใน Developer Portal > Bot (ดู วิธีติดตั้ง.md)
- โหมดเติมซองอัตโนมัติใช้ได้ไหม ดูที่ `/ตรวจระบบ` (เครื่องที่อยู่ในไทยมีโอกาสใช้ได้มากกว่าโฮสต์ต่างประเทศ)

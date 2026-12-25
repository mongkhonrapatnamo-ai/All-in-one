# 🐰 Moonveil Bunny — วิธีตั้งค่า Backend

ทำตามขั้นตอนด้านล่างเพื่อเปิดระบบตรวจสลิปและส่งไฟล์จริง  
ใช้เวลาประมาณ **15–20 นาที**

---

## ขั้นตอนที่ 1 — สมัคร Supabase (ฟรี)

1. ไปที่ **[supabase.com](https://supabase.com)** → คลิก **Start your project**
2. Login ด้วย GitHub หรืออีเมล
3. คลิก **New project** → ตั้งชื่อ เช่น `moonveil-bunny`
4. เลือก Region: **Southeast Asia (Singapore)**
5. รอประมาณ 2 นาที

---

## ขั้นตอนที่ 2 — ตั้งค่าฐานข้อมูล

1. ใน Supabase Dashboard → คลิก **SQL Editor** (ด้านซ้าย)
2. คลิก **New query**
3. เปิดไฟล์ `backend/schema.sql` แล้ว **copy ทั้งหมด** → วางใน SQL Editor → คลิก **Run**
4. ควรเห็น "Success. No rows returned"

### เพิ่ม Google Drive Links ให้สินค้า

1. ไปที่ **Table Editor** → เลือกตาราง `products`
2. แก้ `download_url` แต่ละแถวเป็น Google Drive link จริง

**วิธีได้ Google Drive Link:**
- อัปโหลดไฟล์สินค้าไปที่ Google Drive
- คลิกขวาที่ไฟล์ → **Share** → เปลี่ยน access เป็น **"Anyone with the link"**
- คลิก **Copy link** → วางใน `download_url`

---

## ขั้นตอนที่ 3 — สมัคร EasySlip (ตรวจสลิป)

1. ไปที่ **[developer.easyslip.com](https://developer.easyslip.com)**
2. คลิก **สมัครใช้งาน** → กรอกข้อมูล
3. เมื่อ login เข้ามาแล้ว → ไปที่ **API Keys**
4. คลิก **สร้าง API Key** → copy เก็บไว้

> ค่าบริการ: ~฿0.50 ต่อสลิป (เครดิตแรกฟรี 50 บาท)

---

## ขั้นตอนที่ 4 — Deploy Edge Function

ต้องติดตั้ง **Node.js** ก่อน (ถ้ายังไม่มี) จากนั้น:

### ติดตั้ง Supabase CLI
เปิด Command Prompt หรือ Terminal แล้วพิมพ์:
```bash
npm install -g supabase
```

### Login และ Link Project
```bash
# Login
supabase login

# หา Project Reference จาก Supabase Dashboard → Settings → General → Reference ID
supabase link --project-ref YOUR_PROJECT_REF
```

### Deploy Function
```bash
# รันจากใน folder  "D:\Project MB Website"
cd "D:\Project MB Website"
supabase functions deploy verify-payment --no-verify-jwt
```

### ตั้งค่า Secrets (API Keys)
```bash
supabase secrets set EASYSLIP_API_KEY=วาง_api_key_จาก_easyslip_ที่นี่
supabase secrets set PROMPTPAY_PHONE=0841019191
```
> เปลี่ยน `0841019191` เป็นเบอร์ PromptPay จริงของคุณ (ต้องตรงกับใน `index.html`)

---

## ขั้นตอนที่ 5 — อัปเดต index.html

เปิด `index.html` แล้วหาส่วนนี้ (ประมาณบรรทัด 729):

```javascript
const SUPABASE_URL  = 'https://YOUR_PROJECT_REF.supabase.co';
const SUPABASE_ANON_KEY = 'YOUR_ANON_KEY_HERE';
```

**หา URL และ Anon Key ได้ที่:**  
Supabase Dashboard → **Settings** → **API** → copy `URL` และ `anon` `public` key

แทนที่ค่า placeholder ด้วยค่าจริง เช่น:
```javascript
const SUPABASE_URL  = 'https://abcdefghijkl.supabase.co';
const SUPABASE_ANON_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...';
```

---

## ตรวจสอบว่าพร้อม ✅

- [ ] รัน schema.sql สำเร็จ
- [ ] เพิ่ม Google Drive links ในตาราง `products` แล้ว
- [ ] Deploy Edge Function สำเร็จ (`supabase functions deploy`)
- [ ] ตั้ง secrets สำเร็จ (`EASYSLIP_API_KEY`, `PROMPTPAY_PHONE`)
- [ ] แก้ `SUPABASE_URL` และ `SUPABASE_ANON_KEY` ใน `index.html` แล้ว

เมื่อครบแล้ว: ลองซื้อสินค้า → อัปโหลดสลิป → ระบบจะตรวจสอบและให้ link ดาวน์โหลดอัตโนมัติ!

---

## แก้ไขปัญหาเบื้องต้น

| อาการ | แนวทาง |
|-------|--------|
| "ตรวจสลิปไม่ผ่าน: อ่านสลิปไม่ได้" | ภาพไม่ชัด / ถ่ายไม่ครบ ลองถ่ายใหม่ |
| "จำนวนเงินไม่ตรง" | ยอดโอนไม่ตรงกับราคาสินค้า |
| "เบอร์ผู้รับไม่ตรง" | โอนผิดเบอร์ หรือยังไม่ได้ตั้ง `PROMPTPAY_PHONE` secret |
| "เชื่อมต่อไม่ได้" | `SUPABASE_URL` ใน index.html ยังเป็น placeholder |
| Function ไม่ deploy | ลอง `supabase functions deploy verify-payment --debug` |

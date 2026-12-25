"""skinfix.py — 🧍 สกินทุกขนาด -> สกินที่เกมใช้ได้ (ผู้ใช้ 19 พ.ย. 2026: "ทำให้ได้ทุกขนาด")
================================================================
 เดิม: สกินต้องเป็น PNG สี่เหลี่ยมจัตุรัส 64 ขึ้นไป ไม่งั้น "พัง" / อัปโหลดสกินหุ่นไม่ได้
 ตอนนี้ปรับให้เอง (ใช้ Pillow — เครื่องนี้ไม่มี OpenCV) — ไฟล์ของผู้ใช้ไม่ถูกแก้ ใช้รูปที่ปรับแล้วในแอดออน/เว็บเท่านั้น
  • สกินแบบเก่า กว้าง = 2 เท่าของสูง (64x32, HD 128x64 ...) -> แบบใหม่ สี่เหลี่ยมจัตุรัส
      แขน/ขาซ้ายก๊อปจากแขน/ขาขวาแบบกลับซ้าย-ขวา (วิธีเดียวกับที่เกมแปลงสกินเก่า)
  • สี่เหลี่ยมจัตุรัสขนาดแปลก (100, 300, 1000, 3000 ...) -> ขยายเป็นขนาดมาตรฐานถัดไป (128, 512, 1024, 4096) พิกเซลคม
  • เล็กกว่า 64 -> ขยายเป็น 64 · ใหญ่กว่า 4096 (หรือเกินที่ตั้ง max_texture) -> ย่อลง
  • ไม่ใช่สี่เหลี่ยมและไม่ใช่ 2:1 -> ยืดเป็นสี่เหลี่ยม (ลายอาจเพี้ยน — บอกผู้ใช้)
  • รูป .jpg / .webp / .gif (เฉพาะสกินหุ่นในเว็บ) -> แปลงเป็น PNG
 ไม่มี Pillow = ตรวจแบบเดิม (ต้องเป็นสี่เหลี่ยม 64 ขึ้นไป)
"""
import io

SIZES = (64, 128, 256, 512, 1024, 2048, 4096)
MAX = 4096
try:
    from PIL import Image
    OK = True
except Exception:          # noqa: BLE001 — ไม่มี Pillow
    Image = None
    OK = False

# สกินแบบเก่า 64x32 -> 64x64: (x, y, กว้าง, สูง) ของแขน/ขาขวา -> ไปวางที่ (x+dx, y+dy) แบบกลับซ้าย-ขวา (หน่วยสกิน 64)
LEGACY_COPY = [
    (4, 16, 4, 4, 16, 32), (8, 16, 4, 4, 16, 32),
    (0, 20, 4, 12, 24, 32), (4, 20, 4, 12, 16, 32), (8, 20, 4, 12, 8, 32), (12, 20, 4, 12, 16, 32),
    (44, 16, 4, 4, -8, 32), (48, 16, 4, 4, -8, 32),
    (40, 20, 4, 12, 0, 32), (44, 20, 4, 12, -8, 32), (48, 20, 4, 12, -16, 32), (52, 20, 4, 12, -8, 32),
]
OLD_RULE = "สกินต้องเป็น PNG สี่เหลี่ยมจัตุรัส ขนาด 64 ขึ้นไป (เช่น 64, 128, 256, 512, 1024, 2048, 4096)"


def _png_size(data):
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return None


def _top(max_side):
    """ขนาดใหญ่สุดที่ยอม -> ปัดลงเป็นขนาดมาตรฐาน (เช่น max_texture 1000 -> 512)"""
    m = max(64, min(MAX, int(max_side or MAX)))
    return max(s for s in SIZES if s <= m)


def target_size(n, max_side=MAX):
    """ขนาดด้านเดียว -> ขนาดมาตรฐาน (ขยายเป็นขนาดถัดไป ไม่ย่อให้เสียรายละเอียด · ไม่เกิน max_side)"""
    top = _top(max_side)
    t = next((s for s in SIZES if s >= n), MAX)
    return max(64, min(t, top))


def _legacy(im):
    """สกินแบบเก่า (กว้าง 2:1) -> สี่เหลี่ยมจัตุรัส ก๊อปแขน/ขาซ้ายจากขวา (กลับซ้าย-ขวา)"""
    w, h = im.size
    k = w / 64.0
    out = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    for x, y, cw, ch, dx, dy in LEGACY_COPY:
        box = (round(x * k), round(y * k), round((x + cw) * k), round((y + ch) * k))
        part = im.crop(box).transpose(Image.FLIP_LEFT_RIGHT)
        out.paste(part, (round((x + dx) * k), round((y + dy) * k)))
    return out


def normalize(data, max_side=MAX):
    """รูปสกิน (bytes) -> (PNG bytes ที่เกมใช้ได้, [ข้อความว่าทำอะไรให้]) — ใช้ไม่ได้จริง ๆ = ValueError
    รูปที่ถูกอยู่แล้ว (PNG สี่เหลี่ยม ขนาดมาตรฐาน ไม่เกิน max_side) = คืน bytes เดิมทุกไบต์"""
    size = _png_size(data)
    top = _top(max_side)
    if size and size[0] == size[1] and size[0] in SIZES and size[0] <= top:
        return data, []
    if not OK:
        if size and size[0] == size[1] and size[0] >= 64:
            return data, ([f"สกินใหญ่ {size[0]} px เกิน {top} — เครื่องนี้ไม่มี Pillow ย่อให้ไม่ได้"] if size[0] > top else [])
        raise ValueError(OLD_RULE + " — ติดตั้ง Pillow (pip install pillow) แล้วเว็บจะปรับขนาดให้เอง")
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"เปิดรูปสกินไม่ได้ ({e.__class__.__name__}) — ต้องเป็นไฟล์รูป .png") from None
    fmt = (im.format or "").upper()
    im = im.convert("RGBA")
    w, h = im.size
    if w < 8 or h < 4:
        raise ValueError(f"รูปเล็กเกินไป ({w}x{h}) — ไม่ใช่รูปสกิน")
    notes = []
    if fmt and fmt != "PNG":
        notes.append(f"แปลงรูป {fmt} เป็น PNG")
    if w == 2 * h:
        im = _legacy(im)
        notes.append(f"สกินแบบเก่า {w}x{h} -> แปลงเป็น {w}x{w} (แขน/ขาซ้ายก๊อปจากข้างขวา แบบเดียวกับเกม)")
    elif w != h:
        side = max(w, h)
        im = im.resize((side, side), Image.NEAREST)
        notes.append(f"รูปไม่ใช่สี่เหลี่ยม ({w}x{h}) -> ยืดเป็น {side}x{side} (ลายอาจเพี้ยน ควรแก้รูปให้เป็นสี่เหลี่ยม)")
    n = im.size[0]
    t = n if (n in SIZES and n <= top) else target_size(n, top)
    if t != n:
        im = im.resize((t, t), Image.NEAREST if t > n else Image.LANCZOS)
        notes.append(f"ขนาด {n} px -> {t} px ({'ขยาย' if t > n else 'ย่อ'}ให้เป็นขนาดมาตรฐาน)")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue(), notes

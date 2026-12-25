"""
imaging.py — งานรูปภาพของตู้เสื้อผ้า (ย่อสกิน HD, ทำตากระพริบ/ตาเรืองแสง, ไอคอนหน้า)
================================================================
ใช้ OpenCV + numpy (เครื่องนี้มีอยู่แล้ว) — ถ้าไม่มี โปรแกรมยังทำงานได้ แค่ข้ามงานรูปพวกนี้
  [1] โหลด/บันทึก PNG (รองรับชื่อไฟล์ภาษาไทย)
  [2] ย่อรูป (สกิน 4096 -> 1024 ประหยัดแรมการ์ดจอ 16 เท่า)
  [3] ตา: หาตาอัตโนมัติ (บอท), รูปหลับตา, รูปตาเรืองแสง
  [4] ไอคอนหน้า (เอาหน้าจากสกินมาทำรูปในเมนู)
"""
try:
    import cv2
    import numpy as np
    OK = True
except Exception:          # ไม่มีไลบรารี
    cv2 = np = None
    OK = False


# ─────────────────────────────────────────────────────────────
# [1] โหลด / บันทึก
# ─────────────────────────────────────────────────────────────
def load(data):
    """bytes หรือ Path -> array RGBA (สูง, กว้าง, 4) หรือ None"""
    if not OK:
        return None
    if not isinstance(data, (bytes, bytearray)):
        data = open(data, "rb").read()
    a = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None:
        return None
    if a.ndim == 2:
        a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGRA)
    elif a.shape[2] == 3:
        a = cv2.cvtColor(a, cv2.COLOR_BGR2BGRA)
    if a.dtype != np.uint8:
        a = (a / 257).astype(np.uint8)
    return cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)


def png(a):
    ok, buf = cv2.imencode(".png", cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 6])
    if not ok:
        raise ValueError("บันทึกรูปไม่ได้")
    return buf.tobytes()


# ─────────────────────────────────────────────────────────────
# [2] ย่อ
# ─────────────────────────────────────────────────────────────
def limit_size(a, max_side):
    h, w = a.shape[:2]
    if max(h, w) <= max_side:
        return a, False
    k = max_side / max(h, w)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    # ย่อแบบเฉลี่ยพื้นที่ (คมที่สุดสำหรับย่อ) แยกสี/ความใสกันไม่ให้ขอบดำ
    rgb = a[:, :, :3].astype(np.float32) * (a[:, :, 3:4].astype(np.float32) / 255.0)
    al = a[:, :, 3].astype(np.float32)
    rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)
    al = cv2.resize(al, (nw, nh), interpolation=cv2.INTER_AREA)
    safe = np.maximum(al, 1e-3)[:, :, None] / 255.0
    out = np.zeros((nh, nw, 4), np.uint8)
    out[:, :, :3] = np.clip(rgb / safe, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(al, 0, 255).astype(np.uint8)
    return out, True


# ─────────────────────────────────────────────────────────────
# [3] ตา   (region = [x, y, w, h] เป็นสัดส่วน 0-1 ของรูป -> ใช้ได้ทุกความละเอียด)
# ─────────────────────────────────────────────────────────────
def _box(a, r):
    h, w = a.shape[:2]
    x0 = int(round(r[0] * w)); y0 = int(round(r[1] * h))
    x1 = int(round((r[0] + r[2]) * w)); y1 = int(round((r[1] + r[3]) * h))
    x0, x1 = max(0, min(x0, w - 1)), max(1, min(x1, w))
    y0, y1 = max(0, min(y0, h - 1)), max(1, min(y1, h))
    return x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)


def is_slim(a):
    """สกินแขนเล็ก (Alex) ไหม: ช่อง x=54-55, y=20-31 (หน่วย 64) โปร่งใส = แขนเล็ก"""
    h, w = a.shape[:2]
    if h != w:
        return False
    k = w / 64
    block = a[int(20 * k):int(32 * k), int(54 * k):int(56 * k), 3]
    return block.size > 0 and float(block.mean()) < 8


def skin_coverage(a):
    """ด้านหน้าของแต่ละส่วน (ชั้นใน) ทึบกี่ส่วน 0-1 -> {"head","body","rightArm","leftArm","rightLeg","leftLeg"}
    สกินเต็มตัวจะทึบเกือบหมด / สกินที่วาดแค่บางส่วน (เช่นมีแต่หัว หรือมีแต่ชุด) จะมีส่วนที่ใสหมด"""
    k = a.shape[1] / 64
    parts = {"head": (8, 8, 8, 8), "body": (20, 20, 8, 12), "rightArm": (44, 20, 3, 12),
             "leftArm": (36, 52, 3, 12), "rightLeg": (4, 20, 4, 12), "leftLeg": (20, 52, 4, 12)}
    out = {}
    for name, (x, y, w, h) in parts.items():
        block = a[int(y * k):int((y + h) * k), int(x * k):int((x + w) * k), 3]
        out[name] = round(float((block > 128).mean()), 3) if block.size else 0.0
    return out


def is_partial_skin(a):
    """True = สกินไม่ครบตัว -> ใช้แบบ 'ใส่ทับสกินจริง' (ไม่งั้นส่วนที่ไม่ได้วาดจะหายไปทั้งตัว)"""
    return min(skin_coverage(a).values()) < 0.5


def face(a):
    """หน้า 8x8 (ชั้นหน้า + ชั้นหมวก) จากสกิน -> array"""
    k = a.shape[1] / 64
    base = a[int(8 * k):int(16 * k), int(8 * k):int(16 * k)].astype(np.float32)
    over = a[int(8 * k):int(16 * k), int(40 * k):int(48 * k)].astype(np.float32)
    al = over[:, :, 3:4] / 255.0
    out = base.copy()
    out[:, :, :3] = over[:, :, :3] * al + base[:, :, :3] * (1 - al)
    out[:, :, 3] = np.maximum(base[:, :, 3], over[:, :, 3])
    return out.astype(np.uint8)


def face_icon(a, size=64):
    f = face(a)
    return cv2.resize(f, (size, size), interpolation=cv2.INTER_NEAREST if f.shape[0] <= size else cv2.INTER_AREA)


def detect_eyes(a):
    """บอทหาตาบนหน้าสกิน -> [[x,y,w,h], ...] (สัดส่วนของทั้งรูป) — หาไม่เจอคืน []"""
    if a is None or a.shape[0] != a.shape[1]:
        return []
    f = face(a)
    n = f.shape[0]
    rgb, al = f[:, :, :3].astype(np.float32), f[:, :, 3]
    opaque = al > 128
    if opaque.sum() < n * n * 0.3:
        return []
    # [ก] สีผิว = สีที่มีมากที่สุดแถวแก้ม/จมูก (ครึ่งล่าง กลางหน้า)
    zone = opaque[n // 2:, int(n * 0.3):int(n * 0.7)]
    px = rgb[n // 2:, int(n * 0.3):int(n * 0.7)][zone]
    if len(px) < 4:
        px = rgb[opaque]
    q = (px // 24).astype(np.int32)
    keys = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    skin = px[keys == vals[np.argmax(counts)]].mean(axis=0)
    is_skin = (np.sqrt(((rgb - skin) ** 2).sum(axis=2)) < 52) & opaque
    cand = opaque & ~is_skin

    # [ข] หาแถวของตา: ซ้าย-ขวามีของที่ไม่ใช่ผิว "ตรงกันแบบกระจก" + ตรงกลาง (สันจมูก) เป็นผิว
    #     (แถวผม: ตรงกลางเป็นผมด้วย -> ตกรอบ / แถวปาก: ข้าง ๆ เป็นผิว -> ตกรอบ)
    lo, hi = int(n * 0.06), int(n * 0.44)
    left = cand[:, lo:hi]
    right = cand[:, n - hi:n - lo][:, ::-1]
    sym = (left & right).mean(axis=1)
    mid = is_skin[:, int(n * 0.42):int(n * 0.58)].mean(axis=1)
    row = sym * mid
    row[: int(n * 0.2)] = 0                               # แถวบนสุด = หน้าผาก/ผม
    win = max(1, n // 24)
    row = np.convolve(row, np.ones(win) / win, mode="same")
    if row.max() < 0.04:
        return []
    # คิ้ว/ปอยผมก็ซ้าย-ขวาตรงกันเหมือนตา -> แยกด้วย "หน้าตาของตา":
    #   ตามีความต่าง (ตาขาว+ตาดำ) และสีม่านตาสด  ส่วนคิ้ว/ผมเป็นสีเดียวทึบ ๆ
    strong = row >= row.max() * 0.35
    runs, y = [], 0
    while y < n:
        if strong[y]:
            s = y
            while y < n and strong[y]:
                y += 1
            runs.append((s, y))
        y += 1
    luma = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    side_cols = np.zeros(n, bool)
    side_cols[lo:hi] = True
    side_cols[n - hi:n - lo] = True
    best_run, best_score = runs[-1], -1.0
    for s, e in runs:
        m = cand[s:e] & side_cols[None, :]
        if m.sum() < 3:
            continue
        lv, sv = luma[s:e][m], sat[s:e][m]
        look = float(lv.std() / 128 + sv.mean() / 255)
        score = float(row[s:e].max()) * (0.3 + look)
        if score > best_score:
            best_run, best_score = (s, e), score
    s, e = best_run
    peak = s + int(np.argmax(row[s:e]))
    keep = row >= row[peak] * 0.45
    y0 = peak
    while y0 > 0 and keep[y0 - 1]:
        y0 -= 1
    y1 = peak
    while y1 < n - 1 and keep[y1 + 1]:
        y1 += 1
    y1 += 1
    if y1 - y0 > n * 0.4:                                 # สูงเกินไป ไม่น่าใช่ตา
        return []

    # [ค] ในแถวนั้น หาความกว้างของตาแต่ละข้าง
    boxes = []
    pad = max(1, n // 64)
    k = 8 / (64 * n)        # pixel ของหน้า -> สัดส่วนของรูปเต็ม (หน้าเริ่มที่ 8,8)
    band = cand[y0:y1]
    for xs_range in ((0, int(n * 0.47)), (int(n * 0.53), n)):
        cols = np.nonzero(band[:, xs_range[0]:xs_range[1]].mean(axis=0) > 0.2)[0]
        if len(cols) == 0:
            continue
        x0, x1 = xs_range[0] + cols.min(), xs_range[0] + cols.max() + 1
        bx, by = max(0, x0 - pad), max(0, y0 - pad)
        bw, bh = min(n - bx, x1 - x0 + 2 * pad), min(n - by, y1 - y0 + 2 * pad)
        boxes.append([round(float((n + bx) * k), 5), round(float((n + by) * k), 5),
                      round(float(bw * k), 5), round(float(bh * k), 5)])
    return boxes


def overlay_regions(regions):
    """ตาบนหน้าสกิน (ชั้นหน้า x 8-16) -> ตำแหน่งเดียวกันบนชั้นหมวก (x 40-48) — ตาบางสกินวาดไว้ชั้นนอก"""
    out = []
    for r in regions:
        if 8 / 64 <= r[0] and r[0] + r[2] <= 16 / 64 + 1e-6 and 8 / 64 <= r[1] and r[1] + r[3] <= 16 / 64 + 1e-6:
            out.append([r[0] + 0.5, r[1], r[2], r[3]])
    return out


def _eye_shape(a, r, skin):
    """ในกรอบตา 1 ข้าง -> (สีเปลือกตา, mask ของพิกเซลที่เป็นตาจริง ๆ)"""
    x0, y0, x1, y1 = _box(a, r)
    above = a[max(0, y0 - max(1, (y1 - y0) // 2)):y0, x0:x1]
    src = above if above.size else a[y0:y1, x0:x1]
    px = src.reshape(-1, 4)
    px = px[px[:, 3] > 128] if (px[:, 3] > 128).any() else px
    lid = np.median(px, axis=0).astype(np.uint8)
    lid[3] = 255
    sub = a[y0:y1, x0:x1].astype(np.int16)
    # พิกเซลที่เป็น "ตา" = ต่างจากสีเปลือกตา (หรือมีตาวาดอยู่บนชั้นหมวก)
    eye = (np.abs(sub[:, :, :3] - lid[:3].astype(np.int16)).sum(axis=2) > 60) & (sub[:, :, 3] > 0)
    if skin:
        for o in overlay_regions([r]):
            ox0, oy0, ox1, oy1 = _box(a, o)
            osub = a[oy0:oy1, ox0:ox1, 3]
            hh, ww = min(eye.shape[0], osub.shape[0]), min(eye.shape[1], osub.shape[1])
            eye[:hh, :ww] |= osub[:hh, :ww] > 0
    if not eye.any():
        eye[:] = True
    return lid, eye


def blink_texture(a, regions, skin=False):
    """รูปหลับตา: ระบายตาด้วยสีเปลือกตา (สีแถวเหนือตา) + เส้นขนตาด้านล่าง
    skin=True: ล้างชั้นหมวกตรงตาด้วย (ไม่งั้นตาที่วาดไว้ชั้นนอกจะยังลืมอยู่)"""
    out = a.copy()
    if skin:
        for r in overlay_regions(regions):
            x0, y0, x1, y1 = _box(a, r)
            out[y0:y1, x0:x1, 3] = 0
    h, w = a.shape[:2]
    line = max(1, int(round(w / 64 / 3)))         # ความหนาเส้นขนตา ~1/3 pixel ของสกิน 64
    for r in regions:
        x0, y0, x1, y1 = _box(a, r)
        lid, eye = _eye_shape(a, r, skin)
        region = out[y0:y1, x0:x1]
        region[eye] = lid
        # ขนตา: เส้นโค้งตามขอบล่างของตาแต่ละคอลัมน์ (เหมือนหลับตาจริง)
        lash = np.append((np.array(lid[:3], np.float32) * 0.3).astype(np.uint8), 255)
        for c in range(eye.shape[1]):
            rows = np.nonzero(eye[:, c])[0]
            if len(rows):
                bottom = rows.max()
                region[max(0, bottom - line + 1):bottom + 1, c] = lash
    return out


def glow_texture(a):
    """รูปชั้นเรืองแสง (ทำแบบชั้นเรืองแสงของวอร์เดน): พิกเซลตาทึบเต็ม ที่เหลือใสเต็ม
    ความสว่างไปตั้งที่ตัวควบคุมการวาด (color.a) ไม่ใช่ในรูป"""
    out = a.copy()
    out[:, :, 3] = np.where(out[:, :, 3] >= 128, 255, 0).astype(np.uint8)
    # สีตาสดขึ้น/สว่างขึ้นนิดหน่อย ให้ดูเป็นแสงในที่มืด
    hsv = cv2.cvtColor(np.ascontiguousarray(out[:, :, :3]), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[:, :, 1] = np.minimum(255, hsv[:, :, 1] * 1.15)
    hsv[:, :, 2] = np.minimum(255, hsv[:, :, 2] * 0.6 + 102)
    out[:, :, :3] = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    return out


def glow_mask(a, regions, skin=False):
    """เฉพาะพิกเซลที่เป็นตาจริง ๆ (ไม่เอาผิวรอบตา) — skin=True: รวมตาที่วาดบนชั้นหมวกด้วย"""
    out = np.zeros_like(a)
    for r in regions:
        x0, y0, x1, y1 = _box(a, r)
        _, eye = _eye_shape(a, r, False)
        dst, src = out[y0:y1, x0:x1], a[y0:y1, x0:x1]
        dst[eye] = src[eye]
        if skin:
            for o in overlay_regions([r]):
                ox0, oy0, ox1, oy1 = _box(a, o)
                if (a[oy0:oy1, ox0:ox1, 3] > 0).mean() < 0.05:
                    continue                                   # ชั้นหมวกตรงนั้นว่าง
                _, oeye = _eye_shape(a, o, False)
                if not eye.all() and eye.mean() > 0.05:
                    # ชั้นหน้ามีตาชัดเจน -> ชั้นหมวกเอาเฉพาะจุดที่ทับตาและสีคล้ายตาข้างใต้
                    # (ไม่เอาปอยผม/ขนตาที่วาดไว้ชั้นนอก)
                    hh, ww = min(oeye.shape[0], eye.shape[0]), min(oeye.shape[1], eye.shape[1])
                    diff = np.abs(a[oy0:oy0 + hh, ox0:ox0 + ww, :3].astype(np.int16)
                                  - a[y0:y0 + hh, x0:x0 + ww, :3].astype(np.int16)).sum(axis=2)
                    keep = np.zeros_like(oeye)
                    keep[:hh, :ww] = eye[:hh, :ww] & (diff < 90)
                    oeye &= keep
                odst, osrc = out[oy0:oy1, ox0:ox1], a[oy0:oy1, ox0:ox1]
                odst[oeye] = osrc[oeye]
    out[:, :, 3] = np.where(out[:, :, 3] > 0, 255, 0).astype(np.uint8)
    return out


# ─────────────────────────────────────────────────────────────
# [3b] ตาดำ (ม่านตา + รูม่านตา) — ตาเรืองแสงแบบยางลบ (ผู้ใช้สอน 30 ต.ค.)
#   ผู้ใช้ลบ "เฉพาะตาดำ" ด้วยยางลบ opacity 100-150: ไม่ลบตาขาว ไม่ลบเส้นขนตา/เปลือกตา ไม่ลบผิว
#   (เทียบกับที่ผู้ใช้ลบเองจริง 2 ชุด: ชุดตาน้ำตาลตรงทุกพิกเซล / ชุดตาชมพูบนผิวขาวมาก ถูก ~85%)
#   บอทไม่แน่ใจ (ตา 2 ข้างได้ผลไม่เหมือนกัน / ไปโดนผม) = ไม่ลบให้ แล้วบอกผู้ใช้
# ─────────────────────────────────────────────────────────────
def _lab(rgb):
    f = (rgb.astype(np.float32) / 255.0).reshape(-1, 1, 3)
    return cv2.cvtColor(f, cv2.COLOR_RGB2LAB).reshape(rgb.shape[:-1] + (3,))


def solid(a):
    """พิกเซลกึ่งใส (ตาที่ลบด้วยยางลบไว้แล้ว) นับเป็นทึบ — ไว้ให้บอทหาตาเจอเหมือนเดิม"""
    out = a.copy()
    out[:, :, 3] = np.where(a[:, :, 3] > 0, 255, 0).astype(np.uint8)
    return out


def face_colors(a):
    """สีผิว (แก้ม/จมูก) + สีผม (แถวบนสุดของหน้า ถ้าไม่ใช่ผิว) จากหน้าผังสกิน -> Lab"""
    f = face(a)
    n = f.shape[0]
    rgb, al = f[:, :, :3].astype(np.float32), f[:, :, 3]
    zone = al[n // 2:, int(n * 0.3):int(n * 0.7)] > 128
    px = rgb[n // 2:, int(n * 0.3):int(n * 0.7)][zone]
    if len(px) < 4:
        px = rgb[al > 128] if (al > 128).any() else rgb.reshape(-1, 3)
    q = (px // 24).astype(np.int32)
    keys = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    skin = px[keys == vals[np.argmax(counts)]].mean(axis=0)
    skin_lab = _lab(skin.reshape(1, 1, 3).astype(np.uint8))[0, 0]
    top = rgb[: max(1, n // 8)][al[: max(1, n // 8)] > 128]
    hair_lab = None
    if len(top) >= 2:
        tl = _lab(top.reshape(-1, 1, 3).astype(np.uint8)).reshape(-1, 3)
        far = tl[np.linalg.norm(tl - skin_lab, axis=1) > 15]
        if len(far) >= max(2, len(tl) // 3):
            hair_lab = np.median(far, axis=0)
    return skin_lab, hair_lab


def _outside_palette(a, regions):
    """สีของหัวส่วนที่ไม่ใช่ตา (บน/ข้าง/หลังหัว + หน้านอกกรอบตา ทั้งชั้นหัวและชั้นหมวก) = ผม ผิว แก้มแดง คิ้ว ปาก
    สีที่มีตรงนี้เยอะ ไม่ใช่ตาดำ"""
    h, w = a.shape[:2]
    k = w / 64
    head = np.zeros((h, w), bool)
    head[0:int(16 * k), 0:int(64 * k)] = True
    for r in regions:
        x0, y0, x1, y1 = _box(a, r)
        pad = max(1, int(round(0.3 * (y1 - y0))))
        for dx in (0, int(32 * k), -int(32 * k)):
            xa, xb = x0 + dx - pad, x1 + dx + pad
            if xb <= 0 or xa >= w:
                continue
            head[max(0, y0 - pad):min(h, y1 + pad), max(0, xa):min(w, xb)] = False
    px = a[:, :, :3][head & (a[:, :, 3] > 128)]
    if len(px) == 0:
        return None
    q = np.round(_lab(px.reshape(-1, 1, 3)).reshape(-1, 3) / 3).astype(np.int32)
    uq, cnt = np.unique(q, axis=0, return_counts=True)
    return uq.astype(np.float32) * 3, cnt.astype(np.float32), float(len(px))


def _rarity(lab, pal):
    """ส่วนของพื้นที่นอกตาที่มีสีใกล้เคียง (ΔE < 10) — น้อย = สีที่มีเฉพาะในตา"""
    flat = lab.reshape(-1, 3).astype(np.float32)
    out = np.zeros(len(flat), np.float32)
    if pal is not None:
        uq, cnt, total = pal
        for i in range(0, len(flat), 512):
            d = np.linalg.norm(flat[i:i + 512, None, :] - uq[None], axis=2)
            out[i:i + 512] = ((d < 10) * cnt[None]).sum(axis=1) / total
    return out.reshape(lab.shape[:-1])


def _cc(mask):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return n, lab, stats


def _fill_holes(m):
    h, w = m.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    pad[1:-1, 1:-1] = m
    cv2.floodFill(pad, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 1)
    return m | (pad[1:-1, 1:-1] == 0)


def _hue_dist(h, h0):
    return np.abs((h - h0 + 180) % 360 - 180)


def _iris_box(a, box, inner, skin_lab, hair_lab, pal):
    """กรอบขยายรอบตา 1 ข้าง (box) + กรอบตาจริงข้างใน (inner, พิกัดในกรอบขยาย) -> mask ตาดำ (ขนาดกรอบตาจริง)
    ดูรอบ ๆ ตาด้วย: ก้อนสีที่ยาวต่อออกไปนอกกรอบตา = ผม/คิ้ว/แก้มแดง ไม่ใช่ตาดำ"""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]
    ix0, iy0, ix1, iy1 = inner
    inbox = np.zeros(sub.shape[:2], bool)
    inbox[iy0:iy1, ix0:ix1] = True
    vis = sub[:, :, 3] > 0                         # ตาที่ลบไว้แล้ว (กึ่งใส) ก็นับ
    lab = _lab(sub[:, :, :3])
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(A, B)
    H = np.degrees(np.arctan2(B, A))
    Ls, Cs = float(skin_lab[0]), float(np.hypot(skin_lab[1], skin_lab[2]))
    dskin = np.linalg.norm(lab - skin_lab, axis=2)
    skinlike = vis & (dskin < 13)
    white = vis & ~skinlike & (((L > 45) & (C < max(9.0, 0.4 * Cs))) | ((L > 85) & (C < 20)))   # ตาขาว/ไฮไลต์
    hairlike = np.zeros_like(vis)
    if hair_lab is not None:                       # ผมที่ห้อยลงมาจากขอบบนกรอบ
        n, lb, st = _cc(vis & (np.linalg.norm(lab - hair_lab, axis=2) < 12))
        for i in range(1, n):
            if st[i, cv2.CC_STAT_TOP] == 0:
                hairlike |= lb == i
    base = vis & ~skinlike & ~hairlike
    area_min = max(1, int(round(0.004 * (ix1 - ix0) * (iy1 - iy0))))
    # ตาขาวก้อนใหญ่ = แถวของช่องตา (ใช้ตัดเส้นขนตาบน/เปลือกตาล่างออกในตาสีเข้ม)
    wn, wl, wst = _cc(white & inbox)
    sclera = np.zeros_like(vis)
    rows = None
    if wn > 1:
        big = 1 + int(np.argmax(wst[1:, cv2.CC_STAT_AREA]))
        if wst[big, cv2.CC_STAT_AREA] >= 2 * area_min:
            sclera = wl == big
            t0, hgt = wst[big, cv2.CC_STAT_TOP], wst[big, cv2.CC_STAT_HEIGHT]
            rows = np.zeros(vis.shape[0], bool)
            rows[t0:t0 + hgt] = True
            for i in range(1, wn):
                if i != big and wst[i, cv2.CC_STAT_AREA] >= 0.5 * wst[big, cv2.CC_STAT_AREA]:
                    sclera |= wl == i
    highlight = white & ~sclera
    out = np.zeros_like(vis)
    mode = "none"
    # [ก] ตาสี: แบ่งสีเป็นกลุ่ม (k-means) แล้วหาก้อนที่ "เป็นตาดำที่สุด" — สีที่แทบไม่มีนอกตา, เป็นก้อนไม่ใช่เส้น,
    #     อยู่กลางกรอบ, ไม่ล้นออกนอกกรอบตา
    rar = _rarity(lab, pal)
    cand = base & ~white & (C > max(8.0, Cs + 4)) & (dskin > 12) & (L > 24) & (rar < 0.03)
    npx = int(cand.sum())
    if npx >= area_min:
        kk = int(min(5, max(1, npx // 25)))
        cl = np.full(vis.shape, -1, np.int32)
        if kk > 1:
            cv2.setRNGSeed(7)
            _, labels, _ = cv2.kmeans(lab[cand].astype(np.float32), kk, None,
                                      (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3,
                                      cv2.KMEANS_PP_CENTERS)
            cl[cand] = labels.ravel()
        else:
            cl[cand] = 0
        bh, bw = vis.shape
        ih, iw = iy1 - iy0, ix1 - ix0
        comps = []
        for c in range(kk):
            n, lb, st = _cc(cl == c)
            for i in range(1, n):
                ar = st[i, cv2.CC_STAT_AREA]
                if ar < area_min:
                    continue
                m = lb == i
                out_frac = float((m & ~inbox).sum()) / ar
                if out_frac > 0.5 or not (m & inbox).any():
                    continue
                bx, by, cw, ch = (st[i, cv2.CC_STAT_LEFT], st[i, cv2.CC_STAT_TOP],
                                  st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT])
                fill = ar / float(cw * ch)
                elong = max(cw, ch) / max(1.0, min(cw, ch))
                score = ar * (float(C[m].mean()) + 10) * (0.4 + fill) / (1 + max(0.0, elong - 3.5))
                score /= 1.0 + (float(np.median(rar[m])) / 0.002) ** 2     # สีที่มีนอกตาด้วย (ผม/แก้ม) คะแนนตกแรง
                score *= max(0.03, 1.0 - 1.8 * out_frac)
                edges = int(by == 0) + int(bx == 0) + int(bx + cw >= bw) + int(by + ch >= bh)
                score *= (1.0, 0.3, 0.1, 0.05, 0.05)[edges]
                d = ((by + ch / 2 - (iy0 + ih / 2)) / ih) ** 2 + ((bx + cw / 2 - (ix0 + iw / 2)) / iw) ** 2
                score *= 1.0 - min(0.6, 2 * d)
                comps.append((score, m))
        if comps:
            # ก้อนที่ติดกันและโทนเดียวกัน = ตาดำอันเดียวกัน (ม่านตาไล่สีถูกแบ่งหลายก้อน) -> รวมคะแนน
            labs = [lab[m].mean(axis=0) for _, m in comps]
            hues = [float(np.degrees(np.arctan2(v[2], v[1]))) for v in labs]
            dil = [cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) for _, m in comps]
            par = list(range(len(comps)))

            def root(i):
                while par[i] != i:
                    par[i] = par[par[i]]
                    i = par[i]
                return i
            for i in range(len(comps)):
                for j in range(i + 1, len(comps)):
                    if (dil[i] & comps[j][1]).any() and (abs((hues[i] - hues[j] + 180) % 360 - 180) < 30
                                                         or np.linalg.norm(labs[i] - labs[j]) < 22):
                        par[root(i)] = root(j)
            groups = {}
            for i, (s, m) in enumerate(comps):
                g = groups.setdefault(root(i), [0.0, np.zeros_like(vis)])
                g[0] += s
                g[1] |= m
            comps = sorted(groups.values(), key=lambda x: -x[0])
            best, out = comps[0][0], comps[0][1].copy()
            lab0 = lab[out].mean(axis=0)
            h0 = float(np.degrees(np.arctan2(lab0[2], lab0[1])))
            c0 = float(np.hypot(lab0[1], lab0[2]))
            changed = True                          # ก้อนสีเดียวกันอีกก้อน (ตา 2 กลีบ) / ติดกันโทนเดียวกัน
            while changed:
                changed = False
                near = cv2.dilate(out.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                for s, m in comps[1:]:
                    if (m & out).any():
                        continue
                    lm = lab[m].mean(axis=0)
                    hm = float(np.degrees(np.arctan2(lm[2], lm[1])))
                    same = np.linalg.norm(lm - lab0) < 22 or (abs((hm - h0 + 180) % 360 - 180) < 25
                                                             and np.hypot(lm[1], lm[2]) > 0.45 * c0)
                    if same and ((m & near).any() or s >= 0.3 * best):
                        out |= m
                        changed = True
            # ส่วนที่อ่อนกว่าของม่านตา (ไล่สี) โทนเดียวกัน — โตได้แค่ลง/ออกข้างในแนวตาดำ ไม่ขึ้นไปบนผิวเหนือตา
            cm = float(np.median(C[out]))
            grow = base & ~sclera & (_hue_dist(H, h0) < 20) & (C > max(8.0, 0.5 * cm)) & (dskin > 13) & (rar < 0.02)
            ys_, xs_ = np.nonzero(out)
            lim = np.zeros_like(vis)
            lim[ys_.min():, max(0, xs_.min() - 1):xs_.max() + 2] = True
            grow &= lim
            for _ in range(max(2, int(round(min(vis.shape) * 0.25)))):
                nxt = (cv2.dilate(out.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & grow) | out
                if nxt.sum() == out.sum():
                    break
                out = nxt
            mode = "chroma"
    # [ข] ตาเข้ม (น้ำตาล/ดำ/เทา): ไม่มีสีสด -> ช่องตา (แถวของตาขาว) ส่วนที่ไม่ใช่ตาขาว/ผิว ที่ติดกับจุดเข้ม
    if mode == "none":
        cand = base & ~sclera & inbox
        if rows is not None:
            cand &= rows[:, None]
        dark = cand & (L < Ls * 0.66)
        n, lb, st = _cc(cand)
        best, bi = 0, 0
        for i in range(1, n):
            d = int((dark & (lb == i)).sum())
            if d > best:
                best, bi = d, i
        if best >= area_min:
            out = lb == bi
            for i in range(1, n):
                if i != bi and int((dark & (lb == i)).sum()) >= 0.3 * best:
                    out |= lb == i
            mode = "dark"
    if not out.any():
        return out[iy0:iy1, ix0:ix1]
    # [ค] เติมรู (รูม่านตา/ไฮไลต์ข้างในตาดำ) ไม่ข้ามไปเอาผิว/ตาขาวข้าง ๆ
    out = _fill_holes(out) & vis & ~skinlike & ~sclera
    near = cv2.dilate(out.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    ys_, xs_ = np.nonzero(out)
    inside = np.zeros_like(vis)
    inside[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1] = True
    out |= highlight & near & inside
    if rows is not None and mode == "dark":
        out &= rows[:, None]
    out &= inbox
    # ตาดำ = ก้อนเดียว (+เศษที่ติดกัน) — ก้อนที่อยู่ห่างออกไป (ปอยผม/ขนตาข้าง ๆ) ทิ้ง
    n, lb, st = _cc(out)
    if n > 2:
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        near = cv2.dilate((lb == big).astype(np.uint8), np.ones((3, 3), np.uint8),
                          iterations=max(1, (ix1 - ix0) // 12)).astype(bool)
        keep = lb == big
        for i in range(1, n):
            if i != big and (near & (lb == i)).any():
                keep |= lb == i
        out = keep
    return out[iy0:iy1, ix0:ix1]


def _ext(a, box):
    """กรอบตา -> (กรอบขยายรอบตา, กรอบตาในพิกัดกรอบขยาย) — ไม่ล้นออกนอกหน้า (ชั้นหน้า/ชั้นหมวก) ของผังสกิน"""
    h, w = a.shape[:2]
    k = w / 64
    x0, y0, x1, y1 = box
    fx0, fx1, fy0, fy1 = 0, w, 0, h
    for lo in (8, 40):
        if lo * k <= x0 and x1 <= (lo + 8) * k + 1 and 8 * k <= y0 and y1 <= 16 * k + 1:
            fx0, fx1, fy0, fy1 = int(lo * k), int((lo + 8) * k), int(8 * k), int(16 * k)
    my, mx = max(2, (y1 - y0) // 2), max(2, (x1 - x0) // 5)
    ex0, ey0 = max(fx0, x0 - mx), max(fy0, y0 - my)
    ex1, ey1 = min(fx1, x1 + mx), min(fy1, y1 + my)
    return (ex0, ey0, ex1, ey1), (x0 - ex0, y0 - ey0, x1 - ex0, y1 - ey0)


def _check_pair(a, boxes, masks, skin_lab):
    """ตา 2 ข้างต้องได้ผลคล้ายกัน + ดูเป็นตาดำจริง — ไม่งั้นบอทน่าจะจับผม/เส้นเปลือกตาผิด -> ไม่ลบให้"""
    if len(masks) != 2:
        return bool(masks) and all(m.any() for m in masks), "จำนวนกรอบตาไม่ใช่ 2"
    (ba, ma), (bb, mb) = zip(boxes, masks)
    if not ma.any() or not mb.any():
        return False, "เจอตาดำข้างเดียว"
    sa, sb = int(ma.sum()), int(mb.sum())
    if min(sa, sb) / max(sa, sb) < 0.35:
        return False, f"ตาดำ 2 ข้างขนาดต่างกันมาก ({sa} กับ {sb} จุด)"
    la = _lab(a[ba[1]:ba[3], ba[0]:ba[2], :3])[ma].mean(axis=0)
    lb_ = _lab(a[bb[1]:bb[3], bb[0]:bb[2], :3])[mb].mean(axis=0)
    if np.linalg.norm(la - lb_) > 25:
        return False, "สีตาดำ 2 ข้างต่างกันมาก"
    for (x0, y0, x1, y1), m in ((ba, ma), (bb, mb)):
        sub = a[y0:y1, x0:x1]
        ring = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m & (sub[:, :, 3] > 0)
        if ring.sum() >= 4:
            rl = _lab(sub[:, :, :3])[ring]
            if float((np.linalg.norm(rl - skin_lab, axis=1) < 13).mean()) > 0.7:
                return False, "รอบ ๆ ที่บอทเลือกเป็นผิวเกือบหมด (น่าจะเป็นผม/แก้ม)"
            eyeish = (rl[:, 0] < 0.5 * skin_lab[0]) | ((rl[:, 0] > 45) & (np.hypot(rl[:, 1], rl[:, 2]) < 10))
            if float(eyeish.mean()) < 0.15:
                return False, "รอบ ๆ ที่บอทเลือกไม่มีขนตา/ตาขาว/รูม่านตาเลย"
        if m.sum() > 0.45 * m.size:
            return False, "ที่บอทเลือกใหญ่เกือบทั้งกรอบตา"
        xs = np.nonzero(m.any(axis=0))[0]
        if xs.min() == 0 or xs.max() == m.shape[1] - 1:
            return False, "ที่บอทเลือกชนขอบกรอบตา (น่าจะเป็นผมที่ห้อยเข้ามา)"
    ya, xa = [v.mean() for v in np.nonzero(ma)]
    yb, xb = [v.mean() for v in np.nonzero(mb)]
    ra, rb = (xa / ma.shape[1], ya / ma.shape[0]), (xb / mb.shape[1], yb / mb.shape[0])
    if not (0.15 <= ra[0] <= 0.85 and 0.15 <= rb[0] <= 0.85):
        return False, "ที่บอทเลือกอยู่ริมกรอบตา (น่าจะเป็นผมข้างหน้า)"
    if abs(ra[1] - rb[1]) > 0.3 or min(abs(ra[0] - (1 - rb[0])), abs(ra[0] - rb[0])) > 0.25:
        return False, "ตำแหน่งตาดำ 2 ข้างไม่ตรงกัน"
    return True, ""


def iris_mask(a, regions, skin=False, info=None):
    """เฉพาะตาดำ (ม่านตา + รูม่านตา + ไฮไลต์ในตาดำ) — ไม่เอาตาขาว ขนตา เปลือกตา ผิว ผม
    skin=True: รวมตาที่วาดบนชั้นหมวก (เฉพาะตรงที่ทับตาดำชั้นใน — ชั้นหมวกมักมีปอยผมหน้าม้า)
    info (dict) -> ok (ตา 2 ข้างสอดคล้องกัน), why (เหตุผลถ้าไม่), boxes/masks (ไว้ทำรูปหลับตา)"""
    out = np.zeros_like(a)
    skin_lab, hair_lab = face_colors(a)
    pal = _outside_palette(a, regions)
    boxes, masks = [], []
    for r in regions:
        x0, y0, x1, y1 = _box(a, r)
        eb, ib = _ext(a, (x0, y0, x1, y1))
        m = _iris_box(a, eb, ib, skin_lab, hair_lab, pal)
        dst, src = out[y0:y1, x0:x1], a[y0:y1, x0:x1]
        dst[m] = src[m]
        both = m.copy()
        if skin:
            for o in overlay_regions([r]):
                ox0, oy0, ox1, oy1 = _box(a, o)
                if (a[oy0:oy1, ox0:ox1, 3] > 0).mean() < 0.05:
                    continue
                eb, ib = _ext(a, (ox0, oy0, ox1, oy1))
                om = _iris_box(a, eb, ib, skin_lab, hair_lab, pal)
                hh, ww = min(om.shape[0], m.shape[0]), min(om.shape[1], m.shape[1])
                om = om[:hh, :ww]
                if m.any():
                    om = om & cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)[:hh, :ww]
                odst, osrc = out[oy0:oy0 + hh, ox0:ox0 + ww], a[oy0:oy0 + hh, ox0:ox0 + ww]
                odst[om] = osrc[om]
                both[:hh, :ww] |= om
        boxes.append((x0, y0, x1, y1))
        masks.append(both)
    if info is not None:
        ok, why = _check_pair(a, boxes, masks, skin_lab)
        info.update(ok=ok, why=why, boxes=boxes, masks=masks)
    out[:, :, 3] = np.where(out[:, :, 3] > 0, 255, 0).astype(np.uint8)
    return out


def user_glow(a, regions):
    """ตาที่ผู้ใช้ลบเองใน Blockbench (ยางลบ opacity) = พิกเซลกึ่งใสตรงตา ความทึบเท่ากัน -> mask (bool) หรือ None
    ไม่มีกรอบตา -> ดูทั้งหน้าของผังสกิน (ชั้นหน้า + ชั้นหมวก)"""
    h, w = a.shape[:2]
    k = w / 64
    semi = (a[:, :, 3] >= 8) & (a[:, :, 3] <= 247)
    zone = np.zeros((h, w), bool)
    if regions:
        for r in regions:
            x0, y0, x1, y1 = _box(a, r)
            py, px = max(1, (y1 - y0) // 2), max(1, (x1 - x0) // 4)
            for dx in (0, int(32 * k)):
                zone[max(0, y0 - py):min(h, y1 + py), max(0, x0 + dx - px):min(w, x1 + dx + px)] = True
    else:
        zone[int(8 * k):int(16 * k), int(8 * k):int(16 * k)] = True
        zone[int(8 * k):int(16 * k), int(40 * k):int(48 * k)] = True
    m = semi & zone
    if int(m.sum()) < 8:
        return None
    # ยางลบ opacity คงที่ -> ความทึบเท่ากันทั้งก้อน (เช่น 112 ทุกจุด) / ขอบลายของคนวาดเอง (กึ่งใสหลายค่าปน ๆ) ไม่ใช่
    vals, cnt = np.unique(a[:, :, 3][m], return_counts=True)
    v = int(vals[np.argmax(cnt)])
    if not (40 <= v <= 215) or cnt.max() < max(8, 0.6 * m.sum()):
        return None
    return m & (a[:, :, 3] == v) | (m & (np.abs(a[:, :, 3].astype(np.int16) - v) <= 3))


def iris_from_mask(a, regions, mask):
    """ตาดำจาก mask ที่รู้อยู่แล้ว (เช่นตาที่ผู้ใช้ลบเองใน Blockbench = ตาดำของจริง) -> info แบบ iris_mask (ไว้ทำรูปหลับตา)"""
    k = a.shape[1] / 64
    boxes, masks = [], []
    for r in regions:
        x0, y0, x1, y1 = _box(a, r)
        m = mask[y0:y1, x0:x1].copy()
        o = mask[y0:y1, x0 + int(32 * k):x1 + int(32 * k)]            # ที่ลบบนชั้นหมวกด้วย
        m[:o.shape[0], :o.shape[1]] |= o
        boxes.append((x0, y0, x1, y1))
        masks.append(m)
    ok = bool(masks) and all(m.any() for m in masks)
    return {"ok": ok, "why": "" if ok else "ตาที่ลบเองมีไม่ครบทุกข้าง", "boxes": boxes, "masks": masks}


def blink_shift(a, info, skin=False):
    """รูปหลับตาแบบที่ผู้ใช้สอน (คลิป 30 ต.ค.): เลือกแถบเหนือตา (เส้นขนตาบน + ผิว ไปจนถึงคิ้ว)
    แล้วเลื่อนลงมาเท่าความสูงช่องตา -> เส้นขนตามาอยู่ขอบล่าง = ตาหลับ (เหมือนคัดลอกแล้วเลื่อนใน Blockbench)
    ขอบบนของแถบต้องเป็นผิวเรียบ ๆ (จะได้ไม่มีขนตา/คิ้วซ้อน) — ถ้าเหนือตาไม่มีผิวเรียบ (ผมทับ ฯลฯ)
    ใช้วิธี "ทาสีเปลือกตาทับช่องตา + วาดเส้นหลับตา" แทน (แต่งสีให้เนียนกับผิวรอบ ๆ)
    คืน (รูป, จำนวนตาที่ทำได้)"""
    out = a.copy()
    skin_lab, _ = face_colors(a)
    k = a.shape[1] / 64
    done = 0
    for (x0, y0, x1, y1), m in zip(info.get("boxes", []), info.get("masks", [])):
        if not m.any():
            continue
        rows = np.nonzero(m.any(axis=1))[0]
        top_e, bot_e = y0 + int(rows.min()), y0 + int(rows.max())
        hgt = bot_e - top_e + 1
        # คอลัมน์ของตา = ส่วนที่ไม่ใช่ผิวในแถวช่องตา (ตาดำ + ตาขาว + หางตา) — ไม่เอาผมข้างหน้าที่อยู่ริมกรอบ
        opening = a[top_e:bot_e + 1, x0:x1]
        ol = _lab(opening[:, :, :3])
        dop = np.linalg.norm(ol - skin_lab, axis=2)
        # ตาขาวสีอ่อน (ขาว/เทา ไม่มีสี) ก็นับเป็นตัวตา แม้สีใกล้ผิวขาว ๆ — ผู้ใช้: "อย่าลืมลบข้างในลูกตาด้วย"
        greyish = (ol[..., 0] > 45) & (np.hypot(ol[..., 1], ol[..., 2]) < 8) & (dop >= 4)
        cols_any = (((dop >= 15) | greyish) & (opening[:, :, 3] > 0)).any(axis=0) | m.any(axis=0)
        mc = np.nonzero(m.any(axis=0))[0]
        cx0, cx1 = int(mc.min()), int(mc.max()) + 1
        while cx0 > 0 and cols_any[cx0 - 1]:
            cx0 -= 1
        while cx1 < len(cols_any) and cols_any[cx1]:
            cx1 += 1
        mg = max(1, int(round(0.35 * (mc.max() - mc.min() + 1))))       # ตาขาวสีอ่อนเกือบเท่าผิว ก็ต้องปิดด้วย
        cx0, cx1 = max(0, min(cx0, int(mc.min()) - mg)), min(x1 - x0, max(cx1, int(mc.max()) + 1 + mg))
        xa, xb = x0 + cx0, x0 + cx1
        # วิธีเลื่อนเปลือกตาลงใช้ได้เมื่อเหนือช่องตามีเส้นขนตา (เส้นเข้ม) — ไม่มีก็เลื่อนไปก็ไม่เป็นตาหลับ
        lash = a[max(0, top_e - max(1, hgt // 2)):top_e, xa:xb]
        has_lash = lash.size > 0 and float((_lab(lash[:, :, :3])[..., 0] < 0.6 * skin_lab[0]).mean()) >= 0.5
        # หาแถบผิวเรียบเหนือตา (สูงเท่าช่องตา) ที่อยู่ใกล้ตาที่สุด
        found, best_r, best_f = None, None, 0.0
        for r in range(top_e - hgt, max(-1, top_e - 8 * hgt - 1), -1) if has_lash else ():
            if r < 0:
                break
            blk = a[r:r + hgt, xa:xb]
            d = np.linalg.norm(_lab(blk[:, :, :3]) - skin_lab, axis=2)
            f = float(((d < 15) & (blk[:, :, 3] > 0)).mean())
            if f >= 0.9:                                  # ผิวเรียบจริง ๆ ใกล้ตาที่สุด
                found = r
                break
            if f > best_f:
                best_r, best_f = r, f
        if found is None and best_f >= 0.7:               # ไม่มีเรียบสนิท เอาแถบที่เป็นผิวมากที่สุด
            found = best_r
        layers = [0]
        if skin and (a[top_e:bot_e + 1, xa + int(32 * k):xb + int(32 * k), 3] > 0).any():
            layers.append(int(32 * k))                   # ตาบนชั้นหมวกก็ทำด้วย
        if found is not None:
            for dx in layers:
                out[found + hgt:bot_e + 1, xa + dx:xb + dx] = a[found:top_e, xa + dx:xb + dx]
        # สีเส้นหลับตา = สีเข้มที่สุดของตา (เส้นขนตา/ขอบตา) — ไม่มีของเข้มก็ใช้ส่วนเข้มของตาดำ
        boxpx = a[y0:y1, x0:x1].reshape(-1, 4)
        boxpx = boxpx[boxpx[:, 3] > 0]
        lum = boxpx[:, :3].astype(np.float32).mean(axis=1)
        dark_px = boxpx[lum <= np.percentile(lum, 10)]
        if float(dark_px[:, :3].mean()) > 0.55 * float(_lab_to_rgb(skin_lab).mean()):
            eye_px = a[y0:y1, x0:x1][m]
            el = eye_px[:, :3].astype(np.float32).mean(axis=1)
            dark_px = eye_px[el <= np.percentile(el, 30)]
        line = np.median(dark_px[:, :3], axis=0).astype(np.uint8)
        tt = max(1, hgt // 4)
        if found is None:
            # ไม่มีเส้นขนตาให้เลื่อน -> ทาสีเปลือกตา (สีผิวรอบตาจริง ๆ) ทับเฉพาะตัวตา (ตาดำ + ตาขาว) ไม่ทับผม/ผิว
            #   แล้ววาดเส้นหลับตาตามขอบล่างของตา (โค้งตามตา) = "แต่งสีให้เนียน" แบบที่ผู้ใช้บอก
            ring = a[max(0, top_e - hgt):top_e, xa:xb].reshape(-1, 4)
            dr = np.linalg.norm(_lab(ring[None, :, :3])[0] - skin_lab, axis=1)
            near = ring[(dr < 15) & (ring[:, 3] > 0)]
            lid = np.median(near[:, :3], axis=0).astype(np.uint8) if len(near) >= 3 else _lab_to_rgb(skin_lab)
            lid_lab = _lab(lid.reshape(1, 1, 3))[0, 0]
            sub = a[top_e:bot_e + 1, xa:xb]
            sl = _lab(sub[:, :, :3])
            # ตัวตา = ตาดำ + ตาขาว/เทา (สีไม่มีสี) + ของเข้มในช่องตา — ไม่ทับผิว/ผม
            grey = (sl[..., 0] > 45) & (np.hypot(sl[..., 1], sl[..., 2]) < 12) & (np.linalg.norm(sl - lid_lab, axis=2) > 2)
            darkp = sl[..., 0] < 0.6 * skin_lab[0]
            stuff = m[top_e - y0:bot_e - y0 + 1, xa - x0:xb - x0] | ((grey | darkp) & (sub[:, :, 3] > 0))
            reg = out[top_e:bot_e + 1, xa:xb]
            reg[stuff, :3] = lid
            reg[stuff, 3] = 255
            for c in np.nonzero(stuff.any(axis=0))[0]:
                b_ = int(np.nonzero(stuff[:, c])[0].max())
                reg[max(0, b_ - tt + 1):b_ + 1, c, :3] = line
                reg[max(0, b_ - tt + 1):b_ + 1, c, 3] = 255
            for dx in layers[1:]:                        # ชั้นหมวกตรงตา: เอาออก (ไม่งั้นตาชั้นนอกยังลืมอยู่)
                hreg = out[top_e:bot_e + 1, xa + dx:xb + dx]
                hreg[stuff[:hreg.shape[0], :hreg.shape[1]], 3] = 0
        else:
            # ขอบล่างหลังเลื่อนไม่มีเส้นขนตา (เป็นผิวล้วน) -> วาดเส้นหลับตา (สีเข้มของตาเอง)
            low = out[bot_e, xa:xb]
            dl = np.linalg.norm(_lab(low[None, :, :3])[0] - skin_lab, axis=1)
            if float((dl < 15).mean()) > 0.6:
                out[bot_e - tt + 1:bot_e + 1, xa:xb, :3] = line
                out[bot_e - tt + 1:bot_e + 1, xa:xb, 3] = 255
        done += 1
    return out, done


def _lab_to_rgb(lab):
    px = np.array(lab, np.float32).reshape(1, 1, 3)
    rgb = cv2.cvtColor(px, cv2.COLOR_LAB2RGB)[0, 0]
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)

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

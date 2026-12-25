"""
bbmodel.py — แปลงไฟล์โปรเจกต์ Blockbench (.bbmodel) เป็นโมเดล Bedrock (ใช้กับโมเดล Figura ได้)
================================================================
  [1] convert()   .bbmodel -> {"bones", "texture_width/height", "texture" (png bytes), "animations"}
        - ลูกบาศก์ (cube)  -> cubes แบบ uv รายหน้า
        - mesh (รูปทรงอิสระ ของ Figura/โหมด free) -> poly_mesh ของ Bedrock
        - กฎแปลงแกนเหมือนตอน Blockbench export Bedrock: x กลับด้าน, หมุน [-x, -y, z]
        - โมเดลแบบ Free/Figura หมุนลำดับ XYZ (ไม่ใช่ ZYX แบบ Bedrock) -> แปลงให้ตรง
  [2] figura_physics()  อ่านไฟล์ .lua ของ Figura หา swingOnBody / swingOnHead (ฟิสิกส์ผ้า/ผม)
      -> เอาไปสร้างอนิเมชั่นแกว่งแบบ molang (Bedrock รัน lua ไม่ได้ เลยจำลองให้)
"""
import base64
import json
import math
import re
from pathlib import Path

from common import png_size

FACES = ("north", "east", "south", "west", "up", "down")


def _rx(v, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c]


def _ry(v, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c]


def _rz(v, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]]


def _rotate(v, r, order):
    """หมุนจุดแบบ Blockbench (องศา)
    order "ZYX" (โมเดลแบบ Bedrock): ทำ X ก่อน แล้ว Y แล้ว Z
    order "XYZ" (โมเดลแบบ Free / Java / Figura): ทำ Z ก่อน แล้ว Y แล้ว X
    (ทดสอบกับผ้าคลุม Figura แล้ว: ใช้ผิดแบบ ชายผ้าสองข้างจะไม่สมมาตร กางออกข้างเหมือนกระโปรง)"""
    if order == "ZYX":
        return _rz(_ry(_rx(v, r[0]), r[1]), r[2])
    return _rx(_ry(_rz(v, r[2]), r[1]), r[0])


def _to_bedrock_rot(r, order):
    """มุมหมุนของ Blockbench -> มุมแบบ Bedrock [-x, -y, z]
    Bedrock หมุนแบบ ZYX เสมอ ถ้าโมเดลเป็นแบบ XYZ และหมุนหลายแกน ต้องแปลงมุมใหม่ให้ได้ท่าเดียวกัน"""
    if order == "ZYX" or sum(1 for a in r if abs(a) > 1e-9) <= 1:
        return [-r[0], -r[1], r[2]]
    # เมทริกซ์ของการหมุนแบบ XYZ -> แยกเป็นมุม ZYX (M = Rz·Ry·Rx)
    cols = [_rotate(e, r, order) for e in ([1, 0, 0], [0, 1, 0], [0, 0, 1])]
    m = [[cols[c][rw] for c in range(3)] for rw in range(3)]
    b = math.degrees(math.asin(max(-1.0, min(1.0, -m[2][0]))))
    a = math.degrees(math.atan2(m[2][1], m[2][2]))
    c = math.degrees(math.atan2(m[1][0], m[0][0]))
    return [round(-a, 5), round(-b, 5), round(c, 5)]


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _norm(v):
    l = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / l for x in v]


def _sort_quad(pts, normal):
    """เรียง 4 จุดให้วนรอบ (ไฟล์ Blockbench ไม่ได้เรียงไว้เสมอ)"""
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    ax = _norm(_sub(pts[0], c))
    ay = _norm(_cross(normal, ax))
    return sorted(range(len(pts)), key=lambda i: math.atan2(sum(a * b for a, b in zip(_sub(pts[i], c), ay)),
                                                            sum(a * b for a, b in zip(_sub(pts[i], c), ax))))


def _decode_texture(t):
    src = t.get("source") or ""
    if src.startswith("data:image"):
        raw = base64.b64decode(src.split(",", 1)[1])
        return raw if png_size(raw) else None
    p = t.get("path")
    if p and Path(p).exists():
        raw = Path(p).read_bytes()
        return raw if png_size(raw) else None
    return None


def _crop_used(imgs, kk, elements, pad=2, skip_rotated=False):
    """ตัดแต่ละรูปเหลือแค่ส่วนที่หน้าของชิ้นใช้จริง (กรอบรวมของ UV) ก่อนรวมรูป
    (zxc: มวยผมใช้รูป 1024 px แค่มุมเดียว ทั้งรูปถูกยัดเข้ารูปรวม -> 1028x2316 ต้องย่อ ลายเบลอ)
    คืน (รูปที่ตัดแล้ว, {รูปที่: (ตัดซ้าย px, ตัดบน px)})  — uv ใหม่ = uv*k + ตำแหน่งในรูปรวม - ที่ตัดไป"""
    box = {}
    for e in elements:
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict) or f.get("texture") not in imgs or (skip_rotated and f.get("rotation")):
                continue
            uv = f.get("uv")
            pts = list(uv.values()) if isinstance(uv, dict) else [uv[0:2], uv[2:4]] if isinstance(uv, list) and len(uv) == 4 else []
            kx, ky = kk[f["texture"]]
            for p in pts:
                b = box.setdefault(f["texture"], [1e9, 1e9, -1e9, -1e9])
                b[0], b[1] = min(b[0], p[0] * kx), min(b[1], p[1] * ky)
                b[2], b[3] = max(b[2], p[0] * kx), max(b[3], p[1] * ky)
    out, off = {}, {}
    for i, a in imgs.items():
        h, w = a.shape[:2]
        if i not in box:
            out[i], off[i] = a, (0, 0)
            continue
        x0, y0 = max(0, int(math.floor(box[i][0])) - pad), max(0, int(math.floor(box[i][1])) - pad)
        x1, y1 = min(w, int(math.ceil(box[i][2])) + pad), min(h, int(math.ceil(box[i][3])) + pad)
        if x1 <= x0 or y1 <= y0 or (x1 - x0) * (y1 - y0) > 0.8 * w * h:     # ใช้เกือบทั้งรูป -> ไม่ต้องตัด
            out[i], off[i] = a, (0, 0)
            continue
        out[i], off[i] = a[y0:y1, x0:x1].copy(), (x0, y0)
    return out, off


SKIN_BOX = {(0, 0), (32, 0), (16, 16), (16, 32), (40, 16), (40, 32), (32, 48), (48, 48), (0, 16), (0, 32), (16, 48), (0, 48)}
SKIN_FRONT = {(8, 8): "head", (40, 8): "head", (20, 20): "body", (20, 36): "body", (44, 20): "rarm", (44, 36): "rarm",
              (36, 52): "larm", (52, 52): "larm", (4, 20): "rleg", (4, 36): "rleg", (20, 52): "lleg", (4, 52): "lleg"}


def _skin_layout(elements, tw, th):
    """ลายวางตามตำแหน่งสกิน 64x64 ไหม (ชุดแบบสกิน / สกิน HD) — แบบนี้ห้ามตัดรูป:
    ชิ้นที่ใช้สกินผู้เล่นของไอเทมอื่นอ่านลายชุดนี้ด้วยตำแหน่งสกิน + เว็บใช้ตำแหน่งนี้หาว่าเป็นชุดแบบสกิน (V3)"""
    if not tw or abs(tw - th) > 1e-6:
        return False
    parts = set()
    for e in elements:
        off = e.get("uv_offset")
        if e.get("box_uv") and isinstance(off, list) and len(off) == 2:
            key = (round(off[0] * 64 / tw), round(off[1] * 64 / th))
            if key in SKIN_BOX:
                parts.add(key)
        f = (e.get("faces") or {}).get("north")
        uv = f.get("uv") if isinstance(f, dict) else None
        if isinstance(uv, list) and len(uv) == 4:
            key = (round(min(uv[0], uv[2]) * 64 / tw), round(min(uv[1], uv[3]) * 64 / th))
            if key in SKIN_FRONT:
                parts.add(SKIN_FRONT[key])
    # แม้แค่ส่วนเดียว (เช่นหัวที่วางลายตรงตำแหน่งหัวสกิน) ก็ไม่ตัด — ตาเรืองแสงอัตโนมัติดูลายหน้าที่ตำแหน่ง 8-16 ของสกิน
    return len(parts) >= 1


def _crop_islands(imgs, kk, elements, pad=2):
    """เหมือน _crop_used แต่แยกเป็น "เกาะ" ตามกลุ่มลายที่อยู่ติดกัน (ลายห่างกันในรูป = ตัดแยกชิ้น ไม่เอาที่ว่างตรงกลาง)
    (หัวปกติ: ลายหัวอยู่บน มวยผมอยู่ล่างสุดของรูป 2964 px — กรอบเดียวได้ 1032x2160 ยังต้องย่อ / แยกเกาะแล้วเล็กลงมาก)
    คืน (รูป {(รูปที่, เกาะ): array}, ตำแหน่งตัด {(รูปที่, เกาะ): (x0, y0)}, เกาะของแต่ละหน้า {id(face): (รูปที่, เกาะ)})"""
    rects = {}                                       # รูปที่ -> [[x0, y0, x1, y1, [faces]]]
    for e in elements:
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict) or f.get("texture") not in imgs:
                continue
            uv = f.get("uv")
            pts = list(uv.values()) if isinstance(uv, dict) else [uv[0:2], uv[2:4]] if isinstance(uv, list) and len(uv) == 4 else []
            if not pts:
                continue
            kx, ky = kk[f["texture"]]
            xs, ys = [p[0] * kx for p in pts], [p[1] * ky for p in pts]
            rects.setdefault(f["texture"], []).append([min(xs), min(ys), max(xs), max(ys), [f]])
    import imaging
    np, cv2 = imaging.np, imaging.cv2
    out, off, owner = {}, {}, {}
    for i, a in imgs.items():
        h, w = a.shape[:2]
        rs = rects.get(i, [])
        # วาดกรอบทุกหน้า (ขยาย pad) ลงหน้ากาก แล้วหาก้อนที่ติดกัน = เกาะ (เร็ว แม้หน้าเป็นพัน ๆ)
        mask = np.zeros((h, w), np.uint8)
        for r in rs:
            x0, y0 = max(0, int(math.floor(r[0])) - pad), max(0, int(math.floor(r[1])) - pad)
            x1, y1 = min(w, int(math.ceil(r[2])) + pad), min(h, int(math.ceil(r[3])) + pad)
            mask[y0:max(y0 + 1, y1), x0:max(x0 + 1, x1)] = 1
        n_lab, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        boxes = [tuple(int(v) for v in stats[n][:4]) for n in range(1, n_lab)]      # x, y, w, h
        if not boxes or sum(bw * bh for _, _, bw, bh in boxes) > 0.8 * w * h:
            out[(i, 0)], off[(i, 0)] = a, (0, 0)     # ใช้เกือบทั้งรูป -> ไม่ต้องตัด
            for r in rs:
                owner[id(r[4][0])] = (i, 0)
            continue
        for n, (x0, y0, bw, bh) in enumerate(boxes, 1):
            out[(i, n)], off[(i, n)] = a[y0:y0 + bh, x0:x0 + bw].copy(), (x0, y0)
        for r in rs:
            cx = min(w - 1, max(0, int((r[0] + r[2]) / 2)))
            cy = min(h - 1, max(0, int((r[1] + r[3]) / 2)))
            n = int(lab[cy, cx]) or next((m for m, (x0, y0, bw, bh) in enumerate(boxes, 1)
                                          if x0 <= cx < x0 + bw and y0 <= cy < y0 + bh), 1)
            owner[id(r[4][0])] = (i, n)
    return out, off, owner


def _atlas(imgs, pad=2):
    """หลายรูป -> รูปเดียว (Bedrock ใส่ได้รูปเดียวต่อโมเดล)
    imgs = {index: array RGBA} -> (รูปรวม, {index: (x, y)})
    ขอบแต่ละรูปยืดสีออก pad px กันสีรูปข้าง ๆ ซึมเข้ามาตรงขอบหน้า"""
    import imaging
    np, cv2 = imaging.np, imaging.cv2
    order = sorted(imgs, key=lambda i: (-imgs[i].shape[0], -imgs[i].shape[1]))
    sz = {i: (imgs[i].shape[1] + pad * 2, imgs[i].shape[0] + pad * 2) for i in order}

    def pack(width):
        shelves, pos = [], {}                       # [y, สูง, x ถัดไป]
        for i in order:
            w, h = sz[i]
            for s in shelves:
                if h <= s[1] and s[2] + w <= width:
                    pos[i] = (s[2], s[0])
                    s[2] += w
                    break
            else:
                y = shelves[-1][0] + shelves[-1][1] if shelves else 0
                shelves.append([y, h, w])
                pos[i] = (0, y)
        return pos, max(x + sz[i][0] for i, (x, _) in pos.items()), shelves[-1][0] + shelves[-1][1]

    # ลองหลายความกว้าง เลือกแบบที่รูปรวมเล็กสุด (ประหยัดแรมการ์ดจอ)
    widths, acc = {max(w for w, _ in sz.values())}, 0
    for i in order:
        acc += sz[i][0]
        widths.add(max(acc, max(widths)))
    best = min((pack(w) for w in widths), key=lambda r: (r[1] * r[2], abs(r[1] - r[2])))
    pos, aw, ah = best
    out = np.zeros((ah, aw, 4), np.uint8)
    for i, (x, y) in pos.items():
        out[y:y + sz[i][1], x:x + sz[i][0]] = cv2.copyMakeBorder(imgs[i], pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    return out, {i: (x + pad, y + pad) for i, (x, y) in pos.items()}


# ─────────────────────────────────────────────────────────────
# ชิ้นที่ "ไม่มีรูป" ใน Blockbench = ใช้สกินของผู้เล่นเอง (เช่นหน้าอก/กล้ามที่ต่อจากตัว)
#   -> ฉายตำแหน่งลงบนรูปสกินตรงส่วนที่ชิ้นนั้นอยู่ (ด้านหน้า) สีจะเหมือนเสื้อ/ผิวของสกินที่ใส่อยู่
# ─────────────────────────────────────────────────────────────
#  ส่วน      x ต่ำ-สูง  y ต่ำ-สูง  z ต่ำ-สูง   ช่องในรูปสกิน 64x64 (ด้านหน้า: u0, v0, กว้าง, สูง)
SKIN_PARTS = {
    "head": ((-4, 4), (24, 32), (-4, 4), (8, 8, 8, 8)),
    "body": ((-4, 4), (12, 24), (-2, 2), (20, 20, 8, 12)),
    "rightArm": ((-8, -4), (12, 24), (-2, 2), (44, 20, 4, 12)),
    "leftArm": ((4, 8), (12, 24), (-2, 2), (36, 52, 4, 12)),
    "rightLeg": ((-4, 0), (0, 12), (-2, 2), (4, 20, 4, 12)),
    "leftLeg": ((0, 4), (0, 12), (-2, 2), (20, 52, 4, 12)),
}


# ช่องบนรูปสกิน 64x64 ของแต่ละส่วน (ชั้นใน + ชั้นนอก): (u0, v0, u1, v1)
SKIN_UV_RECTS = {
    "head": ((0, 0, 32, 16), (32, 0, 64, 16)),
    "body": ((16, 16, 40, 32), (16, 32, 40, 48)),
    "rightArm": ((40, 16, 56, 32), (40, 32, 56, 48)),
    "leftArm": ((32, 48, 48, 64), (48, 48, 64, 64)),
    "rightLeg": ((0, 16, 16, 32), (0, 32, 16, 48)),
    "leftLeg": ((16, 48, 32, 64), (0, 48, 16, 64)),
}


def _authored_skin_uv(e, part, res):
    """mesh ไม่มีรูป: UV ทำไว้ตามตำแหน่งสกินแล้วไหม -> ตัวคูณเป็นหน่วย 64 / None = ยังไม่ได้ทำ (ต้องฉายให้)
    ปัญหาเดิม (เห็นในเกม): ฉายทุกหน้าลงช่องด้านหน้า -> ด้านหลังของเอวเป็นลายด้านหน้า ทั้งที่ UV ในไฟล์ถูกอยู่แล้ว
    ไฟล์ที่ตั้ง resolution 16 แต่ UV เกิน 16 = เขียนเป็นหน่วย 64 อยู่แล้ว (เช่นโมเดลเอว)"""
    centers, top = [], 0
    for f in (e.get("faces") or {}).values():
        pts = list((f.get("uv") or {}).values()) if isinstance(f, dict) else []
        if pts:
            centers.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
            top = max(top, *(max(p[0], p[1]) for p in pts))
    if not centers:
        return None
    k = 64 / res if top <= res else 1.0
    inside = sum(any(x0 <= u * k <= x1 and y0 <= v * k <= y1 for x0, y0, x1, y1 in SKIN_UV_RECTS[part])
                 for u, v in centers)
    return k if inside >= len(centers) * 0.7 else None


def skin_part_of(p):
    """จุด (พิกัด Bedrock) -> ส่วนของตัวที่ใกล้ที่สุด"""
    def dist(b):
        return sum(max(lo - v, 0, v - hi) ** 2 for v, (lo, hi) in zip(p, b[:3]))
    return min(SKIN_PARTS, key=lambda k: dist(SKIN_PARTS[k]))


def skin_uv(p, part):
    """จุด -> uv (0-1, v นับจากล่าง) บนรูปสกิน ตรงด้านหน้าของส่วนนั้น"""
    (x0, x1), (y0, y1), _, (u0, v0, du, dv) = SKIN_PARTS[part]
    fx = min(1.0, max(0.0, (p[0] - x0) / (x1 - x0)))
    fy = min(1.0, max(0.0, (y1 - p[1]) / (y1 - y0)))
    return [round((u0 + fx * du) / 64, 6), round(1 - (v0 + fy * dv) / 64, 6)]


BAKE_STEP = 0.05     # วินาที (= 1 tick ของเกม) ระยะห่างจุดที่คำนวณจากโค้ง Smooth


def _bake_smooth(keys):
    """channel ที่มี keyframe แบบ Smooth (catmullrom) -> keyframe เส้นตรงถี่ ๆ ตามโค้งแบบที่ Blockbench วาด
    keys = [(เวลา, ค่าก่อน, ค่าหลัง, interpolation)]  คืน None ถ้าไม่ต้อง/ทำไม่ได้ (เช่นค่าเป็นสูตร molang)
    ทำไม: ทดสอบในเกม — โค้ง catmullrom ของเกมเองต่างจาก Blockbench ที่ keyframe แรก/สุดท้าย
          (ช่วงค้างท่าหลัง keyframe สุดท้ายไม่ตรงค่า -> ผมกระตุกทุกครั้งที่เริ่ม/จบช่วงนิ่ง) ส่วนแบบเส้นตรงเกมเล่นตรงเป๊ะ"""
    if not any(k[3] in ("catmullrom", "bezier") for k in keys):
        return None
    if not all(isinstance(v, float) for k in keys for v in (*k[1], *k[2])):
        return None
    keys = sorted(keys, key=lambda k: k[0])

    def cr(t, p0, p1, p2, p3):     # สูตรเดียวกับ Blockbench
        v0, v1 = (p2 - p0) * 0.5, (p3 - p1) * 0.5
        return (2 * p1 - 2 * p2 + v0 + v1) * t ** 3 + (-3 * p1 + 3 * p2 - 2 * v0 - v1) * t ** 2 + v0 * t + p1

    def bz(f, gap, a, b, ha, hb, k):
        """เส้นโค้ง Bezier แบบ Blockbench (Keyframe.getBezierLerp): จุดจับขวาของ keyframe แรก / จุดจับซ้ายของ keyframe ถัดไป
        เวลาจุดจับถูกบีบไว้ในช่วง แล้วหาค่าที่เวลา f*gap บนเส้นโค้ง (เกมไม่มี Bezier -> เขียนเป็นจุดถี่ ๆ แทน)"""
        x1 = min(max(ha["rt"][k], 0.0), gap) if ha else 0.0
        y1 = a + (ha["rv"][k] if ha else 0.0)
        x2 = gap + (min(max(hb["lt"][k], -gap), 0.0) if hb else 0.0)
        y2 = b + (hb["lv"][k] if hb else 0.0)
        want, lo, hi = f * gap, 0.0, 1.0
        for _ in range(40):                               # หา s ที่เวลา x(s) = want (x เพิ่มตาม s เสมอ)
            s = (lo + hi) / 2
            x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3 * gap
            lo, hi = (s, hi) if x < want else (lo, s)
        s = (lo + hi) / 2
        return (1 - s) ** 3 * a + 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3 * b

    def fmt(v):
        return [round(x, 4) + 0.0 for x in v]

    out = {}
    for i, (t0, pre0, post0, in0, *h0) in enumerate(keys):
        if i == 0:
            out[f"{t0:g}"] = fmt(pre0) if pre0 == post0 else {"pre": fmt(pre0), "post": fmt(post0)}
        if i + 1 == len(keys):
            break
        t1, pre1, post1, in1, *h1 = keys[i + 1]
        if in0 == "step":
            out[f"{t1:g}"] = {"pre": fmt(post0), "post": fmt(post1)}
            continue
        if "bezier" in (in0, in1) and t1 - t0 > 1e-6:
            ha = h0[0] if h0 and in0 == "bezier" else None
            hb = h1[0] if h1 and in1 == "bezier" else None
            n = 1 if post0 == pre1 and not ha and not hb else max(1, int(math.ceil((t1 - t0) / BAKE_STEP - 1e-9)))
            for s in range(1, n):
                f = s / n
                out[f"{round(t0 + (t1 - t0) * f, 4):g}"] = fmt([bz(f, t1 - t0, post0[k], pre1[k], ha, hb, k)
                                                                for k in range(3)])
        elif "catmullrom" in (in0, in1) and t1 - t0 > 1e-6:
            pa = keys[i - 1][2] if i > 0 else post0           # keyframe ก่อนหน้า (ไม่มี = ใช้ตัวเอง แบบ Blockbench)
            pb = keys[i + 2][1] if i + 2 < len(keys) else pre1
            if pa == post0 == pre1 == pb:
                n = 1                                               # ช่วงนี้ค่าไม่เปลี่ยน ไม่ต้องใส่จุดเพิ่ม
            else:
                n = max(1, int(math.ceil((t1 - t0) / BAKE_STEP - 1e-9)))
            for s in range(1, n):
                f = s / n
                out[f"{round(t0 + (t1 - t0) * f, 4):g}"] = fmt([cr(f, pa[k], post0[k], pre1[k], pb[k]) for k in range(3)])
        out[f"{t1:g}"] = fmt(pre1) if pre1 == post1 else {"pre": fmt(pre1), "post": fmt(post1)}
    return out


# ─────────────────────────────────────────────────────────────
# [1] แปลง
# ─────────────────────────────────────────────────────────────
SLICE_NAME_RE = re.compile(r"^(part\d*|aw_cape\d*|hair.*|cape.*|ผม.*)$", re.I)
ROOT_HAIR_RE = re.compile(r"^(hair|physics|phys|cape|tail)", re.I)     # เหมือน chainphys.ROOT_RE


def _slices_to_chains(bones, uniq):
    """ผมแบบแผ่นสไลซ์ที่เป็น "ลูกบาศก์" เรียงต่อกัน (ชื่อ part, part1.. / aw_cape / อยู่ใน group hair)
    -> แยกเป็น bone ซ้อนกันทีละแผ่น (บนสุดเป็นราก) ชื่อ hair_strip... ให้ผมฟิสิกส์จับเป็นโซ่ได้
    ทำไม: เกมขยับได้แค่ bone (group) ลูกบาศก์ขยับเองไม่ได้ — ผู้ใช้เปลี่ยนชื่อลูกบาศก์เป็น part แล้วผมไม่ขยับ (12 พ.ย. 2026 modeltk1532)
    แผ่นที่ใช้ได้: แบน (หนา 0) ไม่หมุน แนวตั้ง กว้างเท่ากัน อยู่ระนาบเดียวกัน ต่อกันพอดี ตั้งแต่ 2 แผ่นขึ้นไป -> 1 ช่อ"""
    made = [0, 0]
    extra = []
    for b in list(bones):
        cubes = b.get("cubes") or []
        cand = [c for c in cubes if c.get("_aw_slice") and not c.get("rotation") and c.get("size")
                and sum(1 for s in c["size"] if abs(s) < 1e-6) == 1 and abs(c["size"][1]) > 1e-6]
        if len(cand) < 2:
            continue
        strips = {}
        for c in cand:
            o, s = c["origin"], c["size"]
            ax = next(i for i in range(3) if abs(s[i]) < 1e-6)       # แกนที่แบน: 2 = แผ่นหน้า/หลัง, 0 = แผ่นข้าง
            other = 0 if ax == 2 else 2
            key = (ax, round(o[ax], 2), round(o[other], 2), round(o[other] + s[other], 2))
            strips.setdefault(key, []).append(c)
        hair_parent = ROOT_HAIR_RE.match(b["name"]) and not b.get("rotation") and b.get("parent")
        parent = b["parent"] if hair_parent else b["name"]
        for (ax, plane, a0, a1), cs in sorted(strips.items()):
            cs.sort(key=lambda c: -(c["origin"][1] + c["size"][1]))    # บนสุดก่อน (โคนผม)
            runs, cur = [], [cs[0]]
            for c in cs[1:]:
                if abs((c["origin"][1] + c["size"][1]) - cur[-1]["origin"][1]) <= 0.06:
                    cur.append(c)
                else:
                    runs.append(cur)
                    cur = [c]
            runs.append(cur)
            for run in runs:
                if len(run) < 2:
                    continue
                root = uniq("hair_strip")
                prev = parent
                for i, c in enumerate(run):
                    top = c["origin"][1] + c["size"][1]
                    mid = (a0 + a1) / 2
                    pivot = [mid, top, plane] if ax == 2 else [plane, top, mid]
                    name = root if i == 0 else uniq(f"{root}_{i}")
                    extra.append({"name": name, "parent": prev, "pivot": [round(v, 5) for v in pivot], "cubes": [c]})
                    cubes.remove(c)
                    prev = name
                made[0] += 1
                made[1] += len(run)
        if not cubes and "cubes" in b:
            b.pop("cubes")
    bones.extend(extra)
    for b in bones:
        for c in b.get("cubes") or []:
            c.pop("_aw_slice", None)
    return made if made[0] else None


KEEP_BONES = {"root", "waist", "body", "head", "hat", "rightarm", "leftarm", "rightleg", "leftleg",
              "right_arm", "left_arm", "right_leg", "left_leg", "torso"}


def _prune_empty(bones, anims):
    """bone ที่ทั้งตัวเองและลูกไม่มีชิ้นเลย (เช่นกลุ่มที่ซ่อนไว้ทั้งกลุ่ม) -> ตัดทิ้ง + ตัดอนิเมชั่นของ bone พวกนั้น
    ส่วนของตัว (head/body/แขน/ขา) เก็บไว้เสมอ (ใช้ผูกกับตัวผู้เล่น)  คืน (bones, anims, จำนวนที่ตัด, [อนิเมชั่นที่ตัดทั้งอัน])"""
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    by = {b["name"]: b for b in bones}
    memo = {}

    def full(n):
        if n not in memo:
            b = by[n]
            memo[n] = (b["name"].lower() in KEEP_BONES
                       or any(b.get(k) for k in ("cubes", "poly_mesh", "skin_cubes", "skin_poly_mesh"))
                       or any(full(k) for k in kids.get(n, [])))
        return memo[n]
    keep = [b for b in bones if full(b["name"])]
    if len(keep) == len(bones):
        return bones, anims, 0, []
    names = {b["name"] for b in keep}
    out, gone = {}, []
    for an, a in anims.items():
        bs = {k: v for k, v in a["bones"].items() if k in names}
        if bs:
            out[an] = {**a, "bones": bs}
        else:
            gone.append(an)
    return keep, out, len(bones) - len(keep), gone


def exported_elements(j, include_hidden=False, keep_hidden=()):
    """uuid ของชิ้นที่จะใส่ในเกมจริง (ชิ้นที่ปิดตาไว้ใน Blockbench ไม่นับ เว้นแต่ include_hidden)
    ใช้คัดรูป/หน้าหมุน UV เฉพาะของชิ้นที่ใช้จริง — เจอ 8 พ.ย. 2026 (zxc): ชิ้นที่ซ่อน 175 ชิ้นใช้รูปอีก 13 รูป
    เดิมรวมทุกรูป -> รูปรวม 2056 px -> โดนย่อเหลือ 1024 ลายหัวเบลอ ทั้งที่ชิ้นพวกนั้นไม่ได้ใส่ในเกม"""
    keep_hidden = {str(x).strip().lower() for x in keep_hidden or () if str(x).strip()}
    groups = {g["uuid"]: g for g in (j.get("groups") or []) if isinstance(g, dict) and g.get("uuid")}
    els = {e["uuid"]: e for e in j.get("elements") or [] if isinstance(e, dict) and e.get("uuid")}
    out = set()

    def walk(nodes, kept):
        for n in nodes:
            if isinstance(n, str):
                e = els.get(n)
                if e and not (e.get("visibility") is False and (not include_hidden or kept)):
                    out.add(n)
                continue
            if not isinstance(n, dict):
                continue
            g = groups.get(n.get("uuid"), n)
            walk(n.get("children", []), kept or str(g.get("name", "")).strip().lower() in keep_hidden)
    walk(j.get("outliner") or [], False)
    return out


def convert(path, include_hidden=False, keep_hidden=(), data=None):
    """include_hidden = ใส่ชิ้นที่ปิดตา (Visibility) ไว้ใน Blockbench ด้วย ยกเว้นกลุ่มชื่อใน keep_hidden
    (ผู้ใช้บางคนปิดตาไว้แค่ตอนแก้งาน แต่อยากให้ติดในเกม — เช่นหัวปกติ: ดอกไม้/หมวก/กิ๊บ ปิดตาไว้ทั้งหมด)
    data = เนื้อไฟล์ที่อ่าน/แก้ไว้แล้ว (เช่นช่องโมเดลอก: ทำให้ทุกหน้าใช้สกินผู้เล่นก่อน) — ไม่ใส่ = อ่านจาก path"""
    keep_hidden = {str(x).strip().lower() for x in keep_hidden or () if str(x).strip()}
    j = data if data is not None else json.loads(Path(path).read_text("utf-8-sig"))
    warnings, warnings_info = [], []
    live = exported_elements(j, include_hidden, keep_hidden)
    # โมเดล Java/Free ที่หมุน UV รายหน้า: Bedrock หมุนไม่ได้ -> แปลงเป็นโปรเจกต์ Bedrock ก่อน (ลายหมุนไว้ในรูปรวม ดู javafix.py)
    #   (ทดสอบ 6 พ.ย. 2026 กับ "หัวปกติ": 444 หน้าหมุน UV, 11 รูป -> เทียบใน Blockbench 5 มุม ตรงทุกพิกเซล)
    try:
        import javafix
        if javafix.needs_fix(j, live):
            j, fix_rep = javafix.to_bedrock(j, only=live)
            warnings_info.extend(fix_rep)
    except Exception as ex:                       # แปลงไม่ได้ -> ใช้ทางเดิม (หน้าที่หมุน UV ลายจะเอียง)
        warnings.append(f"แปลงโมเดลแบบ Java ไม่สำเร็จ ({ex}) — หน้าที่หมุน UV ลายอาจเอียง")
    groups = {g["uuid"]: g for g in (j.get("groups") or []) if isinstance(g, dict) and g.get("uuid")}
    fmt = str((j.get("meta") or {}).get("model_format") or "free")
    # ลำดับการหมุน + เครื่องหมายอนิเมชั่น — ตรวจจากโค้ดของ Blockbench 5 เอง (resources/app.asar, 11 พ.ย. 2026):
    #   [1] ModelFormat ทุกแบบ (free/bedrock/...) ใช้ euler_order ค่าเริ่ม "ZYX" ไม่มีแบบไหนตั้ง XYZ
    #       เดิมเว็บแปลงโมเดล Free เป็น XYZ -> ชิ้นที่หมุน 2-3 แกน (มวยผม zxc / หัวปกติ) บิดผิดท่าในเกม ลายดูเพี้ยน
    #       ยกเว้นโมเดล Figura (มี avatar.json) — ทดสอบในเกมแล้วว่าต้อง XYZ (ผ้าคลุม Figura สมมาตร)
    #   [2] ไฟล์ format_version 5.0 ขึ้นไป เก็บค่าอนิเมชั่นกลับเครื่องหมาย (ขยับ X / หมุน X,Y) "ทุกแบบโมเดล"
    #       ตอน export ไป Bedrock Blockbench กลับอีกที (compileBedrockKeyframe) / ไฟล์เก่ากว่า 5.0 เก็บค่าตรงกับเกม
    #       เดิมเว็บกลับเฉพาะโปรเจกต์ Bedrock -> อนิเมชั่นของโมเดล Free 5.0 หมุนกลับทิศ
    figura = any((p / "avatar.json").exists() for p in (Path(path).parent, Path(path).parent.parent))
    old_rule = "ZYX" if fmt.startswith("bedrock") or fmt == "modded_entity" else "XYZ"     # กติกาเดิม (Figura ใช้ต่อ)
    euler = old_rule if figura else "ZYX"
    try:
        fver = tuple(int(x) for x in str((j.get("meta") or {}).get("format_version") or "0").split(".")[:2])
    except ValueError:
        fver = (0,)
    neg_anim = (fver >= (5, 0)) if not figura else old_rule == "ZYX"
    res = j.get("resolution") or {}
    elements = {e["uuid"]: e for e in j.get("elements", []) if isinstance(e, dict) and e.get("uuid")}
    texs = j.get("textures") or []
    used = {}
    for e in elements.values():
        if e["uuid"] not in live:                 # ชิ้นที่ไม่ได้ใส่ในเกม -> ไม่เอารูปของมัน
            continue
        for f in (e.get("faces") or {}).values():
            if isinstance(f, dict) and isinstance(f.get("texture"), int):
                used[f["texture"]] = used.get(f["texture"], 0) + 1
    main = max(used, key=used.get) if used else 0
    tex_bytes, tw, th = None, res.get("width") or 16, res.get("height") or 16
    atlas_src = j.get("_aw_atlas_src") or 0       # >0 = รูปนี้เป็นรูปรวมหลายรูป (ต้นฉบับใหญ่สุดกี่ px)
    # หลายรูป -> รวมเป็นรูปเดียว แล้วเลื่อน uv ของแต่ละหน้าไปตำแหน่งรูปนั้นในรูปรวม
    #   place[รูปที่] = (x, y, kx, ky)  uv ใหม่ = uv เดิม * k + x  (หน่วย = pixel ของรูปรวม)
    place = None
    islands, owner = {}, {}                        # เกาะลาย (รูปที่, เกาะ) -> (x, y, kx, ky) / id(หน้า) -> เกาะ

    def build_atlas(imgs, kk):
        """ตัดเกาะลายที่ใช้จริงของทุกรูป แล้วรวมเป็นรูปเดียว (ไม่ย่อ) -> (รูปรวม, {รูปที่: เกาะแรก})"""
        cut, off, own = _crop_islands(imgs, kk, [e for e in elements.values() if e["uuid"] in live])
        atlas, pos = _atlas(cut)
        islands.clear()
        owner.clear()
        for key in cut:
            islands[key] = (pos[key][0] - off[key][0], pos[key][1] - off[key][1], kk[key[0]][0], kk[key[0]][1])
        owner.update(own)
        first = {}
        for key in cut:
            first.setdefault(key[0], islands[key])
        return atlas, first

    if len(used) > 1:
        import imaging
        imgs, kk, bad = {}, {}, []
        for i in sorted(used):
            raw = _decode_texture(texs[i]) if i < len(texs) else None
            a = imaging.load(raw) if raw and imaging.OK else None
            if a is None:
                bad.append(i + 1)
                continue
            imgs[i] = a
            kk[i] = (a.shape[1] / (texs[i].get("uv_width") or tw), a.shape[0] / (texs[i].get("uv_height") or th))
        if len(imgs) > 1:
            atlas_src = max(max(a.shape[:2]) for a in imgs.values())
            atlas, place = build_atlas(imgs, kk)
            tw, th = atlas.shape[1], atlas.shape[0]
            small, _ = imaging.limit_size(atlas, 4096)       # ใหญ่เกิน -> ย่อรูป (uv ยังใช้ได้เหมือนเดิม)
            tex_bytes = imaging.png(small)
            warnings_info.append(f"โมเดลใช้รูป {len(imgs)} รูป -> รวมเป็นรูปเดียวให้แล้ว ({small.shape[1]}x{small.shape[0]} px)")
            if bad:
                warnings.append(f"อ่านรูปที่ {', '.join(map(str, bad))} ไม่ได้ — หน้าที่ใช้รูปนั้นจะหายไป")
        else:
            warnings.append(f"โมเดลใช้รูป {len(used)} รูป — รวมรูปไม่ได้ ใช้แค่รูปหลัก (รูปที่ {main + 1}) หน้าที่ใช้รูปอื่นจะหายไป")
    if place is None and texs and main < len(texs):
        t = texs[main]
        tex_bytes = _decode_texture(t)
        tw = t.get("uv_width") or tw
        th = t.get("uv_height") or th
        # รูปเดียวแต่ใหญ่กว่าส่วนที่ใช้มาก (เช่นไฟล์ที่แยกชิ้นจากรูปรวมเดียวกัน: หมวก/กิ๊บ/อีโมท ใช้รูป 1028x2964 คนละมุม)
        #   -> ตัดเหลือเฉพาะส่วนที่ชิ้นที่ใส่ในเกมใช้ (ไม่ย่อ) ไม่งั้นตู้เสื้อผ้าย่อทั้งรูปเหลือ 1024 ลายเบลอ (เจอ 11 พ.ย. 2026 D:\head)
        try:
            import imaging
            live_els = [e for e in elements.values() if e["uuid"] in live]
            a = imaging.load(tex_bytes) if tex_bytes and imaging.OK and used else None
            if a is not None and not _skin_layout(live_els, tw, th):
                k1 = (a.shape[1] / tw, a.shape[0] / th)
                atlas, first = build_atlas({main: a}, {main: k1})
                if atlas.shape[0] * atlas.shape[1] < 0.8 * a.shape[0] * a.shape[1]:
                    place = first
                    atlas_src = max(a.shape[:2])
                    tw, th = atlas.shape[1], atlas.shape[0]
                    tex_bytes = imaging.png(atlas)
                    warnings_info.append(f"รูป {a.shape[1]}x{a.shape[0]} ใช้จริงแค่บางส่วน -> ตัดเหลือ {tw}x{th} px "
                                         "(ไม่ย่อ ลายคมเท่าเดิม)")
        except Exception as ex:                    # ตัดไม่ได้ -> ใช้รูปเต็มเหมือนเดิม
            warnings_info.append(f"ตัดรูปเฉพาะส่วนที่ใช้ไม่ได้ ({ex}) — ใช้รูปเต็ม")
    if tex_bytes is None:
        warnings.append("ไม่มีรูปฝังอยู่ในไฟล์ .bbmodel — วางไฟล์ .png ชื่อเดียวกันไว้ข้าง ๆ")

    def face_tex_ok(f):
        if not isinstance(f, dict):
            return False
        if place is not None:
            return f.get("texture") in place
        return f.get("texture") == main or (len(used) <= 1 and f.get("texture") is not None)

    def to_atlas(f, u, v):
        """uv ของหน้า (หน่วยของรูปนั้น) -> หน่วยของรูปรวม"""
        if place is None:
            return u, v
        key = owner.get(id(f))
        x, y, kx, ky = islands[key] if key in islands else place[f["texture"]]
        return u * kx + x, v * ky + y

    # ชิ้นกึ่งใส (เช่นผ้าคลุมบาง ๆ ที่ลด opacity ทั้งรูป): วัสดุปกติของเกม (alphatest) ทิ้งพิกเซลที่ใสเกินครึ่ง
    #   -> ชิ้นทั้งชิ้นล่องหน (ทดสอบในเกมแล้ว) — แยกชิ้นพวกนี้ไปไว้ bone ลูก "<bone>_aw_blend" ให้วาดด้วยวัสดุโปร่งแสง
    alphas = {}
    try:
        import imaging
        if imaging.OK:
            for i in used:
                raw = _decode_texture(texs[i]) if i < len(texs) else None
                a = imaging.load(raw) if raw else None
                if a is not None:
                    t = texs[i]
                    alphas[i] = (a[:, :, 3], a.shape[1] / (t.get("uv_width") or tw), a.shape[0] / (t.get("uv_height") or th))
    except Exception:
        alphas = {}

    def translucent(e):
        """ชิ้นนี้กึ่งใสเป็นส่วนใหญ่ไหม (ดูจากพิกเซลในรูปตรง uv ของทุกหน้า)"""
        seen = semi = area = 0
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict) or f.get("texture") not in alphas or not f.get("uv"):
                continue
            al, kx, ky = alphas[f["texture"]]
            uv = f["uv"]
            pts = list(uv.values()) if isinstance(uv, dict) else [uv[0:2], uv[2:4]]
            us, vs = [p[0] * kx for p in pts], [p[1] * ky for p in pts]
            x0, y0 = max(0, int(min(us))), max(0, int(min(vs)))
            reg = al[y0:max(y0 + 1, int(math.ceil(max(vs)))), x0:max(x0 + 1, int(math.ceil(max(us))))]
            vis = reg[reg > 0]
            area += reg.size
            seen += vis.size
            semi += int((vis < 128).sum())
        # ต้องกึ่งใสเกินครึ่งของที่มองเห็น + มีมากพอ (ไม่ใช่เศษยางลบไม่กี่จุด)
        return seen > 0 and semi * 2 > seen and semi * 20 >= area

    blend_of = {}

    def blend_bone(b):
        """bone ลูกที่ตำแหน่ง/การหมุนเหมือนแม่ทุกอย่าง (ลูกบาศก์ใช้พิกัดโมเดลอยู่แล้ว)"""
        if b["name"] not in blend_of:
            nb = {"name": uniq(b["name"] + "_aw_blend"), "parent": b["name"], "pivot": list(b["pivot"])}
            bones.append(nb)
            blend_of[b["name"]] = nb
        return blend_of[b["name"]]

    bones, names, by = [], set(), {}

    def uniq(name):
        base = re.sub(r"[^A-Za-z0-9_]+", "_", str(name or "bone")).strip("_") or "bone"
        n, i = base, 2
        while n in names:
            n, i = f"{base}{i}", i + 1
        names.add(n)
        return n

    def cube(e):
        fr, to = e["from"], e["to"]
        c = {"origin": [-to[0], fr[1], fr[2]], "size": [to[k] - fr[k] for k in range(3)]}
        if e.get("inflate"):
            c["inflate"] = e["inflate"]
        rot = e.get("rotation") or [0, 0, 0]
        org = e.get("origin") or [0, 0, 0]
        if any(abs(r) > 1e-9 for r in rot):
            c["pivot"] = [-org[0], org[1], org[2]]
            c["rotation"] = _to_bedrock_rot(rot, euler)
        if e.get("box_uv") and place is None:          # รวมรูปแล้ว -> ใช้ uv รายหน้า (Blockbench เก็บไว้ให้ทุกหน้า)
            off = e.get("uv_offset") or [0, 0]
            c["uv"] = list(off)
            if e.get("mirror_uv"):
                c["mirror"] = True
            return c
        uv = {}
        for key in FACES:
            f = (e.get("faces") or {}).get(key)
            if not face_tex_ok(f) or "uv" not in f:
                continue
            u1, v1 = to_atlas(f, f["uv"][0], f["uv"][1])
            u2, v2 = to_atlas(f, f["uv"][2], f["uv"][3])
            one = {"uv": [u1, v1], "uv_size": [u2 - u1, v2 - v1]}
            if key in ("up", "down"):
                one = {"uv": [u2, v2], "uv_size": [u1 - u2, v1 - v2]}
            uv[key] = one
        if not uv:
            return None
        c["uv"] = uv
        return c

    def skin_cube(e):
        """ลูกบาศก์ที่ไม่มีรูปเลย -> ลูกบาศก์ที่ใช้สกินผู้เล่น (ทุกหน้าใช้ช่องด้านหน้าของส่วนที่อยู่)"""
        faces = [f for f in (e.get("faces") or {}).values() if isinstance(f, dict)]
        if not faces or any(f.get("texture") is not None for f in faces) or "from" not in e:
            return None
        fr, to = e["from"], e["to"]
        lo, hi = [-to[0], fr[1], fr[2]], [-fr[0], to[1], to[2]]
        c = {"origin": lo, "size": [hi[k] - lo[k] for k in range(3)]}
        if e.get("inflate"):
            c["inflate"] = e["inflate"]
        rot, org = e.get("rotation") or [0, 0, 0], e.get("origin") or [0, 0, 0]
        if any(abs(r) > 1e-9 for r in rot):
            c["pivot"] = [-org[0], org[1], org[2]]
            c["rotation"] = _to_bedrock_rot(rot, euler)
        # UV ที่ตั้งเองรายหน้าไว้แล้ว (เช่นหน้าอกเหลี่ยม: ซีกซ้าย/ขวาใช้ลายสกินฝั่งของตัวเอง) -> ใช้ตามนั้น ไม่ฉายใหม่
        #   UV เริ่มต้นของ Blockbench เริ่มที่ 0,0 ทุกหน้า = ยังไม่ได้ตั้ง / หน้าที่ขนาด 0 = ตั้งใจไม่ให้มีหน้านี้
        if not e.get("box_uv") and any(min(f["uv"][0], f["uv"][2]) > 0 or min(f["uv"][1], f["uv"][3]) > 0
                                       for f in faces if len(f.get("uv") or []) == 4):
            uv = {}
            for key in FACES:
                u1, v1, u2, v2 = ((e.get("faces") or {}).get(key) or {}).get("uv") or (0, 0, 0, 0)
                if u1 != u2 and v1 != v2:
                    uv[key] = ({"uv": [u2, v2], "uv_size": [u1 - u2, v1 - v2]} if key in ("up", "down")
                               else {"uv": [u1, v1], "uv_size": [u2 - u1, v2 - v1]})
            c["uv"] = uv
            return c
        part = skin_part_of([(a + b) / 2 for a, b in zip(lo, hi)])
        a, b = skin_uv([lo[0], hi[1], 0], part), skin_uv([hi[0], lo[1], 0], part)
        u, v = a[0] * 64, (1 - a[1]) * 64
        w, h = max(0.01, (b[0] - a[0]) * 64), max(0.01, (a[1] - b[1]) * 64)
        c["uv"] = {k: {"uv": [round(u, 4), round(v, 4)], "uv_size": [round(w, 4), round(h, 4)]} for k in FACES}
        return c

    def mesh(e, pm, spm):
        """mesh ของ Blockbench -> เติมลง poly_mesh ของ bone (พิกัดในโมเดล ไม่ใช่ของ bone)
        หน้าที่ไม่มีรูป -> spm (ใช้สกินผู้เล่น)"""
        verts = e.get("vertices") or {}
        org = e.get("origin") or [0, 0, 0]
        rot = e.get("rotation") or [0, 0, 0]
        world = {}
        # mesh ของ Blockbench หมุนแบบ XYZ เสมอ แม้ในโปรเจกต์ Bedrock (ลูกบาศก์/group = ZYX) — ดูจากโค้ด Blockbench 5:
        #   "convert_to_mesh" เปลี่ยนมุมของลูกบาศก์ด้วย euler.reorder("XYZ") ก่อนใส่ให้ mesh (ตรวจ 17 พ.ย. 2026)
        #   + เจอในงานจริง (ไวโอลิน H.R.T 6 พ.ย. 2026: ZYX เอียงในเกม / XYZ ตรงกับ Blockbench)
        #   ต่างกันเฉพาะ mesh ที่หมุน 2-3 แกน (หมุนแกนเดียวได้ผลเท่าเดิม)
        for k, v in verts.items():
            p = _rotate(v, rot, "XYZ")
            world[k] = [p[0] + org[0], p[1] + org[1], p[2] + org[2]]
        uv_k = None
        if world:
            cx = [sum(p[i] for p in world.values()) / len(world) for i in range(3)]
            part = skin_part_of([-cx[0], cx[1], cx[2]])
            uv_k = _authored_skin_uv(e, part, res.get("width") or 64)
        for f in (e.get("faces") or {}).values():
            skin = isinstance(f, dict) and f.get("texture") is None
            if not face_tex_ok(f) and not skin:
                continue
            target = spm if skin else pm
            vk = [k for k in f.get("vertices", []) if k in world]
            if len(vk) < 3:
                continue
            if len(vk) > 4:
                vk = vk[:4]
            pts = [world[k] for k in vk]
            n = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0])))
            if len(vk) == 4:
                order = _sort_quad(pts, n)
                vk = [vk[i] for i in order]
                pts = [world[k] for k in vk]
                n = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0])))
            poly = []
            ni = len(target["normals"])
            target["normals"].append([round(-n[0], 5), round(n[1], 5), round(n[2], 5)])     # x กลับด้าน
            for k in vk:
                p = world[k]
                pos = [round(-p[0], 5), round(p[1], 5), round(p[2], 5)]
                target["positions"].append(pos)
                if skin and uv_k:                                             # UV ที่ทำไว้ตามสกินแล้ว -> ใช้ตามนั้น
                    u, v = (f.get("uv") or {}).get(k, [0, 0])[:2]
                    target["uvs"].append([round(u * uv_k / 64, 6), round(1 - v * uv_k / 64, 6)])
                elif skin:
                    target["uvs"].append(skin_uv(pos, part))                  # ฉายลงรูปสกิน
                else:
                    uv = to_atlas(f, *(f.get("uv") or {}).get(k, [0, 0])[:2])
                    target["uvs"].append([round(uv[0] / tw, 6), round(1 - uv[1] / th, 6)])     # v นับจากล่าง
                i = len(target["positions"]) - 1
                poly.append([i, ni, len(target["uvs"]) - 1])
            if len(poly) == 3:
                poly.append(poly[2])
            poly.reverse()                     # กลับด้านแกน x แล้ว ลำดับจุดต้องกลับด้วย
            target["polys"].append(poly)

    def walk(nodes, parent, kept=False):
        for n in nodes:
            if isinstance(n, str):
                e = elements.get(n)
                if e and e.get("export") is False:
                    # ปิด Export ไว้ใน Blockbench (คลิกขวา > Export) แต่ Blockbench ยังโชว์อยู่ -> ใส่ให้ด้วย แล้วบอกให้รู้
                    #   (เจอซ้ำหลายไฟล์ของผู้ใช้: Waist/Head/แขน ถูกปิด Export ทั้งที่ตั้งใจให้เห็น -> ถ้าข้ามไป ตัวหายเกือบหมด)
                    not_exported.append(f"{parent or '-'}/{e.get('name') or e.get('type', 'cube')}")
                if not e:
                    continue
                if e.get("visibility") is False:
                    if not include_hidden or kept:
                        hidden_skipped.append(e.get("name") or "cube")
                        continue
                    hidden_used.append(e.get("name") or "cube")
                target = by[parent] if parent else root_bone()
                if alphas and translucent(e):
                    target = blend_bone(target)
                if e.get("type", "cube") == "cube":
                    c = cube(e)
                    if c:
                        if SLICE_NAME_RE.match(str(e.get("name") or "")) or ROOT_HAIR_RE.match(str(target.get("name") or "")):
                            c["_aw_slice"] = True             # ชิ้นผมสไลซ์ (ชื่อ part/aw_cape/hair... หรืออยู่ในกลุ่ม hair)
                        target.setdefault("cubes", []).append(c)
                    else:
                        sc = skin_cube(e)                 # ไม่มีรูปเลย -> ใช้สกินผู้เล่น
                        if sc:
                            target.setdefault("skin_cubes", []).append(sc)
                elif e.get("type") == "mesh":
                    empty = lambda: {"normalized_uvs": True, "positions": [], "normals": [], "uvs": [], "polys": []}  # noqa: E731
                    pm = target.setdefault("poly_mesh", empty())
                    spm = target.setdefault("skin_poly_mesh", empty())
                    mesh(e, pm, spm)
                continue
            if not isinstance(n, dict):
                continue
            # Blockbench 5: ข้อมูล bone (ชื่อ/จุดหมุน/การหมุน) อยู่ใน "groups" แยก — outliner มีแค่ uuid + children
            if n.get("uuid") in groups:
                n = {**groups[n["uuid"]], **{k: v for k, v in n.items() if k in ("children",)}}
            if n.get("export") is False:
                not_exported.append(f"{parent or '-'}/{n.get('name')} (ทั้งกลุ่ม)")
            name = uniq(n.get("name"))
            org = n.get("origin") or [0, 0, 0]
            b = {"name": name, "pivot": [-org[0], org[1], org[2]]}
            if parent:
                b["parent"] = parent
            rot = n.get("rotation") or [0, 0, 0]
            if any(abs(r) > 1e-9 for r in rot):
                b["rotation"] = _to_bedrock_rot(rot, euler)
            bones.append(b)
            by[name] = b
            walk(n.get("children", []), name, kept or str(n.get("name", "")).strip().lower() in keep_hidden)

    root_holder = {}
    not_exported = []
    hidden_skipped, hidden_used = [], []

    def root_bone():
        if "b" not in root_holder:
            b = {"name": uniq("bb_root"), "pivot": [0, 0, 0]}
            bones.insert(0, b)
            root_holder["b"] = b
        return root_holder["b"]

    walk(j.get("outliner", []), None)
    n_strips = _slices_to_chains(bones, uniq)
    if n_strips:
        warnings_info.append(f"ผมเป็นแผ่นสไลซ์ (ลูกบาศก์ชื่อ part/aw_cape/hair...) {n_strips[0]} ช่อ {n_strips[1]} แผ่น -> ต่อเป็นปล้องซ้อนกัน "
                             "(group hair_strip...) ให้ผมฟิสิกส์ขยับได้ — ใน Blockbench ไม่ต้องแก้ (เกมขยับได้แค่ group ไม่ใช่ลูกบาศก์)")
    if hidden_used:
        warnings_info.append(f"ใส่ชิ้นที่ปิดตาไว้ใน Blockbench {len(hidden_used)} ชิ้นด้วย (ตั้งไว้ \"include_hidden\": true)"
                             + (f" · ยังซ่อน: {', '.join(sorted(keep_hidden))} ({len(hidden_skipped)} ชิ้น)" if hidden_skipped else ""))
    elif hidden_skipped:
        warnings.append(f"ชิ้นที่ปิดตา (Visibility) ไว้ใน Blockbench {len(hidden_skipped)} ชิ้น ไม่ได้ใส่ในเกม — "
                        "ถ้าแค่ซ่อนไว้ตอนแก้งาน ติ๊ก \"ใส่ชิ้นที่ปิดตาไว้ด้วย\" (include_hidden) ในเว็บ")
    if not_exported:
        warnings_info.append(f"ใน Blockbench ปิด Export ไว้ {len(not_exported)} ชิ้น -> ใส่ในแอดออนให้ด้วย (เห็นเหมือนใน Blockbench): "
                             + ", ".join(not_exported[:6]) + (" ..." if len(not_exported) > 6 else "")
                             + " · ไม่อยากให้ชิ้นไหนติดไป: ซ่อนด้วยรูปตา (Visibility) แทน")
    for b in bones:
        for key in ("poly_mesh", "skin_poly_mesh"):
            pm = b.get(key)
            if pm is not None and not pm["polys"]:
                b.pop(key)
    blend = [b["name"] for b in blend_of.values() if b.get("cubes") or b.get("poly_mesh")]
    if blend:
        warnings_info.append(f"มีชิ้นกึ่งใส (ลด opacity) -> วาดแบบโปร่งแสงให้ ไม่ล่องหน ({len(blend)} กลุ่ม)")
    if any("skin_poly_mesh" in b or "skin_cubes" in b for b in bones):
        warnings_info.append("มีชิ้นที่ไม่มีรูป (ใน Blockbench) -> ใช้สกินของผู้เล่นเอง (สีตามสกิน/ชุดที่ใส่อยู่)")

    # อนิเมชั่น (ถ้ามี) — ค่าใน Blockbench เก็บแบบเดียวกับที่ export ไป Bedrock
    anims = {}
    bezier = set()
    bezier_baked = set()
    smooth = set()
    for a in j.get("animations") or []:
        bones_a = {}
        for akey, an in (a.get("animators") or {}).items():
            # ชื่อ bone ดูจาก group (uuid) ก่อน — ฟิลด์ name ใน animator ค้างชื่อเก่าได้ ถ้าเปลี่ยนชื่อ group ทีหลัง
            nm = (groups.get(akey) or {}).get("name") or an.get("name")
            if not nm or an.get("type", "bone") != "bone":
                continue
            ch = {}
            raw = {}      # channel -> [(เวลา, ค่าก่อน, ค่าหลัง, interpolation)] ไว้คำนวณโค้ง Smooth เอง
            for kf in an.get("keyframes") or []:
                c = kf.get("channel")
                if c not in ("rotation", "position", "scale"):
                    continue
                def point(dp):
                    val = [dp.get("x", 0), dp.get("y", 0), dp.get("z", 0)]
                    val = [float(v) if re.fullmatch(r"-?\d+(\.\d+)?", str(v).strip()) else str(v) for v in val]
                    if neg_anim:
                        # โปรเจกต์ Bedrock ใน Blockbench เก็บค่าอนิเมชั่นแบบกลับเครื่องหมาย (หมุน X,Y / ขยับ X) — export แล้วกลับอีกที
                        # (ดูจากไฟล์ที่นำอนิเมชั่นของแพ็กเข้า Blockbench: -query.cape_flap_amount... = ของจริง query.cape_flap_amount...)
                        idx = (0, 1) if c == "rotation" else (0,) if c == "position" else ()
                        for i in idx:
                            v = val[i]
                            val[i] = (-v if v else 0.0) if isinstance(v, float) else (v if v.strip() in ("0", "0.0", "") else f"-({v})")
                    return val

                dps = kf.get("data_points") or [{}]
                interp = kf.get("interpolation")
                t_kf = float(kf.get("time", 0))
                hnd = None
                if interp == "bezier":                     # จุดจับเส้นโค้ง (เวลา/ค่า) ซ้าย-ขวา ของ keyframe นี้
                    def vec(k, d):
                        v = kf.get(k)
                        return [float(x) for x in v] if isinstance(v, list) and len(v) == 3 else [d] * 3
                    hnd = {"rt": vec("bezier_right_time", 0.1), "lt": vec("bezier_left_time", -0.1),
                           "rv": vec("bezier_right_value", 0.0), "lv": vec("bezier_left_value", 0.0)}
                    if neg_anim:
                        for i in ((0, 1) if c == "rotation" else (0,) if c == "position" else ()):
                            hnd["rv"][i], hnd["lv"][i] = -hnd["rv"][i], -hnd["lv"][i]
                raw.setdefault(c, []).append((t_kf, point(dps[0]), point(dps[1] if len(dps) > 1 else dps[0]), interp, hnd))
                if len(dps) > 1:
                    # keyframe แบบแยก (Split) มีค่าก่อน/หลังคนละค่า -> pre / post (เดิมใช้แค่ค่าแรก ค่าหลังหายไป)
                    entry = {"pre": point(dps[0]), "post": point(dps[1])}
                elif interp == "catmullrom":
                    v = point(dps[0])
                    entry = {"pre": v, "post": list(v)}
                elif interp == "step":
                    entry = {"post": point(dps[0])}
                else:
                    # keyframe ธรรมดา = ค่าเปล่า ๆ แบบที่ Blockbench export เอง
                    #   ถ้าเขียนเป็น {"post": ...} อย่างเดียว ในเกมช่วงก่อนถึง keyframe นั้นกระโดดไปค่าใหม่ทันที ไม่ค่อย ๆ ขยับ
                    #   (ทดสอบในเกม: ผมหน้าสะบัดออกทีเดียวตอนเริ่มรอบ แล้วค่อย ๆ กลับ — เขียนเป็นค่าเปล่าแล้วแกว่งนุ่มทั้งไปและกลับ)
                    entry = point(dps[0])
                    if interp == "bezier":
                        bezier.add(str(a.get("name") or "anim"))   # เกมไม่มี bezier -> เล่นแบบเส้นตรง
                if isinstance(entry, dict) and interp in ("catmullrom", "step"):
                    entry["lerp_mode"] = interp
                ch.setdefault(c, {})[f"{t_kf:g}"] = entry
            for c, keys in raw.items():
                baked = _bake_smooth(keys)
                if baked:
                    ch[c] = baked
                    (bezier_baked if any(k[3] == "bezier" for k in keys) else smooth).add(str(a.get("name") or "anim"))
            if ch:
                bones_a[re.sub(r"[^A-Za-z0-9_]+", "_", nm).strip("_")] = ch
        if bones_a:
            loop = {"loop": True, "hold": "hold_on_last_frame"}.get(a.get("loop"), False)   # once = เล่นครั้งเดียว
            one = {"loop": loop, "animation_length": a.get("length") or None, "bones": bones_a}
            if not one["animation_length"]:
                one.pop("animation_length")
            # ค่าตั้งของอนิเมชั่นใน Blockbench (แท็บ Animation > Properties) — ส่งต่อให้เกม ไม่งั้นในเกมเล่นต่างจากใน Blockbench
            for src, dst in (("start_delay", "start_delay"), ("loop_delay", "loop_delay"),
                             ("anim_time_update", "anim_time_update"), ("blend_weight", "blend_weight")):
                v = str(a.get(src) if a.get(src) is not None else "").strip()
                if v:
                    one[dst] = float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) else v
            if a.get("override"):
                one["override_previous_animation"] = True
            anims[str(a.get("name") or "anim")] = one
    bones, anims, n_cut, a_cut = _prune_empty(bones, anims)
    if n_cut:
        warnings_info.append(f"ตัด bone เปล่า {n_cut} อัน (กลุ่มที่ไม่มีชิ้นในเกม เช่นกลุ่มที่ซ่อนไว้) -> ไฟล์เล็กลง เกมไม่ต้องคำนวณเปล่า ๆ"
                             + (f" · อนิเมชั่นที่ขยับแค่กลุ่มพวกนั้น ไม่มีผลในเกม ตัดทิ้ง: {', '.join(a_cut)}" if a_cut else ""))
    smooth &= set(anims)
    bezier &= set(anims)
    bezier_baked &= set(anims)
    if smooth:
        warnings_info.append("อนิเมชั่นแบบ Smooth ("+ ", ".join(sorted(smooth)) + ") -> คำนวณโค้งแบบ Blockbench แล้วเขียนเป็นจุดถี่ ๆ ทุก 0.05 วิ "
                             "(โค้ง Smooth ของเกมเองต่างจาก Blockbench ตรง keyframe แรก/สุดท้าย ทำให้กระตุกตอนวนรอบ)")
    if bezier_baked:
        warnings_info.append("อนิเมชั่นแบบ Bezier (" + ", ".join(sorted(bezier_baked)) + ") -> เกมไม่มี Bezier "
                             "เลยคำนวณเส้นโค้งตามจุดจับใน Blockbench แล้วเขียนเป็นจุดถี่ ๆ ทุก 0.05 วิ (ลื่นเหมือนใน Blockbench)")
    bezier -= bezier_baked
    if bezier:
        warnings_info.append("อนิเมชั่นที่ใช้เส้นโค้งแบบ Bezier (" + ", ".join(sorted(bezier)) + ") มีค่าเป็นสูตร molang "
                             "คำนวณโค้งให้ไม่ได้ -> เล่นแบบเส้นตรงแทน")
    return {"bones": bones, "texture_width": tw, "texture_height": th, "texture": tex_bytes, "atlas_src": atlas_src,
            "animations": anims, "warnings": warnings, "info": warnings_info, "name": j.get("name"),
            "blend_bones": blend}


# ─────────────────────────────────────────────────────────────
# [2] ฟิสิกส์จาก Figura
# ─────────────────────────────────────────────────────────────
_SWING = re.compile(r"swingOn(Body|Head)\s*\(\s*models\.[\w.]+?\.(\w+)\s*,\s*(-?[\d.]+)\s*"
                    r"(?:,\s*\{([^}]*)\})?")


def figura_physics(folder):
    """อ่าน *.lua ในโฟลเดอร์ -> [{"bone","on","dir","limits"}]"""
    out = []
    for lua in Path(folder).glob("*.lua"):
        try:
            text = lua.read_text("utf-8", errors="replace")
        except OSError:
            continue
        for m in _SWING.finditer(text):
            lim = None
            if m.group(4):
                try:
                    nums = [float(x) for x in m.group(4).split(",")]
                    if len(nums) == 6:
                        lim = nums
                except ValueError:
                    lim = None
            out.append({"bone": m.group(2), "on": m.group(1).lower(), "dir": float(m.group(3)), "limits": lim})
    return out


_NUM = r"\s*,\s*(-?[\d.]+|nil|nul)?"
_SMOOTH = re.compile(r"squapi\.smoothHead\s*\(\s*models\.[\w.]+" + _NUM + _NUM)
_EYE = re.compile(r"squapi\.eye\s*\(\s*models\.[\w.]+?\.(\w+)" + _NUM + _NUM + _NUM + _NUM)


def figura_head(folder):
    """อ่าน squapi.smoothHead / squapi.eye ใน *.lua (เช่น Plateen) -> {"smooth": {...} | None, "look": {...} | None}
    ค่าที่เว้นว่าง / nil = ค่าเริ่มต้นของ SquAPI"""
    num = lambda v, d: float(v) if v and v not in ("nil", "nul") else d    # noqa: E731
    out = {"smooth": None, "look": None}
    for lua in Path(folder).glob("*.lua"):
        if lua.name.lower() == "squapi.lua":
            continue
        try:
            text = lua.read_text("utf-8", errors="replace")
        except OSError:
            continue
        text = re.sub(r"--[^\n]*", "", text)                           # ตัดคอมเมนต์ Lua
        m = _SMOOTH.search(text)
        if m and out["smooth"] is None:
            out["smooth"] = {"enabled": True, "tilt": num(m.group(1), 0.1), "strength": num(m.group(2), 1.0)}
        m = _EYE.search(text)
        if m and out["look"] is None:
            out["look"] = {"enabled": True, "bone": m.group(1), "left": num(m.group(2), 0.25),
                           "right": num(m.group(3), 1.25), "up": num(m.group(4), 0.5), "down": num(m.group(5), 0.5)}
    return out


def figura_name(folder):
    """ชื่อจาก avatar.json ของ Figura"""
    p = Path(folder) / "avatar.json"
    try:
        return str(json.loads(p.read_text("utf-8-sig")).get("name") or "").strip() or None
    except (OSError, ValueError):
        return None

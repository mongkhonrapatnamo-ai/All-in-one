r"""
autohair.py — (V3 28 ต.ค.) ผมฟิสิกส์อัตโนมัติ สำหรับหัวที่ไม่ได้ตั้งชื่อ group ตามเทมเพลต
================================================================
  ผู้ใช้: "ทำฟิสิกผม ... มีผมหน้าแล้วผมหลัง ... ผมฟิสิกไม่ให้ไปทับกับตัว" (ตัวอย่าง: Project moon\ฟืสิก\หัว ผมฟิสิก ตา\Kuro512B)
  เทมเพลต Kuro512B: ผมหน้า/ผมหลัง = แผ่นแบนห้อยจากคาง (y 24) ลงมา ตัดเป็นท่อนละ ~2 หน่วย ซ้อนเป็นโซ่ (ปล้อง)
  -> ทำแบบเดียวกันให้เอง จากชิ้นผมที่ห้อยต่ำกว่าคางในโมเดล:
     1) หาชิ้น (ลูกบาศก์) ที่ติดกับหัว ต่ำกว่าคาง ไม่ใช่ตัวหัว/ชั้นหมวก — ส่วนที่อยู่เหนือคางอยู่กับหัวเหมือนเดิม
     2) แยกผมหน้า (z < -1) / ผมหลัง (ที่เหลือ)
     3) หั่นเป็นแถบตามความสูง (ทุก 2 หน่วยจากคางลงไป สูงสุด 7 ปล้อง) — uv ของแต่ละท่อนเลื่อนตาม (ลายผมต่อกันเหมือนเดิม)
     4) ใส่เป็นโซ่ bone  hair_front > hair_front_1 > hair_front_2 ...  /  hair_back > ...
        -> chainphys.find_chains เห็นเป็นโซ่ผม ใส่อนิเมชั่นให้ (กางตามเดิน คลื่นตามปล้อง แกว่งตามหันตัว)
     5) กันทะลุตัว: โซ่ที่สร้างเองติดธง "guard" -> chainphys.hair_animation
        - หักล้างมุมก้ม/เงยหัว (ผมห้อยลงตามแรงโน้มถ่วง ไม่ฟาดเข้าอก/หลังตอนก้ม-เงย)
        - คลื่นของปล้องรวมกันแล้วไม่เลยตำแหน่งปกติเข้าหาตัว
  ไม่ยุ่ง: โมเดลที่มีโซ่ผม/เทมเพลตอยู่แล้ว, bone ที่หมุนไว้ (ลูกบาศก์อิงแกนที่หมุน), ลูกบาศก์ที่หมุน, mesh
"""
import copy
import re

import chainphys as CP

STD = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}
TEMPLATE = re.compile(r"capessrtk81", re.I)
CHIN = 24.0          # คาง (ล่างสุดของหัวผู้เล่น)
BAND = 2.0           # ความสูงต่อปล้อง (เทมเพลต: pivot ห่างกัน 2)
MAX_LINKS = 7        # เทมเพลต: ผมหน้า part1-7 / ผมหลัง part8-14
HEAD_BOX = ((-4.0, 4.0), (24.0, 32.0), (-4.0, 4.0))


def _rotated(r):
    return bool(r) and any(abs(x) > 1e-6 for x in r)


def _bounds(c):
    o, s, inf = c["origin"], c["size"], float(c.get("inflate") or 0)
    return [o[i] - inf for i in range(3)], [o[i] + s[i] + inf for i in range(3)]


def _in_head(c):
    lo, hi = _bounds(c)
    return all(lo[i] >= HEAD_BOX[i][0] - 0.7 and hi[i] <= HEAD_BOX[i][1] + 0.7 for i in range(3))


def _slice(c, a, b):
    """ลูกบาศก์ c ส่วนที่อยู่ในช่วง y [a, b] (ไม่รวม inflate) -> ลูกบาศก์ใหม่ที่ uv เลื่อนตาม หรือ None"""
    y0, y1 = c["origin"][1], c["origin"][1] + c["size"][1]
    lo, hi = max(a, y0), min(b, y1)
    if hi - lo < 0.01:
        return None
    n = copy.deepcopy(c)
    n["origin"] = [c["origin"][0], lo, c["origin"][2]]
    n["size"] = [c["size"][0], hi - lo, c["size"][2]]
    H = y1 - y0
    uv = c.get("uv", [0, 0])
    if isinstance(uv, dict):                       # uv รายหน้า: หน้าข้างเลื่อนตามสัดส่วน / บน-ล่าง เฉพาะท่อนบนสุด-ล่างสุด
        nu = {}
        for face, fd in uv.items():
            if not isinstance(fd, dict) or "uv" not in fd:
                continue
            if face == "up":
                if hi >= y1 - 0.01:
                    nu[face] = fd
                continue
            if face == "down":
                if lo <= y0 + 0.01:
                    nu[face] = fd
                continue
            u, v = fd["uv"]
            w, h = (fd.get("uv_size") or [0, 0])
            f0, f1 = (y1 - hi) / H, (y1 - lo) / H
            nu[face] = {**fd, "uv": [u, round(v + h * f0, 5)], "uv_size": [w, round(h * (f1 - f0), 5)]}
        n["uv"] = nu
    else:                                          # box uv: เลื่อนทั้งผังลงตามระยะจากขอบบน (หน้าข้างตรงเป๊ะ)
        n["uv"] = [uv[0], round(uv[1] + (y1 - hi), 5)]
    return n


def _uniq(names, base):
    n, i = base, 2
    while n in names:
        n, i = f"{base}_{i}", i + 1
    names.add(n)
    return n


def apply(bones):
    """bones (ซ่อมแล้ว) -> (bones ใหม่, ข้อมูล) / ไม่มีอะไรทำ = (bones เดิม, None)"""
    by = {b["name"]: b for b in bones}
    if "head" not in by:
        return bones, None
    if any((CP.ROOT_RE.match(b["name"]) or TEMPLATE.search(b["name"])) and b["name"] not in STD for b in bones):
        return bones, None                         # มีโซ่ผม/เทมเพลตของตัวเองอยู่แล้ว

    def under_head(name):
        """bone นี้ติดกับหัว + ไม่มี bone ไหนระหว่างทางที่หมุนไว้ (ลูกบาศก์ใช้พิกัดโมเดลตรง ๆ ย้ายได้)"""
        cur, n = by.get(name), 0
        while cur is not None and n < 64:
            if cur["name"] == "head":
                return True
            if cur["name"] in STD or _rotated(cur.get("rotation")):
                return False
            cur, n = by.get(cur.get("parent")), n + 1
        return False

    out = copy.deepcopy(bones)
    oby = {b["name"]: b for b in out}
    picked = {"front": [], "back": []}
    for b in out:
        if not under_head(b["name"]) or CP.BLINK_RE.match(b["name"]):
            continue
        keep = []
        for c in b.get("cubes") or []:
            lo, hi = _bounds(c)
            if (_in_head(c) or lo[1] >= CHIN - 0.01 or _rotated(c.get("rotation"))
                    or not all(isinstance(v, (int, float)) for v in c["origin"] + c["size"])):
                keep.append(c)
                continue
            if c["origin"][1] + c["size"][1] > CHIN:          # ส่วนเหนือคางอยู่กับหัวเหมือนเดิม
                up = _slice(c, CHIN, 1e9)
                if up:
                    keep.append(up)
                c = _slice(c, -1e9, CHIN)
            zc = c["origin"][2] + c["size"][2] / 2
            picked["front" if zc < -1.0 else "back"].append(c)
        b["cubes"] = keep
    if not picked["front"] and not picked["back"]:
        return bones, None
    names = set(oby)
    info = {"chains": [], "pieces": 0}
    cuts = [CHIN - BAND * k for k in range(MAX_LINKS)]          # 24, 22, 20, ... ปล้องสุดท้ายยาวถึงปลายผม
    for side, cubes in picked.items():
        if not cubes:
            continue
        zs = [c["origin"][2] + c["size"][2] / 2 for c in cubes]
        zp = round(sum(zs) / len(zs), 3)
        root = _uniq(names, f"hair_{side}")
        out.append({"name": root, "parent": "head", "pivot": [0.0, CHIN, zp]})
        parent, links = root, 0
        for k in range(MAX_LINKS):
            top = cuts[k]
            bot = cuts[k + 1] if k + 1 < MAX_LINKS else -1e9
            seg = [s for s in (_slice(c, bot, top) for c in cubes) if s]
            if not seg:
                if any(c["origin"][1] < bot for c in cubes):          # ช่องว่างกลางผม -> ปล้องเปล่า (โซ่ไม่ขาด)
                    seg = []
                else:
                    break
            name = _uniq(names, f"{root}_{k + 1}")
            out.append({"name": name, "parent": parent, "pivot": [0.0, top, zp], "cubes": seg})
            parent, links = name, links + 1
            info["pieces"] += len(seg)
        info["chains"].append({"side": side, "root": root, "links": links, "cubes": len(cubes)})
    for b in out:                                   # bone ว่างที่เหลือ (ชิ้นผมย้ายออกหมด) ยังเก็บไว้ (อนิเมชั่นอื่นอาจอ้างถึง)
        if "cubes" in b and not b["cubes"]:
            b.pop("cubes")
    return out, info

"""
geometry.py — จัดโมเดลจาก Blockbench ให้เข้ากับโครงตัวละคร Minecraft
================================================================
  [1] โครงกระดูกผู้เล่นของ Minecraft (ชื่อ bone, ตำแหน่ง pivot, ใครเป็นแม่ใคร)
  [2] load_geometry()   อ่านไฟล์ได้ทั้งแบบใหม่ (1.12/1.16) และแบบเก่า (1.8)
  [3] fix_geometry()    ซ่อมโมเดลอัตโนมัติ:
        - เปลี่ยนชื่อ bone มาตรฐานให้ตรงกับ Minecraft (Head -> head, RightArm -> rightArm)
        - bone อื่น ๆ ใส่คำนำหน้าชื่อไอเทม กันชื่อชนกับชิ้นส่วนของผู้เล่น
        - bone ที่ไม่มีแม่ -> ผูกเข้ากับส่วนของตัวละครที่ใกล้ที่สุด (หัว/ตัว/แขน/ขา)
        - pivot ของ bone มาตรฐานผิด -> แก้ให้ตรง (ไม่งั้นหมวกจะไม่หมุนตามหัว)
        - ลบลูกบาศก์ตัวผู้เล่นที่ติดมาจาก template (แขน/หัวของ Steve)
        - ตรวจ UV เกินขอบรูป, ขนาดรูปไม่ตรง, bone ชื่อซ้ำ, แม่วนลูป
  [4] mirror_geometry() กลับซ้าย-ขวา (โล่ถือมือขวา / อาวุธถือมือซ้าย)
  [5] เครื่องมือเล็ก ๆ: ขอบเขตโมเดล, ตัดสินว่าออกแบบไว้มือไหน
รายงานทุกอย่างเป็น list ของ {"level": "fix"/"warn"/"error", "msg": "..."}
"""
import copy
import math

from common import load_jsonc

# ─────────────────────────────────────────────────────────────
# [1] โครงผู้เล่น (ตรงกับ geometry.humanoid.custom ของเกม)
# ─────────────────────────────────────────────────────────────
STD_BONES = {
    #  ชื่อ         แม่            pivot
    "root": (None, [0, 0, 0]),
    "waist": ("root", [0, 12, 0]),
    "body": ("waist", [0, 24, 0]),
    "head": ("body", [0, 24, 0]),
    "rightArm": ("body", [-5, 22, 0]),
    "leftArm": ("body", [5, 22, 0]),
    "rightItem": ("rightArm", [-6, 15, 1]),
    "leftItem": ("leftArm", [6, 15, 1]),
    "rightLeg": ("root", [-1.9, 12, 0]),
    "leftLeg": ("root", [1.9, 12, 0]),
}
_STD_KEY = {n.lower(): n for n in STD_BONES}
MIRROR_NAME = {"rightArm": "leftArm", "leftArm": "rightArm", "rightLeg": "leftLeg", "leftLeg": "rightLeg",
               "rightItem": "leftItem", "leftItem": "rightItem"}

# ลูกบาศก์ตัวผู้เล่นที่มักติดมากับ template ใน Blockbench (origin, size, [uv ที่ใช้ได้])
TEMPLATE_CUBES = {
    "head": [([-4, 24, -4], [8, 8, 8], [[0, 0], [32, 0]])],
    "body": [([-4, 12, -2], [8, 12, 4], [[16, 16], [16, 32]])],
    "rightArm": [([-8, 12, -2], [4, 12, 4], [[40, 16], [40, 32]]),
                 ([-7, 12, -2], [3, 12, 4], [[40, 16], [40, 32]])],
    "leftArm": [([4, 12, -2], [4, 12, 4], [[32, 48], [48, 48]]),
                ([4, 12, -2], [3, 12, 4], [[32, 48], [48, 48]])],
    "rightLeg": [([-3.9, 0, -2], [4, 12, 4], [[0, 16], [0, 32]]), ([-4, 0, -2], [4, 12, 4], [[0, 16], [0, 32]])],
    "leftLeg": [([-0.1, 0, -2], [4, 12, 4], [[16, 48], [0, 48]]), ([0, 0, -2], [4, 12, 4], [[16, 48], [0, 48]])],
}

FACES = ("north", "south", "east", "west", "up", "down")


def std_name(name):
    """'Head' / 'RIGHT_ARM' / 'right arm' -> ชื่อมาตรฐาน หรือ None"""
    if not isinstance(name, str):
        return None
    key = "".join(ch for ch in name.lower() if ch.isalnum())
    return _STD_KEY.get(key)


# ─────────────────────────────────────────────────────────────
# [2] อ่านไฟล์โมเดล
# ─────────────────────────────────────────────────────────────
def load_geometry(path):
    """คืน dict {"texture_width","texture_height","bones","source_format","extra_count"}
    raise ValueError ถ้าอ่านไม่ได้"""
    data = load_jsonc(path)
    if not isinstance(data, dict):
        raise ValueError("ไฟล์โมเดลต้องเป็น { ... }")
    geos = []
    if isinstance(data.get("minecraft:geometry"), list):
        for g in data["minecraft:geometry"]:
            if isinstance(g, dict):
                d = g.get("description") or {}
                geos.append({
                    "texture_width": d.get("texture_width", 64),
                    "texture_height": d.get("texture_height", 64),
                    "bones": g.get("bones") or [],
                })
        fmt = str(data.get("format_version", "1.12.0"))
    else:
        # แบบเก่า 1.8: {"geometry.xxx": {"texturewidth":..., "bones": [...]}}
        for key, g in data.items():
            if isinstance(key, str) and key.startswith("geometry.") and isinstance(g, dict):
                bones = copy.deepcopy(g.get("bones") or [])
                for b in bones:                      # mirror ระดับ bone -> ใส่ให้ลูกบาศก์แทน
                    if isinstance(b, dict) and b.get("mirror"):
                        for c in b.get("cubes") or []:
                            if isinstance(c, dict):
                                c.setdefault("mirror", True)
                geos.append({
                    "texture_width": g.get("texturewidth", 64),
                    "texture_height": g.get("textureheight", 64),
                    "bones": bones,
                })
        fmt = "1.8.0"
    if not geos:
        raise ValueError("ไม่พบโมเดลในไฟล์ (ต้อง Export เป็น Bedrock Geometry)")
    g = geos[0]
    if not isinstance(g["bones"], list):
        raise ValueError("'bones' ต้องเป็นรายการ")
    for k in ("texture_width", "texture_height"):
        v = g[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            g[k] = 64
    g["source_format"] = fmt
    g["extra_count"] = len(geos) - 1
    return g


# ─────────────────────────────────────────────────────────────
# เครื่องมือตัวเลข
# ─────────────────────────────────────────────────────────────
def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vec(v, n=3, default=0.0):
    if isinstance(v, list) and len(v) == n and all(_is_num(x) for x in v):
        return [float(x) for x in v]
    return None


def _near(a, b, tol=0.011):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _clean(v):
    """ตัด .0 ทิ้ง ไฟล์อ่านง่าย"""
    if isinstance(v, float):
        r = round(v, 5)
        return int(r) if r == int(r) else r
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


def cube_center(c):
    o, s = c["origin"], c["size"]
    return [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2]


def guess_part(center, kind_bone):
    """ตำแหน่ง (pixel ของตัวผู้เล่น, x ลบ = ขวามือของตัวละคร) -> ส่วนของตัว"""
    x, y, _ = center
    if y >= 24:
        return "head"
    if y >= 12:
        if x <= -4:
            return "rightArm"
        if x >= 4:
            return "leftArm"
        return "body"
    if kind_bone == "body":          # กางเกงช่วงเอว
        return "body" if y >= 11 else ("rightLeg" if x < 0 else "leftLeg")
    return "rightLeg" if x < 0 else "leftLeg"


# ─────────────────────────────────────────────────────────────
# [3] ซ่อมโมเดล
# ─────────────────────────────────────────────────────────────
def _clean_cube(c, where, report):
    """ตรวจลูกบาศก์ 1 อัน -> cube ที่สะอาด หรือ None (ทิ้ง)"""
    if not isinstance(c, dict):
        report.append({"level": "fix", "msg": f"{where}: ลบข้อมูลลูกบาศก์ที่เสีย"})
        return None
    o, s = _vec(c.get("origin")), _vec(c.get("size"))
    if o is None or s is None:
        report.append({"level": "fix", "msg": f"{where}: ลบลูกบาศก์ที่ไม่มี origin/size ที่ถูกต้อง"})
        return None
    out = {"origin": o, "size": s}
    if any(v < 0 for v in s):
        # ขนาดติดลบ: ย้าย origin ให้เป็นบวก (หน้าตาเหมือนเดิม)
        for i in range(3):
            if s[i] < 0:
                o[i] += s[i]
                s[i] = -s[i]
        report.append({"level": "fix", "msg": f"{where}: ขนาดติดลบ -> แก้เป็นบวกแล้ว"})
    if _is_num(c.get("inflate")) and c["inflate"] != 0:
        out["inflate"] = float(c["inflate"])
    rot = _vec(c.get("rotation"))
    if rot and any(rot):
        out["rotation"] = rot
        out["pivot"] = _vec(c.get("pivot")) or cube_center(out)
    elif _vec(c.get("pivot")):
        out["pivot"] = _vec(c.get("pivot"))
    if c.get("mirror") is True:
        out["mirror"] = True
    uv = c.get("uv")
    if isinstance(uv, list) and _vec(uv, 2):
        out["uv"] = _vec(uv, 2)
    elif isinstance(uv, dict):
        faces = {}
        for f in FACES:
            fd = uv.get(f)
            if isinstance(fd, dict) and _vec(fd.get("uv"), 2):
                nf = {"uv": _vec(fd["uv"], 2)}
                if _vec(fd.get("uv_size"), 2):
                    nf["uv_size"] = _vec(fd["uv_size"], 2)
                for extra in ("uv_rotation", "material_instance"):
                    if extra in fd:
                        nf[extra] = fd[extra]
                faces[f] = nf
        out["uv"] = faces
    else:
        out["uv"] = [0.0, 0.0]
        report.append({"level": "warn", "msg": f"{where}: ไม่มี UV -> ใช้ [0, 0]"})
    return out


def _uv_rects(c):
    """พื้นที่บนรูปที่ลูกบาศก์ใช้ -> [(face, u0, v0, u1, v1)]"""
    uv = c["uv"]
    if isinstance(uv, dict):
        r = []
        for f, fd in uv.items():
            u, v = fd["uv"]
            w, h = fd.get("uv_size", [0, 0])
            r.append((f, min(u, u + w), min(v, v + h), max(u, u + w), max(v, v + h)))
        return r
    w, h, d = (math.floor(x) if x > 0 else 0 for x in c["size"])
    u, v = uv
    if w == 0 and h == 0 and d == 0:
        return []
    # Box UV: แยกเป็นรายหน้า (แผ่นแบนที่หนา 0 มีหน้าข้างขนาด 0 ซึ่งเลยขอบได้โดยไม่มีผลอะไร — ตรวจทั้งก้อนจะเตือนผิด)
    return [("up", u + d, v, u + d + w, v + d), ("down", u + d + w, v, u + d + 2 * w, v + d),
            ("east", u, v + d, u + d, v + d + h), ("north", u + d, v + d, u + d + w, v + d + h),
            ("west", u + d + w, v + d, u + 2 * d + w, v + d + h), ("south", u + 2 * d + w, v + d, u + 2 * (d + w), v + d + h)]


def _is_template_cube(c, bone):
    for o, s, uvs in TEMPLATE_CUBES.get(bone, []):
        if _near(c["origin"], o) and _near(c["size"], s) and isinstance(c["uv"], list):
            if any(_near(c["uv"], u, 0.01) for u in uvs) and c.get("inflate", 0) in (0, 0.25, 0.5):
                return True
    return False


def fix_geometry(geo, kind_bone, prefix, keep_player_cubes=False, tex_size=None):
    """geo จาก load_geometry -> (bones ที่ซ่อมแล้ว, name_map ชื่อเดิม->ชื่อใหม่, report)
    kind_bone = ส่วนของตัวที่ไอเทมนี้ควรผูก (head/body/rightArm/...)"""
    report = []
    rep = report.append
    tw, th = geo["texture_width"], geo["texture_height"]
    if geo.get("extra_count"):
        rep({"level": "warn", "msg": f"ไฟล์มีโมเดล {geo['extra_count'] + 1} ตัว — ใช้แค่ตัวแรก"})

    # --- 3.1 อ่าน bone + ตั้งชื่อใหม่ ---
    raw_bones = [b for b in geo["bones"] if isinstance(b, dict)]
    if len(raw_bones) != len(geo["bones"]):
        rep({"level": "fix", "msg": "ลบข้อมูล bone ที่เสีย"})
    name_map, used, bones = {}, set(), []
    for i, b in enumerate(raw_bones):
        orig = b.get("name") if isinstance(b.get("name"), str) and b.get("name").strip() else f"bone_{i}"
        std = std_name(orig)
        if std and std not in used:
            new = std
            if orig != std:
                rep({"level": "fix", "msg": f"เปลี่ยนชื่อ bone '{orig}' -> '{std}' (ให้ตรงกับตัวละคร Minecraft)"})
        else:
            base = prefix + "".join(ch if (ch.isalnum() or ch in "_.") else "_" for ch in orig)
            new, n = base, 2
            while new in used or std_name(new):
                new = f"{base}_{n}"
                n += 1
            if std:
                rep({"level": "warn", "msg": f"bone '{orig}' ซ้ำกับชิ้นส่วนตัวละคร -> ตั้งชื่อใหม่เป็น '{new}'"})
        if orig.lower() not in name_map:
            name_map[orig.lower()] = new
        used.add(new)
        bones.append({"_orig": orig, "_parent": b.get("parent"), "_src": b, "name": new})

    by_new = {b["name"]: b for b in bones}

    # --- 3.2 ลูกบาศก์ ---
    stripped = 0
    for b in bones:
        src = b["_src"]
        cubes = []
        for j, c in enumerate(src.get("cubes") or []):
            cc = _clean_cube(c, f"bone '{b['_orig']}' ลูกบาศก์ที่ {j + 1}", report)
            if cc is None:
                continue
            if not keep_player_cubes and b["name"] in TEMPLATE_CUBES and _is_template_cube(cc, b["name"]):
                stripped += 1
                continue
            cubes.append(cc)
        b["cubes"] = cubes
        piv = _vec(src.get("pivot"))
        b["pivot"] = piv if piv else [0.0, 0.0, 0.0]
        rot = _vec(src.get("rotation"))
        if rot and any(rot):
            b["rotation"] = rot
        for extra in ("binding", "locators", "poly_mesh", "texture_meshes", "skin_poly_mesh", "skin_cubes"):
            if extra in src:
                b[extra] = copy.deepcopy(src[extra])
    if stripped:
        rep({"level": "fix", "msg": f"ลบลูกบาศก์ตัวผู้เล่นที่ติดมากับ template {stripped} อัน "
                                    f"(ถ้าตั้งใจให้มี ใส่ \"keep_player_cubes\": true)"})

    # --- 3.3 แม่ของ bone ---
    for b in bones:
        p = b["_parent"]
        if b["name"] in STD_BONES:
            continue                                   # bone มาตรฐานจัดทีหลัง
        if isinstance(p, str) and p.strip():
            np_ = name_map.get(p.lower())
            if np_ and np_ != b["name"]:
                b["parent"] = np_
                continue
            rep({"level": "fix", "msg": f"bone '{b['_orig']}' อ้างแม่ '{p}' ที่ไม่มีอยู่ -> ผูกใหม่"})
        if "binding" in b:
            continue                                   # attachable แบบ binding ไม่ต้องมีแม่
        # ไม่มีแม่: เดาจากตำแหน่งลูกบาศก์ทั้งหมดใต้ bone นี้
        part = _guess_root_part(b, bones, kind_bone)
        b["parent"] = part
        rep({"level": "fix", "msg": f"bone '{b['_orig']}' ไม่มีแม่ -> ผูกเข้ากับ '{part}' (ดูจากตำแหน่ง)"})

    # ตัดลูปแม่-ลูก (A แม่ B, B แม่ A)
    for b in bones:
        seen, cur = {b["name"]}, b
        while cur.get("parent") in by_new:
            cur = by_new[cur["parent"]]
            if cur["name"] in seen:
                b["parent"] = kind_bone if kind_bone != b["name"] else "root"
                rep({"level": "fix", "msg": f"bone '{b['_orig']}' แม่วนเป็นลูป -> ผูกกับ '{b['parent']}'"})
                break
            seen.add(cur["name"])

    # --- 3.4 bone มาตรฐาน: pivot/แม่ ให้ตรงกับเกม + เติมที่ขาด ---
    need = set()
    for b in bones:
        p = b.get("parent")
        if b["name"] in STD_BONES:
            need.add(b["name"])
        if p in STD_BONES:
            need.add(p)
    changed = True
    while changed:
        changed = False
        for n in list(need):
            par = STD_BONES[n][0]
            if par and par not in need:
                need.add(par)
                changed = True
    for n in need:
        parent, pivot = STD_BONES[n]
        if n in by_new:
            b = by_new[n]
            if not _near(b["pivot"], pivot, 0.05):
                rep({"level": "fix", "msg": f"pivot ของ '{n}' {_clean(b['pivot'])} -> {pivot} "
                                            f"(ตรงกับตัวละคร ไม่งั้นจะหมุนเพี้ยน)"})
            b["pivot"] = [float(x) for x in pivot]
            if "rotation" in b:
                # bone ของตัวละครหมุนตามท่าในเกมอยู่แล้ว — ท่าที่จัดไว้ใน Blockbench (เช่นเอียงหัวตอนถ่ายรูป)
                # ถ้าเก็บไว้ ในเกมจะเอียงค้างตลอด -> ไม่ใช้
                rep({"level": "fix", "msg": f"bone '{n}' ถูกจัดท่าไว้ใน Blockbench {_clean(b['rotation'])} -> ไม่ใช้ "
                                            f"(ในเกมหมุนตามตัวละครเอง ไม่งั้นจะเอียงค้าง)"})
                b.pop("rotation")
        else:
            b = {"_orig": n, "name": n, "pivot": [float(x) for x in pivot], "cubes": []}
            bones.append(b)
            by_new[n] = b
        if parent:
            b["parent"] = parent
        else:
            b.pop("parent", None)

    # --- 3.5 ตรวจ UV + texture ---
    total = 0
    for b in bones:
        bad, example = 0, None
        for c in b["cubes"]:
            total += 1
            for f, u0, v0, u1, v1 in _uv_rects(c):
                if abs(u1 - u0) < 1e-6 or abs(v1 - v0) < 1e-6:
                    continue        # หน้าขนาด 0 (ข้างของแผ่นแบน Box UV) มองไม่เห็นอยู่แล้ว เกินขอบก็ไม่เป็นไร
                if u0 < -0.01 or v0 < -0.01 or u1 > tw + 0.01 or v1 > th + 0.01:
                    bad += 1
                    if example is None:
                        example = f"({_clean(u0)},{_clean(v0)})-({_clean(u1)},{_clean(v1)})"
                    break
        if bad:
            rep({"level": "warn", "msg": f"bone '{b['_orig']}': {bad} ลูกบาศก์ใช้ UV เกินขอบรูป {tw}x{th} "
                                         f"เช่น {example} -> ตรงนั้นจะเป็นสีใส/สีเพี้ยน "
                                         f"(แก้ใน Blockbench แท็บ UV ให้อยู่ในรูป)"})
    # ชิ้นที่ไม่มีรูป (ใช้สกินผู้เล่น: skin_poly_mesh / skin_cubes) ก็นับว่ามีของ — เช่นหน้าอก mesh เปล่าจาก Blockbench
    if total == 0 and not any(k in b for b in bones for k in ("poly_mesh", "skin_poly_mesh", "skin_cubes")):
        rep({"level": "error", "msg": "โมเดลไม่มีลูกบาศก์เหลือเลย (ว่างเปล่า) — ไอเทมนี้จะไม่ถูกใส่แอดออน"})
    if tex_size:
        pw, ph = tex_size
        if abs(pw / tw - ph / th) > 1e-6:
            rep({"level": "warn", "msg": f"สัดส่วนรูป {pw}x{ph} ไม่ตรงกับในโมเดล {tw}x{th} -> ลายจะยืด/เพี้ยน"})
        elif pw != tw:
            rep({"level": "info", "msg": f"รูปใหญ่ {pw}x{ph} (โมเดลตั้ง {tw}x{th}) — สัดส่วนตรง ใช้ได้ปกติ"})

    # --- 3.6 เรียงลำดับ: แม่มาก่อนลูก ---
    order, placed = [], set()

    def place(b, depth=0):
        if b["name"] in placed or depth > 64:
            return
        p = b.get("parent")
        if p in by_new:
            place(by_new[p], depth + 1)
        placed.add(b["name"])
        order.append(b)

    std_first = [by_new[n] for n in STD_BONES if n in by_new]
    for b in std_first + bones:
        place(b)

    out = []
    for b in order:
        nb = {"name": b["name"]}
        if b.get("parent"):
            nb["parent"] = b["parent"]
        nb["pivot"] = b["pivot"]
        if b.get("rotation"):
            nb["rotation"] = b["rotation"]
        for extra in ("binding", "locators", "poly_mesh", "texture_meshes", "skin_poly_mesh", "skin_cubes"):
            if extra in b:
                nb[extra] = b[extra]
        if b.get("cubes"):
            nb["cubes"] = b["cubes"]
        out.append(nb)
    return _clean(out), name_map, report


def split_skin_parts(bones):
    """แยกชิ้นที่ไม่มีรูป (skin_poly_mesh / skin_cubes) ออก -> (bones ปกติ, bones ของชิ้นสกิน หรือ None)
    ชิ้นสกินวาดบนตัวผู้เล่นด้วยรูปสกินของผู้เล่น (UV ฉายไว้แล้วตอนแปลง .bbmodel, รูปขนาด 64x64)"""
    if not any("skin_poly_mesh" in b or "skin_cubes" in b for b in bones):
        return bones, None
    main, skin = [], []
    for b in bones:
        nb = {k: v for k, v in b.items() if k not in ("skin_poly_mesh", "skin_cubes")}
        main.append(nb)
        sb = {k: b[k] for k in ("name", "parent", "pivot", "rotation") if k in b}
        if "skin_poly_mesh" in b:
            sb["poly_mesh"] = b["skin_poly_mesh"]
        if "skin_cubes" in b:
            sb["cubes"] = b["skin_cubes"]
        skin.append(sb)
    return main, skin


def has_content(bones):
    """มีลูกบาศก์ / mesh จริงในโมเดลไหม"""
    return any(b.get("cubes") or (b.get("poly_mesh") or {}).get("polys") for b in bones)


HIDE_OF_PART = {"head": "head", "body": "body", "rightArm": "arms", "leftArm": "arms", "rightLeg": "legs", "leftLeg": "legs"}


def rest_to_skin(bones, skin, hidden):
    """โมเดลที่ไม่มีรูป แต่มีทั้ง mesh (ไปชิ้นสกินแล้ว) และลูกบาศก์ Box UV (เช่น Body Layer ของโมเดลเอว)
    -> ย้ายลูกบาศก์ไปใช้สกินด้วย ไม่งั้นชั้นนอกของสกินหายเฉย ๆ (ถูกวาดด้วยรูปเปล่าที่ใส)
    ยกเว้นลูกบาศก์ขนาดเท่าตัวผู้เล่นพอดี ในส่วนที่ไม่ได้ซ่อนไว้: จะซ้อนกับตัวจริง (เช่น Body/แขน ที่ติดมากับโมเดลหน้าอก)"""
    from bbmodel import SKIN_PARTS, skin_part_of
    hidden = hidden if isinstance(hidden, (list, tuple)) else []
    by = {b["name"]: b for b in skin}
    rest = []
    for b in bones:
        if b.get("cubes") and b["name"] in by:
            keep = []
            for c in b["cubes"]:
                o, s = c.get("origin"), c.get("size")
                if not (o and s):
                    keep.append(c)
                    continue
                part = skin_part_of([o[k] + s[k] / 2 for k in range(3)])
                x, y, z = [hi - lo for lo, hi in SKIN_PARTS[part][:3]]
                same = abs(s[1] - y) < 0.1 and abs(s[2] - z) < 0.1 and (abs(s[0] - x) < 0.1 or abs(s[0] - 3) < 0.1)
                if same and HIDE_OF_PART[part] not in hidden:
                    keep.append(c)
                else:
                    by[b["name"]].setdefault("cubes", []).append(copy.deepcopy(c))
            b = {k: v for k, v in b.items() if k != "cubes"}
            if keep:
                b["cubes"] = keep
        rest.append(b)
    return rest, skin


def all_to_skin(bones):
    """โมเดลที่ไม่มีรูป (เช่นชิ้นหน้าอกจาก Blender/Mingming ที่ UV ทำไว้ตามสกิน 64x64) -> ทุกชิ้นใช้สกินผู้เล่น
    คืน (bones โครงเปล่า, bones ชิ้นสกิน) — UV ที่มีอยู่ใช้ตรง ๆ (ไม่ฉายใหม่)"""
    skeleton, skin = [], []
    for b in bones:
        nb = {k: v for k, v in b.items() if k not in ("cubes", "poly_mesh", "texture_meshes", "skin_poly_mesh", "skin_cubes")}
        skeleton.append(nb)
        sb = {k: copy.deepcopy(b[k]) for k in ("name", "parent", "pivot", "rotation", "cubes", "poly_mesh") if k in b}
        if sb.get("cubes") or (sb.get("poly_mesh") or {}).get("polys"):
            skin.append(sb)
    # ชิ้นสกินต้องมีแม่ครบ (แม่ของมันที่ไม่มีของข้างใน ก็ใส่เป็น bone เปล่าไว้ให้ต่อโซ่ได้)
    have = {b["name"] for b in skin}
    by = {b["name"]: b for b in bones}
    for b in list(skin):
        p = b.get("parent")
        while p and p not in have and p in by:
            src = by[p]
            skin.append({k: copy.deepcopy(src[k]) for k in ("name", "parent", "pivot", "rotation") if k in src})
            have.add(p)
            p = src.get("parent")
    order = {b["name"]: i for i, b in enumerate(bones)}
    skin.sort(key=lambda b: order.get(b["name"], 0))
    return skeleton, skin


def _guess_root_part(root, bones, kind_bone):
    """รวมจุดกลางลูกบาศก์ใต้ root -> ส่วนของตัวที่ใกล้ที่สุด"""
    pts, stack, seen = [], [root], set()
    while stack:
        cur = stack.pop()
        if cur["name"] in seen:
            continue
        seen.add(cur["name"])
        src = cur.get("_src") or cur
        pts += [cube_center(c) for c in cur.get("cubes", []) + (src.get("skin_cubes") or [])]
        for key in ("poly_mesh", "skin_poly_mesh"):          # mesh: ใช้จุดกลางของทุกจุด
            pos = (src.get(key) or {}).get("positions") or []
            if pos:
                pts.append([sum(p[i] for p in pos) / len(pos) for i in range(3)])
        for b in bones:
            if b is not cur and isinstance(b.get("_parent"), str) and b["_parent"].lower() == cur["_orig"].lower():
                stack.append(b)
    if not pts:
        return kind_bone
    if kind_bone in ("rightArm", "leftArm"):          # อาวุธ: ผูกแขนตามที่ออกแบบ
        return kind_bone
    if kind_bone == "head":
        # หมวก: ชิ้นที่หมุนรอบจุดบนหัว (ผม/หู) = หัว / ชิ้นที่อยู่ต่ำลงมา (เช่นหน้าอก ชุด) = ตามตำแหน่งจริง
        piv = root.get("pivot") or (root.get("_src") or {}).get("pivot") or [0, 24, 0]
        if piv[1] >= 23:
            return "head"
        avg = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        return guess_part(avg, "body")
    avg = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    if kind_bone in ("body", "rightLeg", "leftLeg"):
        part = guess_part(avg, kind_bone)
        if kind_bone in ("rightLeg", "leftLeg") and part not in ("rightLeg", "leftLeg"):
            part = "rightLeg" if avg[0] < 0 else "leftLeg"
        return part
    return kind_bone


# ─────────────────────────────────────────────────────────────
# [4] กลับซ้าย-ขวา
# ─────────────────────────────────────────────────────────────
def _mirror_face_uv(fd):
    u, v = fd["uv"]
    w, h = fd.get("uv_size", [0, 0])
    nf = dict(fd)
    nf["uv"] = [u + w, v]
    nf["uv_size"] = [-w, h]
    return nf


def mirror_geometry(bones):
    """คืน bones ที่กลับซ้าย-ขวาแล้ว (หรือ None ถ้ากลับไม่ได้ เช่นมี poly_mesh)"""
    if any("poly_mesh" in b or "texture_meshes" in b for b in bones):
        return None
    out = []
    for b in copy.deepcopy(bones):
        b["name"] = MIRROR_NAME.get(b["name"], b["name"])
        if b.get("parent"):
            b["parent"] = MIRROR_NAME.get(b["parent"], b["parent"])
        p = b["pivot"]
        b["pivot"] = [-p[0], p[1], p[2]]
        if b["name"] in STD_BONES:
            b["pivot"] = list(STD_BONES[b["name"]][1])
        if b.get("rotation"):
            r = b["rotation"]
            b["rotation"] = [r[0], -r[1], -r[2]]
        if isinstance(b.get("locators"), dict):
            for k, lv in b["locators"].items():
                if isinstance(lv, list) and len(lv) == 3:
                    b["locators"][k] = [-lv[0], lv[1], lv[2]]
                elif isinstance(lv, dict) and isinstance(lv.get("offset"), list):
                    o = lv["offset"]
                    lv["offset"] = [-o[0], o[1], o[2]]
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            c["origin"] = [-(o[0] + s[0]), o[1], o[2]]
            if "pivot" in c:
                c["pivot"] = [-c["pivot"][0], c["pivot"][1], c["pivot"][2]]
            if "rotation" in c:
                r = c["rotation"]
                c["rotation"] = [r[0], -r[1], -r[2]]
            if isinstance(c["uv"], dict):
                f = {k: _mirror_face_uv(v) for k, v in c["uv"].items()}
                if "east" in f or "west" in f:
                    e, w = f.pop("east", None), f.pop("west", None)
                    if w is not None:
                        f["east"] = w
                    if e is not None:
                        f["west"] = e
                c["uv"] = f
            else:
                if c.get("mirror"):
                    c.pop("mirror")
                else:
                    c["mirror"] = True
        out.append(b)
    return _clean(out)


# ─────────────────────────────────────────────────────────────
# [5] เครื่องมือเล็ก ๆ
# ─────────────────────────────────────────────────────────────
def designed_hand(geo):
    """โมเดลอาวุธออกแบบไว้ที่แขนไหน: 'rightArm' / 'leftArm'"""
    names = {std_name(b.get("name")) for b in geo["bones"] if isinstance(b, dict)}
    if "leftArm" in names and "rightArm" not in names:
        return "leftArm"
    if "rightArm" in names and "leftArm" not in names:
        return "rightArm"
    # ดูจากตำแหน่งลูกบาศก์ (x บวก = ซ้ายมือของตัวละคร)
    xs = []
    for b in geo["bones"]:
        if isinstance(b, dict):
            for c in b.get("cubes") or []:
                if isinstance(c, dict) and _vec(c.get("origin")) and _vec(c.get("size")):
                    xs.append(cube_center({"origin": _vec(c["origin"]), "size": _vec(c["size"])})[0])
    if xs and sum(xs) / len(xs) > 1:
        return "leftArm"
    return "rightArm"


def bounds(bones):
    """visible bounds (หน่วยบล็อก) กันโมเดลหายเวลาอยู่ขอบจอ"""
    lo, hi = [1e9] * 3, [-1e9] * 3
    for b in bones:
        for p in (b.get("poly_mesh") or {}).get("positions", []):     # โมเดลแบบ mesh (Figura)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            inf = c.get("inflate", 0)
            for i in range(3):
                lo[i] = min(lo[i], o[i] - inf)
                hi[i] = max(hi[i], o[i] + s[i] + inf)
    if lo[0] > hi[0]:
        return 2, 2, [0, 1, 0]
    reach = max(abs(lo[0]), abs(hi[0]), abs(lo[2]), abs(hi[2]), 8) + 8   # +8 เผื่อหมุน/อนิเมชั่น
    width = math.ceil(reach * 2 / 16) + 1
    height = math.ceil((max(hi[1], 32) - min(lo[1], 0) + 16) / 16) + 1
    return width, height, [0, round((max(hi[1], 32) + min(lo[1], 0)) / 32, 3), 0]


def count_cubes(bones):
    return sum(len(b.get("cubes", [])) for b in bones)

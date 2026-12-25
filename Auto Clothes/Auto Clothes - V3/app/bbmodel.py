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


# ─────────────────────────────────────────────────────────────
# [1] แปลง
# ─────────────────────────────────────────────────────────────
def convert(path):
    j = json.loads(Path(path).read_text("utf-8-sig"))
    warnings, warnings_info = [], []
    groups = {g["uuid"]: g for g in (j.get("groups") or []) if isinstance(g, dict) and g.get("uuid")}
    fmt = str((j.get("meta") or {}).get("model_format") or "free")
    # ลำดับการหมุนขึ้นกับชนิดโมเดลใน Blockbench (Bedrock/modded entity = ZYX, Free/Java/Figura = XYZ)
    euler = "ZYX" if fmt.startswith("bedrock") or fmt == "modded_entity" else "XYZ"
    neg_anim = euler == "ZYX"                 # อนิเมชั่นในโปรเจกต์ Bedrock เก็บแบบกลับเครื่องหมาย (ดูตอนอ่านอนิเมชั่นข้างล่าง)
    res = j.get("resolution") or {}
    elements = {e["uuid"]: e for e in j.get("elements", []) if isinstance(e, dict) and e.get("uuid")}
    texs = j.get("textures") or []
    used = {}
    for e in elements.values():
        for f in (e.get("faces") or {}).values():
            if isinstance(f, dict) and isinstance(f.get("texture"), int):
                used[f["texture"]] = used.get(f["texture"], 0) + 1
    main = max(used, key=used.get) if used else 0
    tex_bytes, tw, th = None, res.get("width") or 16, res.get("height") or 16
    # หลายรูป -> รวมเป็นรูปเดียว แล้วเลื่อน uv ของแต่ละหน้าไปตำแหน่งรูปนั้นในรูปรวม
    #   place[รูปที่] = (x, y, kx, ky)  uv ใหม่ = uv เดิม * k + x  (หน่วย = pixel ของรูปรวม)
    place = None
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
            atlas, pos = _atlas(imgs)
            place = {i: (pos[i][0], pos[i][1], kk[i][0], kk[i][1]) for i in imgs}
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
        x, y, kx, ky = place[f["texture"]]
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
        for k, v in verts.items():
            p = _rotate(v, rot, euler)
            world[k] = [p[0] + org[0], p[1] + org[1], p[2] + org[2]]
        if world:
            cx = [sum(p[i] for p in world.values()) / len(world) for i in range(3)]
            part = skin_part_of([-cx[0], cx[1], cx[2]])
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
                if skin:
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

    def walk(nodes, parent):
        for n in nodes:
            if isinstance(n, str):
                e = elements.get(n)
                if not e or e.get("export") is False or e.get("visibility") is False:
                    continue
                target = by[parent] if parent else root_bone()
                if alphas and translucent(e):
                    target = blend_bone(target)
                if e.get("type", "cube") == "cube":
                    c = cube(e)
                    if c:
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
                continue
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
            walk(n.get("children", []), name)

    root_holder = {}

    def root_bone():
        if "b" not in root_holder:
            b = {"name": uniq("bb_root"), "pivot": [0, 0, 0]}
            bones.insert(0, b)
            root_holder["b"] = b
        return root_holder["b"]

    walk(j.get("outliner", []), None)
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
    for a in j.get("animations") or []:
        bones_a = {}
        for akey, an in (a.get("animators") or {}).items():
            # ชื่อ bone ดูจาก group (uuid) ก่อน — ฟิลด์ name ใน animator ค้างชื่อเก่าได้ ถ้าเปลี่ยนชื่อ group ทีหลัง
            nm = (groups.get(akey) or {}).get("name") or an.get("name")
            if not nm or an.get("type", "bone") != "bone":
                continue
            ch = {}
            for kf in an.get("keyframes") or []:
                c = kf.get("channel")
                if c not in ("rotation", "position", "scale"):
                    continue
                dp = (kf.get("data_points") or [{}])[0]
                val = [dp.get("x", 0), dp.get("y", 0), dp.get("z", 0)]
                val = [float(v) if re.fullmatch(r"-?\d+(\.\d+)?", str(v).strip()) else str(v) for v in val]
                if neg_anim:
                    # โปรเจกต์ Bedrock ใน Blockbench เก็บค่าอนิเมชั่นแบบกลับเครื่องหมาย (หมุน X,Y / ขยับ X) — export แล้วกลับอีกที
                    # (ดูจากไฟล์ที่นำอนิเมชั่นของแพ็กเข้า Blockbench: -query.cape_flap_amount... = ของจริง query.cape_flap_amount...)
                    idx = (0, 1) if c == "rotation" else (0,) if c == "position" else ()
                    for i in idx:
                        v = val[i]
                        val[i] = -v if isinstance(v, float) else (v if v.strip() in ("0", "0.0", "") else f"-({v})")
                entry = {"post": val}
                if kf.get("interpolation") == "catmullrom":
                    entry["lerp_mode"] = "catmullrom"
                ch.setdefault(c, {})[f"{float(kf.get('time', 0)):g}"] = entry
            if ch:
                bones_a[re.sub(r"[^A-Za-z0-9_]+", "_", nm).strip("_")] = ch
        if bones_a:
            loop = {"loop": True, "hold": "hold_on_last_frame"}.get(a.get("loop"), False)   # once = เล่นครั้งเดียว
            anims[str(a.get("name") or "anim")] = {"loop": loop,
                                                   "animation_length": a.get("length") or None,
                                                   "bones": bones_a}
            if not anims[str(a.get("name") or "anim")]["animation_length"]:
                anims[str(a.get("name") or "anim")].pop("animation_length")
    return {"bones": bones, "texture_width": tw, "texture_height": th, "texture": tex_bytes,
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


def figura_name(folder):
    """ชื่อจาก avatar.json ของ Figura"""
    p = Path(folder) / "avatar.json"
    try:
        return str(json.loads(p.read_text("utf-8-sig")).get("name") or "").strip() or None
    except (OSError, ValueError):
        return None

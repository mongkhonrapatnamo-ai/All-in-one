r"""
tplinject.py — เติม "โครงผม + ตา" จากเทมเพลตแอดออน (ssr_tk81) ลงในไฟล์โมเดลของผู้ใช้ — ใส่แค่ UV ไม่เอารูปของเขามา
================================================================
  ได้ bone ชื่อเดียวกับเทมเพลตเป๊ะ (อนิเมชั่นของเทมเพลตอ้างชื่อพวกนี้):
    eye                              หนังตา 2 แผ่น (กระพริบ)
    capessrtk81 > part1..part7 > part15      ผมด้านหน้า (โซ่ปล้อง)
    capessrtk812 > part8..part14             ผมด้านหลัง (โซ่ปล้อง)
  แล้วผู้ใช้เปิดใน Blockbench วาดรูปลงตำแหน่ง UV ที่วางไว้ให้ (ตำแหน่ง UV ย่อ/ขยายให้ตรงขนาด UV ของโมเดลเอง)
  ใช้ได้กับโมเดล .json (Bedrock geometry) และ .bbmodel (Blockbench 4/5) — ทำสำเนาสำรองก่อนทุกครั้ง (ที่ server)
"""
import json
import math
import uuid
from pathlib import Path

from common import load_jsonc, write_text

TPL = Path(__file__).resolve().parent / "templates" / "hairblink"
TEMPLATE_BONES = ("eye", "capessrtk81", "capessrtk812")        # ถ้ามี 3 ตัวนี้ตัวใดตัวหนึ่ง = มีโครงเทมเพลตแล้ว


def template_geo():
    return load_jsonc(TPL / "hair_blink.geo.json")["minecraft:geometry"][0]


# 👀 โครง "ตามองตาม" (แบบ Plateen / Figura squapi.eye): แผ่นตาดำ 1 แผ่นคาดหน้า ชื่อ eye2
#   อยู่หน้าหน้า (z -4.2) แต่หลังหนังตาของเทมเพลต (z -4.4) -> กระพริบตาบังตาดำได้
#   UV (พิกัดเทมเพลต 128): มุมซ้ายบน [0,0] ขนาด 16x6 = ช่องว่างของสกิน 64 (u 0-8, v 0-3) ไม่ทับลายเดิม
#   วาดตาดำลงตรงนั้นใน Blockbench ส่วนที่เหลือปล่อยใส
LOOK_BONES = [{"name": "eye2", "parent": "head", "pivot": [0, 24, 0], "cubes": [
    {"origin": [-4, 25, -4.2], "size": [8, 3, 0],
     "uv": {"north": {"uv": [0, 0], "uv_size": [16, 6]}, "south": {"uv": [0, 0], "uv_size": [0, 0]},
            "east": {"uv": [0, 0], "uv_size": [0, 0]}, "west": {"uv": [0, 0], "uv_size": [0, 0]},
            "up": {"uv": [0, 0], "uv_size": [0, 0]}, "down": {"uv": [0, 0], "uv_size": [0, 0]}}}]}]


def template_bones(part="hair"):
    """part = "hair" (ผม + หนังตาของเทมเพลต ssr_tk81) / "look" (ตาดำที่มองตาม)"""
    return LOOK_BONES if part == "look" else template_geo()["bones"]


def _has_look(names):
    from smoothhead import LOOK_RE
    return any(LOOK_RE.match(n or "") for n in names)


def template_animations():
    return load_jsonc(TPL / "hair_blink.animation.json")["animations"]


def _expand_box_uv(cube):
    """uv แบบกล่อง [u, v] (ปล้องผมของเทมเพลตใช้แบบนี้) -> uv รายหน้า {หน้า: {uv, uv_size}} (ผังเดียวกับ Blockbench/Minecraft)"""
    u, v = cube["uv"]
    w, h, d = cube["size"]
    return {
        "up": {"uv": [u + d, v], "uv_size": [w, d]},
        "down": {"uv": [u + d + w, v], "uv_size": [w, d]},
        "west": {"uv": [u, v + d], "uv_size": [d, h]},
        "north": {"uv": [u + d, v + d], "uv_size": [w, h]},
        "east": {"uv": [u + d + w, v + d], "uv_size": [d, h]},
        "south": {"uv": [u + d + w + d, v + d], "uv_size": [w, h]},
    }


def _scale_uv(cube, sx, sy):
    """uv ของลูกบาศก์เทมเพลต (พิกัด 128x128) -> พิกัดของโมเดลผู้ใช้ (แบบรายหน้าเสมอ)"""
    out = {}
    uvs = cube.get("uv")
    if isinstance(uvs, list):
        uvs = _expand_box_uv(cube)
    for face, fd in (uvs or {}).items():
        if not isinstance(fd, dict):
            continue
        u, v = fd["uv"]
        w, h = fd.get("uv_size", [0, 0])
        out[face] = {"uv": [round(u * sx, 4), round(v * sy, 4)], "uv_size": [round(w * sx, 4), round(h * sy, 4)]}
    return out


# ─────────────────────────────────────────────────────────────
# .json (Bedrock geometry)
# ─────────────────────────────────────────────────────────────
def inject_json(path, part="hair"):
    """คืนจำนวน bone ที่เติม"""
    data = load_jsonc(path)
    geos = data.get("minecraft:geometry")
    if not isinstance(geos, list) or not geos:
        raise ValueError("โมเดลแบบนี้เติมให้ไม่ได้ (ต้องเป็น Bedrock geometry แบบ 1.12+ ที่มี minecraft:geometry) — "
                         "เปิดในโปรแกรม Blockbench แล้วเซฟใหม่ก่อน")
    geo = geos[0]
    desc = geo.get("description") or {}
    sx = float(desc.get("texture_width", 64)) / 128
    sy = float(desc.get("texture_height", 64)) / 128
    bones = geo.setdefault("bones", [])
    have = {str(b.get("name", "")).lower() for b in bones if isinstance(b, dict)}
    if part == "look" and _has_look(have):
        return 0
    added = 0
    for b in template_bones(part):
        if b["name"].lower() in have:
            continue
        nb = json.loads(json.dumps(b))
        for c in nb.get("cubes") or []:
            c["uv"] = _scale_uv(c, sx, sy)
        bones.append(nb)
        added += 1
    if added:
        if data.get("format_version", "1.12.0") < "1.12.0":
            data["format_version"] = "1.12.0"
        write_text(Path(path), json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return added


# ─────────────────────────────────────────────────────────────
# .bbmodel (Blockbench)
# ─────────────────────────────────────────────────────────────
def _mat(rot, order):
    """มุม [x,y,z] (องศา) -> เมทริกซ์ 3x3 ตามลำดับ ZYX (Bedrock) หรือ XYZ (Blockbench free)"""
    ax, ay, az = (math.radians(v) for v in rot)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]  # noqa: E731
    return mul(rz, mul(ry, rx)) if order == "ZYX" else mul(rx, mul(ry, rz))


def _bedrock_to_bb_rot(rot, order):
    """มุมหมุนแบบ Bedrock -> มุมของ Blockbench (กลับของ bbmodel._to_bedrock_rot)"""
    if not any(abs(a) > 1e-9 for a in rot):
        return [0, 0, 0]
    if order == "ZYX" or sum(1 for a in rot if abs(a) > 1e-9) <= 1:
        return [-rot[0], -rot[1], rot[2]]
    m = _mat([-rot[0], -rot[1], rot[2]], "ZYX")              # Bedrock: [-x,-y,z] ในลำดับ ZYX
    # แยกเป็น Rx(a)·Ry(b)·Rz(c)
    b = math.degrees(math.asin(max(-1.0, min(1.0, m[0][2]))))
    a = math.degrees(math.atan2(-m[1][2], m[2][2]))
    c = math.degrees(math.atan2(-m[0][1], m[0][0]))
    return [round(a, 4), round(b, 4), round(c, 4)]


def _new_uuid():
    return str(uuid.uuid4())


# ─────────────────────────────────────────────────────────────
# ตำแหน่ง UV ต้อง "ว่างจริง" บนรูปของผู้ใช้
#   เดิมคัดลอก UV ของเทมเพลตมาตรง ๆ (เช่นหนังตา u24 v2) — ถ้ารูปของผู้ใช้มีลายตรงนั้น แผ่นที่เติมจะโชว์ลายนั้นในเกม/เว็บ
#   (เจอ 2026-11-05: Head_pink 5 มีตัว "U คว่ำ" สีชมพูโผล่หน้าหน้า ทั้งที่ใน Blockbench ไม่มี) -> ย้ายหน้าไปช่องที่ใสทั้งช่อง
# ─────────────────────────────────────────────────────────────
def _bbmodel_alpha(tex):
    """texture ของ .bbmodel -> array alpha (สูง, กว้าง) หรือ None"""
    import base64
    import imaging
    src = tex.get("source") or ""
    data = None
    if src.startswith("data:") and "," in src:
        data = base64.b64decode(src.split(",", 1)[1])
    elif tex.get("path") and Path(tex["path"]).exists():
        data = Path(tex["path"]).read_bytes()
    if data is None:
        return None
    arr = imaging.load(data)
    return None if arr is None else arr[:, :, 3]


class _UVSpace:
    """หาช่อง UV ที่ใสทั้งช่อง (และยังไม่มีแผ่นที่เติมใช้) บนรูปของผู้ใช้"""

    def __init__(self, alpha, uw, uh):
        self.a, self.uw, self.uh = alpha, uw, uh
        self.px, self.py = alpha.shape[1] / uw, alpha.shape[0] / uh
        self.taken = []

    def _box(self, u, v, w, h):
        x0, x1 = sorted((u, u + w))
        y0, y1 = sorted((v, v + h))
        return x0, y0, x1, y1

    def clear(self, u, v, w, h):
        x0, y0, x1, y1 = self._box(u, v, w, h)
        if x0 < 0 or y0 < 0 or x1 > self.uw + 1e-6 or y1 > self.uh + 1e-6:
            return False
        a = self.a[int(y0 * self.py):max(int(y0 * self.py) + 1, int(math.ceil(y1 * self.py))),
                   int(x0 * self.px):max(int(x0 * self.px) + 1, int(math.ceil(x1 * self.px)))]
        if a.size and a.max() > 0:
            return False
        return not any(x0 < t[2] and t[0] < x1 and y0 < t[3] and t[1] < y1 for t in self.taken)

    def take(self, u, v, w, h):
        self.taken.append(self._box(u, v, w, h))

    def find(self, w, h):
        """ช่องใสขนาด w x h (หน่วย UV) -> (u, v) หรือ None — ไล่จากมุมซ้ายบนทีละ 1 หน่วย"""
        aw, ah = abs(w), abs(h)
        for v in range(0, int(self.uh - ah) + 1):
            for u in range(0, int(self.uw - aw) + 1):
                if self.clear(u, v, aw, ah):
                    return u, v
        return None


def _place_faces(faces, space, moved):
    """หน้าที่ UV ไปตกบนลายของผู้ใช้ -> ย้ายไปช่องที่ใส (หน้าที่ขนาด 0 ไม่เห็นอยู่แล้ว ข้าม)"""
    for face, fd in faces.items():
        u0, v0, u1, v1 = fd["uv"]
        w, h = u1 - u0, v1 - v0
        if abs(w) < 1e-6 or abs(h) < 1e-6:
            continue
        if space.clear(min(u0, u1), min(v0, v1), abs(w), abs(h)):
            space.take(min(u0, u1), min(v0, v1), abs(w), abs(h))
            continue
        spot = space.find(w, h)
        if spot is None:                                   # รูปเต็ม ไม่มีที่ว่าง -> ซ่อนหน้านี้ไว้ (ดีกว่าโชว์ลายผิด)
            fd["uv"], fd["texture"] = [0, 0, 0, 0], None
        else:
            u, v = spot
            fd["uv"] = [u, v, u + abs(w), v + abs(h)]
            if w < 0:                                      # คงทิศกลับด้านของ UV เดิม (หน้าบน/ล่างของ Blockbench)
                fd["uv"][0], fd["uv"][2] = fd["uv"][2], fd["uv"][0]
            if h < 0:
                fd["uv"][1], fd["uv"][3] = fd["uv"][3], fd["uv"][1]
            space.take(u, v, abs(w), abs(h))
        moved.append(face)


def _find_group_node(nodes, groups, name):
    """หา node ของ outliner ที่ชื่อ group = name (ไม่สนตัวพิมพ์)"""
    for n in nodes:
        if isinstance(n, dict):
            g = groups.get(n.get("uuid"), n)
            if str(g.get("name", "")).lower() == name:
                return n
            sub = _find_group_node(n.get("children") or [], groups, name)
            if sub:
                return sub
    return None


def inject_bbmodel(path, part="hair"):
    j = json.loads(Path(path).read_text("utf-8-sig"))
    texs = j.get("textures") or []
    if not texs:
        raise ValueError("โมเดลนี้ยังไม่มีรูป (texture) ใน Blockbench — เพิ่มรูปก่อน แล้วค่อยเติมโครงผม/ตา "
                         "(โครงที่เติมต้องมีรูปไว้ให้วาดลงตำแหน่ง UV)")
    fmt = str((j.get("meta") or {}).get("model_format") or "free")
    order = "ZYX" if fmt.startswith("bedrock") or fmt == "modded_entity" else "XYZ"
    res = j.get("resolution") or {}
    t0 = texs[0]
    uw = t0.get("uv_width") or res.get("width") or 16
    uh = t0.get("uv_height") or res.get("height") or 16
    sx, sy = uw / 128, uh / 128

    groups_list = j.setdefault("groups", [])
    elements = j.setdefault("elements", [])
    outliner = j.setdefault("outliner", [])
    groups = {g.get("uuid"): g for g in groups_list if isinstance(g, dict)}
    # ชื่อที่มีอยู่แล้ว (group ใน groups + node แบบเก่าที่มีชื่อในตัว)
    names = {str(g.get("name", "")).lower() for g in groups.values()}

    def walk(nodes):
        for n in nodes:
            if isinstance(n, dict):
                names.add(str(n.get("name", "")).lower())
                walk(n.get("children") or [])
    walk(outliner)
    if part == "look" and _has_look(names):
        return 0

    tpl = template_bones(part)
    alpha = _bbmodel_alpha(t0)
    space = _UVSpace(alpha, uw, uh) if alpha is not None else None
    moved = []
    head = _find_group_node(outliner, groups, "head")
    parent_children = head["children"] if head else outliner
    if head is not None:
        head.setdefault("children", [])
        parent_children = head["children"]
    created = {}                                   # ชื่อ bone เทมเพลต -> node ของ outliner
    added = 0
    for b in tpl:
        name = b["name"]
        if name.lower() in names:
            continue
        gid = _new_uuid()
        px = b.get("pivot") or [0, 0, 0]
        group = {"name": name, "uuid": gid, "export": True, "locked": False, "scope": 0, "selected": False,
                 "visibility": True, "_static": {"properties": {}, "temp_data": {}},
                 "origin": [-px[0], px[1], px[2]], "rotation": _bedrock_to_bb_rot(b.get("rotation") or [0, 0, 0], order),
                 "color": 0, "children": [], "reset": False, "shade": True, "mirror_uv": False, "autouv": 0,
                 "isOpen": True, "primary_selected": False}
        groups_list.append(group)
        node = {"uuid": gid, "isOpen": True, "children": []}
        parent = created.get(b.get("parent"))
        (parent["children"] if parent else parent_children).append(node)
        created[name] = node
        for c in b.get("cubes") or []:
            o, s = c["origin"], c["size"]
            faces = {}
            for face, fd in _scale_uv(c, sx, sy).items():
                u, v = fd["uv"]
                w, h = fd["uv_size"]
                faces[face] = {"uv": [u + w, v + h, u, v] if face in ("up", "down") else [u, v, u + w, v + h],
                               "texture": 0}
            for face in ("north", "east", "south", "west", "up", "down"):
                faces.setdefault(face, {"uv": [0, 0, 0, 0], "texture": 0})
            if space is not None:
                _place_faces(faces, space, moved)
            eid = _new_uuid()
            el = {"name": f"{name}_cube", "box_uv": False, "render_order": "default", "locked": False, "export": True,
                  "scope": 0, "allow_mirror_modeling": True,
                  "from": [-(o[0] + s[0]), o[1], o[2]], "to": [-o[0], o[1] + s[1], o[2] + s[2]],
                  "autouv": 0, "color": 0, "origin": [-px[0], px[1], px[2]], "faces": faces, "type": "cube", "uuid": eid}
            if c.get("inflate"):
                el["inflate"] = c["inflate"]
            elements.append(el)
            node["children"].append(eid)
        added += 1
    if added:
        write_text(Path(path), json.dumps(j, ensure_ascii=False))
    return added


def inject(path, part="hair"):
    """เติมโครงเทมเพลตลงไฟล์โมเดล (.json / .bbmodel) -> จำนวน bone ที่เติม (0 = มีครบอยู่แล้ว)
    part = "hair" ผม+หนังตา / "look" ตาดำที่มองตาม"""
    p = Path(path)
    if p.suffix.lower() == ".bbmodel":
        return inject_bbmodel(p, part)
    if p.suffix.lower() == ".json":
        return inject_json(p, part)
    raise ValueError("เติมได้กับไฟล์ .json / .bbmodel เท่านั้น")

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
def inject_json(path):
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
    added = 0
    for b in template_geo()["bones"]:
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


def inject_bbmodel(path):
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

    tpl = template_geo()["bones"]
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


def inject(path):
    """เติมโครงเทมเพลตลงไฟล์โมเดล (.json / .bbmodel) -> จำนวน bone ที่เติม (0 = มีครบอยู่แล้ว)"""
    p = Path(path)
    if p.suffix.lower() == ".bbmodel":
        return inject_bbmodel(p)
    if p.suffix.lower() == ".json":
        return inject_json(p)
    raise ValueError("เติมได้กับไฟล์ .json / .bbmodel เท่านั้น")

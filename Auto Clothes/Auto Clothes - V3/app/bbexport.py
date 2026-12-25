"""
bbexport.py — (V3 28 ต.ค.) โมเดล Bedrock (.geo.json) + รูป + อนิเมชั่น -> ไฟล์โปรเจกต์ Blockbench (.bbmodel)
================================================================
  ใช้กับปุ่ม 🧊 เปิดใน Blockbench: เปิดแล้วได้ทั้งโมเดล + texture + อนิเมชั่นที่เชื่อมกับโมเดลนั้นในไฟล์เดียว
  กฎแกน = ทางกลับของ bbmodel.convert (ทดสอบไปกลับแล้ว): x กลับด้าน, หมุน [-x, -y, z],
  uv รายหน้า up/down กลับด้าน, อนิเมชั่น (โปรเจกต์แบบ Bedrock) หมุน X,Y / ขยับ X กลับเครื่องหมาย
  box uv วางหน้าแบบที่ Blockbench เก็บจริง (ดูจากไฟล์ .bbmodel ในเครื่อง): east north west south / up down กลับด้าน
"""
import base64
import json
import math
import re
import uuid

from common import load_jsonc, png_size

FACES = ("north", "east", "south", "west", "up", "down")


def _uid():
    return str(uuid.uuid4())


def _vec(v, n=3, default=0.0):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [float(v)] * n
    if isinstance(v, list) and len(v) >= n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v[:n]):
        return [float(x) for x in v[:n]]
    return [default] * n


# ─────────────────────────────────────────────────────────────
# [1] อ่านโมเดลทุกตัวในไฟล์ (แบบใหม่ minecraft:geometry และแบบเก่า 1.8 "geometry.xxx")
# ─────────────────────────────────────────────────────────────
def read_geometries(path):
    """-> [{"id", "bones", "texture_width", "texture_height", "visible_bounds"}]  (raise ValueError ถ้าอ่านไม่ได้)"""
    data = load_jsonc(path)
    out = []
    if not isinstance(data, dict):
        raise ValueError("ไฟล์โมเดลต้องเป็น { ... }")
    if isinstance(data.get("minecraft:geometry"), list):
        for g in data["minecraft:geometry"]:
            if not isinstance(g, dict):
                continue
            d = g.get("description") or {}
            out.append({"id": str(d.get("identifier") or "geometry.unknown"), "bones": g.get("bones") or [],
                        "texture_width": d.get("texture_width", 64), "texture_height": d.get("texture_height", 64),
                        "visible_bounds": [d.get("visible_bounds_width", 2), d.get("visible_bounds_height", 2),
                                           (_vec(d.get("visible_bounds_offset"))[1])]})
    else:
        for key, g in data.items():
            if isinstance(key, str) and key.startswith("geometry.") and isinstance(g, dict):
                out.append({"id": key.split(":")[0], "bones": g.get("bones") or [],       # "a:b" = สืบทอดจาก b
                            "texture_width": g.get("texturewidth", 64), "texture_height": g.get("textureheight", 64),
                            "visible_bounds": [g.get("visible_bounds_width", 2), g.get("visible_bounds_height", 2),
                                               _vec(g.get("visible_bounds_offset"))[1]]})
    for g in out:
        for k in ("texture_width", "texture_height"):
            v = g[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
                g[k] = 64
        if not isinstance(g["bones"], list):
            g["bones"] = []
    return out


# ─────────────────────────────────────────────────────────────
# [2] ลูกบาศก์ / mesh
# ─────────────────────────────────────────────────────────────
def _box_faces(off, size, mirror):
    """box uv -> uv รายหน้าแบบที่ Blockbench เก็บ"""
    w, h, d = (math.floor(x) if x > 0 else 0 for x in size)
    u, v = off
    f = {"east": [0, d, d, d + h], "north": [d, d, d + w, d + h], "west": [d + w, d, 2 * d + w, d + h],
         "south": [2 * d + w, d, 2 * d + 2 * w, d + h], "up": [d + w, d, d, 0], "down": [d + 2 * w, 0, d + w, d]}
    if mirror:
        f["east"], f["west"] = f["west"], f["east"]
        f = {k: [r[2], r[1], r[0], r[3]] for k, r in f.items()}
    return {k: [r[0] + u, r[1] + v, r[2] + u, r[3] + v] for k, r in f.items()}


def _cube(c, bone, tex):
    o, s = _vec(c.get("origin")), _vec(c.get("size"))
    fr = [-(o[0] + s[0]), o[1], o[2]]
    e = {"name": bone.get("name") or "cube", "type": "cube", "uuid": _uid(), "color": 0, "autouv": 0,
         "rescale": False, "locked": False, "render_order": "default", "allow_mirror_modeling": True,
         "from": fr, "to": [fr[0] + s[0], fr[1] + s[1], fr[2] + s[2]]}
    inflate = c.get("inflate", bone.get("inflate"))
    if isinstance(inflate, (int, float)) and inflate:
        e["inflate"] = float(inflate)
    rot = _vec(c.get("rotation"))
    piv = _vec(c.get("pivot"), default=None) if c.get("pivot") is not None else _vec(bone.get("pivot"))
    e["origin"] = [-piv[0], piv[1], piv[2]] if piv[0] is not None else [0.0, 0.0, 0.0]
    if any(abs(r) > 1e-9 for r in rot):
        e["rotation"] = [-rot[0], -rot[1], rot[2]]
    uv = c.get("uv", [0, 0])
    mirror = bool(c.get("mirror", bone.get("mirror", False)))
    t = 0 if tex else None
    if isinstance(uv, dict):                                    # uv รายหน้า
        e["box_uv"] = False
        faces = {}
        for k in FACES:
            fd = uv.get(k)
            if not isinstance(fd, dict) or "uv" not in fd:
                faces[k] = {"uv": [0, 0, 0, 0], "texture": None}
                continue
            uu, vv = _vec(fd.get("uv"), 2)
            ww, hh = _vec(fd.get("uv_size", [0, 0]), 2)
            faces[k] = {"uv": [uu + ww, vv + hh, uu, vv] if k in ("up", "down") else [uu, vv, uu + ww, vv + hh],
                        "texture": t}
            if fd.get("uv_rotation"):
                faces[k]["rotation"] = fd["uv_rotation"]
        e["faces"] = faces
    else:                                                       # box uv
        off = _vec(uv, 2)
        e["box_uv"] = True
        e["uv_offset"] = [int(off[0]) if off[0].is_integer() else off[0], int(off[1]) if off[1].is_integer() else off[1]]
        if mirror:
            e["mirror_uv"] = True
        e["faces"] = {k: {"uv": r, "texture": t} for k, r in _box_faces(off, s, mirror).items()}
    return e


def _mesh(pm, bone, tex, tw, th):
    """poly_mesh -> mesh ของ Blockbench (พิกัดในโมเดล)"""
    pos, uvs, polys = pm.get("positions") or [], pm.get("uvs") or [], pm.get("polys")
    if not isinstance(polys, list) or not pos:
        return None
    norm = pm.get("normalized_uvs", False)
    verts, faces = {}, {}
    for i, p in enumerate(pos):
        p = _vec(p)
        verts[f"v{i}"] = [-p[0], p[1], p[2]]
    for poly in polys:
        if not isinstance(poly, list) or len(poly) < 3:
            continue
        pts = []
        for corner in reversed(poly):                            # x กลับด้าน -> ลำดับจุดกลับ
            if not isinstance(corner, list) or len(corner) < 3:
                continue
            key = f"v{int(corner[0])}"
            if key in verts and all(key != k for k, _ in pts):
                uv = _vec(uvs[int(corner[2])] if int(corner[2]) < len(uvs) else [0, 0], 2)
                pts.append((key, [uv[0] * tw, (1 - uv[1]) * th] if norm else uv))
        if len(pts) < 3:
            continue
        faces[_uid()[:8]] = {"vertices": [k for k, _ in pts], "uv": {k: u for k, u in pts}, "texture": 0 if tex else None}
    if not faces:
        return None
    return {"name": (bone.get("name") or "mesh") + "_mesh", "type": "mesh", "uuid": _uid(), "color": 0,
            "origin": [0, 0, 0], "rotation": [0, 0, 0], "export": True, "visibility": True, "locked": False,
            "render_order": "default", "allow_mirror_modeling": True, "vertices": verts, "faces": faces}


# ─────────────────────────────────────────────────────────────
# [3] อนิเมชั่น
# ─────────────────────────────────────────────────────────────
def _neg(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return -v
    s = str(v).strip()
    if s in ("", "0", "0.0"):
        return s or 0
    m = re.fullmatch(r"-\((.*)\)", s)
    if m and m.group(1).count("(") == m.group(1).count(")"):
        return m.group(1)
    return f"-({s})"


def _num_or_str(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        return s


def _vec3(v, ch):
    if isinstance(v, list):
        v = (v + [0, 0, 0])[:3]
    else:
        v = [v, v, v] if ch == "scale" or not isinstance(v, (int, float)) else [v, v, v]
    return [_num_or_str(x) for x in v]


def _frames(chan):
    """ค่าของ channel -> [(เวลา, ค่า, lerp)]"""
    if isinstance(chan, dict) and chan and all(re.fullmatch(r"\d+(\.\d+)?", str(k)) for k in chan):
        out = []
        for t, val in chan.items():
            lerp = "linear"
            if isinstance(val, dict):
                lerp = val.get("lerp_mode", "linear")
                val = val.get("post", val.get("pre", 0))
            out.append((float(t), val, lerp))
        return sorted(out, key=lambda x: x[0])
    return [(0.0, chan, "linear")]


def _animations(anims, group_ids):
    """{"animation.x": {...}} -> รายการอนิเมชั่นของ Blockbench / group_ids = ชื่อ bone (ตัวเล็ก) -> uuid"""
    out, missing = [], set()
    for name, a in anims.items():
        if not isinstance(a, dict):
            continue
        animators, longest = {}, 0.0
        for bone, chans in (a.get("bones") or {}).items():
            gid = group_ids.get(str(bone).lower())
            if not gid or not isinstance(chans, dict):
                missing.add(str(bone))
                continue
            kfs = []
            for ch in ("rotation", "position", "scale"):
                if ch not in chans:
                    continue
                for t, val, lerp in _frames(chans[ch]):
                    x, y, z = _vec3(val, ch)
                    if ch == "rotation":
                        x, y = _neg(x), _neg(y)
                    elif ch == "position":
                        x = _neg(x)
                    kfs.append({"channel": ch, "data_points": [{"x": x, "y": y, "z": z}], "uuid": _uid(),
                                "time": t, "color": -1, "interpolation": "catmullrom" if lerp == "catmullrom" else "linear"})
                    longest = max(longest, t)
            if kfs:
                animators[gid] = {"name": bone, "type": "bone", "keyframes": kfs}
        loop = a.get("loop")
        length = a.get("animation_length")
        out.append({"uuid": _uid(), "name": name, "loop": "loop" if loop is True else "hold" if loop == "hold_on_last_frame" else "once",
                    "override": bool(a.get("override_previous_animation")),
                    "length": float(length) if isinstance(length, (int, float)) else longest, "snapping": 24,
                    "selected": False, "anim_time_update": str(a.get("anim_time_update") or ""),
                    "blend_weight": str(a.get("blend_weight") or ""), "start_delay": str(a.get("start_delay") or ""),
                    "loop_delay": str(a.get("loop_delay") or ""), "animators": animators})
    return out, sorted(missing)


# ─────────────────────────────────────────────────────────────
# [4] รวมเป็นไฟล์ .bbmodel
# ─────────────────────────────────────────────────────────────
def make_bbmodel(geo, textures=(), animations=None, name=None):
    """geo = 1 ตัวจาก read_geometries / textures = [(ชื่อ, png bytes)] (รูปแรก = รูปที่หน้าใช้)
    animations = {"animation.x": {...}} -> (dict ของไฟล์ .bbmodel, คำเตือน [])"""
    warns = []
    tw, th = geo["texture_width"], geo["texture_height"]
    tex_list = []
    for tname, raw in textures:
        sz = png_size(raw)
        if not sz:
            warns.append(f"{tname}: ไม่ใช่ PNG — ข้าม")
            continue
        tex_list.append({"path": "", "name": tname, "folder": "", "namespace": "", "id": str(len(tex_list)),
                         "width": sz[0], "height": sz[1], "uv_width": tw, "uv_height": th, "particle": False,
                         "render_mode": "default", "render_sides": "auto", "frame_time": 1, "visible": True,
                         "mode": "bitmap", "saved": True, "uuid": _uid(),
                         "source": "data:image/png;base64," + base64.b64encode(raw).decode("ascii")})
    has_tex = bool(tex_list)
    elements, groups, by_name, roots = [], {}, {}, []
    bones = [b for b in geo["bones"] if isinstance(b, dict)]
    for i, b in enumerate(bones):
        nm = str(b.get("name") or f"bone{i}")
        piv = _vec(b.get("pivot"))
        g = {"name": nm, "origin": [-piv[0], piv[1], piv[2]], "color": 0, "uuid": _uid(), "export": True,
             "mirror_uv": bool(b.get("mirror")), "isOpen": False, "locked": False, "visibility": True, "autouv": 0,
             "children": []}
        rot = _vec(b.get("rotation"))
        if any(abs(r) > 1e-9 for r in rot):
            g["rotation"] = [-rot[0], -rot[1], rot[2]]
        if b.get("binding"):
            g["bedrock_binding"] = str(b["binding"])
        for c in b.get("cubes") or []:
            if isinstance(c, dict):
                e = _cube(c, b, has_tex)
                elements.append(e)
                g["children"].append(e["uuid"])
        if isinstance(b.get("poly_mesh"), dict):
            m = _mesh(b["poly_mesh"], b, has_tex, tw, th)
            if m:
                elements.append(m)
                g["children"].append(m["uuid"])
            else:
                warns.append(f"bone {nm}: mesh แบบนี้แปลงไม่ได้ — ข้าม")
        for ln, lv in (b.get("locators") or {}).items():
            p = _vec(lv.get("offset") if isinstance(lv, dict) else lv)
            e = {"name": ln, "type": "locator", "uuid": _uid(), "position": [-p[0], p[1], p[2]], "rotation": [0, 0, 0]}
            elements.append(e)
            g["children"].append(e["uuid"])
        groups[nm] = (g, b.get("parent"))
        by_name[nm.lower()] = g
    for nm, (g, parent) in groups.items():
        pg = by_name.get(str(parent).lower()) if parent else None
        if pg is not None and pg is not g:
            pg["children"].append(g)
        else:
            roots.append(g)
    anims_out, missing = _animations(animations or {}, {k: g["uuid"] for k, g in by_name.items()})
    if missing:
        warns.append("อนิเมชั่นอ้าง bone ที่ไม่มีในโมเดล: " + ", ".join(missing[:8]) + (" ..." if len(missing) > 8 else ""))
    boxes = [e for e in elements if e["type"] == "cube"]
    gid = geo["id"]
    model = {
        "meta": {"format_version": "4.10", "model_format": "bedrock",
                 "box_uv": bool(boxes) and all(e.get("box_uv") for e in boxes)},
        "name": name or gid.replace("geometry.", ""),
        "model_identifier": gid[len("geometry."):] if gid.startswith("geometry.") else gid,
        "visible_box": geo.get("visible_bounds") or [2, 2, 0],
        "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [],
        "unhandled_root_fields": {},
        "resolution": {"width": tw, "height": th},
        "elements": elements, "outliner": roots, "textures": tex_list, "animations": anims_out,
    }
    return model, warns


def dumps(model):
    return json.dumps(model, ensure_ascii=False, separators=(",", ":"))

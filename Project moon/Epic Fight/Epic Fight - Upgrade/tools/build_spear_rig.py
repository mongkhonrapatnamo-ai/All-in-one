# -*- coding: utf-8 -*-
"""
build_spear_rig.py — โปรเจกต์ Blockbench "ตัวคน + Dark Spear" ไว้ทำอนิเมชั่นหอก/ท่าสกิลหอก  (1 ต.ค. 2026)
=====================================================================================================
  ต้นทาง (อ่านอย่างเดียว): E:/Project moon/Epic Fight/Epic Fight - backup start/last-model.bbmodel  (rig ตัวคน+คาตานะของผู้ใช้)
  ผลลัพธ์:               E:/Project moon/Epic Fight/Epic Fight - Upgrade/spear-model.bbmodel

  หอกในเกมใช้โครงคาตานะเป๊ะ (geometry.mb_player_spear = geometry.mb_player_sword) -> rig นี้ = rig คาตานะ
    bone3 -> bone : เมชใบคาตานะ -> เมชหอก (ชุดเดียวกับใน RP/models/entity/mb_player_spear.geo.json)
    bone2         : เมชฝักดาบ -> เอาออก (เหลือ group เปล่า คีย์ได้เหมือนเดิม)
    อนิเมชั่นที่ฝังใน last-model (ของเก่า 18 ก.ย.) ล้างออก — ทำงานผ่าน Animate > Import Animation จากไฟล์ในแพ็กแทน
  ชื่อ group / pivot / rotation = ในเกมเป๊ะ (สูตร Blockbench: ตำแหน่ง (-x, y, z) / uv = (u*res, (1-v)*res))

  ไม่ทับไฟล์เดิมถ้ามีอยู่แล้ว (ผู้ใช้อาจแก้ rig ต่อ) — ต้องการสร้างใหม่จริง ๆ: python build_spear_rig.py --force
"""
import base64
import copy
import json
import random
import string
import struct
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
RP = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe") / "RP"
BASE = Path(r"E:\Project moon\Epic Fight\Epic Fight - backup start\last-model.bbmodel")
OUT = WORK / "spear-model.bbmodel"
SPEAR_GEO = RP / "models/entity/mb_player_spear.geo.json"
SPEAR_TEX = RP / "textures/attachables/dark_spear.png"

random.seed(1001)
ALPH = string.ascii_letters + string.digits


def sid(n=4):
    return "".join(random.choice(ALPH) for _ in range(n))


def uuid():
    h = "".join(random.choice("0123456789abcdef") for _ in range(32))
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def png_size(path):
    b = path.read_bytes()[:32]
    return struct.unpack(">II", b[16:24])


def poly_to_mesh(pm, res, tex_index, name, u_off=0.0):
    """poly_mesh ของ geometry (normalized_uvs) -> mesh ของ Blockbench (สูตรเดียวกับที่ Blockbench import เอง: ลำดับจุดเดิม
    ตำแหน่ง (-x, y, z) / uv (u*res, (1-v)*res) — เช็กกับเมชคาตานะใน last-model แล้ว 298/298 หน้าตรง)
    u_off = เลื่อน uv ไปช่องของหอกใน atlas"""
    P, UV = pm["positions"], pm["uvs"]
    ids = [sid() for _ in P]
    verts = {ids[i]: [-p[0], p[1], p[2]] for i, p in enumerate(P)}
    faces = {}
    for poly in pm["polys"]:
        f = {"uv": {}, "vertices": [], "texture": tex_index}
        for pi, _ni, ui in poly:
            vid = ids[pi]
            u, v = UV[ui]
            if vid in f["uv"]:          # จุดซ้ำในหน้าเดียว (สามเหลี่ยมที่เก็บเป็น 4 จุด) -> ข้าม
                continue
            f["vertices"].append(vid)
            f["uv"][vid] = [u_off + u * res, (1 - v) * res]
        faces[sid(8)] = f
    return {"name": name, "color": 0, "origin": [0, 0, 0], "rotation": [0, 0, 0], "shading": True, "export": True,
            "visibility": True, "locked": False, "render_order": "default", "scope": 0, "allow_mirror_modeling": True,
            "vertices": verts, "faces": faces, "type": "mesh", "uuid": uuid()}


def main():
    if OUT.exists() and "--force" not in sys.argv:
        raise SystemExit(f"มี {OUT.name} อยู่แล้ว (อาจแก้ต่อไปแล้ว) — ไม่ทับ / สร้างใหม่: python build_spear_rig.py --force")
    d = json.loads(BASE.read_text(encoding="utf-8"))
    res = d["resolution"]["width"]
    groups = {g["uuid"]: g for g in d["groups"]}
    elems = {e["uuid"]: e for e in d["elements"]}

    def find(nodes, name):
        for n in nodes:
            if isinstance(n, dict):
                if groups[n["uuid"]]["name"] == name:
                    return n
                r = find(n.get("children", []), name)
                if r:
                    return r
        return None

    # เมชหอก (ตัวเดียวกับในเกม)
    geo = jsonc.load(str(SPEAR_GEO))["minecraft:geometry"][0]
    sb = next(b for b in geo["bones"] if b["name"] == "bone")
    # Blockbench รูปแบบ Bedrock entity = "single_texture" (ทุกหน้าใช้เท็กซ์เจอร์แรก ไม่สน index ของหน้า — เห็นในโค้ด bbmodel
    # parse: !format.single_texture เท่านั้นถึงจะอ่าน texture ของหน้า) -> รวมเป็น atlas เดียว: ซ้ายลายตัวคน / ขวาลายหอก
    spear = poly_to_mesh(sb["poly_mesh"], res, 0, "dark_spear", u_off=res)

    drop = set()
    blade = find(d["outliner"], "bone")
    old = [c for c in blade["children"] if isinstance(c, str) and elems[c].get("type") == "mesh"]
    drop.update(old)
    blade["children"] = [spear["uuid"]] + [c for c in blade["children"] if not (isinstance(c, str) and c in drop)]
    sheath = find(d["outliner"], "bone2")
    sm = [c for c in sheath["children"] if isinstance(c, str)]
    drop.update(sm)
    sheath["children"] = [c for c in sheath["children"] if not (isinstance(c, str) and c in drop)]
    d["elements"] = [e for e in d["elements"] if e["uuid"] not in drop] + [spear]

    # atlas: ลายตัวคนเดิม (ซ้าย, uv 0..res) + ลายหอกขยายให้ความละเอียดเท่ากัน (ขวา, uv res..2res)
    #  uv ของกล่องตัวคนเป็นหน่วย uv ตรง ๆ -> ขยายพื้นที่ไปทางขวาเฉย ๆ ไม่ต้องแก้ uv ของตัวคน
    from io import BytesIO
    from PIL import Image
    body_t = d["textures"][0]
    body = Image.open(BytesIO(base64.b64decode(body_t["source"].split(",", 1)[1]))).convert("RGBA")
    spear_img = Image.open(SPEAR_TEX).convert("RGBA").resize(body.size, Image.NEAREST)
    atlas = Image.new("RGBA", (body.width * 2, body.height), (0, 0, 0, 0))
    atlas.paste(body, (0, 0))
    atlas.paste(spear_img, (body.width, 0))
    buf = BytesIO()
    atlas.save(buf, "PNG")
    body_t.update({"name": "spear-rig-atlas.png", "relative_path": "", "width": atlas.width, "height": atlas.height,
                   "uv_width": res * 2, "uv_height": res, "saved": True, "internal": True, "uuid": uuid(),
                   "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")})
    d["textures"] = [body_t]
    d["resolution"] = {"width": res * 2, "height": res}
    tw, th = atlas.size

    # (1 ต.ค. ค่ำ) หัวอยู่ใต้ PBody2 (ผู้ใช้ย้ายเองใน rig + ตัวคนในเกมตอนถือหอก = geometry.mb_player_body_spear)
    head = find(d["outliner"], "PHead")
    body2 = find(d["outliner"], "PBody2")

    def detach(nodes, node):
        for i, n in enumerate(nodes):
            if n is node:
                nodes.pop(i)
                return True
            if isinstance(n, dict) and detach(n.get("children", []), node):
                return True
        return False
    if head is not None and body2 is not None and head not in body2.get("children", []):
        detach(d["outliner"], head)
        body2.setdefault("children", []).append(head)

    d["animations"] = []
    d["name"] = "spear-model"
    d["model_identifier"] = "mb_spear_anim_rig"
    d["visible_box"] = [6, 6, 1.25]
    OUT.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {OUT}: หอก {len(spear['vertices'])} จุด {len(spear['faces'])} หน้า / ถอดใบคาตานะ {len(old)} + ฝัก {len(sm)} ชิ้น"
          f" / atlas ตัวคน+หอก ({tw}x{th}, uv {res * 2}x{res}) / อนิเมชั่นในไฟล์ 0")


if __name__ == "__main__":
    main()

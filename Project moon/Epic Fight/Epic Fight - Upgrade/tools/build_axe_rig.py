# -*- coding: utf-8 -*-
"""
build_axe_rig.py — โปรเจกต์ Blockbench "ตัวคน + ขวาน mb:axe" ไว้แก้อนิเมชั่นขวาน  (2 ต.ค. 2026)
=====================================================================================================
  ต้นทาง (อ่านอย่างเดียว): E:/Project moon/Epic Fight/Epic Fight - backup start/last-model.bbmodel  (rig ตัวคนของผู้ใช้)
                          + RP/models/entity/mb_player_axe.geo.json  (เมชขวานตัวเดียวกับในเกม: bone mb_hand_r)
                          + คลิปขวานในแพ็ก: Axe-Move (20) / Axe-Attack (6) / Skill-Axe-1..3 (ในไฟล์สกิลรวม)
  ผลลัพธ์:               E:/Project moon/Epic Fight/Epic Fight - Upgrade/axe-model.bbmodel

  แบบเดียวกับ spear-model.bbmodel (build_spear_rig.py):
    - ถอดคาตานะ (bone3/bone/bone2) / หัวใต้ PBody2 (เหมือนในเกมทุกอาวุธ)
    - Blockbench แบบ Bedrock entity = single texture -> atlas เดียว: ซ้ายลายตัวคน / ขวาลายขวาน
    - ขวาน = group `mb_hand_r` (ชื่อ/pivot/rotation เหมือนในเกมเป๊ะ) -> คีย์ในคลิปตรงกับที่เกมเล่น
  คลิปขวานฝังในโปรเจกต์พร้อม path ไฟล์ในแพ็ก -> แก้แล้ว Animation > Save All ได้ (Blockbench เขียนกลับเฉพาะคลิปนั้นในไฟล์)
    bone `axe-main` (ชื่อเก่าก่อน 24 ก.ย. — ในเกมไม่มีเมชแล้ว) ในท่าเดินบางท่า = เก็บไว้เป็น animator ไม่มีกลุ่ม (Blockbench เก็บไว้ ไม่หาย)
    ท่าสกิลขวาน 3 ท่ามีแต่ axe-main (ไม่มี mb_hand_r เลย = ในเกมขวานไม่ขยับตามท่าสกิล) -> ใน rig ย้ายคีย์ไปที่ mb_hand_r ให้เห็นท่าที่ทำไว้
      (แพ็กยังไม่เปลี่ยนจนกว่าผู้ใช้จะเซฟคลิปสกิลจาก Blockbench)

  ไม่ทับไฟล์เดิมถ้ามีอยู่แล้ว — สร้างใหม่จริง ๆ: python build_axe_rig.py --force
"""
import base64
import copy
import json
import sys
import uuid as _uuid
from io import BytesIO
from pathlib import Path

from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bb_anim  # noqa: E402
import build_spear_rig as bsr  # noqa: E402
import jsonc  # noqa: E402
import spear_skill_proto as sp  # noqa: E402

WORK = bsr.WORK
RP = bsr.RP
OUT = WORK / "axe-model.bbmodel"
AXE_GEO = RP / "models/entity/mb_player_axe.geo.json"
AXE_TEX = RP / "textures/attachables/axe-epicfight.png"
CLIP = "animation.player_Epic_Fight."
ANIM_DIR = "EpicFight - YKatana - Scythe/RP/animations/"          # path ที่ Blockbench เก็บ (เทียบกับโฟลเดอร์ของ .bbmodel)
SOURCES = [("Axe-Move-EpicFight.animation.json", None),
           ("Axe-Attack-EpicFight.animation.json", None),
           ("Skill-EpicFight.animation.json", ("Skill-Axe-1", "Skill-Axe-2", "Skill-Axe-3"))]
LOOP = {True: "loop", "hold_on_last_frame": "hold"}


def find(nodes, groups, name):
    for n in nodes:
        if isinstance(n, dict):
            if groups[n["uuid"]]["name"] == name:
                return n
            r = find(n.get("children", []), groups, name)
            if r:
                return r
    return None


def detach(nodes, node):
    for i, n in enumerate(nodes):
        if n is node:
            nodes.pop(i)
            return True
        if isinstance(n, dict) and detach(n.get("children", []), node):
            return True
    return False


def drop_subtree(d, groups, node):
    gs, es = {node["uuid"]}, set()

    def walk(n):
        for c in n.get("children", []):
            if isinstance(c, dict):
                gs.add(c["uuid"])
                walk(c)
            else:
                es.add(c)
    walk(node)
    detach(d["outliner"], node)
    d["groups"] = [g for g in d["groups"] if g["uuid"] not in gs]
    d["elements"] = [e for e in d["elements"] if e["uuid"] not in es]
    return len(gs), len(es)


def load_clips():
    out = []
    for fname, only in SOURCES:
        anims = jsonc.load(str(RP / "animations" / fname))["animations"]
        for k, c in anims.items():
            n = k.replace(CLIP, "")
            if only is not None and n not in only:
                continue
            if only is None and "Axe" not in n:
                continue
            out.append((k, fname, c))
    return out


def comparable(c):
    """norm ของคลิปแบบไม่สนความยาวถ้าคลิปต้นทางไม่ได้ประกาศ (rig ต้องมีความยาวเสมอ)"""
    import spear_sync as ss
    n = ss.norm(c)
    if not c.get("animation_length"):
        n.pop("len", None)
    for k, v in list(n.items()):                      # scale: 1 == [1, 1, 1]
        if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(k, tuple):
            n[k] = (v, v, v)
    return n


def main():
    if OUT.exists() and "--force" not in sys.argv:
        raise SystemExit(f"มี {OUT.name} อยู่แล้ว (อาจแก้ต่อไปแล้ว) — ไม่ทับ / สร้างใหม่: python build_axe_rig.py --force")
    d = json.loads(bsr.BASE.read_text(encoding="utf-8"))
    res = d["resolution"]["width"]
    groups = {g["uuid"]: g for g in d["groups"]}

    # ---- ถอดคาตานะ (ใบ + ฝัก) ----
    removed = []
    for name in ("bone3", "bone2"):
        node = find(d["outliner"], groups, name)
        if node is not None:
            removed.append((name,) + drop_subtree(d, groups, node))

    # ---- หัวใต้ PBody2 ----
    head = find(d["outliner"], groups, "PHead")
    body2 = find(d["outliner"], groups, "PBody2")
    if head is not None and body2 is not None and head not in body2.get("children", []):
        detach(d["outliner"], head)
        body2.setdefault("children", []).append(head)

    # ---- ขวาน: group mb_hand_r ใต้ PRightArm2 + เมชจากเกม (uv ไปครึ่งขวาของ atlas) ----
    geo = jsonc.load(str(AXE_GEO))["minecraft:geometry"][0]
    ab = next(b for b in geo["bones"] if b["name"] == "mb_hand_r")
    mesh = bsr.poly_to_mesh(ab["poly_mesh"], res, 0, "axe", u_off=res)
    tmpl = copy.deepcopy(next(iter(groups.values())))
    g = dict(tmpl)
    px, py, pz = ab["pivot"]
    rx, ry, rz = ab.get("rotation", [0, 0, 0])
    g.update({"name": "mb_hand_r", "uuid": bsr.uuid(), "origin": [-px, py, pz], "rotation": [-rx, -ry, rz],
              "children": [], "isOpen": True, "selected": False, "visibility": True})
    for k in ("bedrock_binding", "texture"):
        g.pop(k, None)
    d["groups"].append(g)
    arm2 = find(d["outliner"], {**groups, g["uuid"]: g}, "PRightArm2")
    arm2.setdefault("children", []).append({"uuid": g["uuid"], "isOpen": True, "children": [mesh["uuid"]]})
    d["elements"].append(mesh)
    groups[g["uuid"]] = g

    # ---- atlas ตัวคน + ขวาน ----
    body_t = d["textures"][0]
    body = Image.open(BytesIO(base64.b64decode(body_t["source"].split(",", 1)[1]))).convert("RGBA")
    axe_img = Image.open(AXE_TEX).convert("RGBA").resize(body.size, Image.NEAREST)
    atlas = Image.new("RGBA", (body.width * 2, body.height), (0, 0, 0, 0))
    atlas.paste(body, (0, 0))
    atlas.paste(axe_img, (body.width, 0))
    buf = BytesIO()
    atlas.save(buf, "PNG")
    body_t.update({"name": "axe-rig-atlas.png", "relative_path": "", "width": atlas.width, "height": atlas.height,
                   "uv_width": res * 2, "uv_height": res, "saved": True, "internal": True, "uuid": bsr.uuid(),
                   "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")})
    d["textures"] = [body_t]
    d["resolution"] = {"width": res * 2, "height": res}

    # ---- คลิปขวาน ----
    by_name = {gg["name"]: gg["uuid"] for gg in d["groups"]}
    template = {"override": False, "snapping": 20, "selected": False, "saved": True, "scope": 0,
                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": ""}
    anims, moved = [], []
    for key, fname, clip in load_clips():
        c = copy.deepcopy(clip)
        bones = c.get("bones", {})
        if "axe-main" in bones and "mb_hand_r" not in bones:      # ท่าสกิล: ชื่อเก่า -> ชื่อที่เกมใช้
            bones["mb_hand_r"] = bones.pop("axe-main")
            moved.append(key.replace(CLIP, ""))
        length = float(c.get("animation_length") or 0) or (max(sp.pp.key_times(c)) if bones else 0)
        c2 = dict(c, animation_length=round(length, 4))
        grp = dict(by_name)
        for b in bones:
            grp.setdefault(b, str(_uuid.uuid4()))              # bone ที่ rig ไม่มี (axe-main) = animator ไม่มีกลุ่ม
        a = sp.bb_animation(key, c2, template, grp)
        a.update({"loop": LOOP.get(c.get("loop"), "once"), "length": round(length, 4), "path": ANIM_DIR + fname})
        back = bb_anim.clip_from_bb(a)
        if comparable(back) != comparable(c2):
            x, y = comparable(back), comparable(c2)
            diff = [(k, x.get(k), y.get(k)) for k in set(x) | set(y) if x.get(k) != y.get(k)][:5]
            raise SystemExit(f"✘ {key}: แปลงลง rig แล้วอ่านกลับไม่ตรง {diff}")
        anims.append(a)
    d["animations"] = anims
    d["name"] = "axe-model"
    d["model_identifier"] = "mb_axe_anim_rig"
    d["visible_box"] = [6, 6, 1.25]
    OUT.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {OUT}")
    print(f"  ถอดคาตานะ {removed} / ขวาน {len(mesh['vertices'])} จุด {len(mesh['faces'])} หน้า ใต้ PRightArm2 (group mb_hand_r)")
    print(f"  atlas ตัวคน+ขวาน {atlas.width}x{atlas.height} (uv {res * 2}x{res}) / หัวใต้ PBody2")
    print(f"  คลิป {len(anims)} ท่า (ตรวจไป-กลับตรงทุกท่า) / ย้าย axe-main -> mb_hand_r ใน rig: {moved}")


if __name__ == "__main__":
    main()

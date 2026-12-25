# -*- coding: utf-8 -*-
"""
build_yume_rigs.py — โปรเจกต์ Blockbench ไว้ทำอนิเมชั่นอาวุธ Yume Shirokane 2 ชิ้น  (4 ต.ค. 2026)
=====================================================================================================
  ผู้ใช้: "ทำเป็น bbmodel มาเลยนะทั้งสองอัน" / "จะทำอนิเมชั่น ทั้งสกิล กับอนิเมชั่น ทั้งหมดเลย"
  ต้นทาง (อ่านอย่างเดียว): E:/Project moon/Epic Fight/Epic Fight - backup start/last-model.bbmodel  (rig ตัวคน+คาตานะของผู้ใช้)
                          + เมชอาวุธชุดเดียวกับในเกม (tools/yume_models.py — แพ็กต้องรัน build_yume.py แล้ว)
  ผลลัพธ์ (โฟลเดอร์ Epic Fight):
    scythe-model.bbmodel   ตัวคน + เคียว Yume Shirokane  — ท่าเคียวทั้งชุด 29 ท่า: Scythe-Move (20) / Scythe-Attack (6) / Skill-Scythe-1..3
    ykatana-model.bbmodel  ตัวคน + คาตานะ Yume (ใบ + ฝัก)  — ท่าสกิล 3 ท่า: Skill-YKatana-1..3
                           (ท่าตี/เดิน = ของคาตานะเดิม Onimaru ใช้ร่วมกัน — แก้ที่ rig คาตานะเดิม ไม่ใช่ที่นี่)
  แบบเดียวกับ spear-model.bbmodel: group bone3 -> bone (มือขวา) / bone2 (มือซ้าย = ฝัก) ชื่อ/pivot/rotation เหมือนในเกมเป๊ะ
    -> คีย์ที่ทำใน rig = คีย์ที่เกมเล่น / หัวใต้ PBody2 (เหมือนในเกมทุกอาวุธ)
    Blockbench แบบ Bedrock entity = single texture -> atlas เดียว ซ้ายลายตัวคน / ขวาลายอาวุธ
    ⚠ rig ใช้ทำอนิเมชั่นเท่านั้น ห้าม export โมเดลจาก rig ทับไฟล์ในแพ็ก (ตำแหน่งเมชอยู่ใน yume_models.py)
  ท่าฝังพร้อม path ไฟล์ในแพ็ก -> แก้แล้ว Animation > Save All Animations (เขียนกลับเฉพาะท่านั้นในไฟล์)
    แล้วรัน python tools/build_yume.py (ปรับความยาว state ตอนถือเคียวตามคลิปจริง) หรือบอก Claude
    หรือดึงจาก rig เอง: python tools/rig_sync.py scythe-model.bbmodel --write
  ไม่ทับไฟล์ที่มีอยู่แล้ว (ผู้ใช้อาจแก้ต่อไปแล้ว) — สร้างใหม่จริง ๆ: --force (หรือ --force scythe / --force ykatana)

  (5 ต.ค.) แพ็กทำงานย้ายเป็น "EpicFight - YKatana - Scythe" -> rig อยู่ในโฟลเดอร์แพ็ก (path ท่า = RP/animations/... เทียบกับ rig)
    rig เดิมที่โฟลเดอร์ Epic Fight (ผู้ใช้จัดตำแหน่งอาวุธ 5 ต.ค.) = ฐาน: เก็บโมเดล/กลุ่ม/ลายของผู้ใช้ไว้ทั้งหมด เปลี่ยนแค่ชุดท่า
    ไม่มี rig เดิม = สร้างจาก last-model + เมช/pivot/rotation ของ bone3/bone/bone2 จากโมเดลในเกม (ตำแหน่งตามที่ build_yume ใส่)
    คาตานะ Yume: ชุดท่าของตัวเอง 26 ท่า (YKatana-EpicFight / YKatana-Nomal-Attack) + สกิล 3 / เคียว: 26 ท่า (ไม่มีสกิล)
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
import build_axe_rig as bar  # noqa: E402
import build_spear_rig as bsr  # noqa: E402
import jsonc  # noqa: E402
import spear_skill_proto as sp  # noqa: E402

WORK = bsr.WORK
RP = bsr.RP
CLIP = "animation.player_Epic_Fight."
PACK = RP.parent
ANIM_DIR = "RP/animations/"          # path ที่ Blockbench เก็บ (เทียบกับโฟลเดอร์ของ .bbmodel — rig อยู่ในโฟลเดอร์แพ็ก)
LOOP = {True: "loop", "hold_on_last_frame": "hold"}

RIGS = {
    "scythe": {
        "out": PACK / "scythe-model.bbmodel",
        "base": WORK / "scythe-model.bbmodel",
        "geo": RP / "models/entity/mb_player_scythe.geo.json",
        "tex": RP / "textures/attachables/yume_shirokane.png",
        "sources": [("Scythe-Move-EpicFight.animation.json", None),
                    ("Scythe-Attack-EpicFight.animation.json", None)],
        "ident": "mb_scythe_anim_rig",
    },
    "ykatana": {
        "out": PACK / "ykatana-model.bbmodel",
        "base": WORK / "ykatana-model.bbmodel",
        "geo": RP / "models/entity/mb_player_ykatana.geo.json",
        "tex": RP / "textures/attachables/yume_katana.png",
        "sources": [("YKatana-Move-EpicFight.animation.json", None),     # ผู้ใช้เปลี่ยนชื่อจาก YKatana-EpicFight (5 ต.ค.)
                    ("YKatana-Nomal-Attack-EpicFight.animation.json", None),
                    ("Skill-EpicFight.animation.json", ("Skill-YKatana-1", "Skill-YKatana-2", "Skill-YKatana-3"))],
        "ident": "mb_ykatana_anim_rig",
    },
}


def load_clips(sources):
    out = []
    for fname, only in sources:
        anims = jsonc.load(str(RP / "animations" / fname))["animations"]
        for k, c in anims.items():
            n = k.replace(CLIP, "")
            if only is not None and n not in only:
                continue
            out.append((k, fname, c))
    return out


def make_rig(key, cfg):
    base = cfg.get("base")
    if base and base.exists() and base.resolve() != cfg["out"].resolve():
        return rebase_rig(key, cfg, base)
    d = json.loads(bsr.BASE.read_text(encoding="utf-8"))
    res = d["resolution"]["width"]
    groups = {g["uuid"]: g for g in d["groups"]}
    elems = {e["uuid"]: e for e in d["elements"]}
    geo = {b["name"]: b for b in jsonc.load(str(cfg["geo"]))["minecraft:geometry"][0]["bones"]}

    # ---- เมชอาวุธ: แทนใบคาตานะ (bone) / ฝัก (bone2) ด้วยเมชชุดเดียวกับในเกม (uv ไปครึ่งขวาของ atlas) ----
    drop, added = set(), []
    for gname in ("bone", "bone2"):
        node = bar.find(d["outliner"], groups, gname)
        if node is None:
            raise SystemExit(f"✘ rig ต้นทางไม่มี group {gname}")
        old = [c for c in node.get("children", []) if isinstance(c, str) and elems.get(c, {}).get("type") == "mesh"]
        drop.update(old)
        keep = [c for c in node.get("children", []) if not (isinstance(c, str) and c in drop)]
        pm = geo[gname].get("poly_mesh")
        if pm:
            mesh = bsr.poly_to_mesh(pm, res, 0, f"{key}_{gname}", u_off=res)
            d["elements"].append(mesh)
            keep = [mesh["uuid"]] + keep
            added.append((gname, len(mesh["vertices"])))
        node["children"] = keep
    d["elements"] = [e for e in d["elements"] if e["uuid"] not in drop]
    # pivot/rotation ของกลุ่มอาวุธ = โมเดลในเกม (ตำแหน่งที่ผู้ใช้จัดไว้ ผ่าน build_yume.place_from_rigs)
    for gname in ("bone3", "bone", "bone2"):
        node = bar.find(d["outliner"], groups, gname)
        b = geo.get(gname)
        if node is not None and b is not None:
            g = groups.get(node.get("uuid"), node)
            pv, rt = b.get("pivot", [0, 0, 0]), b.get("rotation", [0, 0, 0])
            g["origin"] = [-pv[0], pv[1], pv[2]]
            g["rotation"] = [-rt[0], -rt[1], rt[2]]

    # ---- หัวใต้ PBody2 ----
    head = bar.find(d["outliner"], groups, "PHead")
    body2 = bar.find(d["outliner"], groups, "PBody2")
    if head is not None and body2 is not None and head not in body2.get("children", []):
        bar.detach(d["outliner"], head)
        body2.setdefault("children", []).append(head)

    # ---- atlas: ลายตัวคน (ซ้าย) + ลายอาวุธ (ขวา) ความละเอียดเท่ากัน (ขยายแบบ nearest ไม่เบลอ) ----
    body_t = d["textures"][0]
    body = Image.open(BytesIO(base64.b64decode(body_t["source"].split(",", 1)[1]))).convert("RGBA")
    wimg = Image.open(cfg["tex"]).convert("RGBA")
    side = max(body.width, wimg.width)
    body = body.resize((side, side), Image.NEAREST)
    wimg = wimg.resize((side, side), Image.NEAREST)
    atlas = Image.new("RGBA", (side * 2, side), (0, 0, 0, 0))
    atlas.paste(body, (0, 0))
    atlas.paste(wimg, (side, 0))
    buf = BytesIO()
    atlas.save(buf, "PNG")
    body_t.update({"name": f"{key}-rig-atlas.png", "relative_path": "", "width": atlas.width, "height": atlas.height,
                   "uv_width": res * 2, "uv_height": res, "saved": True, "internal": True, "uuid": bsr.uuid(),
                   "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")})
    d["textures"] = [body_t]
    d["resolution"] = {"width": res * 2, "height": res}

    d["animations"] = embed_clips(d, cfg)
    d["name"] = cfg["out"].stem
    d["model_identifier"] = cfg["ident"]
    d["visible_box"] = [6, 6, 1.25]
    cfg["out"].write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {cfg['out']}")
    print(f"  เมช {added} / ถอดเมชคาตานะเดิม {len(drop)} ชิ้น / atlas {atlas.width}x{atlas.height} (uv {res * 2}x{res}) / หัวใต้ PBody2")
    report(d)


def rebase_rig(key, cfg, base):
    """rig เดิมของผู้ใช้ (โมเดล/ตำแหน่งอาวุธ/ลายที่ผู้ใช้จัด) -> rig ในโฟลเดอร์แพ็ก: เปลี่ยนแค่ชุดท่า (ชื่อ/path ใหม่)"""
    d = json.loads(base.read_text(encoding="utf-8"))
    old = [a["name"].replace(CLIP, "") for a in d.get("animations", [])]
    d["animations"] = embed_clips(d, cfg)
    d["name"] = cfg["out"].stem
    d["model_identifier"] = cfg["ident"]
    cfg["out"].write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {cfg['out']}  (ฐาน = rig ของผู้ใช้ {base} — โมเดล/กลุ่ม/ลายเหมือนเดิมทุกอย่าง)")
    new = [a["name"].replace(CLIP, "") for a in d["animations"]]
    gone = [n for n in old if n not in new]
    if gone:
        print(f"  ท่าใน rig เดิมที่ไม่ได้ใส่ ({len(gone)}): {', '.join(gone)}")
    report(d)


def report(d):
    anims = d["animations"]
    print(f"  ท่า {len(anims)} ท่า (ตรวจไป-กลับตรงทุกท่า): {', '.join(a['name'].replace(CLIP, '') for a in anims[:6])}{' …' if len(anims) > 6 else ''}")


def embed_clips(d, cfg):
    """ท่าจากแพ็ก -> animation ของ Blockbench (ฝัง path ไฟล์ในแพ็ก) ตรวจไป-กลับทุกท่า"""
    by_name = {gg["name"]: gg["uuid"] for gg in d.get("groups") or []}
    template = {"override": False, "snapping": 20, "selected": False, "saved": True, "scope": 0,
                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": ""}
    anims = []
    for k, fname, clip in load_clips(cfg["sources"]):
        c = copy.deepcopy(clip)
        bones = c.get("bones", {})
        length = float(c.get("animation_length") or 0) or (max(sp.pp.key_times(c)) if bones else 0)
        c2 = dict(c, animation_length=round(length, 4))
        grp = dict(by_name)
        for b in bones:
            grp.setdefault(b, str(_uuid.uuid4()))            # bone ที่ rig ไม่มี = animator ไม่มีกลุ่ม (Blockbench เก็บไว้ ไม่หาย)
        a = sp.bb_animation(k, c2, template, grp)
        a.update({"loop": LOOP.get(c.get("loop"), "once"), "length": round(length, 4), "path": ANIM_DIR + fname})
        back = bb_anim.clip_from_bb(a)
        if bar.comparable(back) != bar.comparable(c2):
            x, y = bar.comparable(back), bar.comparable(c2)
            diff = [(kk, x.get(kk), y.get(kk)) for kk in set(x) | set(y) if x.get(kk) != y.get(kk)][:5]
            raise SystemExit(f"✘ {k}: แปลงลง rig แล้วอ่านกลับไม่ตรง {diff}")
        anims.append(a)
    return anims


def refresh_rig(key, cfg):
    """--refresh: rig ที่มีอยู่ -> ท่าทุกท่าในรายการ = ของในแพ็กตอนนี้ (path ใหม่) / โมเดล กลุ่ม ลาย ไม่แตะ
    ใช้ตอนผู้ใช้แก้ไฟล์ท่าในแพ็กโดยไม่ผ่าน rig (rig ค้างท่าเก่า -> Save All จะทับของใหม่)"""
    import spear_sync as ss
    d = json.loads(cfg["out"].read_text(encoding="utf-8"))
    old = {a["name"]: a for a in d.get("animations", [])}
    fresh = embed_clips(d, cfg)
    keep = [a for n, a in old.items() if n not in {b["name"] for b in fresh}]
    changed = [a["name"].replace(CLIP, "") for a in fresh
               if a["name"] not in old or old[a["name"]].get("path") != a["path"]
               or ss.norm(bb_anim.clip_from_bb(old[a["name"]])) != ss.norm(bb_anim.clip_from_bb(a))]
    d["animations"] = fresh + keep
    cfg["out"].write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"{cfg['out'].name}: ท่า {len(fresh)} ท่าตามแพ็ก (เปลี่ยน {len(changed)}: {', '.join(changed)})"
          + (f" / ท่าที่ไม่มีในรายการ เก็บไว้ {len(keep)}" if keep else ""))


def main():
    args = sys.argv[1:]
    force = "--force" in args
    only = [a for a in args if a in RIGS]
    for key, cfg in RIGS.items():
        if only and key not in only:
            continue
        if "--refresh" in args:
            if cfg["out"].exists():
                refresh_rig(key, cfg)
            continue
        if cfg["out"].exists() and not force:
            print(f"มี {cfg['out'].name} อยู่แล้ว (อาจแก้ต่อไปแล้ว) — ไม่ทับ / สร้างใหม่: python build_yume_rigs.py --force {key}")
            continue
        if not cfg["geo"].exists():
            raise SystemExit(f"✘ ยังไม่มี {cfg['geo'].name} — รัน python tools/build_yume.py ก่อน")
        make_rig(key, cfg)


if __name__ == "__main__":
    main()

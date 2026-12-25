# -*- coding: utf-8 -*-
"""
build_weapons5_rigs.py — โปรเจกต์ Blockbench ไว้ทำท่าอาวุธชุด 8 ต.ค. (5 ชิ้น)  (8 ต.ค. 2026)
  ผู้ใช้: "ทำเป็นเซ็ตอนิเมชั่นให้หน่อย เหมือนอันก่อน ๆ" (แบบ scythe-model / ykatana-model: rig ในโฟลเดอร์แพ็ก ท่าฝัง path ไว้)
  ผลลัพธ์ (โฟลเดอร์แพ็ก EpicFight - YKatana - Scythe):
    reigirisu-model.bbmodel / gothic-model.bbmodel / shield-model.bbmodel / lance-model.bbmodel
        ฐาน = scythe-model.bbmodel ของผู้ใช้ (ตัวคน/กลุ่ม/ลายตัวคนเหมือนเดิม) เปลี่ยนเมชใน bone + ลายครึ่งขวาของ atlas + ชุดท่า
    guitar-model.bbmodel  ฐาน = axe-model.bbmodel (โฟลเดอร์ Epic Fight) เปลี่ยนเมชใน mb_hand_r + หัวใต้ PBody2
  ท่า = ไฟล์ <Tag>-Move / <Tag>-Attack (+ Skill-<Tag>-1..3 ในไฟล์สกิลรวม) — Animation > Save All Animations เขียนกลับลงแพ็กตรง
    แล้วรัน python tools/build_weapons5.py (ความยาว state ตามคลิปจริง) / ท่าตีเปลี่ยนความยาว: แก้ attack_timing.json
  ⚠ rig ใช้ทำท่าเท่านั้น ห้าม export โมเดลจาก rig ทับไฟล์ในแพ็ก (ตำแหน่งเมชอยู่ใน weapons5_models.py)
  ไม่ทับ rig ที่มีอยู่แล้ว (ผู้ใช้อาจแก้ต่อไปแล้ว) — สร้างใหม่: --force [key ...] / --refresh = ท่าตามแพ็กตอนนี้ (โมเดลไม่แตะ)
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
import build_weapons5 as bw5  # noqa: E402
import jsonc  # noqa: E402
import spear_skill_proto as sp  # noqa: E402

PACK = bw5.PACK
RP = PACK / "RP"
WORK = bw5.WORK
CLIP = "animation.player_Epic_Fight."
ANIM_DIR = "RP/animations/"
LOOP = {True: "loop", "hold_on_last_frame": "hold"}


def cfg(key):
    w = bw5.W5[key]
    axe = w["fam"] == "axe"
    src = [(bw5.move_file(key).name, None), (bw5.attack_file(key).name, None)]
    if w.get("skills"):
        src.append(("Skill-EpicFight.animation.json", tuple(f"Skill-{w['tag']}-{i}" for i in range(1, len(w["skills"]) + 1))))
    return {"out": PACK / f"{key}-model.bbmodel",
            "base": WORK / "axe-model.bbmodel" if axe else PACK / "scythe-model.bbmodel",
            "geo": RP / f"models/entity/mb_player_{key}.geo.json",
            "tex": RP / f"textures/attachables/{key}.png",
            "mesh_groups": ("mb_hand_r",) if axe else ("bone", "bone2"),
            "pose_groups": ("mb_hand_r",) if axe else ("bone3", "bone", "bone2"),
            "sources": src, "ident": f"mb_{key}_anim_rig"}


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


def embed_clips(d, c):
    by_name = {gg["name"]: gg["uuid"] for gg in d.get("groups") or []}
    template = {"override": False, "snapping": 20, "selected": False, "saved": True, "scope": 0,
                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": ""}
    anims = []
    for k, fname, clip in load_clips(c["sources"]):
        cc = copy.deepcopy(clip)
        bones = cc.get("bones", {})
        # คีย์ {"pre": x, "post": x} (สองฝั่งเท่ากัน) = ค่าเดียว x — Blockbench เก็บแบบรวบ (ไป-กลับแล้วหน้าตาเปลี่ยน ความหมายเดิม)
        for chs in bones.values():
            for ch in chs.values():
                if isinstance(ch, dict):
                    for t, v in list(ch.items()):
                        if isinstance(v, dict) and "pre" in v and "post" in v and v["pre"] == v["post"] and len(v) == 2:
                            ch[t] = v["pre"]
        length = float(cc.get("animation_length") or 0) or (max(sp.pp.key_times(cc)) if bones else 0)
        c2 = dict(cc, animation_length=round(length, 4))
        grp = dict(by_name)
        for b in bones:
            grp.setdefault(b, str(_uuid.uuid4()))
        a = sp.bb_animation(k, c2, template, grp)
        a.update({"loop": LOOP.get(cc.get("loop"), "once"), "length": round(length, 4), "path": ANIM_DIR + fname})
        if cc.get("override_previous_animation"):
            a["override"] = True
        back = bb_anim.clip_from_bb(a)
        if bar.comparable(back) != bar.comparable(c2):
            x, y = bar.comparable(back), bar.comparable(c2)
            diff = [(kk, x.get(kk), y.get(kk)) for kk in set(x) | set(y) if x.get(kk) != y.get(kk)][:5]
            raise SystemExit(f"✘ {k}: แปลงลง rig แล้วอ่านกลับไม่ตรง {diff}")
        anims.append(a)
    return anims


def make_rig(key):
    c = cfg(key)
    d = json.loads(c["base"].read_text(encoding="utf-8"))
    res_w, res_h = d["resolution"]["width"], d["resolution"]["height"]
    half = res_w // 2                                   # atlas: ซ้าย = ตัวคน / ขวา = อาวุธ (uv กว้าง res_w)
    groups = {g["uuid"]: g for g in d["groups"]}
    elems = {e["uuid"]: e for e in d["elements"]}
    geo = {b["name"]: b for b in jsonc.load(str(c["geo"]))["minecraft:geometry"][0]["bones"]}
    drop, added = set(), []
    for gname in c["mesh_groups"]:
        node = bar.find(d["outliner"], groups, gname)
        if node is None:
            raise SystemExit(f"✘ rig ฐาน {c['base'].name} ไม่มี group {gname}")
        old = [ch for ch in node.get("children", []) if isinstance(ch, str) and elems.get(ch, {}).get("type") in ("mesh", "cube")]
        drop.update(old)
        keep = [ch for ch in node.get("children", []) if not (isinstance(ch, str) and ch in drop)]
        pm = geo.get(gname, {}).get("poly_mesh")
        if pm:
            mesh = bsr.poly_to_mesh(pm, half, 0, f"{key}_{gname}", u_off=half)
            # poly_to_mesh ใช้ res เดียวทั้งแกน u/v -> atlas สูง res_h: แกน v ย่อให้พอดี
            if res_h != half:
                for f in mesh["faces"].values():
                    for vid, uv in f["uv"].items():
                        f["uv"][vid] = [uv[0], uv[1] * res_h / half]
            d["elements"].append(mesh)
            keep = [mesh["uuid"]] + keep
            added.append((gname, len(mesh["vertices"])))
        node["children"] = keep
    d["elements"] = [e for e in d["elements"] if e["uuid"] not in drop]
    for gname in c["pose_groups"]:
        node = bar.find(d["outliner"], groups, gname)
        b = geo.get(gname)
        if node is not None and b is not None:
            g = groups.get(node.get("uuid"), node)
            pv, rt = b.get("pivot", [0, 0, 0]), b.get("rotation", [0, 0, 0])
            g["origin"] = [-pv[0], pv[1], pv[2]]
            g["rotation"] = [-rt[0], -rt[1], rt[2]]
    head = bar.find(d["outliner"], groups, "PHead")
    body2 = bar.find(d["outliner"], groups, "PBody2")
    moved = False
    if head is not None and body2 is not None and head not in body2.get("children", []):
        bar.detach(d["outliner"], head)
        body2.setdefault("children", []).append(head)
        moved = True
    # atlas: ครึ่งซ้ายเดิม (ตัวคนของผู้ใช้) + ครึ่งขวา = ลายอาวุธใหม่
    t0 = d["textures"][0]
    atlas = Image.open(BytesIO(base64.b64decode(t0["source"].split(",", 1)[1]))).convert("RGBA")
    wimg = Image.open(c["tex"]).convert("RGBA").resize((atlas.width // 2, atlas.height), Image.NEAREST)
    out_img = atlas.copy()
    out_img.paste(Image.new("RGBA", wimg.size, (0, 0, 0, 0)), (atlas.width // 2, 0))
    out_img.paste(wimg, (atlas.width // 2, 0))
    buf = BytesIO()
    out_img.save(buf, "PNG")
    t0.update({"name": f"{key}-rig-atlas.png", "relative_path": "", "saved": True, "internal": True, "uuid": bsr.uuid(),
               "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")})
    d["textures"] = [t0]
    d["animations"] = embed_clips(d, c)
    d["name"] = c["out"].stem
    d["model_identifier"] = c["ident"]
    c["out"].write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {c['out'].name}  (ฐาน {c['base'].name}) เมช {added} / ถอดเมชเดิม {len(drop)} ชิ้น"
          + (" / ย้ายหัวไปใต้ PBody2" if moved else "") + f" / ท่า {len(d['animations'])} ท่า (ตรวจไป-กลับตรงทุกท่า)")


def refresh_rig(key):
    import spear_sync as ss
    c = cfg(key)
    d = json.loads(c["out"].read_text(encoding="utf-8"))
    old = {a["name"]: a for a in d.get("animations", [])}
    fresh = embed_clips(d, c)
    keep = [a for n, a in old.items() if n not in {b["name"] for b in fresh}]
    changed = [a["name"].replace(CLIP, "") for a in fresh
               if a["name"] not in old or ss.norm(bb_anim.clip_from_bb(old[a["name"]])) != ss.norm(bb_anim.clip_from_bb(a))]
    d["animations"] = fresh + keep
    c["out"].write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"{c['out'].name}: ท่า {len(fresh)} ท่าตามแพ็ก (เปลี่ยน {len(changed)})")


def main():
    args = sys.argv[1:]
    only = [a for a in args if a in bw5.W5]
    for key in bw5.W5:
        if only and key not in only:
            continue
        c = cfg(key)
        if "--refresh" in args:
            if c["out"].exists():
                refresh_rig(key)
            continue
        if c["out"].exists() and "--force" not in args:
            print(f"มี {c['out'].name} อยู่แล้ว (อาจแก้ต่อไปแล้ว) — ไม่ทับ / สร้างใหม่: python tools/build_weapons5_rigs.py --force {key}")
            continue
        make_rig(key)


if __name__ == "__main__":
    main()

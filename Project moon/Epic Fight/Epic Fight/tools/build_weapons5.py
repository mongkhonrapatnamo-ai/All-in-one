# -*- coding: utf-8 -*-
"""
build_weapons5.py — อาวุธชุด 8 ต.ค. (5 ชิ้น) เข้าแพ็ก EpicFight - YKatana - Scythe  (8 ต.ค. 2026)
==========================================================================================
ผู้ใช้: "ในโฟลเดอร์นี้จะเป็นอาวุธทั้งหมด 5 อันที่จะเอามาใส่ ทำเป็นเซ็ตอนิเมชั่นให้หน่อย เหมือนอันก่อน ๆ บางอันจะไม่มีสกิล
  ก็เอาแค่อนิเมชั่นตีธรรมดากับอนิเมชั่นเคลื่อนที่ธรรมดา อันไหนมีสกิลก็ทำมาให้หน่อยนะ
  อัน 1 ดาบ เอาอนิเมชั่นเหมือนเคียว / อัน 2 กีต้า เอาอนิเมชั่นขวาน / อัน 3 ดาบ ใช้อนิเมชั่น katana ไปก่อน เอาแค่ชุดแรก /
  อัน 4 โล่ ... กางโล่กันได้ใช้โล่ตีได้ / อัน 5 หอกไว้แทง เอาอนิเมชั่นของหอก / ทำแยกก่อน ยังไม่ต้องเข้าตู้เสื้อผ้า"
  ตอบคำถาม: โล่อยู่มือขวา ใส่มือซ้าย = เก็บโล่ / ยกโล่ = กันหมด 100% ทุกทิศ + เดินช้าลง / ชื่อ-ดาเมจตามที่เสนอ (โล่สกิล 3 CD 60)

  ชิ้น        ไอเทม               ชุดท่า (ตั้งต้น = สำเนา)      ช่อง      ตัวแปรถือ             สกิล (mb:skill)
  1 Reigirisu  mb:reigirisu        เคียว (Scythe)                _rg       v.mb_hold_reigirisu   —
  2 กีตาร์      mb:guitasyckle      ขวาน (Axe) + Skill-Axe        _gt       v.mb_hold_guitar      19-21 (skill_guitar.js)
  3 ดาบ Gothic mb:gothic_sword     คาตานะ Yume (= คาตานะชุด 1)   _gs       v.mb_hold_gothic      22-24 (skill_gothic.js)
  4 โล่        mb:aegis_shield     คาตานะ Yume + ท่าโล่ของตัวเอง _sh       v.mb_hold_shield      25-27 (skill_shield.js)
  5 หอก Lance  mb:lance            หอก (Spear)                   _ln       v.mb_hold_lance       —
  ตระกูลคาตานะ (1 3 4 5) = แบบเคียว/คาตานะ Yume: v.mb_hold_sword นับรวม / ถืออาวุธตลอด (ไม่มีชุด 2) / ทุกช่องคาตานะมีคู่ "_xx"
  กีตาร์ = แบบขวาน: v.mb_hold_axe นับรวม (น้ำหนัก v.mb_w_a / คอมโบ / เสียงขวาน) / ทุกช่องขวาน "_a" มีคู่ "_gt"

รันซ้ำได้: ไฟล์กลางแก้แบบแทนข้อความเป็นจุด ๆ (มีคอมเมนต์ + ผู้ใช้แก้มือ) / คลิปที่มีอยู่แล้ว (ผู้ใช้แก้) ไม่แตะ /
  ไฟล์โมเดล/attachable ที่ไม่มีหัว "สร้างโดย tools/build_weapons5.py" = ผู้ใช้แก้เอง -> ไม่ทับ
สำรองไฟล์ที่จะแก้ไว้ที่ _backup/weapons5_<เวลา>/ ทุกครั้ง
ต้นทาง (อ่านอย่างเดียว): weapons5 + prompt/ (สำเนาจาก Downloads\\New folder (2))
"""
import copy
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import ac_chain  # noqa: E402
import bbjson  # noqa: E402
import jsonc  # noqa: E402
import weapons5_models as wm  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
ANIM = RP / "animations"
SRC = wm.SRC
CLIP = "animation.player_Epic_Fight."
MARK = "สร้างโดย tools/build_weapons5.py"

# key: (ไอเทม, ชื่อ, ดาเมจ, ตระกูล, ช่อง, แท็กชื่อคลิป, ชุดท่าต้นแบบ, ตัวแปรถือ, ชื่อแถวตารางเวลาท่าตี)
W5 = {
    "reigirisu": dict(item="mb:reigirisu", name="Reigirisu", damage=15, fam="katana", suf="_rg", tag="Reigirisu",
                      base="Scythe", var="v.mb_hold_reigirisu", row="Reigirisu", base_row="เคียว"),
    "guitar": dict(item="mb:guitasyckle", name="Guitasyckle", damage=20, fam="axe", suf="_gt", tag="Guitar",
                   base="Axe", var="v.mb_hold_guitar", row="กีตาร์", base_row="ขวาน",
                   skills=(19, 20, 21), skill_src=(("Skill-Axe-1", 2.0), ("Skill-Axe-2", 2.0), ("Skill-Axe-3", 2.5))),
    "gothic": dict(item="mb:gothic_sword", name="Gothic Sword", damage=20, fam="katana", suf="_gs", tag="Gothic",   # 12 ต.ค. "ตีปกติ ดาเมจ 20" (เดิม 15)
                   base="YKatana", var="v.mb_hold_gothic", row="ดาบ Gothic", base_row="คาตานะ Yume",
                   skills=(22, 23, 24), skill_src=(("Skill-Katana-2", 1.6), ("Skill-YKatana-2", 3.0), ("Skill-YKatana-3", 5.83))),
    "shield": dict(item="mb:aegis_shield", name="Aegis Shield", damage=10, fam="katana", suf="_sh", tag="Shield",
                   base="YKatana", var="v.mb_hold_shield", row="โล่", base_row="คาตานะ Yume",
                   skills=(25, 26, 27), skill_src=(("Skill-Katana-2", 2.0), ("Skill-Katana-2", 2.0), ("Skill-YKatana-3", 5.5))),
    "lance": dict(item="mb:lance", name="Spear", damage=15, fam="katana", suf="_ln", tag="Lance",
                  base="Spear", var="v.mb_hold_lance", row="หอก Lance", base_row="หอก"),
}
KAT_KEYS = [k for k, w in W5.items() if w["fam"] == "katana"]
BASE_FILES = {   # ชุดท่าต้นแบบ -> (ไฟล์ท่าเดิน, ไฟล์ท่าตี)
    "Scythe": ("Scythe-Move-EpicFight.animation.json", "Scythe-Attack-EpicFight.animation.json"),
    "YKatana": ("YKatana-Move-EpicFight.animation.json", "YKatana-Nomal-Attack-EpicFight.animation.json"),
    "Spear": ("Spear-Move-EpicFight.animation.json", "Spear-Attack-EpicFight.animation.json"),
    "Axe": ("Axe-Move-EpicFight.animation.json", "Axe-Attack-EpicFight.animation.json"),
}
SKILL_FILE = ANIM / "Skill-EpicFight.animation.json"
SKILL_MAX = 27

# particle จาก zip ในโจทย์ (อ่านอย่างเดียว) -> RP/particles + RP/textures/particle
PARTICLE_ZIPS = {
    "guitar": ["2/drive-download-20261008T150015Z-1-001/สกิล/s1music.zip", "2/drive-download-20261008T150015Z-1-001/สกิล 2/s2music.zip",
               "2/drive-download-20261008T150015Z-1-001/สกิล 3/s3music.zip"],
    "gothic": ["3/drive-download-20261008T143612Z-1-001/สกิล/สกิล1/skill1pig.zip",
               "3/drive-download-20261008T143612Z-1-001/สกิล/สกิล2/skill2pig.zip",
               "3/drive-download-20261008T143612Z-1-001/สกิล/สกิล3/skillpig3.zip"],
    "shield": ["4/drive-download-20261008T143312Z-1-001/สกิล 1/skill1.zip", "4/drive-download-20261008T143312Z-1-001/สกิล 1/โดนskill1.zip",
               "4/drive-download-20261008T143312Z-1-001/สกิล 2/skill2.zip", "4/drive-download-20261008T143312Z-1-001/สกิล 3/skill3.zip",
               "4/drive-download-20261008T143312Z-1-001/สกิล 3/skill3bomb.zip"],
}
# ปรับเวลา particle ให้ตรงสกิล (ต้นฉบับใน zip ไม่แตะ):
#   ดาบ Gothic สกิล 2 (wave_*) = ค้าง 10 วิเท่า slowness = ค่าใน zip (12 ต.ค. slowness 5 -> 10 วิ เลยเลิกย่อเหลือ 5 — ไฟล์ในแพ็กแก้คืนแล้ว)
#   ดาบ Gothic สกิล 3 (pact_*) = วงพลัง 5 ครั้ง ห่าง 2 วิ (~10 วิ) -> zip ค้าง 45 วิ -> 10 วิ
PARTICLE_TIME = {f"shadow:pact_{n}": (45, 10) for n in ("cards", "cross", "dome", "motes", "pigs", "rim", "web")}

log = []
KEPT = []


def say(msg):
    log.append(msg)
    print(msg)


BACKUP = None


def backup(*paths):
    global BACKUP
    if BACKUP is None:
        BACKUP = WORK / "_backup" / f"weapons5_{time.strftime('%Y%m%d-%H%M%S')}"
    for p in paths:
        p = Path(p)
        if p.exists():
            try:
                rel = p.relative_to(PACK)
            except ValueError:
                rel = Path("_work") / p.relative_to(WORK)
            dst = BACKUP / rel
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dst)


def keep_user_file(path):
    return path.exists() and MARK not in path.read_text(encoding="utf-8")[:300]


def jdump(path, data, header):
    if keep_user_file(path):
        KEPT.append(path.relative_to(PACK).as_posix())
        return False
    backup(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(f"// {h}\n" for h in [f"{MARK} — {header[0]}"] + list(header[1:])) + json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")
    return True


def write_ours(path, data):
    """ไฟล์ภาพจากต้นทาง: ไม่มี = เขียน / เท่าเดิม = ข้าม / ต่าง = ผู้ใช้แก้แล้ว -> ไม่ทับ"""
    if path.exists():
        if path.read_bytes() == data:
            return True
        KEPT.append(path.relative_to(PACK).as_posix())
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def patch(path, marker, old, new, count=1):
    text = path.read_text(encoding="utf-8")
    if marker and marker in text:
        return 0
    n = text.count(old)
    if n != count:
        raise SystemExit(f"✘ {path.name}: หา «{old[:90]}» เจอ {n} ครั้ง (ต้อง {count}) — ไม่แก้ ดูไฟล์ก่อน")
    backup(path)
    path.write_text(text.replace(old, new), encoding="utf-8")
    return 1


def png_bytes(img):
    import io
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


# ═════════════════════════════ 1. ลาย / ไอคอน / particle ═════════════════════════════

def build_assets():
    tex = RP / "textures"
    names = []
    for key in W5:
        m = wm.source_mesh(key)
        write_ours(tex / f"attachables/{key}.png", png_bytes(m.texture))
        icon = tex / f"items/{key}.png"
        src_icon = wm.SOURCES[key].get("icon")
        if src_icon:
            write_ours(icon, Path(src_icon).read_bytes())
        elif not icon.exists():
            im, rot = wm.icon_mesh(key)
            icon.parent.mkdir(parents=True, exist_ok=True)
            wm.render_icon_png(key, im, rot=rot).save(icon)
        names.append(key)
    say(f"  ลาย attachables/ + ไอคอน items/: {', '.join(names)} (ไอคอนวาดจากโมเดล ยกเว้น Reigirisu = ของแอดออนเดิม)")
    existing = {}
    for p in (RP / "particles").glob("*.json"):
        try:
            existing[jsonc.load(str(p))["particle_effect"]["description"]["identifier"]] = p.name
        except Exception:
            pass
    got, changed = [], 0
    for key, zips in PARTICLE_ZIPS.items():
        for z in zips:
            with zipfile.ZipFile(SRC / z) as zz:
                for info in zz.infolist():
                    name = info.filename.replace("\\", "/")
                    if name.endswith("/") or not (name.startswith("particles/") or name.startswith("textures/particle/")):
                        continue
                    if ".." in name.split("/"):
                        continue
                    data = zz.read(info)
                    dst = RP / name
                    if name.startswith("particles/"):
                        text = data.decode("utf-8-sig")
                        pid = json.loads(text)["particle_effect"]["description"]["identifier"]
                        if pid in existing and existing[pid] != dst.name:
                            raise SystemExit(f"✘ particle id ชนกับของเดิม: {pid} ({existing[pid]})")
                        if pid in PARTICLE_TIME:
                            a, b = PARTICLE_TIME[pid]
                            old = f'"active_time": {a}'
                            if text.count(old) != 1:
                                raise SystemExit(f"✘ {pid}: หา «{old}» ไม่เจอ — ไฟล์ใน zip เปลี่ยนไป")
                            text = text.replace(old, f'"active_time": {b}')
                            changed += 1
                        json.loads(text)
                        data = text.encode("utf-8")
                        got.append(pid)
                    write_ours(dst, data)
    say(f"  particle {len(got)} ตัว (ปรับเวลาค้าง {changed} ตัว): " + ", ".join(sorted(set(p.split(':')[1].split('_')[0] for p in got))) + " *")
    p = RP / "textures/item_texture.json"
    add = "".join(f',\n    "{k}": {{ "textures": "textures/items/{k}" }}' for k in W5)
    old = '"yume_shirokane": { "textures": "textures/items/yume_shirokane" }'
    if patch(p, '"reigirisu": { "textures"', old, old + add + "   // อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)"):
        say("  item_texture.json: + " + ", ".join(W5))


# ═════════════════════════════ 2. โมเดล ═════════════════════════════

def _rig_mesh_poly(e, res_w, res_h):
    """mesh ใน .bbmodel (rig ของแพ็ก: ครึ่งขวาของ atlas = ลายอาวุธ) -> poly_mesh พิกัดเกม (ตรงข้ามกับ build_spear_rig.poly_to_mesh)"""
    import bb_weapon as bw
    o = e.get("origin", [0, 0, 0])
    R = bw.rot_matrix(*(e.get("rotation") or [0, 0, 0]))
    half = res_w / 2
    m = bw.Mesh()
    for f in e["faces"].values():
        verts = []
        for vid in f["vertices"]:
            v = bw._ap(R, e["vertices"][vid])
            p = [o[0] + v[0], o[1] + v[1], o[2] + v[2]]
            U, V = f["uv"][vid]
            verts.append(([-p[0], p[1], p[2]], [(U - half) / half, 1 - V / res_h]))
        m.add_face(verts)
    return m


def rig_extra_bones(key, skeleton):
    """กลุ่มที่ผู้ใช้เพิ่มเองใน rig (<key>-model.bbmodel) ที่โครงในเกมไม่มี -> bone ใหม่ (ชื่อ/แม่/pivot/หมุนตาม rig + เมชข้างใน)
    (10 ต.ค.) ผู้ใช้: ดาบ Gothic "มีส่วนใหม่ที่ผมเพิ่มมา ไว้ใช้ในสกิลสาม อยู่ใน PWaist ใน gothicsword เป็นดาบเหมือนกัน ผมจะมาทำเป็นอนิเมชั่น"
    ตรวจสูตรด้วยเมชในมือ (bone) ก่อน: แปลงกลับแล้วต้องได้จุดชุดเดียวกับ poly_mesh ในเกม"""
    rig = PACK / f"{key}-model.bbmodel"
    if not rig.exists():
        return []
    d = json.loads(rig.read_text(encoding="utf-8"))
    res_w, res_h = d["resolution"]["width"], d["resolution"]["height"]
    groups = {g["uuid"]: g for g in d.get("groups", [])}
    elems = {e["uuid"]: e for e in d["elements"]}
    known = {b["name"] for b in skeleton}
    found = []

    def walk(nodes, parent):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            g = groups.get(n["uuid"], n)
            meshes = [elems[c] for c in n.get("children", []) if isinstance(c, str) and elems.get(c, {}).get("type") == "mesh"]
            found.append((g, parent, meshes))
            walk(n.get("children", []), g["name"])
    walk(d["outliner"], None)
    if not any(g["name"] not in known and ms for g, _p, ms in found):
        return []
    # ตรวจสูตร: เมชในมือ (กลุ่ม bone) แปลงกลับ = poly_mesh ของ bone ในเกม
    hand = next((ms for g, _p, ms in found if g["name"] == "bone" and ms), None)
    geo_bone = next((b for b in skeleton if b["name"] == "bone" and b.get("poly_mesh")), None)
    if hand and geo_bone:
        got = {tuple(round(x, 2) for x in p) for p in _rig_mesh_poly(hand[0], res_w, res_h).positions}
        want = {tuple(round(x, 2) for x in p) for p in geo_bone["poly_mesh"]["positions"]}
        if len(got & want) < 0.98 * len(want):
            raise SystemExit(f"✘ {rig.name}: แปลงเมชในมือกลับไม่ตรงกับเกม ({len(got & want)}/{len(want)} จุด) — สูตรแปลงผิด ไม่ใส่ bone ใหม่")
    out = []
    for g, parent, meshes in found:
        if g["name"] in known or not meshes:
            continue
        if parent not in known:
            raise SystemExit(f"✘ {rig.name}: กลุ่ม {g['name']} อยู่ใต้ {parent} ที่โครงในเกมไม่มี")
        m = meshes[0]
        if len(meshes) > 1:
            m2 = _rig_mesh_poly(meshes[0], res_w, res_h)
            for e in meshes[1:]:
                mm = _rig_mesh_poly(e, res_w, res_h)
                for f in mm.faces:
                    m2.add_face([(mm.positions[pi], mm.uvs[ui]) for pi, ui in f])
            pm = m2.to_poly_mesh()
        else:
            pm = _rig_mesh_poly(m, res_w, res_h).to_poly_mesh()
        o, r = g.get("origin", [0, 0, 0]), g.get("rotation", [0, 0, 0])
        b = {"name": g["name"], "parent": parent, "pivot": [-o[0], o[1], o[2]]}
        if any(r):
            b["rotation"] = [-r[0], -r[1], r[2]]
        b["poly_mesh"] = pm
        out.append(b)
    return out


def build_geometry():
    sword = jsonc.load(str(wm.MODELS / "mb_player_scythe.geo.json"))["minecraft:geometry"][0]
    axe = jsonc.load(str(wm.MODELS / "mb_player_axe.geo.json"))["minecraft:geometry"][0]
    done = []
    for key, w in W5.items():
        hand, note = wm.hand_mesh(key)
        tw, th = hand.texture.size
        if w["fam"] == "axe":
            g = copy.deepcopy(axe)
            for b in g["bones"]:
                if b["name"] == "mb_hand_r":
                    b["poly_mesh"] = hand.to_poly_mesh()
        else:
            g = copy.deepcopy(sword)
            for b in g["bones"]:
                if b["name"] == "bone":
                    b.pop("cubes", None)
                    b["poly_mesh"] = hand.to_poly_mesh()
                elif b["name"] == "bone2":
                    b.pop("cubes", None)
                    b.pop("poly_mesh", None)
        g["description"] = dict(g["description"], identifier=f"geometry.mb_player_{key}", texture_width=tw, texture_height=th,
                                visible_bounds_width=14, visible_bounds_height=14, visible_bounds_offset=[0, 3.5, 0])
        extra = rig_extra_bones(key, g["bones"])          # ชิ้นที่ผู้ใช้เพิ่มเองใน rig (ดาบ Gothic: gothicsword ใต้ PWaist)
        g["bones"] += extra
        jdump(RP / f"models/entity/mb_player_{key}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [g]},
              [f"geometry.mb_player_{key} = โครง{'ขวาน (mb_player_axe: mb_hand_r)' if w['fam'] == 'axe' else 'คาตานะ (bone3 -> bone / bone2 ว่าง)'} — {w['name']}",
               f"เมชจาก weapons5 + prompt ({note}) — tools/weapons5_models.py"
               + (f" / + bone จาก rig ของผู้ใช้: {', '.join(b['name'] + ' (ใต้ ' + b['parent'] + ')' for b in extra)}" if extra else ""),
               "แก้ไฟล์นี้เองได้: ลบบรรทัด 'สร้างโดย' ออก -> สคริปต์จะไม่เขียนทับ"])
        if extra:
            note += " + " + ", ".join(b["name"] for b in extra)
        back, bones = wm.back_mesh(key, hand)
        bones = copy.deepcopy(bones)
        bones[-1]["name"] = bones[-1]["name"].replace("spear-", f"{key}-").replace("axe-", f"{key}-") \
            if key != "gothic" else bones[-1]["name"]
        bones[-1]["poly_mesh"] = back.to_poly_mesh()
        att = {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.mb_{key}_attach", "texture_width": tw, "texture_height": th,
                            "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]},
            "bones": bones}]}
        where = {"reigirisu": "สะพายหลังแบบหอก (mb_spear_attach)", "lance": "สะพายหลังแบบหอก (mb_spear_attach)",
                 "guitar": "สะพายหลังแบบขวาน (mb_axe_attach)", "gothic": "เหน็บเอวซ้ายแบบคาตานะ (mb_ykatana_back) — docx 'เก็บไว้ข้างลำตัว'",
                 "shield": "แปะกลางหลัง หน้าโล่หันหลัง"}[key]
        jdump(RP / f"models/entity/mb_{key}_attach.geo.json", att,
              [f"{w['name']} ตอนใส่มือซ้าย = เก็บ: {where}", "ปรับตำแหน่งเองได้: แก้ไฟล์นี้แล้วลบบรรทัดแรกออก -> สคริปต์จะไม่เขียนทับ"])
        done.append(f"{key} ({note})")
    say("  โมเดล: " + " / ".join(done))


# ═════════════════════════════ 3. attachable (มือซ้าย = เก็บ / มือหลัก = ตัวละครวาดเอง) ═════════════════════════════

def build_attachables():
    hide = {}
    for key, w in W5.items():
        g = jsonc.load(str(RP / f"models/entity/mb_{key}_attach.geo.json"))["minecraft:geometry"][0]
        bones = [b["name"] for b in g["bones"]]
        anims, animate = {}, []
        if key == "gothic":           # แบบคาตานะเหน็บเอว: ท่า katana-t-off-hand + ซ่อน (bone ชื่อเดียวกับ mb_katana_back)
            anims = {"t_off": "animation.katana-epicfight.katana-t-off-hand", "hide": "animation.mb.katana_back_hide"}
            animate = [{"t_off": "!c.is_first_person && c.item_slot != 'main_hand'"},
                       {"hide": "q.is_invisible || c.is_first_person || c.item_slot == 'main_hand'"}]
        else:
            hid = f"animation.mb.{key}_invis"
            hide[hid] = {"loop": True, "bones": {bones[0]: {"scale": 0}}}
            anims = {"invis": hid}
            animate = [{"invis": "q.is_invisible || c.item_slot == 'main_hand' || c.is_first_person"}]
        jdump(RP / f"attachables/mb_{key}.json", {
            "format_version": "1.10.0",
            "minecraft:attachable": {"description": {
                "identifier": w["item"],
                "item": {w["item"]: "query.owner_identifier == 'minecraft:player'"},
                "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
                "textures": {"default": f"textures/attachables/{key}", "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": f"geometry.mb_{key}_attach"},
                "animations": anims,
                "scripts": {"animate": animate},
                "render_controllers": ["controller.render.mb_weapon"]}}},
            [f"{w['name']}: มือหลัก = ตัวละครวาดเอง (mb_player_{key}) / มือซ้าย = เก็บ (mb_{key}_attach)"])
    jdump(ANIM / "mb_weapons5_holds.animation.json", {"format_version": "1.8.0", "animations": hide},
          ["ซ่อนอาวุธชุด 8 ต.ค. ตอนถือมือหลัก / มุมมองที่ 1 / ล่องหน"])
    say("  attachable: " + ", ".join(f"mb_{k}.json" for k in W5) + " + animations/mb_weapons5_holds.animation.json")


# ═════════════════════════════ 4. ชุดท่า ═════════════════════════════

def clip_len(c):
    ln = c.get("animation_length")
    if ln:
        return float(ln)
    m = 0.0
    for b in (c.get("bones") or {}).values():
        for ch in b.values():
            if isinstance(ch, dict):
                for k in ch:
                    try:
                        m = max(m, float(k))
                    except ValueError:
                        pass
    return m


def tag_name(base_clip, base_tag, tag):
    """ชื่อคลิปของชุดต้นแบบ -> ชื่อคลิปของอาวุธใหม่ (Stand-Scythe -> Stand-Reigirisu / Stand-Spear-1 -> Stand-Lance /
    Normal-Attack-Spear-End-1 -> Normal-Attack-Lance-End-1) — กติกาเดียวกับ build_yume.from_spear"""
    if base_clip.startswith(f"Normal-Attack-{base_tag}-"):
        return base_clip.replace(base_tag, tag, 1)
    if base_clip.endswith(f"-{base_tag}-1"):
        return base_clip[:-len(f"-{base_tag}-1")] + "-" + tag
    if base_clip.endswith(f"-{base_tag}"):
        return base_clip[:-len(base_tag)] + tag
    raise SystemExit(f"✘ ตั้งชื่อคลิป {tag} จาก {base_clip} ไม่ได้")


def move_file(key):
    return ANIM / f"{W5[key]['tag']}-Move-EpicFight.animation.json"


def attack_file(key):
    return ANIM / f"{W5[key]['tag']}-Attack-EpicFight.animation.json"


def all_clip_names():
    out = {}
    for f in ANIM.glob("*.json"):
        for k in (jsonc.load(str(f)).get("animations") or {}):
            out.setdefault(k, f.name)
    return out


def build_clips():
    added = {}
    everywhere = all_clip_names()
    for key, w in W5.items():
        for kind, (fname, dst) in enumerate(zip(BASE_FILES[w["base"]], (move_file(key), attack_file(key)))):
            src = jsonc.load(str(ANIM / fname))["animations"]
            want = {CLIP + tag_name(k.replace(CLIP, ""), w["base"], w["tag"]): k for k in src}
            elsewhere = [n for n in want if n in everywhere and everywhere[n] != dst.name]
            if elsewhere:
                raise SystemExit(f"✘ คลิป {w['tag']} อยู่ไฟล์อื่น: {elsewhere[:3]} — ดูก่อน")
            data = jsonc.load(str(dst)) if dst.exists() else {"format_version": "1.8.0", "animations": {}}
            miss = [n for n in want if n not in data["animations"]]
            if not miss:
                continue
            backup(dst)
            for n in miss:
                c = copy.deepcopy(src[want[n]])
                if key == "shield":            # โล่: ท่าเดิน = ตัว/ขาคาตานะ Yume + แขนถือโล่ / ท่าตี = ของโล่เองทั้งตัว (tools/shield_anims.py)
                    import shield_anims as sa
                    stand = jsonc.load(str(ANIM / BASE_FILES["YKatana"][0]))["animations"][CLIP + "Stand-YKatana"]
                    c = sa.shield_clip(n.replace(CLIP, ""), c, clip_len(c), stand)
                data["animations"][n] = c
            if key == "shield" and kind == 0:
                import shield_anims as sa
                for nm, c in sa.block_clips().items():
                    if CLIP + nm not in data["animations"]:
                        data["animations"][CLIP + nm] = c
            bbjson.dump_file(dst, data)          # หน้าตาแบบ Blockbench ไม่มีคอมเมนต์ — ผู้ใช้ Save All ทับได้ตรง ๆ
            added[dst.name] = len(miss)
    # ท่าสกิล: แทรกท้ายไฟล์สกิลรวม (ไฟล์หน้าตาผสม — ห้าม dump ทั้งไฟล์)
    text = SKILL_FILE.read_text(encoding="utf-8")
    have = jsonc.load(str(SKILL_FILE))["animations"]
    ins = []
    for key, w in W5.items():
        for i, (src, ln) in enumerate(w.get("skill_src", ()), 1):
            n = CLIP + f"Skill-{w['tag']}-{i}"
            if n in have:
                continue
            c = copy.deepcopy(have[CLIP + src])
            c["animation_length"] = ln
            if key == "shield":            # ท่าสกิลโล่ของ Claude ทั้งตัว (tools/shield_anims.py)
                import shield_anims as sa
                stand = jsonc.load(str(ANIM / BASE_FILES["YKatana"][0]))["animations"][CLIP + "Stand-YKatana"]
                c = sa.skill_clip(i, ln, stand)
            ins.append(f',\n\t\t{json.dumps(n)}: {bbjson.dumps(c, 2)}')
    if ins:
        tail = "\n\t}\n}"
        if not text.rstrip().endswith(tail.strip()):
            raise SystemExit(f"✘ {SKILL_FILE.name}: ท้ายไฟล์ไม่ใช่แบบที่รู้จัก — ไม่แทรก")
        backup(SKILL_FILE)
        cut = text.rstrip().rfind(tail)
        SKILL_FILE.write_text(text[:cut] + "".join(ins) + text[cut:], encoding="utf-8")
        json.loads(SKILL_FILE.read_text(encoding="utf-8"))
        added[SKILL_FILE.name] = len(ins)
    say("  ท่า: " + (" / ".join(f"{k} +{v}" for k, v in added.items()) if added else "ครบแล้ว (ไม่แตะ)"))


def all_lengths():
    out = {}
    for p in sorted(ANIM.glob("*.json")):
        for k, c in (jsonc.load(str(p)).get("animations") or {}).items():
            out[k.replace(CLIP, "")] = clip_len(c)
    return out


# ═════════════════════════════ 5. player.entity.json ═════════════════════════════

ENT = RP / "entity/player.entity.json"
RC_COND = "!variable.is_first_person && !variable.map_face_icon && !variable.is_paperdoll"
KAT_ORS = " || ".join(W5[k]["var"] for k in KAT_KEYS)          # ตระกูลคาตานะของชุดนี้ (ถืออาวุธตลอด)


def patch_entity():
    p = ENT
    n = 0
    tex = "".join(f'\n        "mb_{k}": "textures/attachables/{k}",' for k in W5)
    n += patch(p, '"mb_reigirisu": "textures/attachables/reigirisu"', '"mb_scythe": "textures/attachables/yume_shirokane",',
               '"mb_scythe": "textures/attachables/yume_shirokane",' + tex)
    geo = "".join(f'\n        "mb_player_{k}": "geometry.mb_player_{k}",' for k in W5)
    n += patch(p, '"mb_player_reigirisu": "geometry.mb_player_reigirisu"', '"mb_player_scythe": "geometry.mb_player_scythe",',
               '"mb_player_scythe": "geometry.mb_player_scythe",' + geo)
    kat_ids = ", ".join(f"'{W5[k]['item']}'" for k in KAT_KEYS)
    n += patch(p, f"'mb:yume_shirokane', {kat_ids});", "'mb:yume_katana', 'mb:yume_shirokane');\",",
               f"'mb:yume_katana', 'mb:yume_shirokane', {kat_ids});\",")
    n += patch(p, "'mb:axe', 'mb:guitasyckle');", "\"v.mb_hold_axe = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:axe');\",",
               "\"v.mb_hold_axe = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:axe', 'mb:guitasyckle');\",")
    old = "\"v.mb_hold_scythe = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:yume_shirokane');\","
    lines = "".join(f"\n          \"{w['var']} = q.is_item_name_any('slot.weapon.mainhand', 0, '{w['item']}');\"," for w in W5.values())
    n += patch(p, "v.mb_hold_reigirisu =", old, old +
               "\n          // อาวุธชุด 8 ต.ค. (tools/build_weapons5.py): ตระกูลคาตานะ = ชุดท่าของตัวเองแบบเคียว (ถืออาวุธตลอด) / กีตาร์ = แบบขวาน" + lines)
    # ถืออาวุธตลอด (ไม่มีชุด 2) แบบหอก/เคียว/คาตานะ Yume
    n += patch(p, f"v.mb_hold_ykatana || {KAT_ORS} || (q.life_time", "v.mb_hold_ykatana || (q.life_time",
               f"v.mb_hold_ykatana || {KAT_ORS} || (q.life_time")
    n += patch(p, f"v.mb_hold_ykatana || {KAT_ORS}) ? 1.0 :", '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana) ? 1.0 :',
               f'"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana || {KAT_ORS}) ? 1.0 :')
    # ท่าสกิลตระกูลคาตานะนับเป็น "ชักดาบ" (ช่วงเลขสกิลถึง 27)
    n += patch(p, f"v.mb_skill <= {SKILL_MAX}.0", "(v.mb_skill >= 7.0 && v.mb_skill <= 18.0)", f"(v.mb_skill >= 7.0 && v.mb_skill <= {SKILL_MAX}.0)")
    # ยกโล่ (กดค้างไม่ย่อ): ตัวแปรให้เลเยอร์แขน (mb_arm_layer) + สคริปต์ฝั่ง BP เช็ก q.is_using_item เอง
    old = '"v.mb_block_r = v.mb_block && !v.mb_shield_l;",'
    n += patch(p, "v.mb_shield_up =", old, old +
               "\n          // (8 ต.ค.) โล่ Aegis (tools/build_weapons5.py): กดค้าง (ไม่ย่อ) = ยกโล่กัน — ย่อ+ค้าง = สกิล 2 / ระหว่างตี-สกิลไม่ยก"
               "\n          \"v.mb_shield_up = v.mb_hold_shield && q.is_using_item && !q.is_sneaking && !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack;\",")
    text = p.read_text(encoding="utf-8")
    text, k1 = twin_aliases(text)
    text, k2 = axe_twin_aliases(text)
    n += k1 + k2
    anchor = f'"mb.skill_ykatana_3": "{CLIP}Skill-YKatana-3"'
    if '"mb.skill_gothic_1"' not in text:
        if text.count(anchor) != 1:
            raise SystemExit("✘ entity: หา alias mb.skill_ykatana_3 ไม่เจอ")
        add = [f'"mb.skill_{k}_{i}": "{CLIP}Skill-{w["tag"]}-{i}"' for k, w in W5.items() for i in range(1, len(w.get("skills", ())) + 1)]
        text = text.replace(anchor, anchor + ",\n        " + ",\n        ".join(add))
        n += 1
    if '"mb.shield_block"' not in text:
        anchor = f'"mb.skill_shield_3": "{CLIP}Skill-Shield-3"'
        text = text.replace(anchor, anchor + f',\n        "mb.shield_block": "{CLIP}Shield-Block",\n        "mb.shield_block_end": "{CLIP}Shield-Block-End"')
        n += 1
    backup(p)
    p.write_text(text, encoding="utf-8")
    # render controller: คาตานะเดิมไม่วาดตอนถือของชุดนี้ / ขวานไม่วาดตอนถือกีตาร์ / แต่ละชิ้นวาดโมเดลของตัวเอง
    excl = "".join(f" && !(variable.{W5[k]['var'][2:]} ?? 0.0)" for k in KAT_KEYS)
    n += patch(p, excl, "!(variable.mb_hold_ykatana ?? 0.0) && !(variable.mb_hold_scythe ?? 0.0)\"",
               "!(variable.mb_hold_ykatana ?? 0.0) && !(variable.mb_hold_scythe ?? 0.0)" + excl + "\"")
    old = f'"controller.render.mb_player_axe": "{RC_COND} && (variable.mb_hold_axe ?? 0.0)"'
    n += patch(p, "!(variable.mb_hold_guitar ?? 0.0)", old, old[:-1] + ' && !(variable.mb_hold_guitar ?? 0.0)"')
    old_rc = f'"controller.render.mb_player_scythe": "{RC_COND} && (variable.mb_hold_scythe ?? 0.0)"\n        }},'
    new_rc = old_rc + "".join(f'\n        {{\n          "controller.render.mb_player_{k}": "{RC_COND} && (variable.{w["var"][2:]} ?? 0.0)"\n        }},'
                              for k, w in W5.items())
    n += patch(p, '"controller.render.mb_player_reigirisu"', old_rc, new_rc)
    jsonc.load(str(p))
    say(f"  player.entity.json: แทรก/แก้ {n} จุด (alias คู่ตระกูลคาตานะ {k1} / กีตาร์ {k2})")


def twin_aliases(text):
    """ทุกบรรทัด alias "<a>_sp": "<คลิปหอก>" -> มีคู่ "<a>_rg" / "_gs" / "_sh" / "_ln" ต่อท้ายกลุ่ม (ชี้คลิปชื่อตามกติกา from_spear)"""
    sp_re = re.compile(r'^(\s*)"(mb\.[A-Za-z0-9_]+)_sp": "' + re.escape(CLIP) + r'([^"]+)"(,?)\s*$')
    lines = text.split("\n")
    sp = {m.group(2): m.group(3) for m in map(sp_re.match, lines) if m}
    sufs = [(W5[k]["suf"], W5[k]["tag"]) for k in KAT_KEYS]
    have = set()
    for ln in lines:
        m = re.match(r'^\s*"(mb\.[A-Za-z0-9_]+?)(_rg|_gs|_sh|_ln)":', ln)
        if m:
            have.add(m.group(1) + m.group(2))
    out, i, n = [], 0, 0
    grp = re.compile(r'^\s*"(mb\.[A-Za-z0-9_]+?)(_sc|_yk|_rg|_gs|_sh|_ln)":')
    while i < len(lines):
        out.append(lines[i])
        m = sp_re.match(lines[i])
        i += 1
        if not m:
            continue
        ind, a = m.group(1), m.group(2)
        while i < len(lines) and (g := grp.match(lines[i])) and g.group(1) == a:
            out.append(lines[i])
            i += 1
        for suf, tag in sufs:
            if a + suf in have:
                continue
            comma = out[-1].rstrip().endswith(",")
            if not comma:
                out[-1] = out[-1].rstrip() + ","
            out.append(f'{ind}"{a}{suf}": "{CLIP}{from_spear(sp[a], tag)}"' + ("," if comma else ""))
            have.add(a + suf)
            n += 1
    return "\n".join(out), n


def from_spear(spear_clip, tag):
    if spear_clip.startswith("Normal-Attack-Spear-"):
        return spear_clip.replace("Spear", tag)
    if spear_clip.endswith("-Spear-1"):
        return spear_clip[:-len("-Spear-1")] + "-" + tag
    raise SystemExit(f"✘ ตั้งชื่อคลิป{tag}จาก {spear_clip} ไม่ได้")


def axe_twin_aliases(text):
    """ทุกบรรทัด alias "<a>_a": "<คลิปขวาน>" -> มีคู่ "<a>_gt" (กีตาร์: ชื่อคลิป Axe -> Guitar)"""
    a_re = re.compile(r'^(\s*)"(mb\.[A-Za-z0-9_]+)_a": "' + re.escape(CLIP) + r'([^"]*Axe[^"]*)"(,?)\s*$')
    lines = text.split("\n")
    have = {m.group(1) for m in (re.match(r'^\s*"(mb\.[A-Za-z0-9_]+)_gt":', ln) for ln in lines) if m}
    out, n = [], 0
    for i, ln in enumerate(lines):
        out.append(ln)
        m = a_re.match(ln)
        if not m or m.group(2) in have:
            continue
        ind, a, clip = m.group(1), m.group(2), m.group(3)
        comma = ln.rstrip().endswith(",")
        if not comma:
            out[-1] = ln.rstrip() + ","
        out.append(f'{ind}"{a}_gt": "{CLIP}{clip.replace("Axe", "Guitar")}"' + ("," if comma else ""))
        n += 1
    return "\n".join(out), n


# ═════════════════════════════ 6. mb_player_body.ac.json ═════════════════════════════

AC = RP / "animation_controllers/mb_player_body.ac.json"


def patch_ac():
    p = AC
    backup(p)
    text = p.read_text(encoding="utf-8")
    n = 0
    old_d = '"v.mb_drawn && (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana)"'
    new_d = f'"v.mb_drawn && (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana || {KAT_ORS})"'
    n += text.count(old_d)
    text = text.replace(old_d, new_d)
    # ช่องคาตานะ: x (1 - หอก - เคียว - คาตานะ Yume) -> ลบของชุดนี้ด้วย / ช่องคู่ต่อจาก "_yk"
    rest_old = "(1.0 - v.mb_hold_spear - v.mb_hold_scythe - v.mb_hold_ykatana)"
    rest_new = "(1.0 - v.mb_hold_spear - v.mb_hold_scythe - v.mb_hold_ykatana - " + " - ".join(W5[k]["var"] for k in KAT_KEYS) + ")"
    c = text.count(f"* {rest_old}\"")
    text = text.replace(f"* {rest_old}\"", f"* {rest_new}\"")
    n += c
    prev, pvar = "_yk", r"v\.mb_hold_ykatana"
    for k in KAT_KEYS:
        suf, var = W5[k]["suf"], W5[k]["var"]
        pat = re.compile(r'(?P<ind>[ \t]*)\{\n(?P<inn>[ \t]*)"(?P<a>mb\.[A-Za-z0-9_]+)' + prev + r'": "\((?P<w>[^"]*)\) \* ' + pvar +
                         r'"\n(?P=ind)\}(?!,\n[ \t]*\{\n[ \t]*"(?P=a)' + suf + '")')
        text, c = pat.subn(lambda m: (m.group(0) + f',\n{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}{suf}": '
                                      f'"({m.group("w")}) * {var}"\n{m.group("ind")}}}'), text)
        n += c
        prev, pvar = suf, re.escape(var)
    # ช่องขวาน: v.mb_w_a -> x (1 - กีตาร์) / คู่ "_gt" x กีตาร์
    pat = re.compile(r'(?P<ind>[ \t]*)\{\n(?P<inn>[ \t]*)"(?P<a>mb\.[A-Za-z0-9_]+)_a": "v\.mb_w_a"\n(?P=ind)\}')
    text, c = pat.subn(lambda m: (f'{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}_a": "(v.mb_w_a) * (1.0 - v.mb_hold_guitar)"\n{m.group("ind")}}},'
                                  f'\n{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}_gt": "(v.mb_w_a) * v.mb_hold_guitar"\n{m.group("ind")}}}'), text)
    n += c
    # state skill
    if "mb.skill_gothic_1" not in text:
        old = '"mb.skill_ykatana_3": "v.mb_skill_cur == 15.0"\n            }'
        if text.count(old) != 1:
            raise SystemExit("✘ ac: หา mb.skill_ykatana_3 ไม่เจอ")
        ind = "            "
        blocks = [(f"mb.skill_{k}_{i}", v) for k, w in W5.items() for i, v in enumerate(w.get("skills", ()), 1)]
        text = text.replace(old, old + "".join(f',\n{ind}{{\n{ind}  "{a}": "v.mb_skill_cur == {v}.0"\n{ind}}}' for a, v in blocks))
        n += 1
    lens = all_lengths()
    sk = {}
    for k, w in W5.items():
        for i, (v, (_src, d)) in enumerate(zip(w.get("skills", ()), w.get("skill_src", ())), 1):
            sk[v] = lens.get(f"Skill-{w['tag']}-{i}", d)
    text, ch = ac_chain.patch_skill_lens(text, sk)
    n += int(ch)
    p.write_text(text, encoding="utf-8")
    for k, w in W5.items():
        n += sync_hold_lengths(lens, w["suf"], w["var"])
    jsonc.load(str(p))
    say(f"  mb_player_body.ac.json: แก้ {n} จุด")


def _state_span(text, name):
    import build_dark_spear as bds
    return bds._state_span(text, name)


def sync_hold_lengths(lens, suffix, var):
    """ความยาว state (ไม่ใช่ท่าตี/สกิล) ตอนถืออาวุธนี้ = คลิปของอาวุธนั้นที่ยาวสุดใน state (แบบ build_yume.sync_hold_lengths)"""
    ent = jsonc.load(str(ENT))["minecraft:client_entity"]["description"]["animations"]
    states = jsonc.load(str(AC))["animation_controllers"]["controller.animation.mb_player_body"]["states"]
    text = AC.read_text(encoding="utf-8")
    n = 0
    for name, st in states.items():
        sc = [next(iter(a)) for a in st.get("animations", []) if isinstance(a, dict) and next(iter(a)).endswith(suffix)]
        if not sc or name == "skill" or name.startswith("attack"):
            continue
        lines = [e for e in st.get("on_entry", []) if e.startswith("v.mb_len = ")]
        if not lines:
            continue
        miss = [ent.get(a) for a in sc if a not in ent or ent[a].replace(CLIP, "") not in lens]
        if miss:
            raise SystemExit(f"✘ state {name}: alias {suffix} ชี้คลิปที่ไม่มีในแพ็ก {miss[:3]}")
        L = max(lens[ent[a].replace(CLIP, "")] for a in sc)
        if L <= 0:
            continue
        a, b = _state_span(text, name)
        blk = text[a:b]
        for line in lines:
            expr, ch = ac_chain.set_hold_len(line[len("v.mb_len = "):-1], var, L)
            if not ch:
                continue
            if blk.count(json.dumps(line)) != 1:
                raise SystemExit(f"✘ ac: state {name} หาบรรทัด mb_len ไม่เจอ")
            blk = blk.replace(json.dumps(line), json.dumps(f"v.mb_len = {expr};"))
            n += 1
        text = text[:a] + blk + text[b:]
    AC.write_text(text, encoding="utf-8")
    return n


def patch_arm_layer():
    """เลเยอร์แขน (mb_arm_layer.ac.json): ยกโล่ Aegis = state hold_ms / end_ms (ท่า Shield-Block / Shield-Block-End)"""
    p = RP / "animation_controllers/mb_arm_layer.ac.json"
    text = p.read_text(encoding="utf-8")
    if '"hold_ms"' in text:
        return
    old = '{"spyglass": "v.mb_spyglass"}'
    t = text
    m = re.search(r'\{\s*"spyglass":\s*"v\.mb_spyglass"\s*\}', t)
    if not m:
        raise SystemExit("✘ mb_arm_layer.ac.json: หา transition spyglass ไม่เจอ")
    ind = re.match(r"[ \t]*", t[t.rfind("\n", 0, m.start()) + 1:]).group(0)
    t = t[:m.start()] + '{ "hold_ms": "v.mb_shield_up" },\n' + ind + t[m.start():]
    sm = re.search(r'\n([ \t]*)"spyglass": \{', t)
    if not sm:
        raise SystemExit("✘ mb_arm_layer.ac.json: หา state spyglass ไม่เจอ")
    si = sm.group(1)
    states = (f'\n{si}// (8 ต.ค.) โล่ Aegis: ยกกัน (tools/build_weapons5.py) — สคริปต์ shield_guard.js กันดาเมจตอน q.is_using_item\n'
              f'{si}"hold_ms": {{\n{si}  "animations": [ {{ "mb.shield_block": "1.0" }} ],\n{si}  "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
              f'{si}  "transitions": [ {{ "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }}, {{ "end_ms": "!v.mb_shield_up" }} ]\n{si}}},\n'
              f'{si}"end_ms": {{\n{si}  "animations": [ {{ "mb.shield_block_end": "1.0" }} ],\n{si}  "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
              f'{si}  "transitions": [ {{ "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }}, {{ "hold_ms": "v.mb_shield_up" }}, '
              f'{{ "off": "q.life_time - v.mb_sh >= 0.25" }} ]\n{si}}},')
    t = t[:sm.start()] + states + t[sm.start():]
    backup(p)
    p.write_text(t, encoding="utf-8")
    jsonc.load(str(p))
    say("  mb_arm_layer.ac.json: + hold_ms / end_ms (ยกโล่ Aegis)")


# ═════════════════════════════ 7. render controller ═════════════════════════════

def patch_rc():
    p = RP / "render_controllers/mb_player.rc.json"
    old = '"controller.render.mb_axe_loc": {'

    def rc(k):
        return (f'"controller.render.mb_player_{k}": {{\n      "geometry": "Geometry.mb_player_{k}",\n'
                '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
                f'      "textures": [ "Texture.mb_{k}" ],\n      "is_hurt_color": {{}}\n    }},\n    ')
    if patch(p, "controller.render.mb_player_reigirisu", old, "".join(rc(k) for k in W5) + old):
        say("  mb_player.rc.json: + " + ", ".join(f"mb_player_{k}" for k in W5))
    # ชิ้นที่ผู้ใช้เพิ่มใน rig: โชว์เฉพาะตอนสกิลที่ใช้ (นอกนั้นซ่อน — คลิปไหนลืมคีย์ scale 0 ก็ไม่โผล่)
    for k, vis in PART_VIS.items():
        anchor = f'"geometry": "Geometry.mb_player_{k}",'
        parts = ", ".join(f'{{ "{b}": "{cond}" }}' for b, cond in vis.items())
        if patch(p, f'"{next(iter(vis))}": "', anchor, anchor + f'\n      "part_visibility": [ {{ "*": true }}, {parts} ],'):
            say(f"  mb_player.rc.json: mb_player_{k} part_visibility {list(vis)}")


# (10 ต.ค.) ดาบ Gothic: ดาบเล่มที่ 2 (gothicsword ใต้ PWaist — ผู้ใช้เพิ่มใน rig) ใช้ในสกิล 3 (mb:skill 24) -> โชว์เฉพาะตอนสกิล 3
#   ในสกิล 3 ผู้ใช้คุมเองด้วยคีย์ (scale/ตำแหน่ง) / อยากให้โชว์ตอนอื่นด้วย: แก้เงื่อนไขตรงนี้แล้วรันใหม่ (หรือแก้ใน mb_player.rc.json)
# (19 ต.ค. ดึก) เคียวกีต้า: กีตาร์ตัวที่ 2 (กลุ่ม "bone" ใต้ PBody1 — ผู้ใช้เพิ่มใน guitar-model.bbmodel ไว้ดีดในสกิล 2-3)
#   ผู้ใช้: "ปิดให้ไม่เห็นหน่อยนะ ยกเว้นสกิล 2 3" -> โชว์เฉพาะ mb:skill 20 / 21 (ในท่าผู้ใช้คีย์ scale 0 -> 1 ที่ 0.1 เอง)
# (21 ต.ค.) ผู้ใช้ลบกลุ่ม gothicsword ออกจาก gothic-model.bbmodel แล้ว -> ซ่อนตลอด ("0.0") — bone ยังอยู่ใน geometry (ไม่มีเมชให้เห็น)
PART_VIS = {"gothic": {"gothicsword": "0.0"},
            "guitar": {"bone": "v.mb_in_skill && (v.mb_skill_cur == 20.0 || v.mb_skill_cur == 21.0)"},
            # (21 ต.ค.) โล่: bone4 = โล่ใบที่ 2 ใต้ PRoot ที่ผู้ใช้เพิ่มใน rig (ซ่อน scale 0 ทุกท่า) — โชว์ได้เฉพาะสกิล 3 (mb:skill 27)
            "shield": {"bone4": "v.mb_in_skill && v.mb_skill_cur == 27.0"}}


# ═════════════════════════════ 8. BP ═════════════════════════════

def build_bp():
    def item(w, icon):
        return {"format_version": "1.20.60", "minecraft:item": {
            "description": {"identifier": w["item"], "menu_category": {"category": "equipment", "group": "itemGroup.name.sword"}},
            "components": {
                "minecraft:icon": icon,
                "minecraft:display_name": {"value": w["name"]},
                "minecraft:can_destroy_in_creative": False,
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
                "minecraft:damage": w["damage"],
                "minecraft:enchantable": {"value": 14, "slot": "sword"},
                "minecraft:allow_off_hand": True,
                "minecraft:use_modifiers": {"use_duration": 99999, "movement_modifier": 1},
                "minecraft:food": {"can_always_eat": True}}}}
    for k, w in W5.items():
        jdump(BP / "items" / f"{k}.json", item(w, k),
              [f"{w['name']} — ตีธรรมดา {w['damage']}",
               "use_modifiers + food = ปุ่ม 'กดค้าง' (สกิล 2 / ยกโล่) (q.is_using_item) — ต้องมีสองตัวนี้ (ดู onimaru_kunitsuna.json)"])
    say("  BP/items: " + ", ".join(f"{k}.json" for k in W5))

    p = BP / "entities/player.json"
    if patch(p, f'"range": [ 0, {SKILL_MAX} ]', '"mb:skill": { "type": "int", "range": [ 0, 18 ]', f'"mb:skill": {{ "type": "int", "range": [ 0, {SKILL_MAX} ]'):
        say(f"  BP player.json: mb:skill 0-18 -> 0-{SKILL_MAX} (กีตาร์ 19-21 / ดาบ Gothic 22-24 / โล่ 25-27)")

    p = BP / "animation_controllers/mb_input.ac.json"
    yk2 = "{ \"yk_2\": \"q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:yume_katana') && q.is_sneaking && q.is_using_item\" }"
    tr = ""
    sts = ""
    yk3 = ('"yk_3": {\n          "on_entry": [ "/tag @s add mbc_ykatana3" ],\n'
           '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
    for k in ("guitar", "gothic", "shield"):
        w = W5[k]
        st = {"guitar": "gt", "gothic": "gs", "shield": "sh"}[k]
        q = f"q.is_item_name_any('slot.weapon.mainhand', 0, '{w['item']}')"
        tr += (f',\n\n            {{ "{st}_1": "{q} && q.is_sneaking && (variable.attack_time ?? 0.0) > 0.0" }},\n'
               f'            {{ "{st}_3": "{q} && q.is_sneaking && q.is_jumping" }},\n'
               f'            {{ "{st}_2": "{q} && q.is_sneaking && q.is_using_item" }}')
        sts += (f',\n\n        // ---- อาวุธชุด 8 ต.ค.: {w["name"]} (tools/build_weapons5.py) ----\n'
                f'        "{st}_1": {{\n          "on_entry": [ "/tag @s add mbc_{k}1" ],\n'
                '          "transitions": [ { "default": "(variable.attack_time ?? 0.0) <= 0.0" } ]\n        },\n'
                f'        "{st}_2": {{\n          "on_entry": [ "/tag @s add mbc_{k}2" ],\n'
                '          "transitions": [ { "default": "!q.is_using_item" } ]\n        },\n'
                f'        "{st}_3": {{\n          "on_entry": [ "/tag @s add mbc_{k}3" ],\n'
                '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
        if k == "shield":          # ยกโล่ = กดค้างไม่ย่อ (tag mbs_block ค้างตลอดที่ยก — skill_shield.js กันดาเมจ)
            tr += f',\n            {{ "sh_block": "{q} && !q.is_sneaking && q.is_using_item" }}'
            sts += (',\n        "sh_block": {\n          "on_entry": [ "/tag @s add mbs_block" ],\n'
                    '          "on_exit": [ "/tag @s remove mbs_block" ],\n'
                    '          "transitions": [ { "default": "!q.is_using_item || q.is_sneaking" } ]\n        }')
    a = patch(p, '"gt_1"', yk2, yk2 + tr)
    b = patch(p, 'add mbc_guitar1"', yk3, yk3 + sts)
    jsonc.load(str(p))
    if a or b:
        say("  mb_input.ac.json: + gt_1..3 / gs_1..3 / sh_1..3 (mbc_guitar / mbc_gothic / mbc_shield 1..3)")

    p = BP / "scripts/main.js"
    old = 'import "./skills/skill_ykatana";'
    if patch(p, '"./skills/skill_guitar"', old, old + '\n// อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)\n'
             'import "./skills/skill_guitar";   // กีตาร์ Guitasyckle: สกิล 3 (soulhope__.docx)\n'
             'import "./skills/skill_gothic";   // ดาบ Gothic: สกิล 3 (docx "เก็บไว้ข้างหลังตรงช่องโล่")\n'
             'import "./skills/skill_shield";   // โล่ Aegis: สกิล 3 + ยกโล่กัน (เอกสารไม่มีชื่อ.docx)'):
        say("  main.js: + skill_guitar / skill_gothic / skill_shield")

    p = BP / "scripts/offhand_guard.js"
    ids = ", ".join(f'"{w["item"]}"' for w in W5.values())
    if patch(p, f'"mb:yume_shirokane", {ids}]);', '"mb:yume_katana", "mb:yume_shirokane"]);',
             f'"mb:yume_katana", "mb:yume_shirokane", {ids}]);   // (8 ต.ค.) ชุดใหม่ใส่มือซ้าย = เก็บ'):
        say("  offhand_guard.js: อาวุธชุดใหม่ใส่มือซ้ายได้ (เก็บ)")

    p = BP / "scripts/combo.js"
    if '"mb:guitasyckle"' not in p.read_text(encoding="utf-8"):
        text = p.read_text(encoding="utf-8")
        import apply_attack_timing as aat
        span = aat._block_span(text, "mb:axe")
        blk = text[span[0]:span[1]].replace('"mb:axe": {', '"mb:guitasyckle": {', 1)
        blk = blk.replace("// ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Axe-1..3)", "// ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Guitar-1..3)")
        blk = blk.replace("// ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Axe-End-1..3)", "// ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Guitar-End-1..3)")
        add = ("\n    // (8 ต.ค.) กีตาร์ Guitasyckle = ชุดท่าขวาน (ไม้ 3 ฟาดถึงพื้นแบบขวาน) — ตัวเลขชุดบนจาก attack_timing.json แถว \"กีตาร์\"\n    "
               + blk + ",")
        backup(p)
        p.write_text(text[:span[1] + 1] + add + text[span[1] + 1:], encoding="utf-8")
        say("  combo.js: + mb:guitasyckle (ไม้ 3 ฟาดพื้นแบบขวาน)")
    lore()


LORE = {
    "guitar": ("§5", [("guitar1", "ริฟฟ์วงโค้ง", "Sneak + Click", "ฟาดเป็นวงโค้งข้างหน้า ดาเมจ 35"),
                      ("guitar2", "เบสกระแทก", "Sneak + Hold", "ตัวโน้ตเบสกระแทกพื้นรอบตัว 5 วิ ตัวโน้ตละ 25"),
                      ("guitar3", "คลื่นเสียง", "Sneak + Jump", "เหวี่ยงเคียวเป็นวงกว้าง ปล่อยคลื่นเสียง 4 วิ คลื่นละ 25")]),
    "gothic": ("§d", [("gothic1", "พรแห่งรัตติกาล", "Sneak + Click", "ฟื้นเลือด 5 หัวใจ + Regeneration II 10 วิ ล้างพิษ/เหี่ยวเฉา/บัพลบ"),
                      ("gothic2", "คลื่นพลังรอบตัว", "Sneak + Hold", "ดาเมจ 50 รอบตัว + Slowness I 10 วิ / ผู้ใช้ Strength I 10 วิ"),
                      ("gothic3", "พันธะแห่งวงเวท", "Sneak + Jump", "วงพลังใหญ่ ตี 5 ครั้ง ครั้งละ 20 ห่าง 2 วิ / ผู้ใช้ Resistance I + Regen I 10 วิ")]),
    "shield": ("§b", [("shield1", "ปฏิญาณผู้พิทักษ์", "Sneak + Click", "ยกโล่ วงฮีล 10 บล็อก 10 วิ: Instant Health III + Regen II / ผู้ใช้ Resistance III"),
                      ("shield2", "พลังแห่งความมืด", "Sneak + Hold", "วงมืด 10 บล็อก 10 วิ: ศัตรูติด Blindness III + Weakness II / ผู้ใช้ Speed III"),
                      ("shield3", "ผนึกระเบิด", "Sneak + Jump", "ชาร์จ 5 วิ แล้วระเบิดรัศมี 15 ลดเลือดทุกคน (ยกเว้นผู้ใช้) 50")]),
}


def lore():
    p = BP / "scripts/lore.js"
    text = p.read_text(encoding="utf-8")
    if '["mb:guitasyckle"' in text:
        return
    anchor = '["mb:yume_katana", {'
    i = text.find(anchor)
    j = text.find("    }],", i)
    if i < 0 or j < 0:
        raise SystemExit("✘ lore.js: หาบล็อก Yume Katana ไม่เจอ")
    j += len("    }],")
    add = ""
    for k, (color, skills) in LORE.items():
        w = W5[k]
        rows = "\n".join(f'            {{ id: "{sid}", name: "{nm}", how: "{how}", note: "{note}" }},' for sid, nm, how, note in skills)
        add += f'\n    ["{w["item"]}", {{\n        color: "{color}",\n        title: "{w["name"]}",\n        skills: [\n{rows}\n        ],\n    }}],'
    backup(p)
    p.write_text(text[:j] + add + text[j:], encoding="utf-8")
    say("  lore.js: + Guitasyckle / Gothic Sword / Aegis Shield")


# ═════════════════════════════ 9. เวลาท่าตี + เสียง/เอฟเฟกต์ ═════════════════════════════

def run(script, *args):
    r = subprocess.run([sys.executable, str(TOOLS / script), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout + r.stderr).strip()
    for line in out.splitlines()[-8:]:
        say("    " + line)
    if r.returncode:
        raise SystemExit(f"✘ {script} ไม่ผ่าน")


def build_timing():
    table = WORK / "attack_timing.json"
    t = json.loads(table.read_text(encoding="utf-8-sig"))
    import apply_attack_timing as aat
    names = {w[0] for w in aat.WEAPONS}
    miss = [w["row"] for w in W5.values() if w["row"] not in names]
    if miss:
        raise SystemExit(f"✘ apply_attack_timing.WEAPONS ยังไม่มี {miss} — แก้ apply_attack_timing.py ก่อน")
    changed = False
    for k, w in W5.items():
        if w["row"] in t:
            continue
        rows = {r: dict(v, clip=v["clip"].replace(w["base"], w["tag"], 1) if w["base"] != "Spear" else
                        v["clip"].replace("Spear", w["tag"], 1)) for r, v in t[w["base_row"]].items()}
        new = {}
        for kk, v in t.items():
            if kk == w["base_row"]:
                new[w["row"]] = rows
            new[kk] = v
        t = new
        changed = True
        say(f"  attack_timing.json: + แถว {w['row']} (เริ่มจากค่าของ{w['base_row']})")
    if changed:
        backup(table)
        table.write_text(aat.dump_table(t), encoding="utf-8")
    backup(RP / "animation_controllers/mb_fx.ac.json", RP / "animations/mb_fx.animation.json",
           RP / "sounds/sound_definitions.json", ENT, BP / "scripts/combo.js", TOOLS / "atkcheck.js")
    say("  build_fx.py:")
    run("build_fx.py")
    say("  patch_fx_spear.py:")
    run("patch_fx_spear.py")
    say("  apply_attack_timing.py:")
    run("apply_attack_timing.py")


def main():
    say(f"แพ็ก: {PACK}")
    build_assets()
    build_geometry()
    build_attachables()
    build_clips()
    patch_entity()
    patch_ac()
    patch_arm_layer()
    patch_rc()
    build_bp()
    build_timing()
    if KEPT:
        say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ ({len(KEPT)}): {', '.join(KEPT)}")
    if BACKUP:
        say(f"สำรองไฟล์ก่อนแก้: {BACKUP}")
    say("เสร็จ")


if __name__ == "__main__":
    main()

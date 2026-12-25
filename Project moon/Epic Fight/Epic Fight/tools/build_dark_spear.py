# -*- coding: utf-8 -*-
"""
build_dark_spear.py — ต่อ "Dark Spear" (mb:dark_spear) เข้าแพ็ก EpicFight - YKatana - Scythe  (30 ก.ย. 2026)
==========================================================================================
แบบ "คาตานะ" (ผู้ใช้สั่ง 30 ก.ย. ดึก): "ทำให้มันเหมือนดาบทั้งหมด ดาบเป็นต้นแบบ ทั้งอนิเมชั่นทั้งหมด แค่โมเดลเป็นหอกนี้"
  - ในตัวละคร หอก = คาตานะทุกอย่าง: v.mb_hold_sword นับ mb:dark_spear ด้วย
      -> ชุดท่า 1/2 (ชัก/เก็บดาบ), ท่าตี, ความยาว, คอมโบ, เสียงฟัน/รอยฟัน (mb_fx), ชักดาบค้าง 4 วิ — ของคาตานะทั้งหมด
  - ต่างแค่โมเดล: geometry.mb_player_spear = โครงเดียวกับ geometry.mb_player_sword (bone3 -> bone / bone2)
      เมชใบคาตานะ (bone) -> เมชหอก Demon Spear / เมชฝักดาบ (bone2) -> ไม่มี
      render controller: คาตานะวาดเฉพาะตอนถือคาตานะจริง / หอกวาด mb_player_spear
  - (1 ต.ค.) ชุดท่าของหอกเอง 53 คลิป (เริ่มจากสำเนาคาตานะ ชื่อ *-Spear-*) แยกไฟล์แบบอาวุธอื่น:
      RP/animations/Spear-Move-EpicFight (42) / Spear-Attack-EpicFight (8) / Skill-Spear-1..3 ท้ายไฟล์สกิลรวม Skill-EpicFight
      ทุกช่องของคาตานะในตัวคุมท่าแตกเป็น คาตานะ x (1 - v.mb_hold_spear) + "<alias>_sp" x v.mb_hold_spear
      ผู้ใช้ทำท่าใหม่ใน spear-model.bbmodel (tools/build_spear_rig.py) แล้ว Save All Animations ทับไฟล์นี้ -> เข้าเกมได้เลย
      ความยาวคลิปยังใช้ของคาตานะ (v.mb_hold_sword) — เปลี่ยนความยาวเมื่อไหร่ต้องเติม (v.mb_hold_spear ? ...) ใน v.mb_len
  - ท่าสกิลหอก (mb:skill 10/11/12) = Skill-Spear-1/2/3 (alias mb.skill_spear_N, ความยาว SKILL_LEN)
      เอฟเฟกต์/ดาเมจยังเป็นของหอกตามโจทย์ (BP/scripts/skill_spear.js) ตั้งเวลาตามจังหวะในคลิป
  (แบบเดิม "ชุด S" = ท่าขวาน + ท่าเขียนใหม่ ถอดออกแล้ว — สำเนาอยู่ใน _backup/s-set_2026-09-30)

รันซ้ำได้: ไฟล์กลาง (entity, ac, rc, BP) แก้แบบแทนข้อความ ยืนยันจุดละครั้ง ไม่ round-trip json (มีคอมเมนต์ + ผู้ใช้แก้มือ)
ไม่แตะไฟล์ที่ผู้ใช้แก้เอง: models/entity/mb_spear_attach.geo.json (หอกสะพายหลัง) / EpicFight_body.geo.json

ที่มา
  โมเดล/ลาย/ไอคอน   E:\\Project moon\\Addon general\\Demon Spear (อ่านอย่างเดียว)
  โจทย์สกิล/พาร์ทิเคิล/เสียง  E:\\Project moon\\Epic Fight\\Epic Fight\\skill + prompt (อ่านอย่างเดียว)
ตัวเลขทั้งหมดของหอก (ดาเมจ/คูลดาวน์/ระยะ/เวลา) อยู่ใน BP/scripts/skill_spear.js -> CFG
"""
import copy
import json
import re
import shutil
import sys
import zipfile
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
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
PROMPT = WORK / "skill + prompt"
DEMON = Path(r"E:\Project moon\Addon general\Demon Spear")

ITEM = "mb:dark_spear"
CLIP = "animation.player_Epic_Fight."
SKILL_VARIANTS = (10, 11, 12)          # mb:skill ของหอก (1-3 ขวาน / 4-6 มีดคู่ / 7-9 คาตานะ)
KATANA_SKILLS = ("Skill-Katana-1", "Skill-Katana-2", "Skill-Katana-3")
SKILL_CLIPS = ("Skill-Spear-1", "Skill-Spear-2", "Skill-Spear-3")   # alias mb.skill_spear_N
SKILL_LEN = (2.1, 2.0, 4.3)            # ความยาวท่าสกิลหอก (ใช้เมื่ออ่านคลิปไม่ได้ — ปกติ patch_ac ใช้ความยาวคลิปจริง) 2 ต.ค.: ต้นแบบ 1/2 + ท่าผู้ใช้ 3

# (1 ต.ค.) ชุดท่าของหอกเอง: ผู้ใช้จะทำอนิเมชั่นหอก + ท่าสกิลใหม่ทั้งหมดใน spear-model.bbmodel
#   เริ่มจาก "สำเนาท่าคาตานะ เปลี่ยนชื่อเป็น *-Spear-*" (เติมเฉพาะที่ขาด ไม่ทับของที่ผู้ใช้แก้แล้ว)
#   แยกไฟล์แบบอาวุธอื่น (ผู้ใช้สั่ง): Spear-Move / Spear-Attack / ท่าสกิลอยู่ในไฟล์สกิลรวม Skill-EpicFight
#   ในตัวคุมท่า ทุกช่องที่คาตานะใช้ (น้ำหนัก v.mb_w_1/v.mb_w_2) แตกเป็น 2 ช่อง: คาตานะ x (1 - หอก) / หอก x หอก
ANIM = RP / "animations"
SPEAR_FILES = {"move": ANIM / "Spear-Move-EpicFight.animation.json",
               "attack": ANIM / "Spear-Attack-EpicFight.animation.json",
               "skill": ANIM / "Skill-EpicFight.animation.json"}      # ไฟล์สกิลรวมของผู้ใช้ — เติมแบบแทรกข้อความท้ายไฟล์
OLD_COMBINED = ANIM / "Spear-EpicFight.animation.json"                 # แบบแรก (รวมไฟล์เดียว) — ถ้ายังอยู่จะแตกออกแล้วย้ายไป _backup


def spear_file_kind(name):
    if name.startswith("Skill-"):
        return "skill"
    if name.startswith("Normal-Attack-"):
        return "attack"
    return "move"


def spear_clip_name(katana_clip):
    """ชื่อคลิปหอกที่คู่กับคลิปคาตานะ: Sword/Katana -> Spear / ท่ากลาง (Run-Start-1) -> Run-Start-Spear-1"""
    if "Sword" in katana_clip:
        return katana_clip.replace("Sword", "Spear")
    if "Katana" in katana_clip:
        return katana_clip.replace("Katana", "Spear")
    m = re.match(r"^(.*)-([12])$", katana_clip)
    if not m:
        raise SystemExit(f"✘ ตั้งชื่อคลิปหอกจาก {katana_clip} ไม่ได้")
    return f"{m.group(1)}-Spear-{m.group(2)}"


# (1 ต.ค. ค่ำ) ผู้ใช้: "หอกมันมีชุดสองด้วย เอาออก" -> หอกถืออาวุธตลอด ไม่มีท่าเก็บ (ชุด 2) / ท่าชัก-เก็บ / ตีชัก
#   v.mb_drawn = 1 ตลอดเวลาถือหอก + v.mb_blend = 1 ทันที + stand/swim -> *_drawn ตรง ๆ (ไม่ผ่านท่าชัก)
#   ช่องของชุด 2 / ท่าชัก-เก็บ ในตัวคุมท่า ชี้ไปคลิปชุด 1 ที่คู่กัน (กันพลาดถ้ามีทางเข้าที่ไม่คาด — ไม่มีวันเห็นท่าชุด 2)
SET2_EXTRA = {"Stand-Spear-1-2", "Stand-Spear-2-1", "swim-Spear-1-2", "swim-Spear-2-1",
              "Normal-Attack-Spear-1-2", "Normal-Attack-Spear-End-1-2"}
SET2_REDIRECT = {"mb.draw": "mb.stand_1", "mb.sheathe": "mb.stand_1", "mb.swim_draw": "mb.swim_1",
                 "mb.swim_sheathe": "mb.swim_1", "mb.atk_draw": "mb.satk_1", "mb.atk_draw_end": "mb.satk_end_1"}


def is_set2(spear_name):
    if spear_name in SET2_EXTRA:
        return True
    return spear_name.endswith("-Spear-2") and not spear_name.startswith(("Normal-Attack-", "Skill-"))


def spear_targets(kmap):
    """alias ของคาตานะ -> คลิปหอกที่เล่นแทน (ชุด 2 / ท่าชัก-เก็บ / ตีชัก -> คลิปชุด 1 ที่คู่กัน)"""
    out = {}
    for a, c in kmap.items():
        n = spear_clip_name(c)
        if is_set2(n):
            src = SET2_REDIRECT.get(a) or (a[:-2] + "_1" if a.endswith("_2") else None)
            if src not in kmap:
                raise SystemExit(f"✘ หาคู่ชุด 1 ของ {a} ไม่เจอ")
            n = spear_clip_name(kmap[src])
            if is_set2(n):
                raise SystemExit(f"✘ คู่ของ {a} ยังเป็นชุด 2: {n}")
        out[a] = n
    return out


def strip_head_pos(clip):
    """ตัด position ของ PHead (หัวอยู่ใต้ PBody2 แล้ว ไม่ต้องเลื่อนหัวตามตัวเอง) — คืน True ถ้ามีการตัด"""
    ph = (clip.get("bones") or {}).get("PHead")
    if not ph or "position" not in ph:
        return False
    ph.pop("position")
    if not ph:
        clip["bones"].pop("PHead")
    return True


def clip_len(clip):
    ln = clip.get("animation_length")
    if ln:
        return float(ln)
    m = 0.0
    for b in (clip.get("bones") or {}).values():
        for ch in b.values():
            if isinstance(ch, dict) and all(re.match(r"^-?\d+(\.\d+)?$", k) for k in ch):
                m = max([m] + [float(k) for k in ch])
    return m

# เมชหอกวางใน bone "bone" ของโครงคาตานะ (ใบคาตานะเดิม): ใบหอก/ใบคาตานะอยู่ระนาบ x-y ปลายไป +y เหมือนกัน
# จุดจับหอก [-6,14,0.5] -> จุดจับคาตานะ (pivot bone3) [-6,14,1]
SPEAR_OFFSET = (0.0, 0.0, 0.5)

log = []


def say(msg):
    log.append(msg)
    print(msg)


def jdump(path, data, header=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if header:
        text = "".join(f"// {h}\n" for h in header) + text
    path.write_text(text + "\n", encoding="utf-8")


def patch(path, marker, old, new, count=1):
    """แทรกข้อความครั้งเดียว: มี marker อยู่แล้ว = ข้าม / หา old ไม่เจอหรือเจอเกิน = หยุด (ไฟล์เปลี่ยนไปจากที่รู้จัก)"""
    text = path.read_text(encoding="utf-8")
    if marker and marker in text:
        return False
    n = text.count(old)
    if n != count:
        raise SystemExit(f"✘ {path.name}: หา «{old[:70]}» เจอ {n} ครั้ง (ต้อง {count}) — ไม่แก้ ดูไฟล์ก่อน")
    path.write_text(text.replace(old, new), encoding="utf-8")
    return True


def unpatch(path, old, new):
    """ถอดของเก่าออก (ชุด S เดิม) — ไม่มีแล้ว = ข้าม"""
    text = path.read_text(encoding="utf-8")
    n = text.count(old)
    if n == 0:
        return 0
    path.write_text(text.replace(old, new), encoding="utf-8")
    return n


# ═════════════════════════════ 1. โมเดล ═════════════════════════════

def build_geometry():
    sword = jsonc.load(str(RP / "models/entity/EpicFight_sword.geo.json"))["minecraft:geometry"][0]
    demon = jsonc.load(str(DEMON / "RP/models/entity/demon_spear.geo.json"))["minecraft:geometry"][0]
    src = next(b for b in demon["bones"] if b["name"] == "bone")          # หอกในมือของ Demon Spear
    g = copy.deepcopy(sword)
    g["description"] = dict(g["description"], identifier="geometry.mb_player_spear",
                            texture_width=demon["description"]["texture_width"],
                            texture_height=demon["description"]["texture_height"])
    ox, oy, oz = SPEAR_OFFSET
    for b in g["bones"]:
        if b["name"] == "bone":                      # ใบคาตานะ -> หอก
            pm = copy.deepcopy(src["poly_mesh"])
            pm["positions"] = [[x + ox, y + oy, z + oz] for x, y, z in pm["positions"]]
            b["poly_mesh"] = pm
        elif b["name"] == "bone2":                   # ฝักดาบ -> ไม่มี (เหลือ bone เปล่าให้ท่าคาตานะคีย์ได้เหมือนเดิม)
            b.pop("poly_mesh", None)
            b.pop("cubes", None)
    jdump(RP / "models/entity/mb_player_spear.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [g]},
          ["สร้างโดย tools/build_dark_spear.py — geometry.mb_player_spear = โครงเดียวกับ geometry.mb_player_sword (คาตานะ)",
           "bone3 -> bone = หอก Demon Spear (แทนใบคาตานะ) / bone2 = ฝักดาบ (ไม่มีเมช) — ท่าคาตานะทุกท่าพาหอกไปแบบเดียวกับใบดาบ",
           "ห้ามใส่ binding ใน bone ของโมเดลตัวละคร (binding ใช้กับ attachable เท่านั้น)"])
    say(f"  โมเดลในมือ: mb_player_spear.geo.json (โครงคาตานะ, หอก {len(src['poly_mesh']['positions'])} จุดใน bone 'bone')")

    # (1 ต.ค. ค่ำ) ตัวคนตอนถือหอก: หัว (PHead) อยู่ใต้ PBody2 — เหมือน rig spear-model.bbmodel ที่ผู้ใช้ทำท่า
    #   ทำเป็นโมเดลแยก (ตัวคนของอาวุธอื่นยังเป็นหัวใต้ body/PWaist เหมือนเดิม ท่าเก่าไม่เพี้ยน)
    #   สร้างจาก EpicFight_body.geo.json ทุกครั้ง (ไฟล์นั้นผู้ใช้แก้ได้ — เช่น bone offhand-back) แก้แค่ parent ของ PHead
    body = jsonc.load(str(RP / "models/entity/EpicFight_body.geo.json"))
    bg = copy.deepcopy(body["minecraft:geometry"][0])
    bg["description"] = dict(bg["description"], identifier="geometry.mb_player_body_spear")
    ph = next(b for b in bg["bones"] if b["name"] == "PHead")
    ph["parent"] = "PBody2"
    jdump(RP / "models/entity/mb_player_body_spear.geo.json",
          {"format_version": body.get("format_version", "1.12.0"), "minecraft:geometry": [bg]},
          ["สร้างโดย tools/build_dark_spear.py จาก EpicFight_body.geo.json — ห้ามแก้ไฟล์นี้ (แก้ที่ EpicFight_body แล้วรันใหม่)",
           "geometry.mb_player_body_spear = ตัวคนตอนถือ Dark Spear: PHead อยู่ใต้ PBody2 (หัวตามลำตัวเอง เหมือน rig spear-model)"])
    say("  ตัวคนตอนถือหอก: mb_player_body_spear.geo.json (PHead -> PBody2)")


# ═════════════════════════════ 2. ไฟล์ภาพ/เสียง/พาร์ทิเคิล ═════════════════════════════

SOUNDS = {
    # id: (ไฟล์ต้นทางใน skill + prompt, ไฟล์ปลายทางใน RP/sounds/mb, ความดัง)
    "mb.ds.wave": ("สกิล 1/สกิล/New_Project.ogg", "dark_spear_wave.ogg", 1.0),
    "mb.ds.slash": ("สกิล 2/สกิล/aw.ogg", "dark_spear_slash.ogg", 0.8),
    # อันติ: (2 ต.ค.) เสียงสกิล 3 ของผู้ใช้เล่นจากเลเยอร์ mb_fx (tools/build_fx.py: ds_s3) — mb.ds.ult / dark_spear_ult.ogg ลบแล้ว
}
PARTICLE_ZIPS = ["สกิล 1/สกิล/ดาบม่วงสกิล1.zip", "สกิล 2/สกิล/ดาบม่วงสกิล2.zip", "อันติ/สกิล/ดาบม่วงสกิลอันติ.zip"]


def build_assets():
    shutil.copy2(DEMON / "RP/textures/attachables/demon_spear.png", RP / "textures/attachables/dark_spear.png")
    shutil.copy2(DEMON / "RP/textures/items/demon_spear.png", RP / "textures/items/dark_spear.png")
    say("  ลาย: textures/attachables/dark_spear.png / ไอคอน: textures/items/dark_spear.png")
    (RP / "sounds/mb").mkdir(parents=True, exist_ok=True)
    for sid, (src, dst, _vol) in SOUNDS.items():
        shutil.copy2(PROMPT / src, RP / "sounds/mb" / dst)
    say(f"  เสียง {len(SOUNDS)} ไฟล์ -> RP/sounds/mb/dark_spear_*.ogg")
    existing_ids = set()
    for p in (RP / "particles").glob("*.json"):
        try:
            existing_ids.add(jsonc.load(str(p))["particle_effect"]["description"]["identifier"])
        except Exception:
            pass
    got = []
    for z in PARTICLE_ZIPS:
        with zipfile.ZipFile(PROMPT / z) as zz:
            for info in zz.infolist():
                name = info.filename.replace("\\", "/")
                if not (name.startswith("particles/") or name.startswith("textures/particle/")) or name.endswith("/"):
                    continue
                dst = RP / name
                data = zz.read(info)
                if name.startswith("particles/"):
                    pid = json.loads(data.decode("utf-8-sig"))["particle_effect"]["description"]["identifier"]
                    if pid in existing_ids and not dst.exists():
                        raise SystemExit(f"✘ particle id ชนกับของเดิม: {pid}")
                    got.append(pid)
                elif dst.exists() and dst.read_bytes() != data and not dst.name.startswith(("void_", "lattice_", "bolt_")):
                    raise SystemExit(f"✘ ไฟล์ลายชนกับของเดิม: {name}")
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
    say(f"  พาร์ทิเคิล {len(got)} ตัว: {', '.join(sorted(got))}")


# ═════════════════════════════ 3. ชุดท่าหอก ═════════════════════════════

def katana_aliases():
    """alias ที่คาตานะใช้ใน controller.animation.mb_player_body (น้ำหนักมี v.mb_w_1 / v.mb_w_2) -> ชื่อคลิป"""
    ent = jsonc.load(str(RP / "entity/player.entity.json"))["minecraft:client_entity"]["description"]["animations"]
    ac = jsonc.load(str(RP / "animation_controllers/mb_player_body.ac.json"))["animation_controllers"]
    out = {}
    for st in ac["controller.animation.mb_player_body"]["states"].values():
        for a in st.get("animations", []):
            if not isinstance(a, dict):
                continue
            k, w = next(iter(a.items()))
            # (4 ต.ค.) _sc = ช่องเคียว Yume Shirokane / (5 ต.ค.) _yk = ช่องคาตานะ Yume (tools/build_yume.py) แตกแบบเดียวกับ _sp
            if k.endswith(("_sp", "_sc", "_yk")) or not re.search(r"v\.mb_w_[12]\b", w):
                continue
            out[k] = ent[k].replace(CLIP, "")
    if len(out) < 40:
        raise SystemExit(f"✘ หา alias ของคาตานะได้แค่ {len(out)} ตัว — ตัวคุมท่าเปลี่ยนไป ดูก่อน")
    return out


def all_clips():
    """ทุกคลิปในแพ็ก เรียงตามไฟล์ (ชื่อไฟล์) แล้วตามลำดับในไฟล์ — ใช้ลำดับนี้เรียงคลิปหอกให้เหมือนชุดคาตานะ"""
    out = {}
    for f in sorted(ANIM.glob("*.json")):
        try:
            out.update(jsonc.load(str(f)).get("animations") or {})
        except Exception:
            pass
    return out


def build_spear_clips(kmap):
    """เติมคลิปหอกที่ยังไม่มี (สำเนาคลิปคาตานะ) ลงไฟล์ตามประเภท — คลิปที่มีอยู่แล้ว (ผู้ใช้แก้) ไม่แตะ"""
    import bbjson
    src = all_clips()
    order = {k: i for i, k in enumerate(src)}
    targets = spear_targets(kmap)
    inv = {spear_clip_name(c): c for c in kmap.values()}
    want = {n: inv[n] for n in set(targets.values())}           # ชุด 1 + ท่าตี 3 ไม้ (ไม่มีชุด 2 / ท่าชัก-เก็บ / ตีชัก)
    want.update(dict(zip(SKILL_CLIPS, KATANA_SKILLS)))
    names = sorted(want, key=lambda n: order.get(CLIP + want[n], 1e9))

    # ถอดคลิปชุด 2 / ท่าชัก-เก็บ / ตีชัก ออกจากไฟล์หอก (ผู้ใช้สั่ง 1 ต.ค. ค่ำ — สำรองไว้ใน _backup ก่อนรัน)
    removed = 0
    for kind in ("move", "attack"):
        p = SPEAR_FILES[kind]
        if not p.exists():
            continue
        data = jsonc.load(str(p))
        drop = [k for k in data.get("animations", {}) if is_set2(k.replace(CLIP, ""))]
        if drop:
            for k in drop:
                data["animations"].pop(k)
            bbjson.dump_file(p, data)
            removed += len(drop)
    if removed:
        say(f"  ท่าหอก: ถอดชุด 2 / ท่าชัก-เก็บ / ตีชัก ออก {removed} คลิป")
    old = jsonc.load(str(OLD_COMBINED))["animations"] if OLD_COMBINED.exists() else {}   # ของในไฟล์รวมเดิมมาก่อน
    have = set()
    for p in SPEAR_FILES.values():
        if p.exists() and p != OLD_COMBINED:
            have |= set(jsonc.load(str(p)).get("animations") or {})

    def clip_for(n):
        c = copy.deepcopy(old.get(CLIP + n) or src[CLIP + want[n]])
        strip_head_pos(c)          # สำเนาจากคาตานะ: คาตานะเลื่อนหัวตามตัวเอง แต่หอกหัวอยู่ใต้ PBody2 แล้ว
        return c

    added = {}
    for kind in ("move", "attack"):
        p = SPEAR_FILES[kind]
        todo = [n for n in names if spear_file_kind(n) == kind and CLIP + n not in have]
        if not todo:
            continue
        data = jsonc.load(str(p)) if p.exists() else {"format_version": "1.8.0", "animations": {}}
        for n in todo:
            data["animations"][CLIP + n] = clip_for(n)
        # ไม่มีคอมเมนต์ + หน้าตาแบบ Blockbench (bbjson) — ผู้ใช้เปิด/Save All Animations ทับไฟล์นี้ตรง ๆ
        bbjson.dump_file(p, data)
        added[p.name] = len(todo)
    # ท่าสกิล: แทรกท้ายไฟล์สกิลรวม (ไม่ dump ทั้งไฟล์ — ไฟล์นี้หน้าตาผสม เขียนใหม่ทั้งไฟล์จะเปลี่ยนส่วนอื่น)
    p = SPEAR_FILES["skill"]
    todo = [n for n in names if spear_file_kind(n) == "skill" and CLIP + n not in have]
    if todo:
        text = p.read_text(encoding="utf-8")
        tail = "\n\t}\n}"
        if not text.rstrip().endswith(tail.strip()) or text.count(tail) < 1:
            raise SystemExit(f"✘ {p.name}: ท้ายไฟล์ไม่ใช่แบบที่รู้จัก — ไม่แทรก")
        cut = text.rstrip().rfind(tail)
        ins = "".join(f',\n\t\t{json.dumps(CLIP + n)}: {bbjson.dumps(clip_for(n), 2)}' for n in todo)
        p.write_text(text[:cut] + ins + text[cut:], encoding="utf-8")
        json.loads(p.read_text(encoding="utf-8"))                      # ต้องยังเป็น JSON ถูกต้อง
        added[p.name] = len(todo)
    if OLD_COMBINED.exists():
        bk = WORK / "_backup" / "spear-combined_2026-10-01"
        bk.mkdir(parents=True, exist_ok=True)
        shutil.move(str(OLD_COMBINED), str(bk / OLD_COMBINED.name))
        say(f"  ท่าหอก: แตกไฟล์รวม {OLD_COMBINED.name} แล้ว ย้ายไป _backup/{bk.name}")
    if added:
        say("  ท่าหอก: " + " / ".join(f"{k} +{v}" for k, v in added.items()))
    else:
        say(f"  ท่าหอก: ครบ {len(names)} คลิปแล้ว (ไม่แตะ)")


# ═════════════════════════════ 4. ไฟล์กลาง RP ═════════════════════════════

W_OLD = ('"v.mb_w_a = v.mb_armed * (1.0 - v.mb_gw) * v.mb_ax;",\n'
         '          "v.mb_w_d = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_ax) * v.mb_dg;",\n'
         '          "v.mb_w_1 = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_ax) * (1.0 - v.mb_dg) * v.mb_blend;",\n'
         '          "v.mb_w_2 = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_ax) * (1.0 - v.mb_dg) * (1.0 - v.mb_blend);",')
W_S = ('"v.mb_w_s = v.mb_armed * (1.0 - v.mb_gw) * v.mb_sp;",\n'
       '          "v.mb_w_a = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_sp) * v.mb_ax;",\n'
       '          "v.mb_w_d = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_sp) * (1.0 - v.mb_ax) * v.mb_dg;",\n'
       '          "v.mb_w_1 = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_sp) * (1.0 - v.mb_ax) * (1.0 - v.mb_dg) * v.mb_blend;",\n'
       '          "v.mb_w_2 = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_sp) * (1.0 - v.mb_ax) * (1.0 - v.mb_dg) * (1.0 - v.mb_blend);",')


def migrate_entity(p):
    """ถอด "ชุด S" (แบบแรก) ออกจาก player.entity.json — ไม่มีแล้วก็ข้าม"""
    n = 0
    n += unpatch(p, '\n          "v.mb_sp = 0.0;",\n          "v.mb_sp_from = 0.0;",'
                    '\n          "v.mb_sp_t = -100.0;",\n          "v.mb_spear_prev = 0.0;",', "")
    n += unpatch(p, '"v.mb_ef_weapon = v.mb_hold_sword || v.mb_hold_axe || v.mb_hold_dagger || v.mb_hold_spear;"',
                 '"v.mb_ef_weapon = v.mb_hold_sword || v.mb_hold_axe || v.mb_hold_dagger;"')
    n += unpatch(p, "(v.mb_hold_dagger ? 5.0 : (v.mb_hold_spear ? 6.0 : (v.mb_global ? 2.0 : 1.0))));",
                 "(v.mb_hold_dagger ? 5.0 : (v.mb_global ? 2.0 : 1.0)));")
    n += unpatch(p, "5 มีดคู่ / 6 หอก)", "5 มีดคู่)")
    n += unpatch(p, '\n          "v.mb_sp_from = (v.mb_hold_spear != v.mb_spear_prev) ? v.mb_sp : v.mb_sp_from;",'
                    '\n          "v.mb_sp_t = (v.mb_hold_spear != v.mb_spear_prev) ? q.life_time : v.mb_sp_t;",'
                    '\n          "v.mb_spear_prev = v.mb_hold_spear;",'
                    '\n          "v.mb_sp = v.mb_sp_from + ((v.mb_hold_spear ? 1.0 : 0.0) - v.mb_sp_from) * '
                    'math.clamp((q.life_time - v.mb_sp_t) / 0.25, 0.0, 1.0);",', "")
    n += unpatch(p, W_S, W_OLD)
    n += unpatch(p, "s หอก Dark Spear / d มีดคู่ / 1 คาตานะชัก", "d มีดคู่ / 1 คาตานะชัก")
    n += unpatch(p, "น้ำหนัก 7 ชุด", "น้ำหนัก 6 ชุด")
    text = p.read_text(encoding="utf-8")
    pat = re.compile(r',\n[ \t]*// ---- Dark Spear \(ชุด S\)[^\n]*\n(?:[ \t]*"mb\.[a-z0-9_]+_s": "[^"]+",?\n)+')
    text2, k = pat.subn(",\n", text)
    if k:
        p.write_text(text2, encoding="utf-8")
        n += k
    return n


def patch_entity(kmap):
    p = RP / "entity/player.entity.json"
    m = migrate_entity(p)
    if m:
        say(f"  player.entity.json: ถอดชุด S เดิมออก {m} จุด")
    n = 0
    n += patch(p, '"mb_spear": "textures/attachables/dark_spear"',
               '"mb_dagger": "textures/attachables/dagger-epicfight",',
               '"mb_dagger": "textures/attachables/dagger-epicfight",\n        "mb_spear": "textures/attachables/dark_spear",')
    n += patch(p, '"mb_player_spear": "geometry.mb_player_spear"',
               '"mb_player_axe": "geometry.mb_player_axe",',
               '"mb_player_axe": "geometry.mb_player_axe",\n        "mb_player_spear": "geometry.mb_player_spear",')
    # หอก = คาตานะทุกอย่าง (ตัวแปรเดียวกัน) — v.mb_hold_spear เหลือไว้เลือกว่าจะวาดโมเดลไหน
    n += patch(p, "'mb:onimaru_kunitsuna', 'mb:dark_spear'",       # (4 ต.ค.) build_yume.py เติมอาวุธต่อท้ายรายการนี้
               "\"v.mb_hold_sword = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:onimaru_kunitsuna');\",",
               "// Dark Spear (30 ก.ย.) = คาตานะทุกอย่าง (ท่า/ความยาว/ชัก-เก็บ/เสียงฟัน) ต่างแค่โมเดล -> นับเป็น mb_hold_sword ด้วย\n"
               "          \"v.mb_hold_sword = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:onimaru_kunitsuna', 'mb:dark_spear');\",")
    #   (5 ต.ค.) marker เดิม "...'mb:dark_spear');" + บรรทัด v.mb_ef_weapon" ใช้ไม่ได้แล้ว (build_yume แทรกบรรทัดคั่น) -> ใช้ตัวบรรทัดเลย
    n += patch(p, "\"v.mb_hold_spear = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dark_spear');\"",
               "\"v.mb_hold_dagger = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dagger');\",",
               "\"v.mb_hold_dagger = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dagger');\",\n"
               "          \"v.mb_hold_spear = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dark_spear');\",")
    # ท่าสกิลหอก (10-12) ก็นับเป็น "ชักดาบ" แบบสกิลคาตานะ (7-9)
    #   (4 ต.ค.) build_yume.py ขยายต่อเป็น <= 18.0 (คาตานะ Yume 13-15 / เคียว 16-18) -> marker แค่ "<= 1"
    n += patch(p, "v.mb_skill >= 7.0 && v.mb_skill <= 1",
               "(v.mb_skill >= 7.0 && v.mb_skill <= 9.0)", "(v.mb_skill >= 7.0 && v.mb_skill <= 12.0)")
    # alias ท่าสกิลหอก -> คลิปสกิลคาตานะ
    text = p.read_text(encoding="utf-8")
    for i, clip in enumerate(SKILL_CLIPS, 1):
        want = f'"mb.skill_spear_{i}": "{CLIP}{clip}"'
        if want in text:
            continue
        cur = re.search(rf'"mb\.skill_spear_{i}": "[^"]*"', text)
        if cur:
            text = text.replace(cur.group(0), want)
        else:
            anchor = f'"mb.skill_katana_3": "{CLIP}Skill-Katana-3"'
            if text.count(anchor) != 1:
                raise SystemExit("✘ entity: หา alias mb.skill_katana_3 ไม่เจอ")
            text = text.replace(anchor, anchor + ",\n        " + want)
        n += 1
    # alias ชุดท่าหอก: ทุกช่องของคาตานะมีคู่ "<alias>_sp" -> คลิปหอก (ชุด 2 / ท่าชัก-เก็บ -> คลิปชุด 1 ที่คู่กัน)
    targets = spear_targets(kmap)
    for a, tgt in sorted(targets.items()):
        cur = re.search(rf'"{re.escape(a)}_sp": "([^"]*)"', text)
        if cur and cur.group(1) != CLIP + tgt:
            text = text.replace(cur.group(0), f'"{a}_sp": "{CLIP}{tgt}"')
            n += 1
    add = [f'"{a}_sp": "{CLIP}{targets[a]}"' for a in sorted(kmap) if f'"{a}_sp"' not in text]
    if add:
        anchor = f'"mb.skill_spear_3": "{CLIP}{SKILL_CLIPS[2]}"'
        if text.count(anchor) != 1:
            raise SystemExit("✘ entity: หา alias mb.skill_spear_3 ไม่เจอ")
        text = text.replace(anchor, anchor + ",\n        // ---- Dark Spear: ชุดท่าหอก (คู่กับช่องของคาตานะ, ไฟล์ Spear-Move/Spear-Attack + Skill-EpicFight)"
                            " — tools/build_dark_spear.py ----\n        " + ",\n        ".join(add))
        n += len(add)
    p.write_text(text, encoding="utf-8")
    # render controller: คาตานะวาดเฉพาะคาตานะจริง / หอกวาดโมเดลหอก (player.first_person ต้องอยู่ตัวแรกเสมอ)
    n += patch(p, "(variable.mb_hold_sword ?? 0.0) && !(variable.mb_hold_spear ?? 0.0)",
               '"controller.render.mb_player_sword": "!variable.is_first_person && !variable.map_face_icon && '
               '!variable.is_paperdoll && (variable.mb_hold_sword ?? 0.0)"',
               '"controller.render.mb_player_sword": "!variable.is_first_person && !variable.map_face_icon && '
               '!variable.is_paperdoll && (variable.mb_hold_sword ?? 0.0) && !(variable.mb_hold_spear ?? 0.0)"')
    old_rc = ('"controller.render.mb_player_dagger": "!variable.is_first_person && !variable.map_face_icon && '
              '!variable.is_paperdoll && (variable.mb_hold_dagger ?? 0.0)"\n        },')
    new_rc = old_rc + ('\n        {\n          "controller.render.mb_player_spear": "!variable.is_first_person && !variable.map_face_icon'
                       ' && !variable.is_paperdoll && (variable.mb_hold_spear ?? 0.0)"\n        },')
    n += patch(p, '"controller.render.mb_player_spear"', old_rc, new_rc)
    # (1 ต.ค. ค่ำ) หอกไม่มีชุด 2: ถือหอก = ชักอาวุธตลอด และน้ำหนักชุดชักขึ้นเต็มทันที (ไม่ค่อย ๆ เฟดผ่านท่าเก็บ)
    n += patch(p, "v.mb_hold_sword && (v.mb_hold_spear ||",
               '"v.mb_drawn = v.mb_hold_sword && (q.life_time - v.mb_last_attack) < 4.0;"',
               '"v.mb_drawn = v.mb_hold_sword && (v.mb_hold_spear || (q.life_time - v.mb_last_attack) < 4.0);"')
    #   (4 ต.ค.) build_yume.py แก้หัวเป็น (v.mb_hold_spear || v.mb_hold_scythe) -> marker ส่วนที่เหมือนกันทั้งสองแบบ
    n += patch(p, ' ? 1.0 : (v.mb_blend_from + ((v.mb_drawn',
               '"v.mb_blend = v.mb_blend_from + ((v.mb_drawn ? 1.0 : 0.0) - v.mb_blend_from) * '
               'math.clamp((q.life_time - v.mb_switch_t) / 0.5, 0.0, 1.0);"',
               '"v.mb_blend = v.mb_hold_spear ? 1.0 : (v.mb_blend_from + ((v.mb_drawn ? 1.0 : 0.0) - v.mb_blend_from) * '
               'math.clamp((q.life_time - v.mb_switch_t) / 0.5, 0.0, 1.0));"')
    # ตัวคนตอนถือหอก (PHead ใต้ PBody2)
    n += patch(p, '"mb_player_body_spear": "geometry.mb_player_body_spear"',
               '"mb_player_spear": "geometry.mb_player_spear",',
               '"mb_player_spear": "geometry.mb_player_spear",\n        "mb_player_body_spear": "geometry.mb_player_body_spear",')
    say(f"  player.entity.json: แทรก/แก้ {n} จุด")


def _state_span(text, name):
    """ช่วงข้อความของ state หนึ่งใน mb_player_body (หาหัว state ที่ย่อหน้า 8 ช่อง แล้วนับวงเล็บแบบรู้จัก string)"""
    head = f'\n        "{name}": {{'
    i = text.find(head)
    if i < 0 or text.find(head, i + 1) >= 0:
        raise SystemExit(f"✘ ac: หาหัว state {name} ไม่เจอ/เจอซ้ำ")
    j = i + len(head) - 1
    depth, ins, esc = 0, False, False
    for k in range(j, len(text)):
        c = text[k]
        if ins:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                ins = False
            continue
        if c == '"':
            ins = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j, k + 1
    raise SystemExit(f"✘ ac: state {name} ปิดวงเล็บไม่ครบ")


def spear_clip_lengths():
    out = {}
    for kind in ("move", "attack", "skill"):
        p = SPEAR_FILES[kind]
        if p.exists():
            for k, c in (jsonc.load(str(p)).get("animations") or {}).items():
                if "Spear" in k:
                    out[k.replace(CLIP, "")] = clip_len(c)
    return out


def patch_ac(kmap):
    p = RP / "animation_controllers/mb_player_body.ac.json"
    text = p.read_text(encoding="utf-8")
    n = 0
    # (1 ต.ค. ค่ำ) หอกไม่มีชุด 2: ยืน/ว่ายน้ำ -> ท่าถืออาวุธตรง ๆ ไม่ผ่านท่าชัก (stand_draw / swim_draw)
    for st, dst, cond in (("stand", "stand_drawn", "stand_draw"), ("swim", "swim_drawn", "swim_draw"),
                          # ถอดหอกแล้วถือกลับระหว่างท่าเก็บ (sheathe) -> กลับท่าถืออาวุธตรง ๆ เหมือนกัน
                          ("stand_sheathe", "stand_drawn", "stand_draw"), ("swim_sheathe", "swim_drawn", "swim_draw")):
        a, b = _state_span(text, st)
        blk = text[a:b]
        mark = f'"{dst}": "v.mb_drawn && v.mb_hold_spear"'
        # (4 ต.ค.) build_yume.py แก้เป็น "v.mb_drawn && (v.mb_hold_spear || v.mb_hold_scythe)" — ถือว่ามีแล้ว
        if mark in blk or f'"{dst}": "v.mb_drawn && (v.mb_hold_spear' in blk:
            continue
        old = f'            {{\n              "{cond}": "v.mb_drawn"\n            }}'
        if blk.count(old) != 1:
            raise SystemExit(f"✘ ac: state {st} หา transition {cond} ไม่เจอ")
        blk = blk.replace(old, f'            {{\n              {mark}\n            }},\n' + old)
        text = text[:a] + blk + text[b:]
        n += 1
    # ช่องของคาตานะทุกช่อง -> แตกเป็น คาตานะ x (1 - หอก) + หอก ("<alias>_sp") x หอก  (รวมยังเท่าเดิม)
    pat = re.compile(r'(?P<ind>[ \t]*)\{\n(?P<inn>[ \t]*)"(?P<a>mb\.[A-Za-z0-9_]+)": "(?P<w>[^"]*)"\n(?P=ind)\}')

    def split(m):
        a, w, ind, inn = m.group("a"), m.group("w"), m.group("ind"), m.group("inn")
        if a not in kmap or "mb_hold_spear" in w:
            return m.group(0)
        return (f'{ind}{{\n{inn}"{a}": "({w}) * (1.0 - v.mb_hold_spear)"\n{ind}}},\n'
                f'{ind}{{\n{inn}"{a}_sp": "({w}) * v.mb_hold_spear"\n{ind}}}')
    before = text.count('_sp": "(')
    text = pat.sub(split, text)
    n += text.count('_sp": "(') - before
    # ถอดชุด S เดิม: บล็อก {"mb.X_s": "v.mb_w_s"} ทุกตัว + ความยาวที่เคยผูกหอกกับขวาน
    text, k = re.subn(r',\n[ \t]*\{\n[ \t]*"mb\.[A-Za-z0-9_]+_s": "v\.mb_w_s"\n[ \t]*\}', "", text)
    n += k
    k2 = text.count('"v.mb_len = (v.mb_hold_axe || v.mb_hold_spear) ?')
    text = text.replace('"v.mb_len = (v.mb_hold_axe || v.mb_hold_spear) ?', '"v.mb_len = v.mb_hold_axe ?')
    n += k2
    # state skill: ท่าสกิลหอก 3 ท่า (= คลิปคาตานะ) + ความยาว
    if "mb.skill_spear_1" not in text:
        old = '"mb.skill_katana_3": "v.mb_skill_cur == 9.0"\n            }'
        if text.count(old) != 1:
            raise SystemExit("✘ ac: หา mb.skill_katana_3 ไม่เจอ")
        ind = "            "
        text = text.replace(old, old + "".join(
            f',\n{ind}{{\n{ind}  "mb.skill_spear_{i + 1}": "v.mb_skill_cur == {v}.0"\n{ind}}}'
            for i, v in enumerate(SKILL_VARIANTS)))
        n += 1
    lens = spear_clip_lengths()
    skill_len = [lens.get(nm, d) for nm, d in zip(SKILL_CLIPS, SKILL_LEN)]   # ความยาวจริงของท่าสกิลหอก
    # (4 ต.ค.) แก้เฉพาะเลข 10-12 ในโซ่ (tools/ac_chain.py) — โซ่มีสกิลอาวุธอื่นต่อท้ายแล้ว (คาตานะ Yume 13-15 / เคียว 16-18)
    import ac_chain
    text, ch = ac_chain.patch_skill_lens(text, dict(zip(SKILL_VARIANTS, skill_len)))
    n += int(ch)
    p.write_text(text, encoding="utf-8")
    n += sync_spear_lengths(p, kmap, lens)
    say(f"  mb_player_body.ac.json: แก้ {n} จุด")


def sync_spear_lengths(p, kmap, lens):
    """ความยาว state ตอนถือหอก = ความยาวคลิปหอกจริง (ผู้ใช้ทำท่าใหม่ ความยาวเปลี่ยนได้)
    state ที่มีช่อง "<alias>_sp" + บรรทัด v.mb_len -> "v.mb_len = v.mb_hold_spear ? L : (<สูตรเดิม>);"  (L = คลิปหอกที่ยาวสุดใน state)"""
    targets = spear_targets(kmap)
    states = jsonc.load(str(p))["animation_controllers"]["controller.animation.mb_player_body"]["states"]
    text = p.read_text(encoding="utf-8")
    n = 0
    for name, st in states.items():
        sp = [next(iter(a)) for a in st.get("animations", []) if isinstance(a, dict) and next(iter(a)).endswith("_sp")]
        # state ท่าตี (attack_*) ใช้ตาราง attack_timing.json แทน (tools/apply_attack_timing.py) — ผู้ใช้ตั้งเวลาเองทีละท่า
        if not sp or name == "skill" or name.startswith("attack"):
            continue
        lines = [e for e in st.get("on_entry", []) if e.startswith("v.mb_len = ")]
        if not lines:
            continue
        L = max(lens.get(targets[a[:-3]], 0.0) for a in sp)
        if L <= 0:
            continue
        a, b = _state_span(text, name)
        blk = text[a:b]
        import ac_chain
        for line in lines:
            # (4 ต.ค.) แก้/เติมเฉพาะเลขของหอกในหัวโซ่ (ac_chain) — เคียว Yume เติม v.mb_hold_scythe ไว้หัวโซ่เดียวกัน
            expr, ch = ac_chain.set_hold_len(line[len("v.mb_len = "):-1], "v.mb_hold_spear", L)
            if not ch:
                continue
            new = f"v.mb_len = {expr};"
            if blk.count(json.dumps(line)) != 1:
                raise SystemExit(f"✘ ac: state {name} หาบรรทัด mb_len ไม่เจอ")
            blk = blk.replace(json.dumps(line), json.dumps(new))
            n += 1
        text = text[:a] + blk + text[b:]
    p.write_text(text, encoding="utf-8")
    return n


def patch_rc():
    p = RP / "render_controllers/mb_player.rc.json"
    old = '"controller.render.mb_axe_loc": {'
    new = ('"controller.render.mb_player_spear": {\n      "geometry": "Geometry.mb_player_spear",\n'
           '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
           '      "textures": [ "Texture.mb_spear" ],\n      "is_hurt_color": {}\n    },\n    ' + old)
    if patch(p, "controller.render.mb_player_spear", old, new):
        say("  mb_player.rc.json: + controller.render.mb_player_spear")
    # (1 ต.ค. ค่ำ) ถือหอก = ตัวคนแบบหัวใต้ PBody2 — ทั้งตัวที่วาด และโครงตัวแรก (ที่หมวกเกราะ/ของบนหัวเกาะ)
    body_sel = "((variable.mb_hold_spear ?? 0.0) ? Geometry.mb_player_body_spear : Geometry.mb_player_body)"
    a = patch(p, "Geometry.vanilla_body : ((variable.mb_hold_spear",
              '"geometry": "(variable.is_first_person || variable.is_paperdoll) ? Geometry.vanilla_body : Geometry.mb_player_body",',
              f'"geometry": "(variable.is_first_person || variable.is_paperdoll) ? Geometry.vanilla_body : {body_sel}",')
    b = patch(p, f'"geometry": "{body_sel}"',
              '"controller.render.mb_player_body": {\n      "geometry": "Geometry.mb_player_body",',
              f'"controller.render.mb_player_body": {{\n      "geometry": "{body_sel}",')
    if a or b:
        say("  mb_player.rc.json: ถือหอก -> Geometry.mb_player_body_spear (หัวใต้ PBody2)")


def build_attachable():
    att = {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": ITEM,
                "item": {ITEM: "query.owner_identifier == 'minecraft:player'"},
                "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
                "textures": {"default": "textures/attachables/dark_spear", "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": "geometry.mb_spear_attach"},
                "animations": {"invis": "animation.mb.spear_invis"},
                "scripts": {"animate": [
                    # มือหลัก = ตัวละครวาด geometry.mb_player_spear เอง / มุมมองที่ 1 ปิดทั้งหมด (กติกาเดียวกับอาวุธอื่น)
                    {"invis": "q.is_invisible || c.item_slot == 'main_hand' || c.is_first_person"}
                ]},
                "render_controllers": ["controller.render.mb_weapon"],
            }
        },
    }
    jdump(RP / "attachables/mb_dark_spear.json", att,
          ["สร้างโดย tools/build_dark_spear.py — Dark Spear: มือหลักไม่วาด (ตัวละครวาดเอง) / มือซ้าย = สะพายหลัง",
           "โมเดลสะพายหลัง geometry.mb_spear_attach = ไฟล์ที่ผู้ใช้แก้เอง (สคริปต์ไม่ทับ)"])
    holds = {"format_version": "1.8.0", "animations": {
        "animation.mb.spear_invis": {"loop": True, "bones": {"spear-offhand": {"scale": 0}}}}}
    jdump(RP / "animations/mb_spear_holds.animation.json", holds,
          ["สร้างโดย tools/build_dark_spear.py — ซ่อนหอกสะพายหลังตอนถือมือหลัก/มุมมองที่ 1"])
    say("  attachable: attachables/mb_dark_spear.json + animations/mb_spear_holds.animation.json")


def patch_rp_lists():
    p = RP / "textures/item_texture.json"
    t = p.read_text(encoding="utf-8")
    if '"dark_spear"' not in t:
        old = '"dagger-epicfight": { "textures": "textures/items/dagger-epicfight" }'
        if t.count(old) == 1:
            t = t.replace(old, old + ',\n    "dark_spear": { "textures": "textures/items/dark_spear" }')
        else:
            d = jsonc.load(str(p))
            d["texture_data"]["dark_spear"] = {"textures": "textures/items/dark_spear"}
            t = json.dumps(d, ensure_ascii=False, indent=2)
        p.write_text(t, encoding="utf-8")
        say("  item_texture.json: + dark_spear")
    p = RP / "sounds/sound_definitions.json"
    d = jsonc.load(str(p))
    defs = d.setdefault("sound_definitions", {})
    changed = False
    for sid, (_src, dst, vol) in SOUNDS.items():
        want = {"category": "player", "sounds": [{"name": _pp.ref_sound("sounds/mb/" + dst[:-4]), "volume": vol, "load_on_low_memory": True}]}
        if defs.get(sid) != want:
            defs[sid] = want
            changed = True
    if changed:
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        say(f"  sound_definitions.json: {', '.join(SOUNDS)}")


# ═════════════════════════════ 4. BP ═════════════════════════════

def build_bp():
    item = {
        "format_version": "1.20.60",
        "minecraft:item": {
            "description": {"identifier": ITEM, "menu_category": {"category": "equipment", "group": "itemGroup.name.sword"}},
            "components": {
                "minecraft:icon": "dark_spear",
                "minecraft:display_name": {"value": "Dark Spear"},
                "minecraft:can_destroy_in_creative": False,
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
                "minecraft:damage": 10,
                "minecraft:enchantable": {"value": 14, "slot": "sword"},
                "minecraft:allow_off_hand": True,
                "minecraft:use_modifiers": {"use_duration": 99999, "movement_modifier": 1},
                "minecraft:food": {"can_always_eat": True},
            },
        },
    }
    jdump(BP / "items/dark_spear.json", item,
          ["สร้างโดย tools/build_dark_spear.py — Dark Spear (ทวน) ดาเมจ 10 ต่อการตี 1 ครั้ง",
           "use_modifiers + food = ปุ่ม 'กดค้าง' ของสกิล 2 (q.is_using_item) — ต้องมีสองตัวนี้ (ดู axe.json)"])
    say("  BP/items/dark_spear.json")

    p = BP / "entities/player.json"
    if patch(p, '"range": [ 0, 12 ]', '"mb:skill": { "type": "int", "range": [ 0, 9 ]', '"mb:skill": { "type": "int", "range": [ 0, 12 ]'):
        say("  BP player.json: mb:skill 0-9 -> 0-12 (หอก 10-12)")

    p = BP / "animation_controllers/mb_input.ac.json"
    q = "q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dark_spear')"
    old_t = ('{ "kat_2": "q.is_item_name_any(\'slot.weapon.mainhand\', 0, \'mb:onimaru_kunitsuna\') && q.is_sneaking && q.is_using_item" }')
    new_t = (old_t + ",\n\n"
             f'            {{ "spr_1": "{q} && q.is_sneaking && (variable.attack_time ?? 0.0) > 0.0" }},\n'
             f'            {{ "spr_3": "{q} && q.is_sneaking && q.is_jumping" }},\n'
             f'            {{ "spr_2": "{q} && q.is_sneaking && q.is_using_item" }}')
    a = patch(p, '"spr_1"', old_t, new_t)
    old_s = ('"kat_3": {\n          "on_entry": [ "/tag @s add mbc_katana3" ],\n'
             '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
    new_s = (old_s + ',\n\n        // ---- Dark Spear (tools/build_dark_spear.py) ----\n'
             '        "spr_1": {\n          "on_entry": [ "/tag @s add mbc_spear1" ],\n'
             '          "transitions": [ { "default": "(variable.attack_time ?? 0.0) <= 0.0" } ]\n        },\n'
             '        "spr_2": {\n          "on_entry": [ "/tag @s add mbc_spear2" ],\n'
             '          "transitions": [ { "default": "!q.is_using_item" } ]\n        },\n'
             '        "spr_3": {\n          "on_entry": [ "/tag @s add mbc_spear3" ],\n'
             '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
    b = patch(p, 'add mbc_spear1"', old_s, new_s)
    if a or b:
        say("  mb_input.ac.json: + spr_1..3 -> tag mbc_spear1..3")

    p = BP / "scripts/main.js"
    if patch(p, '"./skills/skill_spear"', 'import "./skills/skill_katana";',
             'import "./skills/skill_katana";\nimport "./skills/skill_spear";    // Dark Spear: สกิล 3 ตัว + บัพตอนถือ (30 ก.ย.)'):
        say("  main.js: + import ./skill_spear")

    p = BP / "scripts/offhand_guard.js"
    if patch(p, '"mb:dark_spear"', 'const BACK_OK = new Set(["mb:onimaru_kunitsuna", "mb:axe", "mb:dagger"]);',
             'const BACK_OK = new Set(["mb:onimaru_kunitsuna", "mb:axe", "mb:dagger", "mb:dark_spear"]);'):
        say("  offhand_guard.js: หอกใส่มือซ้ายได้ (สะพายหลัง)")

    p = BP / "scripts/lore.js"
    old = '            { id: "dagger3", name: "อัลติ — ระบำเงา", how: "Sneak + Jump", note: "กวาดเป็นหมู่ 12 บล็อก ขยับไม่ได้" },\n        ],\n    }],'
    new = old + '''
    ["mb:dark_spear", {
        color: "§5",
        title: "Dark Spear",
        skills: [
            { id: "spear1", name: "คลื่นอเวจี", how: "Sneak + Click", note: "คลื่นม่วงดำ 5 ลูก ไกล 12 บล็อก กว้าง 7 ดาเมจ 20" },
            { id: "spear2", name: "ตาข่ายเงาดาบ", how: "Sneak + Hold", note: "รอยดาบกว้าง 10 บล็อก ดาเมจ 10 x 5 รอบ" },
            { id: "spear3", name: "อัลติ — อสนีอเวจี", how: "Sneak + Jump", note: "สายฟ้าม่วงไกล 10 บล็อก ดาเมจ 100" },
        ],
    }],'''
    if patch(p, '"mb:dark_spear"', old, new):
        say("  lore.js: + Dark Spear")


def main():
    say(f"แพ็ก: {PACK}")
    build_geometry()
    build_assets()
    build_attachable()
    kmap = katana_aliases()
    build_spear_clips(kmap)
    patch_entity(kmap)
    patch_ac(kmap)
    patch_rc()
    patch_rp_lists()
    build_bp()
    say("เสร็จ")


if __name__ == "__main__":
    main()

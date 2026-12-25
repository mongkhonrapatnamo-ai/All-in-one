# -*- coding: utf-8 -*-
"""
build_yume.py — อาวุธ 2 ชิ้นของ Yume Shirokane เข้าแพ็ก EpicFight - YKatana - Scythe  (4 ต.ค. 2026)
==========================================================================================
ผู้ใช้ (4 ต.ค.): "เป็นสองอาวุธ ของ Yume Shirokane มีแค่อนิเมชั่น ทำมาให้หน่อย / ใน zip มีสกิล กับอนิเมชั่น จัดมาให้หน่อย
  ทั้งสองอันเลย จะทำอนิเมชั่น ทั้งสกิล กับอนิเมชั่น ทั้งหมดเลย / ใน zip มันเป็น katana อีกอัน ก็ใช้อนิเมชั่นอันเดียวกันได้
  แต่คนละโมเดล ขนาดอันเดียวกันเลย" + "ทำเป็น bbmodel มาเลยนะทั้งสองอัน"
  ตอบคำถาม: คาตานะใช้ท่าเดียวกับคาตานะเดิม (Onimaru) / สกิลใน docx ให้คาตานะอย่างเดียว / ลงแพ็ก Dark Spear

  1) คาตานะ Yume  mb:yume_katana  = คาตานะเดิมทุกอย่าง (ท่า/ชัก-เก็บ/คอมโบ/เสียงฟัน) ต่างแค่โมเดล + สกิลของตัวเอง
       v.mb_hold_sword นับรวม / v.mb_hold_ykatana ใช้เลือกโมเดล (geometry.mb_player_ykatana) + มือซ้าย mb_ykatana_back
       สกิล mb:skill 13/14/15 = Skill-YKatana-1..3 (ท่าตั้งต้น = สำเนาสกิลคาตานะ — ผู้ใช้ทำท่าเองใน ykatana-model.bbmodel)
       ตัวเลขสกิล (docx "อันใหม่") อยู่ใน BP/scripts/skill_ykatana.js -> CFG
  2) เคียว Yume Shirokane  mb:yume_shirokane  = แบบหอก: ชุดท่าของตัวเอง ถืออาวุธตลอด (ไม่มีชุด 2 / ชัก-เก็บ)
       v.mb_hold_sword นับรวม / v.mb_hold_scythe -> ทุกช่องคาตานะในตัวคุมท่ามีคู่ "<alias>_sc" (แบบ _sp ของหอก)
       ท่าตั้งต้น = สำเนาท่าหอก (*-Spear-* -> *-Scythe-*) ไฟล์ Scythe-Move / Scythe-Attack + Skill-Scythe-1..3 ในไฟล์สกิลรวม
       ยังไม่มีสกิลจริง: mb:skill 16/17/18 เล่นแค่ท่า (BP/scripts/skill_scythe.js) ไว้ดูท่าในเกม
       ผู้ใช้ทำท่าเองใน scythe-model.bbmodel (tools/build_yume_rigs.py) -> Save All -> รันไฟล์นี้ซ้ำ (ปรับความยาว state ตามคลิป)

(5 ต.ค.) ผู้ใช้: "จัดตำแหน่งของดาบกับเคียวที่เพิ่มไปใหม่แล้ว แล้วก็ทำอนิเมชั่นเชื่อม ... ykatana จะใช้อนิเมชั่นเดียวกันกับของ katana
  อันแรกเลย แค่ไม่มีชุดสอง ... แยกโฟลเดอร์เป็น YKatana - Scythe เป็นเหมือน backup ไว้"
  -> แพ็กทำงานย้ายเป็น "EpicFight - YKatana - Scythe" (สำเนา Dark Spear 5 ต.ค. — แพ็ก Dark Spear เก็บไว้เป็น backup ไม่แตะแล้ว)
  1) คาตานะ Yume มีชุดท่าของตัวเองแบบหอก/เคียว (ถืออาวุธตลอด ไม่มีชุด 2): ไฟล์ YKatana-EpicFight / YKatana-Nomal-Attack-EpicFight
     (ผู้ใช้คัดลอกจาก 1-EpicFight / 1-Nomal-Attack เอง) ชื่อคลิป Stand-YKatana / Normal-Attack-YKatana-1 ... ช่อง "<alias>_yk"
  2) เคียว: ผู้ใช้เปลี่ยนชื่อคลิป Stand-Scythe-1 -> Stand-Scythe (ตัด -1) + ทำท่าใหม่ทั้งชุด / ลบท่าสกิลเคียว -> ถอดช่องสกิลเคียว (16-18) ออก
  3) ตำแหน่งอาวุธในมือ = ตาม rig ที่ผู้ใช้จัด (place_from_rigs: เมช bone/bone2 + pivot/rotation ของ bone3/bone/bone2)

รันซ้ำได้: ไฟล์กลางแก้แบบแทนข้อความเป็นจุด ๆ (มีคอมเมนต์ + ผู้ใช้แก้มือ) / คลิปที่มีอยู่แล้ว (ผู้ใช้แก้) ไม่แตะ
สำรองไฟล์ที่จะแก้ไว้ที่ _backup/yume_<เวลา>/ ทุกครั้ง
ที่มา (อ่านอย่างเดียว): yume + prompt/ (zip ของผู้ใช้) / E:\\Project moon\\Addon general\\Yume Shirokane
"""
import base64
import copy
import io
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
import yume_models as ym  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
ANIM = RP / "animations"
PROMPT = ym.PROMPT
CLIP = "animation.player_Epic_Fight."

KATANA = "mb:yume_katana"
SCYTHE = "mb:yume_shirokane"
YK_VARIANTS = (13, 14, 15)
YK_SKILLS = ("Skill-YKatana-1", "Skill-YKatana-2", "Skill-YKatana-3")
# (5 ต.ค.) เคียวไม่มีสกิล (ผู้ใช้ลบท่า Skill-Scythe-1..3) — เลขเดิมไว้ถอดของที่ใส่ไปแล้วออก (remove_scythe_skills)
OLD_SC_VARIANTS = (16, 17, 18)
OLD_SC_SKILLS = ("Skill-Scythe-1", "Skill-Scythe-2", "Skill-Scythe-3")
# ท่าสกิลตั้งต้น (ผู้ใช้จะทำใหม่): คาตานะ Yume = สำเนาสกิลคาตานะ ยืดความยาวให้พอดีจังหวะใน skill_ykatana.js
#   (คลิปยาวกว่าคีย์สุดท้าย = ค้างท่าสุดท้ายรอ)
YK_SKILL_SRC = (("Skill-Katana-1", 2.1), ("Skill-Katana-2", 3.0), ("Skill-Katana-3", 5.5))
SCYTHE_FILES = {"move": ANIM / "Scythe-Move-EpicFight.animation.json",
                "attack": ANIM / "Scythe-Attack-EpicFight.animation.json"}
# (5 ต.ค.) ชุดท่าคาตานะ Yume = สำเนาชุด 1 ของคาตานะเดิม (ชื่อไฟล์ตามที่ผู้ใช้คัดลอกเอง)
#   ผู้ใช้เปลี่ยนชื่อไฟล์ท่าเดินเอง (5 ต.ค. บ่าย) YKatana-EpicFight -> YKatana-Move-EpicFight
YK_FILES = {"move": ANIM / "YKatana-Move-EpicFight.animation.json",
            "attack": ANIM / "YKatana-Nomal-Attack-EpicFight.animation.json"}
KATANA1_FILES = {"move": ANIM / "1-EpicFight.animation.json",
                 "attack": ANIM / "1-Nomal-Attack-EpicFight.animation.json"}
# rig ของผู้ใช้ (ตำแหน่งอาวุธในมือ): ในโฟลเดอร์แพ็กก่อน / ไม่มีใช้ของเดิมที่โฟลเดอร์ Epic Fight (rig 4 ต.ค. ที่ผู้ใช้จัดตำแหน่ง 5 ต.ค.)
RIG_FILES = {"ykatana": (PACK / "ykatana-model.bbmodel", WORK / "ykatana-model.bbmodel"),
             "scythe": (PACK / "scythe-model.bbmodel", WORK / "scythe-model.bbmodel")}
SPEAR_FILES = {"move": ANIM / "Spear-Move-EpicFight.animation.json",
               "attack": ANIM / "Spear-Attack-EpicFight.animation.json"}
SKILL_FILE = ANIM / "Skill-EpicFight.animation.json"

SOUNDS = {   # ไฟล์ใน yume + prompt -> Sound/yume/ (ต้นทางของ tools/build_fx.py)
    "yk_s1.ogg": "สกิล1/1moon.ogg",
    "yk_s2.ogg": "สกิล 2/2.ogg",
    "yk_s3.ogg": "อันติ/อันติ.ogg",
}
PARTICLE_ZIPS = ["สกิล1/1_pack.zip", "สกิล 2/2_pack.zip", "อันติ/อันติ_pack.zip"]

log = []


def say(msg):
    log.append(msg)
    print(msg)


KEPT = []          # ไฟล์ที่ผู้ใช้แก้แล้ว (ไม่ทับ) — สรุปท้ายรอบ


def jdump(path, data, header=None):
    """เขียนไฟล์ที่สคริปต์สร้าง / (5 ต.ค.) มีไฟล์อยู่แล้วแต่ไม่มีหัว 'สร้างโดย tools/build_yume.py' = ผู้ใช้แก้/export เอง -> ไม่ทับ"""
    if header and keep_user_file(path):
        KEPT.append(path.relative_to(PACK).as_posix())
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if header:
        text = "".join(f"// {h}\n" for h in header) + text
    path.write_text(text + "\n", encoding="utf-8")
    return True


def write_ours(path, data, last=None):
    """ไฟล์จากต้นทาง (zip / bbmodel): ไม่มี = เขียน / เท่าเดิม = ข้าม / ต่าง = ผู้ใช้แก้แล้ว -> ไม่ทับ (เว้นแต่ last = ของรุ่นก่อนเป๊ะ)"""
    if path.exists():
        cur = path.read_bytes()
        if cur == data:
            return True
        if last is None or cur != last:
            KEPT.append(path.relative_to(PACK).as_posix())
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def patch(path, marker, old, new, count=1):
    """แทรกข้อความครั้งเดียว: มี marker แล้ว = ข้าม / หา old ไม่เจอหรือเจอเกิน = หยุด"""
    text = path.read_text(encoding="utf-8")
    if marker and marker in text:
        return False
    n = text.count(old)
    if n != count:
        raise SystemExit(f"✘ {path.name}: หา «{old[:80]}» เจอ {n} ครั้ง (ต้อง {count}) — ไม่แก้ ดูไฟล์ก่อน")
    path.write_text(text.replace(old, new), encoding="utf-8")
    return True


BACKUP = None


def backup(*paths):
    global BACKUP
    if BACKUP is None:
        BACKUP = WORK / "_backup" / f"yume_{time.strftime('%Y%m%d-%H%M%S')}"
    for p in paths:
        if p.exists():
            dst = BACKUP / p.relative_to(PACK)
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dst)


# ═════════════════════════════ 1. ไฟล์ภาพ / เสียง / พาร์ทิเคิล ═════════════════════════════

def bb_texture(bb_path):
    d = json.loads(Path(bb_path).read_text(encoding="utf-8-sig"))
    return base64.b64decode(d["textures"][0]["source"].split(",", 1)[1])


# (4 ต.ค.) ปรับพาร์ทิเคิลจาก zip ให้ตรงตัวเลขสกิล "อันใหม่" (ต้นฉบับใน yume + prompt ไม่แตะ)
#   tenman_* (ท่าที่ 2): ทำมาตอนระยะ 15 (โจทย์เดิม) -> โจทย์ใหม่ระยะ 20: วงขยายเร็วขึ้น 21 -> 28/วิ ถึง 20 ในเวลาเดิม / ประกายรอบวง 13 -> 17.5
#   rakugetsu_haze/petals/orbit (อัลติ): emitter อยู่ 20 วิ ตรงจุดที่ปล่อย (ไม่ตามตัว — สคริปต์ปล่อยได้ที่จุดเดียว)
#     -> อยู่เท่าท่าอัลติ (CFG.s3.animLen 5.5 ใน skill_ykatana.js) ไม่ค้างกลางทุ่งหลังวิ่งออกไปแล้ว
#   (7 ต.ค.) ผู้ใช้: "ปรับ particle ของสกิล 1 ของ Ykatana ให้น้อยลงหน่อย ให้มันไม่แล็ค เพราะมันปล่อยมาเยอะมาก"
#     yakkyo_* (ท่า 7) ทั้งชุดค้างพร้อมกัน ~550 ชิ้น (แฉกละ ~52 x 5 แฉก แผ่นใหญ่สุด 2.5x8.6 บล็อก ซ้อนกัน) -> ~240 ชิ้น
#     แฉก 90 -> 35/วิ ต่อแฉก (ยังต่อกันเป็นเส้น ห่าง ~0.8 บล็อกตอนแผ่ 28 บล็อก/วิ) / เศษ 300 -> 110 / หมอก 130 -> 45 / พระจันทร์ 95 -> 45
PARTICLE_PATCH = {
    "shadow:yakkyo_spikes": [('"spawn_rate": "variable.has_lane ? 90 : 430",\n\t\t\t\t"max_particles": 230',
                              '"spawn_rate": "variable.has_lane ? 35 : 170",\n\t\t\t\t"max_particles": 90')],
    "shadow:yakkyo_shards": [('"spawn_rate": 300,\n\t\t\t\t"max_particles": 140', '"spawn_rate": 110,\n\t\t\t\t"max_particles": 60')],
    "shadow:yakkyo_haze": [('"spawn_rate": 130,\n\t\t\t\t"max_particles": 80', '"spawn_rate": 45,\n\t\t\t\t"max_particles": 30')],
    "shadow:yakkyo_moons": [('"spawn_rate": 95,\n\t\t\t\t"max_particles": 56', '"spawn_rate": 45,\n\t\t\t\t"max_particles": 28')],
    "shadow:tenman_wave": [('"radius": "math.clamp(variable.emitter_age * 21.0, 0.6, 15.0)"',
                            '"radius": "math.clamp(variable.emitter_age * 28.0, 0.6, 20.0)"')],
    "shadow:tenman_embers": [('"radius": 13', '"radius": 17.5')],
    "shadow:rakugetsu_haze": [('"active_time": 20', '"active_time": 5.5')],
    "shadow:rakugetsu_petals": [('"active_time": 20', '"active_time": 5.5')],
    "shadow:rakugetsu_orbit": [('"active_time": 20', '"active_time": 5.5')],
}
PATCH_7OCT = {"shadow:yakkyo_spikes", "shadow:yakkyo_shards", "shadow:yakkyo_haze", "shadow:yakkyo_moons"}   # ไฟล์ในแพ็กรุ่นก่อนปรับ = ทับได้


def build_assets():
    tex = RP / "textures"
    (tex / "attachables").mkdir(parents=True, exist_ok=True)
    write_ours(tex / "attachables/yume_katana.png", bb_texture(ym.KATANA_BB))
    write_ours(tex / "attachables/yume_shirokane.png", Path(ym.SCYTHE_TEX).read_bytes())
    write_ours(tex / "items/yume_shirokane.png", Path(ym.SCYTHE_ICON).read_bytes())
    icon = tex / "items/yume_katana.png"
    if not icon.exists():
        make_katana_icon(icon)
    say("  ลาย: attachables/yume_katana.png (จาก bbmodel) / yume_shirokane.png  ไอคอน: items/yume_katana.png / yume_shirokane.png")

    snd = WORK / "Sound" / "yume"
    snd.mkdir(parents=True, exist_ok=True)
    for dst, src in SOUNDS.items():
        shutil.copy2(PROMPT / src, snd / dst)
    say(f"  เสียงสกิล {len(SOUNDS)} ไฟล์ -> Sound/yume/ (build_fx.py แปลง/คัดลอกลง RP/sounds/mb)")

    existing = {}
    for p in (RP / "particles").glob("*.json"):
        try:
            existing[jsonc.load(str(p))["particle_effect"]["description"]["identifier"]] = p.name
        except Exception:
            pass
    got, patched = [], 0
    for z in PARTICLE_ZIPS:
        with zipfile.ZipFile(PROMPT / z) as zz:
            for info in zz.infolist():
                name = info.filename.replace("\\", "/")
                if name.endswith("/") or not (name.startswith("particles/") or name.startswith("textures/particle/")):
                    continue
                data = zz.read(info)
                dst = RP / name
                last = None
                if name.startswith("particles/"):
                    text = data.decode("utf-8-sig")
                    pid = json.loads(text)["particle_effect"]["description"]["identifier"]
                    if pid in existing and existing[pid] != dst.name:
                        raise SystemExit(f"✘ particle id ชนกับของเดิม: {pid} ({existing[pid]})")
                    for old, new in PARTICLE_PATCH.get(pid, []):
                        if text.count(old) != 1:
                            raise SystemExit(f"✘ {pid}: หา «{old}» ไม่เจอ — ไฟล์ใน zip เปลี่ยนไป")
                        text = text.replace(old, new)
                        patched += 1
                    json.loads(text)
                    if pid in PATCH_7OCT:        # ไฟล์ในแพ็กยังเป็นรุ่นก่อนปรับ 7 ต.ค. (ไม่มีใครแก้) -> ทับได้
                        last = data.decode("utf-8-sig").encode("utf-8")
                    data = text.encode("utf-8")
                    got.append(pid)
                elif dst.exists() and dst.read_bytes() != data and not dst.name.startswith(("yakkyo_", "tenman_", "rakugetsu_")):
                    raise SystemExit(f"✘ ไฟล์ลายชนกับของเดิม: {name}")
                write_ours(dst, data, last)      # ผู้ใช้แก้ particle/ลายเองแล้ว = ไม่ทับ
    say(f"  พาร์ทิเคิล {len(got)} ตัว (ปรับให้ตรงโจทย์ใหม่ {patched} จุด): {', '.join(sorted(got))}")


def make_katana_icon(path):
    """ไอคอนคาตานะ Yume (zip ไม่มีไอคอนมา) — วาดจากโมเดลด้วย geo_render ของโปรแกรมตู้ ครั้งเดียว (มีแล้วไม่ทับ)"""
    sys.path.insert(0, r"E:\Auto Clothes\Auto Clothes - V2\tools")
    try:
        import geo_render as gr
        from PIL import Image
    except Exception as e:
        raise SystemExit(f"✘ วาดไอคอนคาตานะไม่ได้ ({e}) — ใส่รูปเองที่ {path}")
    # (7 ต.ค.) ผู้ใช้: "ปรับ UV กับไอเท็มของดาบ Ykatana" — รุ่นแรกวาดใบกับฝักแยกกันเป็นเส้นดำบาง 2 เส้น (ลายดาบดำ) + ครอปไม่จัตุรัส
    #   -> ดาบอยู่ในฝัก (โผล่แค่ด้าม) เฉียง 45° เต็มกรอบ 64x64 + ขอบสว่าง 1 px ให้เห็นบนพื้นช่องเก็บของ
    km = ym.katana_meshes()
    S = km["sheath"]["positions"]
    B = km["blade"]["positions"]
    s_lo, s_hi = ym.box(S)
    b_lo, b_hi = ym.box(B)
    guard = b_hi[1] - (s_hi[1] - s_lo[1])                  # ใบจากกระบังถึงปลาย = ยาวเท่าฝัก
    d = [(s_lo[0] + s_hi[0]) / 2 - (b_lo[0] + b_hi[0]) / 2, s_lo[1] - guard, (s_lo[2] + s_hi[2]) / 2 - (b_lo[2] + b_hi[2]) / 2]
    blade_in = ym.map_mesh(km["blade"], lambda p: [p[0] + d[0], p[1] + d[1], p[2] + d[2]])
    #   ดาบยาว:กว้าง ~20:1 -> ที่ 64 px ฝักกว้างแค่ 2 px -> ไอคอนอย่างเดียว ขยายหน้าตัด (x, z) 2.2 เท่ารอบแกนฝัก
    cx, cz = (s_lo[0] + s_hi[0]) / 2, (s_lo[2] + s_hi[2]) / 2
    fat = lambda pm: ym.map_mesh(pm, lambda p: [cx + (p[0] - cx) * 2.2, p[1], cz + (p[2] - cz) * 2.2])   # noqa: E731
    blade_in, sheath = fat(blade_in), fat(km["sheath"])
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.icon", "texture_width": 64, "texture_height": 64},
        "bones": [{"name": "b", "pivot": [0, 0, 0], "rotation": [0, 0, -45], "poly_mesh": blade_in},
                  {"name": "s", "pivot": [0, 0, 0], "rotation": [0, 0, -45], "poly_mesh": sheath}]}]}
    tmp = WORK / "_backup" / "_yume_icon.geo.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(geo), encoding="utf-8")
    try:
        img = Image.open(io.BytesIO(bb_texture(ym.KATANA_BB))).convert("RGBA")
        art = gr.render_icon(gr.load_model(str(tmp)), img, size=256, yaw=0.0, pitch=0.0)
    finally:
        tmp.unlink()
    from PIL import ImageFilter
    k = 58 / max(art.size)
    art = art.resize((max(1, round(art.width * k)), max(1, round(art.height * k))), Image.LANCZOS)
    icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    icon.paste(art, ((64 - art.width) // 2, (64 - art.height) // 2), art)
    a = icon.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    ring = a.filter(ImageFilter.MaxFilter(3))
    edge = Image.new("RGBA", icon.size, (190, 235, 255, 255))
    out = Image.new("RGBA", icon.size, (0, 0, 0, 0))
    out.paste(edge, (0, 0), ring)
    out.alpha_composite(icon)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


# ═════════════════════════════ 2. โมเดล ═════════════════════════════

def build_geometry():
    """(5 ต.ค.) ไฟล์โมเดลที่ไม่มีหัว 'สร้างโดย tools/build_yume.py' = ผู้ใช้แก้/export จาก Blockbench เอง -> ไม่ทับทุกไฟล์
    (เคยทับ mb_ykatana_back ที่ผู้ใช้ย้ายตำแหน่งสะพายไว้ 5 ต.ค. — คืนจาก .mcaddon 18:16 แล้ว)"""
    kept = [n for n in ("mb_player_ykatana", "mb_ykatana_back", "mb_player_scythe", "mb_scythe_attach")
            if keep_user_file(RP / f"models/entity/{n}.geo.json")]
    sword = jsonc.load(str(ym.SWORD_GEO))["minecraft:geometry"][0]
    km = ym.katana_meshes()
    g = copy.deepcopy(sword)
    g["description"] = dict(g["description"], identifier="geometry.mb_player_ykatana", texture_width=64, texture_height=64)
    for b in g["bones"]:
        if b["name"] == "bone":
            b.pop("cubes", None)
            b["poly_mesh"] = km["blade"]
        elif b["name"] == "bone2":
            b.pop("cubes", None)
            b["poly_mesh"] = km["sheath"]
    if "mb_player_ykatana" not in kept:
        jdump(RP / "models/entity/mb_player_ykatana.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [g]},
              ["สร้างโดย tools/build_yume.py — geometry.mb_player_ykatana = โครงเดียวกับ geometry.mb_player_sword (คาตานะเดิม)",
               f"bone = ใบ+ด้าม / bone2 = ฝัก จาก nolin_kdz.bbmodel (zip 4 ต.ค.) ย่อ x{km['scale']:.4f} ให้ยาวเท่าคาตานะเดิม — tools/yume_models.py",
               "ตำแหน่งในมือ = ตาม rig (place_from_rigs) / แก้ไฟล์นี้เองได้: ลบบรรทัด 'สร้างโดย' ออก -> สคริปต์จะไม่เขียนทับ"])
    kb, _errs = ym.katana_back_meshes(km)
    back = jsonc.load(str(ym.KATANA_BACK_GEO))["minecraft:geometry"][0]
    bk = copy.deepcopy(back)
    bk["description"] = dict(bk["description"], identifier="geometry.mb_ykatana_back", texture_width=64, texture_height=64)
    for b in bk["bones"]:
        if b["name"] == "katana-offhand-2":
            b["poly_mesh"] = kb["blade"]
        elif b["name"] == "katana-offhand-1":
            b["poly_mesh"] = kb["sheath"]
    if "mb_ykatana_back" not in kept:
        jdump(RP / "models/entity/mb_ykatana_back.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [bk]},
              ["สร้างโดย tools/build_yume.py — คาตานะ Yume ตอนใส่มือซ้าย (สะพาย) = โครง/ชื่อ bone เดียวกับ mb_katana_back.geo.json",
               "เมชย้ายแบบเดียวกับที่ mb_katana_back ย้ายคาตานะเดิม (หมุน/เลื่อน/ย่อ จากจุดคู่กัน) -> ใช้ท่า katana-t-off-hand ได้เลย"])
    sm = ym.scythe_meshes()
    s = copy.deepcopy(sword)
    w, h = sm["tex_size"]
    s["description"] = dict(s["description"], identifier="geometry.mb_player_scythe", texture_width=w, texture_height=h)
    for b in s["bones"]:
        if b["name"] == "bone":
            b.pop("cubes", None)
            b["poly_mesh"] = sm["hand"]
        elif b["name"] == "bone2":                  # ไม่มีฝัก — เหลือ bone เปล่าให้ท่าคีย์ได้เหมือนเดิม
            b.pop("cubes", None)
            b.pop("poly_mesh", None)
    if "mb_player_scythe" not in kept:
        jdump(RP / "models/entity/mb_player_scythe.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [s]},
              ["สร้างโดย tools/build_yume.py — geometry.mb_player_scythe = โครงคาตานะ (แบบหอก): bone3 -> bone = เคียว Yume Shirokane / bone2 ว่าง",
               "เมชจาก Yume Shirokane/m_mamoji.bbmodel ตำแหน่งเทียบมือเท่าแอดออนต้นทาง (หมุนกลับหน้า) — tools/yume_models.py"])
    bb = sm["back_bone"]
    note = f"  (ไฟล์ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(kept)})" if kept else ""
    if "mb_scythe_attach" in kept:
        say(f"  โมเดล: mb_player_ykatana (x{km['scale']:.3f}) / mb_ykatana_back / mb_player_scythe{note}")
        return
    att = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_scythe_attach", "texture_width": w, "texture_height": h,
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "scythe-offhand", "pivot": bb["pivot"], "rotation": bb["rotation"], "binding": bb["binding"],
                   "poly_mesh": sm["back"]}]}]}
    jdump(RP / "models/entity/mb_scythe_attach.geo.json", att,
          ["สร้างโดย tools/build_yume.py — เคียวสะพายหลัง (ใส่มือซ้าย) วางแบบหอก mb_spear_attach (pivot/rotation/binding เดียวกัน)",
           "ปรับตำแหน่งเองได้: แก้ไฟล์นี้แล้วลบบรรทัดแรก ('สร้างโดย') ออก -> สคริปต์จะไม่เขียนทับ"])
    say(f"  โมเดล: mb_player_ykatana (x{km['scale']:.3f}) / mb_ykatana_back / mb_player_scythe / mb_scythe_attach{note}")


def keep_user_file(path):
    """ไฟล์ที่ผู้ใช้แก้แล้ว (ไม่มีหัว 'สร้างโดย tools/build_yume.py') = ไม่ทับ"""
    return path.exists() and "สร้างโดย tools/build_yume.py" not in path.read_text(encoding="utf-8")[:200]


# ═════════════════════════════ 2b. ตำแหน่งอาวุธในมือตาม rig ที่ผู้ใช้จัด (5 ต.ค.) ═════════════════════════════
#   ผู้ใช้: "จัดตำแหน่งของดาบกับเคียวที่เพิ่มไปใหม่แล้ว" (ใน ykatana-model / scythe-model.bbmodel)
#   -> เมช bone/bone2 ในเกม = เมชเดิม (yume_models.py) หมุน/เลื่อนแบบแข็งให้ทับเมชใน rig + pivot/rotation ของ bone3/bone/bone2 ตาม rig
#   (ลาย/uv/จำนวนจุดคงเดิม — ถ้าผู้ใช้แก้รูปทรงเมชใน rig จะหยุดแล้วบอก) / ท่ามือซ้าย (สะพาย) ไม่เกี่ยว

PLACE = {"ykatana": RP / "models/entity/mb_player_ykatana.geo.json",
         "scythe": RP / "models/entity/mb_player_scythe.geo.json"}
WEAPON_BONES = ("bone3", "bone", "bone2")


def rig_path(key):
    return next((p for p in RIG_FILES[key] if p.exists()), None)


def rig_weapon(rig):
    """rig -> {ชื่อกลุ่มอาวุธ: (origin, rotation, จุดโลกของเมชในกลุ่ม)} (bbmodel 5.x group แยก / 4.x อยู่ใน outliner)"""
    import export_rig_geo as erg
    groups = {g["uuid"]: g for g in rig.get("groups", [])}
    elems = {e["uuid"]: e for e in rig["elements"]}
    out = {}

    def walk(nodes):
        for nd in nodes:
            if not isinstance(nd, dict):
                continue
            g = dict(groups.get(nd.get("uuid"), {}), **{k: v for k, v in nd.items() if k != "children"})
            if g.get("name") in WEAPON_BONES:
                pts = []
                for c in nd.get("children", []):
                    e = elems.get(c) if isinstance(c, str) else None
                    if e and e.get("type") == "mesh":
                        O, M = e.get("origin", [0, 0, 0]), erg.rot_matrix(*e.get("rotation", [0, 0, 0]))
                        pts += [[O[i] + w[i] for i in range(3)] for w in (erg.apply(M, v) for v in e["vertices"].values())]
                out[g["name"]] = (g.get("origin", [0, 0, 0]), g.get("rotation", [0, 0, 0]), pts)
            walk(nd.get("children", []))
    walk(rig["outliner"])
    return out


def fit_rigid(A, B):
    """จุด A -> จุด B หมุน+เลื่อนแบบแข็ง -> (R, t, คลาดมากสุด)
    ลำดับจุดตรงกัน (rig สร้างจากเมชในเกม) = Kabsch ตรง ๆ / Blockbench เรียงจุดใหม่ = ICP จุดใกล้สุด เริ่มจากการหมุนตามแกน 24 แบบ"""
    import itertools
    import numpy as np
    from scipy.spatial import cKDTree
    A, B = np.asarray(A, float), np.asarray(B, float)

    def kabsch(X, Y):
        cx, cy = X.mean(0), Y.mean(0)
        U, _S, Vt = np.linalg.svd((X - cx).T @ (Y - cy))
        D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
        R = Vt.T @ D @ U.T
        return R, cy - R @ cx
    if len(A) == len(B):
        R, t = kabsch(A, B)
        e = float(np.abs(A @ R.T + t - B).max())
        if e < 1e-3:
            return R, t, e
    tb = cKDTree(B)
    best = None
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            R = np.zeros((3, 3))
            for i, (j, sg) in enumerate(zip(perm, signs)):
                R[i, j] = sg
            if np.linalg.det(R) < 0:
                continue
            t = B.mean(0) - R @ A.mean(0)
            for _ in range(60):
                R, t = kabsch(A, B[tb.query(A @ R.T + t)[1]])
            X = A @ R.T + t
            e = float(max(tb.query(X)[0].max(), cKDTree(X).query(B)[0].max()))
            if best is None or e < best[2]:
                best = (R, t, e)
    return best


def r5(x):
    return round(float(x) + 0.0, 5) + 0.0


def place_from_rigs():
    import numpy as np
    F = np.diag([-1.0, 1.0, 1.0])                     # พิกัดในเกม <-> Blockbench (กลับแกน x)
    for key, gp in PLACE.items():
        rp = rig_path(key)
        if rp is None or not gp.exists() or keep_user_file(gp):
            continue
        rig = rig_weapon(json.loads(rp.read_text(encoding="utf-8")))
        text = gp.read_text(encoding="utf-8")
        header = [ln[3:] for ln in text.split("\n") if ln.startswith("// ")]
        geo = jsonc.load(str(gp))
        bones = {b["name"]: b for b in geo["minecraft:geometry"][0]["bones"]}
        notes = []
        for name in WEAPON_BONES:
            if name not in rig or name not in bones:
                continue
            origin, rot, pts = rig[name]
            b = bones[name]
            piv = [r5(-origin[0]), r5(origin[1]), r5(origin[2])]
            rr = [r5(-rot[0]), r5(-rot[1]), r5(rot[2])]
            if any(abs(x - y) > 1e-4 for x, y in zip(piv, b.get("pivot", [0, 0, 0]))):
                notes.append(f"{name} pivot {b.get('pivot')} -> {piv}")
                b["pivot"] = piv
            if any(abs(x - y) > 1e-4 for x, y in zip(rr, b.get("rotation", [0, 0, 0]))):
                notes.append(f"{name} rotation {b.get('rotation', [0, 0, 0])} -> {rr}")
                if any(abs(x) > 1e-9 for x in rr):
                    b["rotation"] = rr
                else:
                    b.pop("rotation", None)
            pm = b.get("poly_mesh")
            if not pm or not pts:
                if bool(pm) != bool(pts):
                    say(f"  ⚠ {rp.name}: {name} มีเมชใน{'เกม' if pm else ' rig'}อย่างเดียว — ไม่ย้าย")
                continue
            A = np.array(pm["positions"], float) @ F
            R, t, e = fit_rigid(A, pts)
            if e > 0.01:
                raise SystemExit(f"✘ {rp.name}: เมช {name} ใน rig ไม่ใช่เมชเดียวกับในเกม (คลาด {e:.3f}) — แก้รูปทรงเมชใน rig? ดูก่อน")
            if np.abs(R - np.eye(3)).max() < 1e-6 and np.abs(t).max() < 1e-6:
                continue
            pm["positions"] = [[r5(x) for x in p] for p in ((A @ R.T + t) @ F).tolist()]
            if pm.get("normals"):
                pm["normals"] = [[r5(x) for x in nn] for nn in (np.array(pm["normals"], float) @ F @ R.T @ F).tolist()]
            ang = float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
            notes.append(f"{name} เมช หมุน {ang:.1f}° เลื่อน {np.round(t, 3).tolist()} (Blockbench)")
        if notes:
            header = [h for h in header if not h.startswith("ตำแหน่งในมือตาม rig")]
            header.append(f"ตำแหน่งในมือตาม rig {rp.name} ที่ผู้ใช้จัด (build_yume.place_from_rigs 5 ต.ค.) — ย้ายอาวุธใน rig แล้วรันใหม่")
            jdump(gp, geo, header)
            say(f"  ตำแหน่งตาม {rp.parent.name}/{rp.name}: {gp.name}")
            for nt in notes:
                say(f"      {nt}")


# ═════════════════════════════ 3. attachable (มือซ้าย / มุมมองที่ 1) ═════════════════════════════

def build_attachables():
    jdump(RP / "attachables/mb_yume_katana.json", {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": KATANA,
            "item": {KATANA: "query.owner_identifier == 'minecraft:player'"},
            "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": "textures/attachables/yume_katana", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": "geometry.mb_ykatana_back"},
            "animations": {"t_off": "animation.katana-epicfight.katana-t-off-hand", "hide": "animation.mb.katana_back_hide"},
            "scripts": {"animate": [{"t_off": "!c.is_first_person && c.item_slot != 'main_hand'"},
                                    {"hide": "q.is_invisible || c.is_first_person || c.item_slot == 'main_hand'"}]},
            "render_controllers": ["controller.render.mb_weapon"]}}},
        ["สร้างโดย tools/build_yume.py — คาตานะ Yume: แบบเดียวกับ mb_onimaru_kunitsuna.json (มือหลัก = ตัวละครวาดเอง / มือซ้าย = สะพาย)"])
    jdump(RP / "attachables/mb_yume_shirokane.json", {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": SCYTHE,
            "item": {SCYTHE: "query.owner_identifier == 'minecraft:player'"},
            "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": "textures/attachables/yume_shirokane", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": "geometry.mb_scythe_attach"},
            "animations": {"invis": "animation.mb.scythe_invis"},
            "scripts": {"animate": [{"invis": "q.is_invisible || c.item_slot == 'main_hand' || c.is_first_person"}]},
            "render_controllers": ["controller.render.mb_weapon"]}}},
        ["สร้างโดย tools/build_yume.py — เคียว Yume Shirokane: แบบเดียวกับหอก (มือหลัก = ตัวละครวาดเอง / มือซ้าย = สะพายหลัง)"])
    jdump(ANIM / "mb_yume_holds.animation.json",
          {"format_version": "1.8.0", "animations": {
              "animation.mb.scythe_invis": {"loop": True, "bones": {"scythe-offhand": {"scale": 0}}}}},
          ["สร้างโดย tools/build_yume.py — ซ่อนเคียวสะพายหลังตอนถือมือหลัก/มุมมองที่ 1"])
    say("  attachable: mb_yume_katana.json / mb_yume_shirokane.json + animations/mb_yume_holds.animation.json")


# ═════════════════════════════ 4. ชุดท่าเคียว + ท่าสกิล ═════════════════════════════

def from_spear(spear_clip, tag):
    """ชื่อคลิปหอก -> ชื่อคลิปอาวุธที่มีชุดท่าแบบหอก (5 ต.ค. ตามที่ผู้ใช้ตั้งชื่อคลิปเคียวเอง)
    ท่าตี Normal-Attack-Spear-End-1 -> Normal-Attack-<tag>-End-1 / ท่าอื่น Run-Start-Spear-1 -> Run-Start-<tag> (ตัด -1)"""
    if spear_clip.startswith("Normal-Attack-Spear-"):
        return spear_clip.replace("Spear", tag)
    if spear_clip.endswith("-Spear-1"):
        return spear_clip[:-len("-Spear-1")] + "-" + tag
    raise SystemExit(f"✘ ตั้งชื่อคลิป{tag}จาก {spear_clip} ไม่ได้")


def scythe_name(spear_clip):
    return from_spear(spear_clip, "Scythe")


def ykatana_name(katana_clip):
    """คลิปคาตานะชุด 1 (Stand-Sword-1 / Run-Start-1 / Normal-Attack-Sword-1) -> คลิปคาตานะ Yume (Stand-YKatana / ...)"""
    import build_dark_spear as bds
    return from_spear(bds.spear_clip_name(katana_clip), "YKatana")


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


def build_clips():
    added = {}
    for kind in ("move", "attack"):
        src = jsonc.load(str(SPEAR_FILES[kind]))["animations"]
        p = SCYTHE_FILES[kind]
        data = jsonc.load(str(p)) if p.exists() else {"format_version": "1.8.0", "animations": {}}
        todo = [k for k in src if "Spear" in k and CLIP + scythe_name(k.replace(CLIP, "")) not in data["animations"]]
        if not todo:
            continue
        backup(p)
        for k in todo:
            data["animations"][CLIP + scythe_name(k.replace(CLIP, ""))] = copy.deepcopy(src[k])
        bbjson.dump_file(p, data)            # หน้าตาแบบ Blockbench ไม่มีคอมเมนต์ — ผู้ใช้ Save All ทับได้ตรง ๆ
        added[p.name] = len(todo)
    added.update(build_ykatana_clips())
    # ท่าสกิล: แทรกท้ายไฟล์สกิลรวม (ไฟล์หน้าตาผสม — ห้าม dump ทั้งไฟล์)
    text = SKILL_FILE.read_text(encoding="utf-8")
    have = jsonc.load(str(SKILL_FILE))["animations"]
    ins = []
    for names, srcs in ((YK_SKILLS, YK_SKILL_SRC),):
        for n, (src, ln) in zip(names, srcs):
            if CLIP + n in have:
                continue
            c = copy.deepcopy(have[CLIP + src])
            if ln:
                c["animation_length"] = ln
            ins.append(f',\n\t\t{json.dumps(CLIP + n)}: {bbjson.dumps(c, 2)}')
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


def build_ykatana_clips():
    """(5 ต.ค.) ชุดท่าคาตานะ Yume = ชุด 1 ของคาตานะเดิม (ไม่มีชุด 2) ชื่อคลิปของตัวเอง
    ไฟล์ที่ผู้ใช้คัดลอกมา (ชื่อคลิปยังเป็นของคาตานะ) -> เปลี่ยนแค่ชื่อคลิปแบบแทนข้อความ (ส่วนอื่นเหมือนเดิมทุกตัวอักษร)
    คลิปที่ยังไม่มี -> คัดลอกจากคลิปคาตานะชุด 1 / คลิปที่เป็นชื่อใหม่แล้ว (ผู้ใช้แก้) ไม่แตะ"""
    added = {}
    everywhere = {}
    for f in ANIM.glob("*.json"):
        for k in (jsonc.load(str(f)).get("animations") or {}):
            everywhere.setdefault(k, f.name)
    for kind, p in YK_FILES.items():
        src = jsonc.load(str(KATANA1_FILES[kind]))["animations"]
        want = {CLIP + ykatana_name(k.replace(CLIP, "")): k for k in src}
        elsewhere = {n: everywhere[n] for n in want if n in everywhere and everywhere[n] != p.name}
        if elsewhere:
            if len(elsewhere) != len(want):
                raise SystemExit(f"✘ ท่าคาตานะ Yume ({kind}) อยู่คนละไฟล์กัน {sorted(set(elsewhere.values()))} — ดูก่อน")
            continue                                  # ผู้ใช้ย้าย/เปลี่ยนชื่อไฟล์เอง = ใช้ตามนั้น ไม่สร้างซ้ำ
        if not p.exists():
            data = {"format_version": "1.8.0", "animations": {n: copy.deepcopy(src[k]) for n, k in want.items()}}
            bbjson.dump_file(p, data)
            added[p.name] = len(want)
            continue
        text = p.read_text(encoding="utf-8")
        have = jsonc.load(str(p))["animations"]
        ren = [(k, n) for n, k in want.items() if n not in have and k in have]
        if ren:
            backup(p)
            for old, new in ren:
                key = json.dumps(old) + ":"
                if text.count(key) != 1:
                    raise SystemExit(f"✘ {p.name}: หาคลิป {old} เจอ {text.count(key)} ครั้ง — ไม่แก้")
                text = text.replace(key, json.dumps(new) + ":")
            p.write_text(text, encoding="utf-8")
            have = jsonc.load(str(p))["animations"]
            added[p.name + " (เปลี่ยนชื่อคลิป)"] = len(ren)
        miss = [n for n in want if n not in have]
        if miss:
            backup(p)
            data = jsonc.load(str(p))
            for n in miss:
                data["animations"][n] = copy.deepcopy(src[want[n]])
            bbjson.dump_file(p, data)
            added[p.name] = len(miss)
        extra = [k.replace(CLIP, "") for k in have if k not in want]
        if extra:
            say(f"  ⚠ {p.name} มีคลิปที่ไม่ใช่ชุดคาตานะ Yume: {extra} (ไม่แตะ — ชื่อซ้ำกับไฟล์อื่น = เกมเลือกตัวใดตัวหนึ่ง)")
    return added


def all_lengths():
    out = {}
    for p in sorted(ANIM.glob("*.json")):
        if p.exists():
            for k, c in (jsonc.load(str(p)).get("animations") or {}).items():
                out[k.replace(CLIP, "")] = clip_len(c)
    return out


# ═════════════════════════════ 5. player.entity.json ═════════════════════════════

ENT = RP / "entity/player.entity.json"
RC_COND = "!variable.is_first_person && !variable.map_face_icon && !variable.is_paperdoll"


def patch_entity():
    p = ENT
    backup(p)
    n = 0
    n += patch(p, '"mb_ykatana": "textures/attachables/yume_katana"',
               '"mb_spear": "textures/attachables/dark_spear",',
               '"mb_spear": "textures/attachables/dark_spear",\n        "mb_ykatana": "textures/attachables/yume_katana",'
               '\n        "mb_scythe": "textures/attachables/yume_shirokane",')
    n += patch(p, '"mb_player_ykatana": "geometry.mb_player_ykatana"',
               '"mb_player_spear": "geometry.mb_player_spear",',
               '"mb_player_spear": "geometry.mb_player_spear",\n        "mb_player_ykatana": "geometry.mb_player_ykatana",'
               '\n        "mb_player_scythe": "geometry.mb_player_scythe",')
    # ถือ 2 ชิ้นนี้ = คาตานะ (ตัวคุมท่าเดียวกัน) / ตัวแปรของตัวเองไว้เลือกโมเดล + ชุดท่าเคียว
    n += patch(p, f"'mb:dark_spear', '{KATANA}', '{SCYTHE}');",
               "'mb:onimaru_kunitsuna', 'mb:dark_spear');\",",
               f"'mb:onimaru_kunitsuna', 'mb:dark_spear', '{KATANA}', '{SCYTHE}');\",")
    old = "\"v.mb_hold_spear = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dark_spear');\","
    n += patch(p, "v.mb_hold_ykatana =", old, old +
               "\n          // Yume Shirokane (tools/build_yume.py): คาตานะ Yume / เคียว = ชุดท่าของตัวเองแบบหอก (ถืออาวุธตลอด)"
               f"\n          \"v.mb_hold_ykatana = q.is_item_name_any('slot.weapon.mainhand', 0, '{KATANA}');\","
               f"\n          \"v.mb_hold_scythe = q.is_item_name_any('slot.weapon.mainhand', 0, '{SCYTHE}');\",")
    n += patch(p, "คาตานะ Yume / เคียว = ชุดท่าของตัวเองแบบหอก",
               "// Yume Shirokane (4 ต.ค. tools/build_yume.py): คาตานะ Yume = คาตานะต่างแค่โมเดล / เคียว = ชุดท่าของตัวเองแบบหอก",
               "// Yume Shirokane (tools/build_yume.py): คาตานะ Yume / เคียว = ชุดท่าของตัวเองแบบหอก (ถืออาวุธตลอด)"
               " — 5 ต.ค. คาตานะ Yume แยกชุดท่าแล้ว (ช่อง _yk)")
    # ท่าสกิลคาตานะ Yume (13-15) นับเป็น "ชักดาบ" แบบสกิลคาตานะ (ช่วงถึง 18 = เลขเดิมของเคียว ไม่มีใครใช้แล้ว ไม่เป็นไร)
    n += patch(p, "v.mb_skill >= 7.0 && v.mb_skill <= 18.0",
               "(v.mb_skill >= 7.0 && v.mb_skill <= 12.0)", "(v.mb_skill >= 7.0 && v.mb_skill <= 18.0)")
    # เคียว + คาตานะ Yume (5 ต.ค.) = ถืออาวุธตลอด (ไม่มีชุด 2) เหมือนหอก
    n += patch(p, "(v.mb_hold_spear || v.mb_hold_scythe ||",           # marker = ส่วนที่เหมือนกันทั้งรุ่น 4 ต.ค. และ 5 ต.ค.
               "(v.mb_hold_spear || (q.life_time", "(v.mb_hold_spear || v.mb_hold_scythe || (q.life_time")
    n += patch(p, "(v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana || (q.life_time",
               "(v.mb_hold_spear || v.mb_hold_scythe || (q.life_time",
               "(v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana || (q.life_time")
    n += patch(p, '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe',
               '"v.mb_blend = v.mb_hold_spear ? 1.0 :', '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe) ? 1.0 :')
    n += patch(p, '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana) ? 1.0 :',
               '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe) ? 1.0 :',
               '"v.mb_blend = (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana) ? 1.0 :')
    # alias: ชุดท่าเคียว "_sc" + คาตานะ Yume "_yk" คู่กับทุกช่อง _sp ของหอก + ท่าสกิลคาตานะ Yume
    text = p.read_text(encoding="utf-8")
    text, k = twin_aliases(text)
    n += k
    anchor = f'"mb.skill_spear_3": "{CLIP}Skill-Spear-3"'
    if '"mb.skill_ykatana_1"' not in text:
        if text.count(anchor) != 1:
            raise SystemExit("✘ entity: หา alias mb.skill_spear_3 ไม่เจอ")
        add = [f'"mb.skill_ykatana_{i}": "{CLIP}{c}"' for i, c in enumerate(YK_SKILLS, 1)]
        text = text.replace(anchor, anchor + ",\n        " + ",\n        ".join(add))
        n += 1
    p.write_text(text, encoding="utf-8")
    # render controller: คาตานะเดิมไม่วาดตอนถือ 2 ชิ้นนี้ / แต่ละชิ้นวาดโมเดลของตัวเอง
    n += patch(p, "!(variable.mb_hold_ykatana ?? 0.0) && !(variable.mb_hold_scythe ?? 0.0)",
               "(variable.mb_hold_sword ?? 0.0) && !(variable.mb_hold_spear ?? 0.0)\"",
               "(variable.mb_hold_sword ?? 0.0) && !(variable.mb_hold_spear ?? 0.0)"
               " && !(variable.mb_hold_ykatana ?? 0.0) && !(variable.mb_hold_scythe ?? 0.0)\"")
    old_rc = (f'"controller.render.mb_player_spear": "{RC_COND} && (variable.mb_hold_spear ?? 0.0)"\n        }},')
    new_rc = old_rc + (f'\n        {{\n          "controller.render.mb_player_ykatana": "{RC_COND} && (variable.mb_hold_ykatana ?? 0.0)"\n        }},'
                       f'\n        {{\n          "controller.render.mb_player_scythe": "{RC_COND} && (variable.mb_hold_scythe ?? 0.0)"\n        }},')
    n += patch(p, '"controller.render.mb_player_ykatana"', old_rc, new_rc)
    jsonc.load(str(p))
    say(f"  player.entity.json: แทรก/แก้ {n} จุด (alias เคียว/คาตานะ Yume แก้-เติม {k})")


TWINS = (("_sc", "Scythe"), ("_yk", "YKatana"))


def twin_aliases(text):
    """ทุกบรรทัด alias "<a>_sp": "<คลิปหอก>" -> มีคู่ "<a>_sc" (เคียว) / "<a>_yk" (คาตานะ Yume) ต่อท้าย ชี้คลิปชื่อที่ถูก
    (แก้ค่าที่ชี้ชื่อเก่า เช่น Stand-Scythe-1 -> Stand-Scythe / เติมที่ขาด) — คืน (text, จำนวนจุดที่แก้)"""
    sp_re = re.compile(r'^(\s*)"(mb\.[A-Za-z0-9_]+)_sp": "' + re.escape(CLIP) + r'([^"]+)"(,?)\s*$')
    tw_re = re.compile(r'^(\s*)"(mb\.[A-Za-z0-9_]+)(_sc|_yk)": "([^"]*)"(,?)\s*$')
    lines = text.split("\n")
    sp = {m.group(2): m.group(3) for m in map(sp_re.match, lines) if m}
    tags = dict(TWINS)
    n = 0
    for i, line in enumerate(lines):
        m = tw_re.match(line)
        if m and m.group(2) in sp:
            want = CLIP + from_spear(sp[m.group(2)], tags[m.group(3)])
            if m.group(4) != want:
                lines[i] = f'{m.group(1)}"{m.group(2)}{m.group(3)}": "{want}"{m.group(5)}'
                n += 1
    have = {m.group(2) + m.group(3) for m in map(tw_re.match, lines) if m}
    out, i = [], 0
    while i < len(lines):
        out.append(lines[i])
        m = sp_re.match(lines[i])
        i += 1
        if not m:
            continue
        ind, a = m.group(1), m.group(2)
        while i < len(lines) and re.match(r'^\s*"' + re.escape(a) + r'(_sc|_yk)":', lines[i]):
            out.append(lines[i])
            i += 1
        for suf, tag in TWINS:
            if a + suf in have:
                continue
            comma = out[-1].rstrip().endswith(",")
            if not comma:
                out[-1] = out[-1].rstrip() + ","
            out.append(f'{ind}"{a}{suf}": "{CLIP}{from_spear(sp[a], tag)}"' + ("," if comma else ""))
            have.add(a + suf)
            n += 1
    return "\n".join(out), n


# ═════════════════════════════ 6. mb_player_body.ac.json ═════════════════════════════

AC = RP / "animation_controllers/mb_player_body.ac.json"


def _state_span(text, name):
    import build_dark_spear as bds
    return bds._state_span(text, name)


def patch_ac():
    p = AC
    backup(p)
    text = p.read_text(encoding="utf-8")
    n = 0
    # ยืน/ว่าย -> ท่าถืออาวุธตรง ๆ (ไม่มีชุด 2) ทั้งหอก เคียว และคาตานะ Yume (5 ต.ค.)
    drawn = '"v.mb_drawn && (v.mb_hold_spear || v.mb_hold_scythe || v.mb_hold_ykatana)"'
    for old in ('"v.mb_drawn && v.mb_hold_spear"', '"v.mb_drawn && (v.mb_hold_spear || v.mb_hold_scythe)"'):
        n += text.count(old)
        text = text.replace(old, drawn)
    # ช่องคาตานะ: x (1 - หอก) -> x (1 - หอก - เคียว - คาตานะ Yume) / ช่อง "_sc" ต่อจาก "_sp" / ช่อง "_yk" ต่อจาก "_sc" ทุกช่อง
    rest = "(1.0 - v.mb_hold_spear - v.mb_hold_scythe - v.mb_hold_ykatana)"
    for old in (r"\(1\.0 - v\.mb_hold_spear\)", r"\(1\.0 - v\.mb_hold_spear - v\.mb_hold_scythe\)"):
        text, c = re.subn(r'"(mb\.[A-Za-z0-9_]+)": "\(([^"]*)\) \* ' + old + '"', lambda m: f'"{m.group(1)}": "({m.group(2)}) * {rest}"', text)
        n += c
    for prev, suf, var in (("_sp", "_sc", "v.mb_hold_scythe"), ("_sc", "_yk", "v.mb_hold_ykatana")):
        pvar = {"_sp": r"v\.mb_hold_spear", "_sc": r"v\.mb_hold_scythe"}[prev]
        pat = re.compile(r'(?P<ind>[ \t]*)\{\n(?P<inn>[ \t]*)"(?P<a>mb\.[A-Za-z0-9_]+)' + prev + r'": "\((?P<w>[^"]*)\) \* ' + pvar +
                         r'"\n(?P=ind)\}(?!,\n[ \t]*\{\n[ \t]*"(?P=a)' + suf + '")')
        text, c = pat.subn(lambda m: (m.group(0) + f',\n{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}{suf}": '
                                      f'"({m.group("w")}) * {var}"\n{m.group("ind")}}}'), text)
        n += c
    # state skill: ท่าสกิลคาตานะ Yume
    if "mb.skill_ykatana_1" not in text:
        old = '"mb.skill_spear_3": "v.mb_skill_cur == 12.0"\n            }'
        if text.count(old) != 1:
            raise SystemExit("✘ ac: หา mb.skill_spear_3 ไม่เจอ")
        ind = "            "
        blocks = [(f"mb.skill_ykatana_{i + 1}", v) for i, v in enumerate(YK_VARIANTS)]
        text = text.replace(old, old + "".join(f',\n{ind}{{\n{ind}  "{a}": "v.mb_skill_cur == {v}.0"\n{ind}}}' for a, v in blocks))
        n += 1
    lens = all_lengths()
    sk = {v: lens.get(c, d[1] or 2.0) for v, c, d in zip(YK_VARIANTS, YK_SKILLS, YK_SKILL_SRC)}
    text, ch = ac_chain.patch_skill_lens(text, sk)
    n += int(ch)
    p.write_text(text, encoding="utf-8")
    n += sync_hold_lengths(lens, "_sc", "v.mb_hold_scythe")
    n += sync_hold_lengths(lens, "_yk", "v.mb_hold_ykatana")
    jsonc.load(str(p))
    say(f"  mb_player_body.ac.json: แก้ {n} จุด")


def sync_hold_lengths(lens, suffix, var):
    """ความยาว state ตอนถือเคียว (_sc) / คาตานะ Yume (_yk) = คลิปของอาวุธนั้นที่ยาวสุดใน state (ผู้ใช้ทำท่าใหม่ความยาวเปลี่ยนได้)
    เฉพาะ state ที่ไม่ใช่ท่าตี (ท่าตีใช้ attack_timing.json) / ไม่ใช่ skill (โซ่ความยาวสกิลแยก)"""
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


# ═════════════════════════════ 7. render controller / item_texture ═════════════════════════════

def patch_rc():
    p = RP / "render_controllers/mb_player.rc.json"
    backup(p)
    old = '"controller.render.mb_axe_loc": {'

    def rc(name, geo, tex):
        return (f'"controller.render.{name}": {{\n      "geometry": "Geometry.{geo}",\n'
                '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
                f'      "textures": [ "Texture.{tex}" ],\n      "is_hurt_color": {{}}\n    }},\n    ')
    if patch(p, "controller.render.mb_player_ykatana", old,
             rc("mb_player_ykatana", "mb_player_ykatana", "mb_ykatana") + rc("mb_player_scythe", "mb_player_scythe", "mb_scythe") + old):
        say("  mb_player.rc.json: + mb_player_ykatana / mb_player_scythe")
    p = RP / "textures/item_texture.json"
    backup(p)
    if patch(p, '"yume_katana"', '"dark_spear": { "textures": "textures/items/dark_spear" }',
             '"dark_spear": { "textures": "textures/items/dark_spear" },\n'
             '    "yume_katana": { "textures": "textures/items/yume_katana" },\n'
             '    "yume_shirokane": { "textures": "textures/items/yume_shirokane" }'):
        say("  item_texture.json: + yume_katana / yume_shirokane")


# ═════════════════════════════ 8. BP ═════════════════════════════

def build_bp():
    def item(ident, name, icon, damage, note):
        return {"format_version": "1.20.60", "minecraft:item": {
            "description": {"identifier": ident, "menu_category": {"category": "equipment", "group": "itemGroup.name.sword"}},
            "components": {
                "minecraft:icon": icon,
                "minecraft:display_name": {"value": name},
                "minecraft:can_destroy_in_creative": False,
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
                "minecraft:damage": damage,
                "minecraft:enchantable": {"value": 14, "slot": "sword"},
                "minecraft:allow_off_hand": True,
                "minecraft:use_modifiers": {"use_duration": 99999, "movement_modifier": 1},
                "minecraft:food": {"can_always_eat": True}}}}, note
    for fname, (data, note) in (
            ("yume_katana.json", item(KATANA, "Yume Katana", "yume_katana", 20,
                                      "คาตานะ Yume — docx: ตีธรรมดา 20 (คาตานะเดิม 12)")),
            ("yume_shirokane.json", item(SCYTHE, "Yume Shirokane", "yume_shirokane", 15,
                                         "เคียว Yume Shirokane — ดาเมจเท่าแอดออนต้นทาง (15)"))):
        jdump(BP / "items" / fname, data,
              [f"สร้างโดย tools/build_yume.py — {note}",
               "use_modifiers + food = ปุ่ม 'กดค้าง' ของสกิล 2 (q.is_using_item) — ต้องมีสองตัวนี้ (ดู onimaru_kunitsuna.json)"])
    say("  BP/items/yume_katana.json / yume_shirokane.json")

    p = BP / "entities/player.json"
    backup(p)
    if patch(p, '"range": [ 0, 18 ]', '"mb:skill": { "type": "int", "range": [ 0, 12 ]', '"mb:skill": { "type": "int", "range": [ 0, 18 ]'):
        say("  BP player.json: mb:skill 0-12 -> 0-18 (คาตานะ Yume 13-15 / เคียว 16-18)")

    p = BP / "animation_controllers/mb_input.ac.json"
    backup(p)
    spr2 = "{ \"spr_2\": \"q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:dark_spear') && q.is_sneaking && q.is_using_item\" }"
    tr = ""
    for st, item_id in (("yk", KATANA),):          # (5 ต.ค.) เคียวไม่มีสกิล
        q = f"q.is_item_name_any('slot.weapon.mainhand', 0, '{item_id}')"
        tr += (f',\n\n            {{ "{st}_1": "{q} && q.is_sneaking && (variable.attack_time ?? 0.0) > 0.0" }},\n'
               f'            {{ "{st}_3": "{q} && q.is_sneaking && q.is_jumping" }},\n'
               f'            {{ "{st}_2": "{q} && q.is_sneaking && q.is_using_item" }}')
    a = patch(p, '"yk_1"', spr2, spr2 + tr)
    spr3 = ('"spr_3": {\n          "on_entry": [ "/tag @s add mbc_spear3" ],\n'
            '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
    sts = ""
    for st, tag in (("yk", "ykatana"),):
        sts += (f',\n\n        // ---- Yume Shirokane: {"คาตานะ Yume" if st == "yk" else "เคียว"} (tools/build_yume.py) ----\n'
                f'        "{st}_1": {{\n          "on_entry": [ "/tag @s add mbc_{tag}1" ],\n'
                '          "transitions": [ { "default": "(variable.attack_time ?? 0.0) <= 0.0" } ]\n        },\n'
                f'        "{st}_2": {{\n          "on_entry": [ "/tag @s add mbc_{tag}2" ],\n'
                '          "transitions": [ { "default": "!q.is_using_item" } ]\n        },\n'
                f'        "{st}_3": {{\n          "on_entry": [ "/tag @s add mbc_{tag}3" ],\n'
                '          "transitions": [ { "default": "!q.is_jumping" } ]\n        }')
    b = patch(p, 'add mbc_ykatana1"', spr3, spr3 + sts)
    jsonc.load(str(p))
    if a or b:
        say("  mb_input.ac.json: + yk_1..3 (mbc_ykatana1..3)")

    p = BP / "scripts/main.js"
    backup(p)
    old = 'import "./skills/skill_spear";'
    if patch(p, '"./skills/skill_ykatana"', old,
             'import "./skills/skill_ykatana";  // คาตานะ Yume: สกิล 3 ตัว (docx ใน yume + prompt) + ติดผลตอนถือ (4 ต.ค.)\n' + old):
        say("  main.js: + import ./skill_ykatana")

    p = BP / "scripts/offhand_guard.js"
    backup(p)
    a = patch(p, f'"mb:onimaru_kunitsuna", "{KATANA}"]);', 'const NO_OFFHAND = new Set(["mb:onimaru_kunitsuna"]);',
              f'const NO_OFFHAND = new Set(["mb:onimaru_kunitsuna", "{KATANA}"]);   // (4 ต.ค.) คาตานะ Yume = แบบคาตานะ')
    b = patch(p, f'"mb:dark_spear", "{KATANA}", "{SCYTHE}"', '"mb:axe", "mb:dagger", "mb:dark_spear"]);',
              f'"mb:axe", "mb:dagger", "mb:dark_spear", "{KATANA}", "{SCYTHE}"]);')
    if a or b:
        say("  offhand_guard.js: คาตานะ Yume มือซ้ายต้องว่าง (แบบคาตานะ) / ทั้งสองชิ้นใส่มือซ้ายได้ (สะพาย)")

    p = BP / "scripts/lore.js"
    backup(p)
    anchor = '{ id: "spear3", name: "อัลติ — อสนีอเวจี"'
    text = p.read_text(encoding="utf-8")
    if f'["{KATANA}"' not in text:
        i = text.find(anchor)
        j = text.find("    }],", i)
        if i < 0 or j < 0:
            raise SystemExit("✘ lore.js: หาบล็อก Dark Spear ไม่เจอ")
        j += len("    }],")
        add = f'''
    ["{KATANA}", {{
        color: "§d",
        title: "Yume Katana",
        skills: [
            {{ id: "ykatana1", name: "ปราณจันทรา ท่า 7", how: "Sneak + Click", note: "ฟันไปข้างหน้า 5 แฉก กว้าง 15 ยาว 15 ดาเมจ 25" }},
            {{ id: "ykatana2", name: "ปราณจันทรา ท่า 14", how: "Sneak + Hold", note: "ฟันรอบตัว ระยะ 20 ดาเมจ 40" }},
            {{ id: "ykatana3", name: "อัลติ — จันทร์ร่วง", how: "Sneak + Jump", note: "ฟันรอบตัว 10 ครั้ง x 10 ระยะ 30 แล้วได้บัพเบอร์เซิร์ก / หลังใช้มึนหัว 5 วิ" }},
        ],
    }}],'''
        p.write_text(text[:j] + add + text[j:], encoding="utf-8")
        say("  lore.js: + Yume Katana")


def remove_scythe_skills():
    """(5 ต.ค.) ผู้ใช้: เคียว "มีแค่อนิเมชั่น" (ลบท่า Skill-Scythe-1..3 จากแพ็กเอง) -> ถอดช่องสกิลเคียว 16-18 ที่ใส่ไว้ 4 ต.ค. ออก
    (ปุ่ม sc_1..3 / tag mbc_scythe* / skill_scythe.js / lore / alias + state + ความยาวในตัวคุมท่า) — ไม่มีแล้ว = ข้าม
    ช่วง mb:skill 0-18 / v.mb_skill <= 18.0 คงไว้ (ไม่มีใครตั้ง 16-18 แล้ว ไม่มีผล)"""
    done = []
    p = ENT
    text = p.read_text(encoding="utf-8")
    t2 = re.sub(r',\n[ \t]*"mb\.skill_scythe_[123]": "[^"]*"', "", text)
    if t2 != text:
        backup(p)
        p.write_text(t2, encoding="utf-8")
        jsonc.load(str(p))
        done.append("entity alias")
    p = AC
    text = p.read_text(encoding="utf-8")
    t2 = re.sub(r',\n(?P<i>[ \t]*)\{\n[ \t]*"mb\.skill_scythe_[123]": "v\.mb_skill_cur == 1[678]\.0"\n(?P=i)\}', "", text)
    old = ac_chain.skill_len_line(t2)
    new, ch = ac_chain.drop_skill_lens(old, OLD_SC_VARIANTS)
    if ch:
        t2 = t2.replace(f'"v.mb_len = {old};"', f'"v.mb_len = {new};"')
    if t2 != text:
        backup(p)
        p.write_text(t2, encoding="utf-8")
        jsonc.load(str(p))
        done.append("ตัวคุมท่า (state skill + ความยาว 16-18)")
    p = BP / "animation_controllers/mb_input.ac.json"
    text = p.read_text(encoding="utf-8")
    t2 = re.sub(r',\n\n[ \t]*\{ "sc_1": [^\n]*\},\n[ \t]*\{ "sc_3": [^\n]*\},\n[ \t]*\{ "sc_2": [^\n]*\}', "", text)
    t2 = re.sub(r',\n\n[ \t]*// ---- Yume Shirokane: เคียว \(tools/build_yume\.py\) ----\n'
                r'[ \t]*"sc_1": \{[^{}]*(?:\{[^{}]*\}[^{}]*)*\},\n[ \t]*"sc_2": \{[^{}]*(?:\{[^{}]*\}[^{}]*)*\},\n'
                r'[ \t]*"sc_3": \{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', "", t2)
    if t2 != text:
        if '"sc_' in t2 or "mbc_scythe" in t2:
            raise SystemExit("✘ mb_input.ac.json: ถอดปุ่มเคียวไม่หมด — ไฟล์หน้าตาเปลี่ยนไป ดูก่อน")
        backup(p)
        p.write_text(t2, encoding="utf-8")
        jsonc.load(str(p))
        done.append("ปุ่ม sc_1..3")
    p = BP / "scripts/main.js"
    text = p.read_text(encoding="utf-8")
    t2 = re.sub(r'import "\./skill_scythe";[^\n]*\n', "", text)
    if t2 != text:
        backup(p)
        p.write_text(t2, encoding="utf-8")
        done.append("main.js import")
    p = BP / "scripts/skill_scythe.js"
    if p.exists():
        backup(p)
        p.unlink()
        done.append("skill_scythe.js")
    p = BP / "scripts/lore.js"
    text = p.read_text(encoding="utf-8")
    t2 = re.sub(r'\n    \["' + re.escape(SCYTHE) + r'", \{\n(?:(?!\n    \}\],)[\s\S])*\n    \}\],', "", text)
    if t2 != text:
        backup(p)
        p.write_text(t2, encoding="utf-8")
        done.append("lore.js")
    if done:
        say("  ถอดสกิลเคียว: " + " / ".join(done))


# ═════════════════════════════ 9. เสียง/เอฟเฟกต์ (mb_fx) + เวลาท่าตี ═════════════════════════════

def run(script, *args):
    r = subprocess.run([sys.executable, str(TOOLS / script), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout + r.stderr).strip()
    for line in out.splitlines()[-6:]:
        say("    " + line)
    if r.returncode:
        raise SystemExit(f"✘ {script} ไม่ผ่าน")


def build_fx_and_timing():
    backup(RP / "animation_controllers/mb_fx.ac.json", RP / "animations/mb_fx.animation.json",
           RP / "sounds/sound_definitions.json", RP / "entity/player.entity.json")
    say("  build_fx.py:")
    run("build_fx.py")
    say("  patch_fx_spear.py:")
    run("patch_fx_spear.py")
    table = WORK / "attack_timing.json"
    t = json.loads(table.read_text(encoding="utf-8-sig"))
    if "เคียว" not in t:
        rows = {r: dict(v, clip=v["clip"].replace("Spear", "Scythe")) for r, v in t["หอก"].items()}
        new = {}
        for k, v in t.items():
            if k == "หอก":
                new["เคียว"] = rows          # ก่อนหอก = ลำดับเดียวกับ WEAPONS ใน apply_attack_timing.py
            new[k] = v
        import apply_attack_timing as aat
        table.write_text(aat.dump_table(new), encoding="utf-8")
        say("  attack_timing.json: + แถวเคียว (เริ่มจากค่าของหอก — ท่าเริ่มต้นคือสำเนาท่าหอก)")
        t = new
    if "คาตานะ Yume" not in t:
        # (5 ต.ค.) คาตานะ Yume ชุดท่าของตัวเอง = ชุด 1 ของคาตานะ (ไม่มีตีชัก) -> เริ่มจากค่าของคาตานะ / วางก่อนแถวคาตานะ
        rows = {r: dict(v, clip=ykatana_name(v["clip"])) for r, v in t["คาตานะ"].items() if not r.startswith("ตีชัก")}
        new = {}
        for k, v in t.items():
            if k == "คาตานะ":
                new["คาตานะ Yume"] = rows
            new[k] = v
        import apply_attack_timing as aat
        table.write_text(aat.dump_table(new), encoding="utf-8")
        say("  attack_timing.json: + แถวคาตานะ Yume (เริ่มจากค่าของคาตานะ)")
        t = new
    if "--sync-timing" in sys.argv:
        sync_timing(table, t, ("เคียว", "คาตานะ Yume"))
    say("  apply_attack_timing.py:")
    run("apply_attack_timing.py")


def sync_timing(table, t, weapons):
    """--sync-timing: แถวของอาวุธที่ผู้ใช้ทำท่าใหม่ -> len = ความยาวคลิปจริง / skip ย่อขยายตามสัดส่วนเดิม (ปัด 2 ตำแหน่ง)
    ไม่ทำเองทุกครั้ง: ผู้ใช้อาจตั้ง len ไม่เท่าคลิปโดยตั้งใจ (ตัดท่าก่อนจบ) — apply_attack_timing แค่เตือน"""
    import apply_attack_timing as aat
    clips = aat.all_clip_lengths()
    changed = []
    for w in weapons:
        for r, row in t.get(w, {}).items():
            cl = clips.get(row["clip"])
            if cl is None or abs(cl - float(row["len"])) <= 1e-3:
                continue
            old = (row["len"], row["skip"])
            skip = min(cl, round(float(row["skip"]) * cl / float(row["len"]), 2))
            row["len"], row["skip"] = round(cl, 4), skip
            changed.append(f"{w} {r}: len {old[0]:g}->{row['len']:g} skip {old[1]:g}->{skip:g}")
    if changed:
        table.write_text(aat.dump_table(t), encoding="utf-8")
    for c in changed:
        say("  attack_timing.json: " + c)
    if not changed:
        say("  attack_timing.json: ความยาวตรงคลิปแล้ว")


def main():
    say(f"แพ็ก: {PACK}")
    build_assets()
    build_geometry()
    place_from_rigs()
    build_attachables()
    build_clips()
    patch_entity()
    patch_ac()
    patch_rc()
    build_bp()
    remove_scythe_skills()
    build_fx_and_timing()
    if KEPT:
        say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ ({len(KEPT)}): {', '.join(KEPT)}")
    if BACKUP:
        say(f"สำรองไฟล์ก่อนแก้: {BACKUP}")
    say("เสร็จ")


if __name__ == "__main__":
    main()

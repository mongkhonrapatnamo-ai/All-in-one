# -*- coding: utf-8 -*-
"""
patch_bow_fx.py — particle ของผู้ใช้สำหรับธนู (Pink Bow)  (19 ต.ค. 2026)
  ผู้ใช้: @Downloads/สกิล-20261018T220106Z-1-001.zip "อันนี้สกิล particle ของ สกิลกับยิง ธรรมดา"
  ใน zip มี 3 ชุด (identifier shadow:...):
    Bows1  bow_s1_hit_flash / _ring / _sparks        ทองชมพู  = สกิล 1 (ธนูระเบิด) ตอนระเบิด  -> สคริปต์ปล่อยที่จุดระเบิด (bow.js blast)
    Bows2  bow_s2_launch_bolts / _glow / _sparks     ม่วงชมพู = สกิล 2 (ธนูสายฟ้า) ตอนยิง     -> ท่า (mb_fx: fx_skill_29 วิ CFG.s2.at)
    Bows3  bow_s3_launch_streaks / _puff / _ring     ขาวชมพู = ยิงปกติ ตอนปล่อยสาย           -> ท่า (เลเยอร์แขน: end_bw_shot)
  ชุดตอนยิง (Bows2/3) ผู้ใช้ทำให้พุ่งไปทาง +z ของ emitter ที่สูง 1.2 (กรอบตัวผู้เล่น) -> ต้องปล่อยจากท่าของผู้เล่น (ผูกกับตัว)
    + ใส่ minecraft:emitter_local_space (position + rotation) ให้หันตามตัว (parametric ใช้แกนโลกถ้าไม่ใส่) — ที่เหลือเหมือนของผู้ใช้ทุกอย่าง
  (19 ต.ค. ค่ำ) ผู้ใช้: ยิงปกติ particle อยู่บนหัว ใกล้ตัวเกิน ไม่อยู่ตรงธนู -> ราก player ในเกมอยู่ระดับตา (1.2 ของผู้ใช้ = เหนือหัว)
    -> ปล่อยที่ locator ปลายลูกธนูตอนปล่อย (geometry.mb_bow_loc แบบ mb_axe_loc ของขวาน) + ตัดความสูง 1.2 ในสำเนาออก (drop_height)
  ลำดับ: python tools/patch_bow_fx.py (รันซ้ำได้ เจอว่าแก้แล้ว = ข้าม / สำรองก่อนแก้ใน _backup/bow_<เวลา>)
  สำเนา zip ต้นฉบับเก็บไว้ที่ bow + prompt/ (ไม่แตะไฟล์ใน Downloads)
"""
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bow as bb  # noqa: E402
import packpaths as _pp  # noqa: E402
import jsonc  # noqa: E402
import patch_fx_spear as pfs  # noqa: E402

ZIP_SRC = Path(r"C:\Users\Admin\Downloads\สกิล-20261018T220106Z-1-001.zip")
ZIP = bb.WORK / "bow + prompt" / "สกิล particle (ผู้ใช้) - สกิล-20261018T220106Z-1-001.zip"
RP = bb.RP
FX_FILE = RP / "animations/mb_bow_fx.animation.json"
ARM = RP / "animation_controllers/mb_arm_layer.ac.json"
FXAC = RP / "animation_controllers/mb_fx.ac.json"
ENT = RP / "entity/player.entity.json"
S2_AT = 1.0           # = bow.js CFG.s2.at (วิที่ปล่อยลูกในท่า Skill-Bow-2) — (21 ต.ค. 19:15) ท่าใหม่ของผู้ใช้ 0.45 -> 1.0
S2_LEN = 1.25        # = ความยาวท่า Skill-Bow-2 (0.85 -> 1.25)
SHOT_MIN = 0.3        # = bow.js CFG.shot.minDraw (6 tick) ง้างน้อยกว่านี้ไม่ยิง -> ไม่มี particle
LAUNCH = ("bow_s2_", "bow_s3_")
# (19 ต.ค. ค่ำ) ผู้ใช้: "particle ของยิงธรรมดา มันต้องอยู่ห่างไปข้างหน้าหน่อย ... มันอยู่บนหัวด้วย ไม่ได้อยู่ตรงธนู" -> ปล่อยที่ locator ปลายลูก
LOC_FILE = RP / "models/entity/mb_bow_loc.geo.json"
RC = RP / "render_controllers/mb_player.rc.json"
LOC_AT = {"mb_bw_shot": ("Bow-Aim", None), "mb_bw_s2": ("Skill-Bow-2", S2_AT)}     # None = ท้ายคลิป (ง้างสุด)
LOC_ROT = (0, 180, 0)
# ชื่อสั้นใน player.entity.json particle_effects -> identifier ของผู้ใช้
SHORT = {f"bow_{p}_{n}": f"shadow:bow_{p}_{k}_{n}" for p, k, ns in (("s2", "launch", ("bolts", "glow", "sparks")),
                                                               ("s3", "launch", ("streaks", "puff", "ring")))
         for n in ns}


def copy_zip():
    if not ZIP.exists():
        if not ZIP_SRC.exists():
            raise SystemExit(f"✘ ไม่มี {ZIP.name} และไม่มี {ZIP_SRC}")
        shutil.copy2(ZIP_SRC, ZIP)
        bb.say(f"  สำเนา zip -> bow + prompt/{ZIP.name}")


def drop_height(d, base):
    """(19 ต.ค. ค่ำ) ชุดตอนยิง: ตัดความสูง 1.2 ของผู้ใช้ออก — ตอนนี้ปล่อยที่ locator ปลายลูก (ราก player ในเกมอยู่ระดับตา -> 1.2 = เหนือหัว)
    offset [x, 1.2, z] -> [x, 0, z] / relative_position y: 1.2 -> 0, "1.2 + ..." -> "..." """
    n = 0
    for comp in d["particle_effect"]["components"].values():
        if not isinstance(comp, dict):
            continue
        for key in ("offset", "relative_position"):
            v = comp.get(key)
            if not isinstance(v, list) or len(v) != 3:
                continue
            if isinstance(v[1], (int, float)) and abs(v[1] - 1.2) < 1e-9:
                v[1] = 0
                n += 1
            elif isinstance(v[1], str) and v[1].startswith("1.2 + "):
                v[1] = v[1][len("1.2 + "):]
                n += 1
    if n == 0:
        raise SystemExit(f"✘ {base}: ไม่เจอความสูง 1.2 ของผู้ใช้ — particle เปลี่ยนแบบไปแล้ว ดูก่อน")


def install():
    """particle + ลาย จาก zip -> RP/particles, RP/textures/particle (ไฟล์ที่ต่าง = ผู้ใช้แก้แล้ว ไม่ทับ)"""
    from PIL import Image
    n = 0
    files = []                                         # zip ของผู้ใช้ = zip ซ้อน (สกิล/Bows1.zip ...) -> [(path, bytes)]
    with zipfile.ZipFile(ZIP) as z:
        for name in z.namelist():
            if name.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(z.read(name))) as zz:
                    files += [(f"/{name}/{m}", zz.read(m)) for m in zz.namelist() if not m.endswith("/")]
            elif not name.endswith("/"):
                files.append((f"/{name}", z.read(name)))
    for name, raw in files:
        name = name.replace("\\", "/")
        base = name.rsplit("/", 1)[-1]
        if name.endswith(".particle.json") and "/particles/" in name:
            d = json.loads(raw.decode("utf-8-sig"))
            ident = d["particle_effect"]["description"]["identifier"]
            if not re.fullmatch(r"shadow:bow_s[123]_[a-z_]+", ident) or base != ident.split(":")[1] + ".particle.json":
                raise SystemExit(f"✘ {name}: identifier {ident} ไม่ตรงแบบที่รู้จัก")
            # (20 ต.ค.) ลายอยู่โฟลเดอร์ย่อยตามอาวุธ -> แก้ path ลายในสำเนาให้ตรง (tools/packpaths.py)
            brp = d["particle_effect"]["description"]["basic_render_parameters"]
            if isinstance(brp.get("texture"), str):
                brp["texture"] = _pp.ref_texture(brp["texture"])
            legacy = None
            if base.startswith(LAUNCH):
                comps = d["particle_effect"]["components"]
                d["particle_effect"]["components"] = {"minecraft:emitter_local_space": {"position": True, "rotation": True}, **comps}
                legacy = (json.dumps(d, ensure_ascii=False, indent="\t") + "\n").encode("utf-8")   # รุ่นแรก (19 ต.ค. เช้า)
                drop_height(d, base)
            out = (json.dumps(d, ensure_ascii=False, indent="\t") + "\n").encode("utf-8")
            dst = RP / "particles" / base
            if legacy and dst.exists() and dst.read_bytes() == legacy:      # ของเราเอง รุ่นก่อน -> ทับได้
                bb.backup(dst)
                dst.write_bytes(out)
                n += 1
                continue
        elif base.endswith(".png") and "/textures/particle/" in name:
            out = raw
            Image.open(io.BytesIO(out)).verify()
            dst = RP / "textures/particle" / base
        else:
            continue
        if dst.exists():
            if dst.read_bytes() != out:
                bb.KEPT.append(dst.relative_to(bb.PACK).as_posix())
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(out)
        n += 1
    bb.say(f"  particle ของผู้ใช้: เขียน {n} ไฟล์ (RP/particles/bow_s*.particle.json + textures/particle/bow_s*_texture.png)")


def locator_points():
    """จุดปล่อย particle (พิกัดไฟล์ geometry, px จากเท้า หน้า = -z) = ปลายลูกธนูตอนปล่อย: ยิงปกติ = Bow-Aim ง้างสุด / สกิล 2 = Skill-Bow-2 วิ S2_AT
    (23 ต.ค.) ธนูใหม่ sci-fi: คำนวณจาก rig sci-fi-bow-body.bbmodel (tools/scifi_bow_install.py) — ธนูเดิม (bow_models / BowRig) เลิกใช้"""
    import scifi_bow_install as sbi
    sbi.LOC_AT = {k: (clip, S2_AT if t is not None else None) for k, (clip, t) in LOC_AT.items()}
    return {k: [round(x, 3) + 0.0 for x in v] for k, v in sbi.locator_points().items()}


def build_loc():
    """geometry.mb_bow_loc = locator ล้วน (แยกจากเมช — locator ปน poly_mesh แล้วเมชไม่ขึ้น 19 ก.ย.) แบบ mb_axe_loc ของขวาน
    bone mb_bw_fx ไม่มีแม่ ไม่มีท่า = กรอบตัวผู้เล่น / หมุน locator 180 = แกน +z ของ particle ชี้หน้า (หน้าในไฟล์ geometry = -z)"""
    pts = locator_points()
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_bow_loc", "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "mb_bw_fx", "pivot": [0, 0, 0],
                   "locators": {k: {"offset": v, "rotation": list(LOC_ROT)} for k, v in pts.items()}}]}]}
    head = ("// สร้างโดย tools/patch_bow_fx.py — geometry locator ล้วนของธนู: จุดปล่อย particle ตอนยิง (ปลายลูกธนูตอนปล่อย)\n"
            f"// mb_bw_shot = ยิงปกติ (Bow-Aim ง้างสุด) / mb_bw_s2 = สกิล 2 (Skill-Bow-2 วิ {S2_AT:g}) — แก้ท่าแล้ว รัน python tools/patch_bow_fx.py ใหม่\n"
            f"// rotation {list(LOC_ROT)} = ให้ +z ของ particle ชี้หน้า — ถ้าในเกมพุ่งไปข้างหลัง เปลี่ยน LOC_ROT ในสคริปต์เป็น (0, 0, 0)\n")
    out = (head + json.dumps(geo, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if LOC_FILE.exists() and "patch_bow_fx.py" not in LOC_FILE.read_text(encoding="utf-8", errors="replace")[:200]:
        bb.KEPT.append(LOC_FILE.relative_to(bb.PACK).as_posix())
    elif not LOC_FILE.exists() or LOC_FILE.read_bytes() != out:
        bb.backup(LOC_FILE)
        LOC_FILE.write_bytes(out)
        bb.say(f"  locator: models/entity/{LOC_FILE.name} " + " / ".join(f"{k} {v}" for k, v in pts.items()))
    n = 0
    old = '"mb_axe_loc": "geometry.mb_axe_loc",'
    n += bb.patch(ENT, '"mb_bow_loc"', old, old + '\n        "mb_bow_loc": "geometry.mb_bow_loc",')
    old = ('{\n          "controller.render.mb_player_bow": "!variable.is_first_person && !variable.map_face_icon && '
           '!variable.is_paperdoll && (variable.mb_hold_bow ?? 0.0)"\n        },')
    n += bb.patch(ENT, '"controller.render.mb_bow_loc"', old, old +
                  '\n        {\n          "controller.render.mb_bow_loc": "!variable.is_first_person && !variable.map_face_icon && '
                  '!variable.is_paperdoll && (variable.mb_hold_bow ?? 0.0)"\n        },')
    jsonc.load(str(ENT))
    old = '    "controller.render.mb_axe_loc": {'
    new = ('    "controller.render.mb_bow_loc": {\n      "geometry": "Geometry.mb_bow_loc",\n'
           '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
           '      "textures": [ "Texture.mb_bow" ]\n    },\n' + old)
    n += bb.patch(RC, '"controller.render.mb_bow_loc"', old, new)
    jsonc.load(str(RC))
    bb.say(f"  locator ธนู: แก้ {n} จุด (player.entity.json geometry + render_controllers / mb_player.rc.json)")


def fx_clips():
    anims = {
        "animation.mb.fx_bow_shot": {"animation_length": 0.05, "particle_effects": {
            "0.0": [{"effect": e, "locator": "mb_bw_shot"} for e in ("bow_s3_streaks", "bow_s3_puff", "bow_s3_ring")]}},
        "animation.mb.fx_skill_29": {"animation_length": S2_LEN, "particle_effects": {
            f"{S2_AT:g}": [{"effect": e, "locator": "mb_bw_s2"} for e in ("bow_s2_bolts", "bow_s2_glow", "bow_s2_sparks")]}},
    }
    data = {"format_version": "1.8.0", "animations": anims}
    p = FX_FILE
    head = ("// สร้างโดย tools/patch_bow_fx.py — particle ของผู้ใช้ (zip สกิล) ตอนยิงธนู\n"
            "// fx_bow_shot = ยิงปกติ (เลเยอร์แขน end_bw_shot) / fx_skill_29 = สกิล 2 ตอนปล่อยลูก (mb_fx) — สกิล 1 ระเบิด = bow.js\n")
    out = (head + json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if p.exists() and p.read_bytes() != out:
        if "patch_bow_fx.py" not in p.read_text(encoding="utf-8", errors="replace")[:200]:
            bb.KEPT.append(p.relative_to(bb.PACK).as_posix())
            return anims
        bb.backup(p)
    if not p.exists() or p.read_bytes() != out:
        p.write_bytes(out)
        bb.say(f"  ท่า fx: animations/{p.name} (fx_bow_shot / fx_skill_29)")
    return anims


def patch_entity():
    n = 0
    old = '"mb_axe_hit3": "mb:axe_normal_attack"'
    n += bb.patch(ENT, '"bow_s3_streaks"', old, old + "".join(f',\n        "{k}": "{v}"' for k, v in SHORT.items()))
    old = '"mb.bow_aim_end": "animation.player_Epic_Fight.Bow-Aim-End",'
    n += bb.patch(ENT, '"mb.fx_bow_shot"', old, old + '\n        "mb.fx_bow_shot": "animation.mb.fx_bow_shot",'
                  '\n        "mb.fx_skill_29": "animation.mb.fx_skill_29",')
    jsonc.load(str(ENT))
    bb.say(f"  player.entity.json: แก้ {n} จุด (particle_effects bow_s2_* / bow_s3_* + mb.fx_bow_shot / mb.fx_skill_29)")


def patch_arm():
    """ปล่อยสายหลังง้าง >= SHOT_MIN วิ (= สคริปต์ยิงจริง) -> end_bw_shot = end_bw + particle ยิงปกติ"""
    text, nl = bb.read(ARM)
    if '"end_bw_shot"' in text:
        return
    old = '{ "end_bw": "!v.mb_bow_aim" } ],'
    if text.count(old) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: หาทางออกของ hold_bw ไม่เจอ")
    cond = f"!v.mb_bow_aim && v.mb_hold_bow && !q.is_using_item && q.life_time - v.mb_sh >= {SHOT_MIN:g}"   # (19 ต.ค.) ย่อตอนปล่อยก็ยิง
    text = text.replace(old, f'{{ "end_bw_shot": "{cond}" }}, ' + old)
    m = re.search(r'\n        "end_bw": \{\n.*?\n        \},\n', text, re.S)
    if not m:
        raise SystemExit("✘ mb_arm_layer.ac.json: หา state end_bw ไม่เจอ")
    blk = m.group(0)
    a = '[ { "mb.bow_aim_end": "1.0" } ]'
    if blk.count(a) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: end_bw ไม่ได้เล่น mb.bow_aim_end แบบเดิม")
    new = (blk.replace('"end_bw": {', '"end_bw_shot": {').replace(a, '[ { "mb.bow_aim_end": "1.0" }, "mb.fx_bow_shot" ]')
           .replace('\n        "end_bw_shot"', '\n        // (19 ต.ค.) ยิงปกติจริง (ง้างพอ) = end_bw + particle ของผู้ใช้ (tools/patch_bow_fx.py)\n        "end_bw_shot"', 1))
    text = text[:m.end()] + new.lstrip("\n") + text[m.end():]
    bb.backup(ARM)
    bb.write(ARM, text, nl)
    jsonc.load(str(ARM))
    bb.say("  mb_arm_layer.ac.json: + end_bw_shot (particle ยิงปกติ)")


def patch_fx_ac(anims):
    text, nl = bb.read(FXAC)
    header, body = pfs.split_header(text)
    d = json.loads(body)
    if pfs.dumps(d) + "\n" != body:
        raise SystemExit("✘ mb_fx.ac.json: รูปแบบไฟล์ไม่ตรงแบบ build_player — แก้แบบ dump ไม่ได้ ดูก่อน")
    ctl = d["animation_controllers"]["controller.animation.mb_fx"]
    if "fx_skill_29" in ctl["states"]:
        return
    ctl["states"] = pfs.add_skill(ctl["states"], anims, 29)
    bb.backup(FXAC)
    bb.write(FXAC, header + pfs.dumps(d) + "\n", nl)
    jsonc.load(str(FXAC))
    bb.say("  mb_fx.ac.json: + fx_skill_29 (particle สกิล 2 ธนู)")


def main():
    bb.say(f"แพ็ก: {bb.PACK}")
    copy_zip()
    install()
    anims = fx_clips()
    patch_entity()
    build_loc()
    patch_arm()
    patch_fx_ac(anims)
    if bb.KEPT:
        bb.say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(bb.KEPT)}")
    if bb.BACKUP.exists():
        bb.say(f"สำรองไฟล์ก่อนแก้: {bb.BACKUP}")
    bb.say("เสร็จ")


if __name__ == "__main__":
    main()

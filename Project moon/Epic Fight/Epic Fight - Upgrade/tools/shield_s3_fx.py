# -*- coding: utf-8 -*-
"""
shield_s3_fx.py — โล่ Aegis สกิล 3 "ผนึกระเบิด" ตามท่าใหม่ของผู้ใช้ (Skill-Shield-3 3.8 วิ)  (21 ต.ค. 2026)
  ผู้ใช้: "สกิล 3 โล่ทำเสร็จแล้ว ลงทุกแพ็กที่มีโล่ให้หน่อย แล้วก็ปรับให้หน่อยนะ อนิเมชั่นจะชาร์จพลัง 0.7 - 1.8
          แล้วก็ระเบิดพลังตอน 2.15 ให้ดูแบบมีแรงกดดันมหาศาลอะ" + "จบที่วิที่ 3 ของระเบิดพลัง ก็ปรับ particle ให้ใหม่ให้หน่อยนะ"
  จังหวะ (วินาทีในคลิป) = T ข้างล่าง — skill_shield.js CFG.s3 ต้องตรงกัน (ปล่อย particle / ดาเมจ / จอสั่น)
    ชาร์จ    0.7 - 1.8   ตราผนึก + วงนับถอยหลังหดเข้าหาตัว (ถี่ขึ้นเรื่อย ๆ) + ใบมีดหุบเข้า + พลังดูดเข้า + พื้นสั่นเศษหินกระเด็นถี่ขึ้น
    อัดแน่น  1.8 - 2.15  แกนพลังกลางตัวสว่างขึ้น บีบตัวสั่น (mb:sh_s3_core)
    ระเบิด   2.15 - 3.0  แสงปล่อย + คลื่นระเบิด + เศษ + รอยไหม้ (ของผู้ใช้) + คลื่นกระแทกพื้น 3 ชั้นถึงรัศมี 15 + ลมแรงพุ่งออกรอบตัว — จบในวิ 3.0
  ของผู้ใช้ (shadow:seal_* zip เดิม — ตั้งไว้ชาร์จ 5 วิ): แก้แค่เวลา (active_time / อายุ / ความเร็วหุบ) ให้ลงช่วงข้างบน — รูป สี ลาย เท่าเดิม
    seal_timer อายุ = variable.life (สคริปต์ส่งเวลาที่เหลือถึงระเบิด) -> ทุกวงหดถึงกลางพอดีตอนระเบิด
  ของใหม่ (mb:sh_s3_*): quake / core / shock / gust + ลายวงแหวน textures/particle/shield/mb_sh_ring.png (สร้างเอง)
  เสียง: build_fx SKILL 27 = ชาร์จ sh_s3 ที่ 0.7 / ระเบิด sh_boom ที่ 2.15 (+ คลิป fx_skill_27 ใน mb_fx.animation.json) / สคริปต์หยุดเสียงชาร์จตอนระเบิด
  ความยาวล็อกสกิล 27 = 3.8 (โซ่ v.mb_len + skill_len.js)
  รันซ้ำได้ (เท่าเดิม = ข้าม) / สำรองก่อนแก้ _backup/bow_<เวลา> (ตัวสำรองกลางของ build_bow)
  python tools/shield_s3_fx.py
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bow as bb  # noqa: E402
import jsonc  # noqa: E402

T = {"charge": 0.7, "charge_end": 1.8, "boom": 2.15, "end": 3.0, "len": 3.8}
CHARGE = round(T["boom"] - T["charge"], 3)          # 1.45 วิ ตั้งแต่เริ่มชาร์จถึงระเบิด
BLAST = round(T["end"] - T["boom"], 3)              # 0.85 วิ ระเบิดถึงจบ
RP = bb.RP
PACK_RP = Path(str(bb.PACK)) / "RP"
MARK = "tools/shield_s3_fx.py"
RED, EMBER, WHITE, DARK = (1.0, 0.25, 0.22), (1.0, 0.55, 0.3), (1.0, 1.0, 1.0), (0.45, 0.12, 0.1)
GLOW, STAR, STREAK = bb.GLOW, bb.STAR, bb.STREAK
RING = bb._pp.ref_texture("textures/particle/mb_sh_ring")
U = "(v.particle_age / v.particle_lifetime)"


# ═════════════ ของผู้ใช้: ย่อเวลาให้ลงจังหวะท่าใหม่ ═════════════

def seal_timing():
    """{ชื่อ: {path ใน components: ค่าใหม่}} — ค่าเดิมทำไว้สำหรับชาร์จ 5 วิ"""
    close = round((9.40 - 0.90) / CHARGE, 2)        # ใบมีดหุบจากรัศมี 9.4 ถึง 0.9 ในช่วงชาร์จ (เดิม 1.72 = 5 วิ)
    return {
        "seal_sigil": {("minecraft:particle_lifetime_expression", "max_lifetime"): round(T["end"] - T["charge"], 3)},
        "seal_timer": {("minecraft:particle_lifetime_expression", "max_lifetime"): f"variable.life > 0.05 ? variable.life : {CHARGE:g}"},
        "seal_blades": {("minecraft:emitter_lifetime_once", "active_time"): CHARGE,
                        ("minecraft:emitter_shape_point", "offset"): None},           # None = ใช้ fix_blades
        "seal_intake": {("minecraft:emitter_lifetime_once", "active_time"): round(CHARGE - 0.35, 3),
                        ("minecraft:particle_lifetime_expression", "max_lifetime"): "math.random(0.35, 0.6)"},
        "seal_blast": {("minecraft:particle_lifetime_expression", "max_lifetime"): BLAST},
        "seal_scorch": {("minecraft:particle_lifetime_expression", "max_lifetime"): BLAST},
        "seal_shards": {("minecraft:particle_lifetime_expression", "max_lifetime"): BLAST},
    }, close


def patch_seals():
    table, close = seal_timing()
    n = 0
    for name, edits in table.items():
        hits = list(PACK_RP.glob(f"particles/**/{name}.particle.json"))
        if len(hits) != 1:
            raise SystemExit(f"✘ หา {name}.particle.json ไม่เจอ/เจอซ้ำ: {hits}")
        p = hits[0]
        raw = p.read_bytes().decode("utf-8-sig")
        d = json.loads(jsonc.strip(raw))
        comps = d["particle_effect"]["components"]
        for (comp, key), val in edits.items():
            if val is None:                             # ใบมีด: ความเร็วหุบใน offset
                comps[comp][key] = [re.sub(r"variable\.emitter_age \* [0-9.]+", f"variable.emitter_age * {close:g}", s)
                                    if isinstance(s, str) else s for s in comps[comp][key]]
            else:
                comps[comp][key] = val
        out = json.dumps(d, ensure_ascii=False, indent="\t") + "\n"
        if out != raw:
            bb.backup(p)
            p.write_bytes(out.encode("utf-8"))
            n += 1
    return n


# ═════════════ ของใหม่: แรงกดดัน ═════════════

def particles():
    P = {}
    # ชาร์จ: พื้นสั่น — เศษหิน/ฝุ่นเด้งขึ้นรอบตัว ถี่ขึ้นตามเวลา (แรงกดลงพื้น)
    P["sh_s3_quake"] = bb._pe("mb:sh_s3_quake", STAR, {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"20 + v.emitter_age * {round(160 / CHARGE, 1)}", "max_particles": 220},
        "minecraft:emitter_lifetime_once": {"active_time": CHARGE},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.05, 0], "radius": 8, "plane_normal": "y"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25, 0.45)"},
        "minecraft:particle_initial_speed": "math.random(1.5, 4.0)",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-300, 300)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -22, 0]},
        "minecraft:emitter_initialization": {"creation_expression": ""},
        "minecraft:particle_appearance_billboard": {"size": ["0.05 + v.particle_random_4 * 0.08", "0.05 + v.particle_random_4 * 0.08"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(EMBER, DARK, 0.9, 0.2)}, material="particles_alpha")
    # ให้เศษเด้ง "ขึ้น" (disc ไม่มีทิศ = ทุกทาง -> ใส่ทิศขึ้นเอง)
    P["sh_s3_quake"]["particle_effect"]["components"]["minecraft:emitter_shape_disc"]["direction"] = [
        "(v.particle_random_1 - 0.5) * 0.4", 1, "(v.particle_random_2 - 0.5) * 0.4"]
    del P["sh_s3_quake"]["particle_effect"]["components"]["minecraft:emitter_initialization"]
    # อัดแน่น: แกนพลังกลางตัว บีบตัวสั่น สว่างขึ้นจนระเบิด
    P["sh_s3_core"] = bb._pe("mb:sh_s3_core", GLOW, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 40, "max_particles": 16},
        "minecraft:emitter_lifetime_once": {"active_time": round(T["boom"] - T["charge_end"], 3)},
        "minecraft:emitter_shape_point": {"offset": [0, 1.2, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.18},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(0.5 + v.emitter_age * 3.0) * (0.85 + math.sin(v.particle_age * 2200) * 0.15)",
                     f"(0.5 + v.emitter_age * 3.0) * (0.85 + math.sin(v.particle_age * 2200) * 0.15)"],
            "facing_camera_mode": "lookat_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, RED, 1.0, 0.0)})
    # ระเบิด: คลื่นกระแทกพื้น 3 ชั้น ขยายถึงรัศมี 15 (= ระยะดาเมจ) ห่างกัน ~0.25 วิ — จบในช่วงระเบิด
    P["sh_s3_shock"] = bb._pe("mb:sh_s3_shock", RING, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 4.2, "max_particles": 4},
        "minecraft:emitter_lifetime_once": {"active_time": round(BLAST - 0.3, 3)},
        "minecraft:emitter_shape_point": {"offset": [0, 0.15, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.32},
        "minecraft:particle_appearance_billboard": {
            "size": [f"1.0 + math.pow({U}, 0.55) * 15.0", f"1.0 + math.pow({U}, 0.55) * 15.0"],
            "facing_camera_mode": "emitter_transform_xz", "uv": bb._uv(256, 256)},
        "minecraft:particle_appearance_tinting": {"color": [1.0, f"math.lerp(0.95, 0.45, {U})", f"math.lerp(0.9, 0.35, {U})",
                                                            f"(1.0 - {U}) * 0.95"]}})
    # ระเบิด: ลมแรงพุ่งออกรอบตัว (เส้นลม) ต่อเนื่องถึงจบ
    P["sh_s3_gust"] = bb._pe("mb:sh_s3_gust", STREAK, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 320, "max_particles": 160},
        "minecraft:emitter_lifetime_once": {"active_time": round(BLAST - 0.3, 3)},
        "minecraft:emitter_shape_disc": {"offset": [0, "0.2 + v.particle_random_3 * 2.2", 0], "radius": 1.2, "plane_normal": "y",
                                         "surface_only": True, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.18, 0.3)"},
        "minecraft:particle_initial_speed": "math.random(26, 38)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.2},
        "minecraft:particle_appearance_billboard": {"size": ["0.9 + v.particle_random_4 * 0.9", "0.06 + v.particle_random_4 * 0.04"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, EMBER, 0.9, 0.0)})
    return P


def ring_texture():
    """วงแหวนขาวขอบนุ่ม 256x256 (รัศมี 0.86 ของครึ่งภาพ ความหนา ~0.1) — คลื่นกระแทกพื้น"""
    import numpy as np
    from PIL import Image
    n = 256
    y, x = np.mgrid[0:n, 0:n].astype(float)
    c = (n - 1) / 2
    r = np.hypot(x - c, y - c) / (n / 2)
    alpha = np.exp(-((r - 0.86) / 0.07) ** 2) + 0.35 * np.exp(-((r - 0.72) / 0.16) ** 2) * (r < 0.86)
    img = np.zeros((n, n, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def write_ring():
    import io
    p = Path(str(bb.PACK)) / "RP" / (RING + ".png")
    buf = io.BytesIO()
    ring_texture().save(buf, "PNG")
    data = buf.getvalue()
    if p.exists() and p.read_bytes() == data:
        return 0
    if p.exists():
        bb.backup(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return 1


def write_particle(name, data):
    p = RP / "particles" / f"mb_{name}.particle.json"
    out = (f"// สร้างโดย {MARK} — โล่สกิล 3 แรงกดดัน (แก้ในสคริปต์แล้วรันใหม่)\n"
           + json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if p.exists():
        if MARK not in p.read_text(encoding="utf-8", errors="replace")[:200]:
            bb.KEPT.append(p.relative_to(bb.PACK).as_posix())
            return 0
        if p.read_bytes() == out:
            return 0
        bb.backup(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(out)
    return 1


# ═════════════ เสียง + ความยาวล็อก ═════════════

def patch_sounds():
    """build_fx SKILL 27 + คลิป fx_skill_27 (ไม่รัน build_fx ทั้งไฟล์ — mb_fx.ac.json มีของแก้มือ)"""
    n = 0
    src = (bb.TOOLS / "build_fx.py") if hasattr(bb, "TOOLS") else Path(__file__).resolve().parent / "build_fx.py"
    t = src.read_text(encoding="utf-8")
    new_row = f"    27: [({T['charge']:g}, 'sh_s3'), ({T['boom']:g}, 'sh_boom')],"
    m = re.search(r"^    27: \[.*\],$", t, re.M)
    if not m:
        raise SystemExit("✘ build_fx.py: หาแถว SKILL 27 ไม่เจอ")
    if m.group(0) != new_row:
        t = t[:m.start()] + new_row + t[m.end():]
        bb.backup(src)
        src.write_text(t, encoding="utf-8", newline="")
        n += 1
    fx = RP / "animations/mb_fx.animation.json"
    text, nl = bb.read(fx)
    d = json.loads(jsonc.strip(text))
    clip = d["animations"]["animation.mb.fx_skill_27"]
    want = {"animation_length": round(T["len"] + 0.15, 3),
            "sound_effects": {f"{T['charge']:g}": {"effect": "mb_sh_s3"}, f"{T['boom']:g}": {"effect": "mb_sh_boom"}}}
    if {k: clip.get(k) for k in want} != want:
        key = '\t\t"animation.mb.fx_skill_27": '
        s = text.index(key) + len(key)
        e = text.index("\n\t\t}", s) + len("\n\t\t}")
        import bbjson
        text = text[:s] + bbjson.dumps(dict(clip, **want), 2) + text[e:]
        json.loads(jsonc.strip(text))
        bb.backup(fx)
        bb.write(fx, text, nl)
        n += 1
    return n


def patch_len():
    import ac_chain
    ac = RP / "animation_controllers/mb_player_body.ac.json"
    text, nl = bb.read(ac)
    t2, ch = ac_chain.patch_skill_lens(text, {27: T["len"]})
    if ch:
        bb.backup(ac)
        bb.write(ac, t2, nl)
        import build_skill_len
        build_skill_len.main() if hasattr(build_skill_len, "main") else None
    return int(ch)


def main():
    for t in (GLOW, STAR, STREAK):
        if not (Path(str(bb.PACK)) / "RP" / (t + ".png")).exists():
            raise SystemExit(f"✘ ไม่มีลาย {t}.png (สร้างโดย build_bow.py)")
    s = patch_seals()
    r = write_ring()
    P = particles()
    w = sum(write_particle(k, v) for k, v in P.items())
    snd = patch_sounds()
    ln = patch_len()
    bb.say(f"โล่สกิล 3: particle ของผู้ใช้ปรับเวลา {s} ไฟล์ / ใหม่ {len(P)} ตัว (เขียน {w}) {', '.join('mb:' + k for k in P)} / "
           f"ลายวงแหวน {r} / เสียง {snd} / ความยาวล็อก {ln} — จังหวะ {T}")
    if bb.KEPT:
        bb.say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(bb.KEPT)}")
    if bb.BACKUP.exists():
        bb.say(f"สำรองไฟล์ก่อนแก้: {bb.BACKUP}")


if __name__ == "__main__":
    main()

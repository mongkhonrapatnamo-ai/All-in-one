# -*- coding: utf-8 -*-
"""
build_guitar_fx.py — particle สีขาวเพิ่มของเคียวกีต้า (Guitasyckle) สกิล 1-3  (19 ต.ค. 2026 ดึก)
  ผู้ใช้ (ทำท่าสกิลกีตาร์ใหม่เสร็จแล้ว): "particle ของสกิล 1 2 ก็เพิ่มเติมให้หน่อย มีมันดูดีกว่านี้หน่อย
    เวลาสกิล 1 ก็มีเหมือนละอองสีขาว ส่วนสกิล 2 ทุกครั้งที่เล่น particle ให้มี aura สีขาวพุ่งออกมาทุกครั้ง ตอนที่เป็นจังหวะที่บอกมา
    ให้อยู่กับที่ด้วย สกิล 2 นะ ส่วนสกิลสาม ก็เหมือนสกิล 2 เลย แต่แค่หันหน้าแล้วปล่อย particle ไปตามที่หันได้"
  เพิ่มจาก particle ในโจทย์ (shadow:riff_*) — ไม่แทน / สคริปต์ปล่อยที่จุดในโลก (BP/scripts/skill_guitar.js) = อยู่กับที่ ไม่ตามตัว
    สกิล 1  mb:gt_s1_swirl  ละอองขาวหมุนรอบตัวตอนหมุนตัว (วิ CFG.s1.swirlAt)  / mb:gt_s1_mist  หมอกขาวจาง ๆ รอบตัว
            mb:gt_s1_dust   ละอองขาวแตกออกรอบตัวตอนฟาด (วิ CFG.s1.at) / mb:gt_s1_glint ประกายดาวขาว
    สกิล 2  mb:gt_aura_ring วงคลื่นขาวแผ่บนพื้น / mb:gt_aura_rise ไอขาวพุ่งขึ้น / mb:gt_aura_flash แสงขาวกลางตัว — ทุกจังหวะดีด ที่จุดเดิม
    สกิล 3  mb:gt_aura_flash + mb:gt_aura_wave (ไอขาวพุ่งไปทางที่หัน) + mb:gt_aura_cone (ก้อนแสงตามไป) — ทิศ = ทางที่หันตอนดีดแต่ละครั้ง
            (อ่าน variable.dir_x / dir_z จากสคริปต์)
  ลาย: textures/particle/mb_bow_glow / mb_bow_star / mb_bow_streak (ลายขาวของธนู ย้อมสีในนี้)
  รันซ้ำได้ (เท่าเดิม = ข้าม / ไฟล์ที่ไม่ใช่ของสคริปต์นี้ = ไม่ทับ)
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bow as bb  # noqa: E402

RP = bb.RP
MARK = "tools/build_guitar_fx.py"
WHITE, ICE, PEARL = (1.0, 1.0, 1.0), (0.82, 0.92, 1.0), (0.95, 0.93, 1.0)
GLOW, STAR, STREAK = bb.GLOW, bb.STAR, bb.STREAK
U = "(v.particle_age / v.particle_lifetime)"
DIR2 = ("v.mag = math.sqrt(v.dir_x * v.dir_x + v.dir_z * v.dir_z); v.fx = v.mag > 0.01 ? v.dir_x / v.mag : 0.0; "
        "v.fz = v.mag > 0.01 ? v.dir_z / v.mag : 1.0;")


def shrink(base, rnd="v.particle_random_4", k=0.0):
    s = f"({base}) * (1.0 - {U} * {1 - k})"
    return [s, s]


def particles():
    P = {}
    # ---------------- สกิล 1: ละอองสีขาว ----------------
    P["gt_s1_swirl"] = bb._pe("mb:gt_s1_swirl", GLOW, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 110, "max_particles": 90},
        "minecraft:emitter_lifetime_once": {"active_time": 0.6},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.45, 0.8)"},
        "minecraft:particle_motion_parametric": {"relative_position": [
            f"(1.2 + v.particle_random_1 * 1.5) * math.cos(v.particle_random_2 * 360 + v.particle_age * 560)",
            f"0.25 + v.particle_random_3 * 1.6 + v.particle_age * 0.9",
            f"(1.2 + v.particle_random_1 * 1.5) * math.sin(v.particle_random_2 * 360 + v.particle_age * 560)"]},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.05 + v.particle_random_4 * 0.09"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.95, 0.0)})
    P["gt_s1_mist"] = bb._pe("mb:gt_s1_mist", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 16},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.5, 0], "radius": 1.8, "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.1)"},
        "minecraft:particle_initial_speed": "math.random(0.4, 1.0)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(0.55 + v.particle_random_4 * 0.5) * (0.7 + {U} * 0.6)", f"(0.55 + v.particle_random_4 * 0.5) * (0.7 + {U} * 0.6)"],
            "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, PEARL, 0.35, 0.0)})
    P["gt_s1_dust"] = bb._pe("mb:gt_s1_dust", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 70},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.9, 0], "radius": 0.5, "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.75)"},
        "minecraft:particle_initial_speed": "math.random(5, 11)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.5, 0], "linear_drag_coefficient": 3.2},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.07 + v.particle_random_4 * 0.12"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 1.0, 0.0)})
    P["gt_s1_glint"] = bb._pe("mb:gt_s1_glint", STAR, {
        "minecraft:emitter_rate_instant": {"num_particles": 18},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"offset": [0, 1.0, 0], "radius": 2.6, "plane_normal": "y", "direction": [0, 1, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.6)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.8)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(0.12 + v.particle_random_4 * 0.16) * math.sin({U} * 180)", f"(0.12 + v.particle_random_4 * 0.16) * math.sin({U} * 180)"],
            "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, WHITE, 1.0, 0.2)})
    # ---------------- สกิล 2 (และ 3): aura สีขาวพุ่งออก ทุกจังหวะดีด ----------------
    P["gt_aura_ring"] = bb._pe("mb:gt_aura_ring", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 90},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.15, 0], "radius": 0.6, "plane_normal": "y", "surface_only": True,
                                         "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.45, 0.6)"},
        "minecraft:particle_initial_speed": "math.random(10, 12)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3.0},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.2 + v.particle_random_4 * 0.12"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.95, 0.0)})
    P["gt_aura_rise"] = bb._pe("mb:gt_aura_rise", STREAK, {
        "minecraft:emitter_rate_instant": {"num_particles": 46},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.1, 0], "radius": 1.3, "plane_normal": "y",
                                         "direction": ["(v.particle_random_1 - 0.5) * 0.35", 1, "(v.particle_random_2 - 0.5) * 0.35"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.9)"},
        "minecraft:particle_initial_speed": "math.random(3, 6.5)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.6},
        "minecraft:particle_appearance_billboard": {"size": ["0.55 + v.particle_random_4 * 0.5", "0.06 + v.particle_random_4 * 0.03"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.9, 0.0)})
    P["gt_aura_flash"] = bb._pe("mb:gt_aura_flash", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 2},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 1.0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.32},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(1.6 + v.particle_random_1 * 0.8) * (0.6 + {U} * 0.8)", f"(1.6 + v.particle_random_1 * 0.8) * (0.6 + {U} * 0.8)"],
            "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, PEARL, 0.7, 0.0)})
    # ---------------- สกิล 3: aura พุ่งไปทางที่หัน ----------------
    P["gt_aura_wave"] = bb._pe("mb:gt_aura_wave", STREAK, {
        "minecraft:emitter_initialization": {"creation_expression": DIR2},
        "minecraft:emitter_rate_instant": {"num_particles": 80},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_point": {
            "offset": ["v.fx * 0.8 + (v.particle_random_1 - 0.5) * 0.7", "0.4 + v.particle_random_2 * 1.4",
                       "v.fz * 0.8 + (v.particle_random_3 - 0.5) * 0.7"],
            "direction": ["v.fx + (v.particle_random_2 - 0.5) * 0.9", "(v.particle_random_3 - 0.3) * 0.25",
                          "v.fz + (v.particle_random_1 - 0.5) * 0.9"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.8)"},
        "minecraft:particle_initial_speed": "math.random(9, 15)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.2},
        "minecraft:particle_appearance_billboard": {"size": ["0.7 + v.particle_random_4 * 0.6", "0.08 + v.particle_random_4 * 0.04"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.95, 0.0)})
    P["gt_aura_cone"] = bb._pe("mb:gt_aura_cone", GLOW, {
        "minecraft:emitter_initialization": {"creation_expression": DIR2},
        "minecraft:emitter_rate_instant": {"num_particles": 24},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_point": {
            "offset": ["v.fx * 0.6", "0.6 + v.particle_random_2 * 1.0", "v.fz * 0.6"],
            "direction": ["v.fx + (v.particle_random_2 - 0.5) * 0.7", "(v.particle_random_3 - 0.4) * 0.2",
                          "v.fz + (v.particle_random_1 - 0.5) * 0.7"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.55, 0.85)"},
        "minecraft:particle_initial_speed": "math.random(6, 10)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.6},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(0.45 + v.particle_random_4 * 0.4) * (0.6 + {U} * 0.9)", f"(0.45 + v.particle_random_4 * 0.4) * (0.6 + {U} * 0.9)"],
            "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, PEARL, 0.55, 0.0)})
    return P


def write(name, data):
    p = RP / "particles" / f"mb_{name}.particle.json"
    out = (f"// สร้างโดย {MARK} — เคียวกีต้า particle สีขาว (แก้ในสคริปต์แล้วรันใหม่)\n"
           + json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if p.exists():
        if MARK not in p.read_text(encoding="utf-8", errors="replace")[:200]:
            bb.KEPT.append(p.relative_to(bb.PACK).as_posix())
            return 0
        if p.read_bytes() == out:
            return 0
        bb.backup(p)
    p.write_bytes(out)
    return 1


def main():
    for t in (GLOW, STAR, STREAK):
        if not (RP / (t + ".png")).exists():
            raise SystemExit(f"✘ ไม่มีลาย {t}.png (สร้างโดย build_bow.py)")
    P = particles()
    n = sum(write(k, v) for k, v in P.items())
    bb.say(f"particle เคียวกีต้า: {len(P)} ตัว (เขียน {n}) — " + " / ".join("mb:" + k for k in P))
    if bb.KEPT:
        bb.say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(bb.KEPT)}")


if __name__ == "__main__":
    main()

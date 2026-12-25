# -*- coding: utf-8 -*-
"""
build_shield_fx.py — particle ตีพิเศษของโล่ Aegis (ไม้ 3 พุ่ง)  (21 ต.ค. 2026)
  ผู้ใช้: "การตีครั้งที่ 3 จะเป็นการตีพิเศษ ... พุ่งไปข้างหน้า 3 บล็อก ... มีเอฟเฟค particle พุ่ง แล้วก็เสียงพุ่งเร็ว ๆ แล้วก็ถ้าโดนก็จะมีเสียงกระแทกด้วย"
  สคริปต์ปล่อย (BP/scripts/combo.js bash) ที่จุดในโลก + ส่ง variable.dir_x / dir_z = ทิศที่พุ่ง
    mb:sh_bash_wave   ตอนเริ่มพุ่ง: ลมแดง-ขาวพุ่งไปข้างหน้าหน้าโล่ + แสงวาบ
    mb:sh_bash_trail  ทุกก้าวที่พุ่ง: เส้นลมทิ้งไว้ข้างหลัง (ชี้ไปทางพุ่ง) + ละอองแดงจาง ๆ
    mb:sh_bash_hit    ตอนโดนตัว (ทุกตัว): ประกายแตกกระจาย + วงแสงกระแทก
  สี: โล่แดง (Aegis) แดง/ส้มถ่าน/ขาว / ลาย: textures/particle/bow/mb_bow_glow / _star / _streak (ลายขาวของธนู ย้อมสีในนี้)
  รันซ้ำได้ (เท่าเดิม = ข้าม / ไฟล์ที่ไม่ใช่ของสคริปต์นี้ = ไม่ทับ)
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bow as bb  # noqa: E402

RP = bb.RP
MARK = "tools/build_shield_fx.py"
RED, EMBER, WHITE, PALE = (1.0, 0.25, 0.22), (1.0, 0.55, 0.3), (1.0, 1.0, 1.0), (1.0, 0.85, 0.8)
GLOW, STAR, STREAK = bb.GLOW, bb.STAR, bb.STREAK
U = "(v.particle_age / v.particle_lifetime)"
DIR2 = ("v.mag = math.sqrt(v.dir_x * v.dir_x + v.dir_z * v.dir_z); v.fx = v.mag > 0.01 ? v.dir_x / v.mag : 0.0; "
        "v.fz = v.mag > 0.01 ? v.dir_z / v.mag : 1.0;")


def shrink(base):
    s = f"({base}) * (1.0 - {U})"
    return [s, s]


def particles():
    P = {}
    P["sh_bash_wave"] = bb._pe("mb:sh_bash_wave", STREAK, {
        "minecraft:emitter_initialization": {"creation_expression": DIR2},
        "minecraft:emitter_rate_instant": {"num_particles": 60},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_point": {
            "offset": ["(v.particle_random_1 - 0.5) * 0.9 * v.fz", "(v.particle_random_2 - 0.5) * 1.3",
                       "-(v.particle_random_1 - 0.5) * 0.9 * v.fx"],
            "direction": ["v.fx + (v.particle_random_3 - 0.5) * 0.5", "(v.particle_random_4 - 0.5) * 0.25",
                          "v.fz + (v.particle_random_2 - 0.5) * 0.5"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.34)"},
        "minecraft:particle_initial_speed": "math.random(12, 20)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 4.5},
        "minecraft:particle_appearance_billboard": {"size": ["0.55 + v.particle_random_4 * 0.5", "0.05 + v.particle_random_4 * 0.03"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, RED, 0.95, 0.0)})
    P["sh_bash_trail"] = bb._pe("mb:sh_bash_trail", STREAK, {
        "minecraft:emitter_initialization": {"creation_expression": DIR2},
        "minecraft:emitter_rate_instant": {"num_particles": 14},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        # เส้นลมรอบตัว (ข้างลำตัว/หัว/เท้า) วิ่งตามทิศที่พุ่งช้า ๆ แล้วจางเร็ว = ทิ้งเป็นทางไว้ข้างหลัง
        "minecraft:emitter_shape_point": {
            "offset": ["(v.particle_random_1 - 0.5) * 1.1 * v.fz", "(v.particle_random_2 - 0.5) * 1.6",
                       "-(v.particle_random_1 - 0.5) * 1.1 * v.fx"],
            "direction": ["v.fx", "0", "v.fz"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.14, 0.24)"},
        "minecraft:particle_initial_speed": "math.random(2, 5)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 5},
        "minecraft:particle_appearance_billboard": {"size": ["0.7 + v.particle_random_4 * 0.6", "0.04 + v.particle_random_4 * 0.025"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(PALE, RED, 0.75, 0.0)})
    P["sh_bash_trail_mote"] = bb._pe("mb:sh_bash_trail_mote", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 6},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"half_dimensions": [0.35, 0.8, 0.35], "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25, 0.45)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.7)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.4, 0], "linear_drag_coefficient": 2},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.1 + v.particle_random_4 * 0.12"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(EMBER, RED, 0.8, 0.0)})
    P["sh_bash_hit"] = bb._pe("mb:sh_bash_hit", STAR, {
        "minecraft:emitter_rate_instant": {"num_particles": 34},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.4)"},
        "minecraft:particle_initial_speed": "math.random(5, 10)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -6, 0], "linear_drag_coefficient": 3},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.1 + v.particle_random_4 * 0.12"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, EMBER, 1.0, 0.0)})
    P["sh_bash_hit_flash"] = bb._pe("mb:sh_bash_hit_flash", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 2},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.22},
        "minecraft:particle_appearance_billboard": {
            "size": [f"(0.9 + v.particle_random_1 * 0.4) * (0.5 + {U} * 0.9)", f"(0.9 + v.particle_random_1 * 0.4) * (0.5 + {U} * 0.9)"],
            "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, RED, 0.8, 0.0)})
    return P


def write(name, data):
    p = RP / "particles" / f"mb_{name}.particle.json"
    out = (f"// สร้างโดย {MARK} — โล่ Aegis ตีพิเศษ (แก้ในสคริปต์แล้วรันใหม่)\n"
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


def main():
    for t in (GLOW, STAR, STREAK):
        if not (RP / (t + ".png")).exists():
            raise SystemExit(f"✘ ไม่มีลาย {t}.png (สร้างโดย build_bow.py)")
    P = particles()
    n = sum(write(k, v) for k, v in P.items())
    bb.say(f"particle โล่ตีพิเศษ: {len(P)} ตัว (เขียน {n}) — " + " / ".join("mb:" + k for k in P))
    if bb.KEPT:
        bb.say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(bb.KEPT)}")


if __name__ == "__main__":
    main()

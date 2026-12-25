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
  (21 ต.ค.) + ตีไม้ 3 ลมตามเคียว (wind_particles: mb:gt_wind_arc / _streak / _trail / _gust) + ลาย mb_gt_wind_arc.png (สร้างเอง)
            + geometry.mb_guitar_loc (locator mb_gt_core / mb_gt_tip) ต่อเข้า player.entity.json + mb_player.rc.json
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
    P.update(wind_particles())
    return P


# ═════════════ (21 ต.ค.) ตีไม้ 3: ลมตามเคียว — ท่าใหม่ของผู้ใช้หมุนตัว ~505° ใน 0.05-0.4 วิ ฟันรอบตัว ═════════════
# ผู้ใช้: "ตีครั้งที่ 3 ของกีต้า ปรับใหม่ให้มันมี particle ลมตามเคียวหน่อย แบบเป็นฟันเร็ว ๆ แล้วก็เอาแบบที่มันเป็นทุบเหมือนขวานในกีต้าออก
#          ให้เอาเป็นการทำดาเมจแบบรอบ ๆ เพราะอนิเมชั่นนี้มันทำดาเมจหมุนรอบ ๆ"
# วัดจาก FK (weapons5_anims.Rig) ท่า Normal-Attack-Guitar-3: ใบเคียววนรัศมี 2.3-2.7 บล็อก สูงจากเท้า 0.6-0.8 / หมุนตามเข็มนาฬิกา (มองจากบน)
#   (21 ต.ค. เช้า ผู้ใช้ทำท่าช้าลง: คลิป 0.4 -> 0.75 หมุน 0.05-0.75 ~790°/วิ ครบรอบแรก ~0.44) — SPIN = ช่วงหมุน (ต้องตรงกับท่า)
#   ตัวหลักคือ "วงลม" ที่จุดกลางตัว (ไม่ต้องรู้มุมเคียว) + ประกายตามปลายเคียว
#   mb:gt_wind_arc     เสี้ยวพระจันทร์ลมแนวนอน รัศมี ~2.6 โผล่ทีละอันที่มุมสุ่ม (ฟันเร็ว ๆ) ตลอดช่วงหมุน     — locator mb_gt_core
#   mb:gt_wind_streak  เส้นลมพุ่งตามแนวสัมผัสวง (ตามเข็มนาฬิกา) รัศมี 2-3                                   — locator mb_gt_core
#   mb:gt_wind_trail   ละอองลมขาวที่ปลายเคียว (ทิ้งเป็นทางตามเคียว)                                           — locator mb_gt_tip
#   mb:gt_wind_gust    จบท่า: เส้นลมพุ่งออกรอบตัว                                                               — locator mb_gt_core
# จังหวะ (วินาทีในคลิป) อยู่ใน tools/build_fx.py ATTACK_PARTICLES[('gt', 3)] / locator อยู่ geometry.mb_guitar_loc (ข้างล่าง)
SPIN = (0.05, 0.75)                  # (21 ต.ค.) วินาทีในคลิปที่หมุน — วงลม/เส้นลมปล่อยตลอดช่วงนี้
WIND = bb._pp.ref_texture("textures/particle/mb_gt_wind_arc")
RING = "math.random(0.45, 1.05)"     # ความสูงวงลม (ใบเคียว 0.6-1.0)
# (21 ต.ค. 19:15) ผู้ใช้: "particle ของเคียวกีต้า วงมันแคบไป ให้ออกมาหน่อย อีก 1 บล็อก" -> วงลม / เส้นลม / ลมจบท่า ห่างตัวเพิ่ม WIDEN บล็อก
#   (ดาเมจรอบตัวใน combo.js spin.radius 3.2 ไม่ได้แก้) / เสี้ยวลม: รัศมีในลาย = 0.86 ของขนาด billboard -> ขนาดเพิ่ม WIDEN / 0.86
WIDEN = 1.0


def wind_texture():
    """ลายเสี้ยวพระจันทร์ขาว 256x256 (วงรัศมี 0.86 ของครึ่งภาพ กวาด 150° ปลายเรียวทั้งสองข้าง ขอบนุ่ม)"""
    import numpy as np
    from PIL import Image
    n = 256
    y, x = np.mgrid[0:n, 0:n].astype(float)
    cx = cy = (n - 1) / 2
    r = np.hypot(x - cx, y - cy) / (n / 2)
    a = (np.degrees(np.arctan2(y - cy, x - cx)) + 360) % 360
    span = 150.0
    u = np.clip(a / span, 0, 1)
    inside = a <= span
    thick = 0.11 * np.sin(np.pi * u) ** 0.8 + 1e-6
    d = np.abs(r - 0.86) / thick
    alpha = np.where(inside, np.exp(-d * d * 1.6), 0.0) * (0.55 + 0.45 * np.sin(np.pi * u))
    img = np.zeros((n, n, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def write_wind_texture():
    import io
    p = bb.PACK / "RP" / (WIND + ".png")
    buf = io.BytesIO()
    wind_texture().save(buf, "PNG")
    data = buf.getvalue()
    if p.exists() and p.read_bytes() == data:
        return 0
    if p.exists():
        bb.backup(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return 1


def wind_particles():
    P = {}
    P["gt_wind_arc"] = bb._pe("mb:gt_wind_arc", WIND, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 18, "max_particles": 8},
        "minecraft:emitter_lifetime_once": {"active_time": round(SPIN[1] - SPIN[0] - 0.08, 2)},
        "minecraft:emitter_shape_point": {"offset": [0, f"{RING} - 0.75", 0]},     # locator mb_gt_core สูง 0.75
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.14, 0.2)"},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-240, 240)"},
        "minecraft:particle_appearance_billboard": {
            "size": [f"{2.5 + WIDEN / 0.86:.2f} + v.particle_random_4 * 0.5 + {U} * 0.35", f"{2.5 + WIDEN / 0.86:.2f} + v.particle_random_4 * 0.5 + {U} * 0.35"],
            "facing_camera_mode": "emitter_transform_xz", "uv": bb._uv(256, 256)},
        "minecraft:particle_appearance_tinting": {"color": [1.0, 1.0, 1.0, f"math.clamp({U} * 6.0, 0, 1) * (1.0 - {U}) * 0.9"]}})
    P["gt_wind_streak"] = bb._pe("mb:gt_wind_streak", STREAK, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 220, "max_particles": 70},
        "minecraft:emitter_lifetime_once": {"active_time": round(SPIN[1] - SPIN[0] - 0.05, 2)},
        # จุดบนวง (มุม a) แล้วพุ่งตามแนวสัมผัส ตามเข็มนาฬิกา: ตำแหน่ง (sin a, -cos a) ทิศ (cos a, sin a)
        "minecraft:emitter_shape_point": {
            "offset": [f"({2.0 + WIDEN:g} + v.particle_random_2 * 0.9) * math.sin(v.particle_random_1 * 360)", f"{RING} - 0.75",
                       f"-({2.0 + WIDEN:g} + v.particle_random_2 * 0.9) * math.cos(v.particle_random_1 * 360)"],
            "direction": ["math.cos(v.particle_random_1 * 360)", "(v.particle_random_3 - 0.5) * 0.15",
                          "math.sin(v.particle_random_1 * 360)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.14, 0.24)"},
        "minecraft:particle_initial_speed": "math.random(10, 17)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 4.0},
        "minecraft:particle_appearance_billboard": {"size": ["0.6 + v.particle_random_4 * 0.6", "0.045 + v.particle_random_4 * 0.03"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.85, 0.0)})
    P["gt_wind_trail"] = bb._pe("mb:gt_wind_trail", GLOW, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 160, "max_particles": 40},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_sphere": {"radius": 0.25, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.16, 0.3)"},
        "minecraft:particle_initial_speed": "math.random(0.4, 1.4)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3.0},
        "minecraft:particle_appearance_billboard": {"size": shrink("0.16 + v.particle_random_4 * 0.18"),
                                                   "facing_camera_mode": "rotate_xyz", "uv": bb._uv(32, 32)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.75, 0.0)})
    P["gt_wind_gust"] = bb._pe("mb:gt_wind_gust", STREAK, {
        "minecraft:emitter_rate_instant": {"num_particles": 54},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        # ออกจากวงรัศมี 1 (+ WIDEN) ไปข้างนอก + เอียงตามเข็มนาฬิกานิดหน่อย (ลมหมุนคลายออก)
        "minecraft:emitter_shape_point": {
            "offset": [f"{1.0 + WIDEN:g} * math.sin(v.particle_random_1 * 360)", f"{RING} - 0.75", f"-{1.0 + WIDEN:g} * math.cos(v.particle_random_1 * 360)"],
            "direction": ["math.sin(v.particle_random_1 * 360) + math.cos(v.particle_random_1 * 360) * 0.45", "(v.particle_random_3 - 0.4) * 0.2",
                          "-math.cos(v.particle_random_1 * 360) + math.sin(v.particle_random_1 * 360) * 0.45"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.22, 0.36)"},
        "minecraft:particle_initial_speed": "math.random(8, 13)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3.2},
        "minecraft:particle_appearance_billboard": {"size": ["0.55 + v.particle_random_4 * 0.5", "0.05 + v.particle_random_4 * 0.03"],
                                                   "facing_camera_mode": "lookat_direction", "uv": bb._uv(64, 8)},
        "minecraft:particle_appearance_tinting": bb._fade(WHITE, ICE, 0.8, 0.0)})
    return P


# ---------------- locator ให้ particle ของท่า (แบบ mb_axe_loc / mb_bow_loc: geometry แยก ไม่มีเมช) ----------------
# ตำแหน่ง = พิกัดในไฟล์ geometry (แบบเดียวกับเมช) — ใบเคียวใน mb_hand_r: ปลาย [-5.4, 6.5, -19.3] (เมช y 6-8 z -19.6)
LOCATORS = {"PRoot": {"mb_gt_core": [0, 12, 0]},                 # กลางตัว สูง 0.75 บล็อก (ระดับใบเคียวตอนหมุน)
            "mb_hand_r": {"mb_gt_tip": [-5.4, 6.5, -19.3]}}
LOC_GEO = RP / "models/entity/mb_guitar_loc.geo.json"
LOC_MARK = "สร้างโดย tools/build_guitar_fx.py"


def write_loc_geo():
    import jsonc
    src = jsonc.load(str(RP / "models/entity/mb_player_guitar.geo.json"))["minecraft:geometry"][0]["bones"]
    bones = []
    for b in src:
        nb = {k: b[k] for k in ("name", "parent", "pivot", "rotation") if k in b}
        if b["name"] in LOCATORS:
            nb["locators"] = dict(LOCATORS[b["name"]])
        bones.append(nb)
    miss = [n for n in LOCATORS if not any(b["name"] == n for b in bones)]
    if miss:
        raise SystemExit(f"✘ mb_player_guitar.geo.json ไม่มี bone {miss}")
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": "geometry.mb_guitar_loc", "texture_width": 16, "texture_height": 16,
        "visible_bounds_width": 14, "visible_bounds_height": 14, "visible_bounds_offset": [0, 3.5, 0]}, "bones": bones}]}
    out = (f"// {LOC_MARK} — geometry \"locator ล้วน\" ของเคียวกีต้า (โครงจาก mb_player_guitar ไม่มีเมช)\n"
           "// mb_gt_core = กลางตัว / mb_gt_tip = ปลายใบเคียว — particle ลมตีไม้ 3 (tools/build_fx.py) อ้าง\n"
           + json.dumps(geo, ensure_ascii=False, indent="\t") + "\n").encode("utf-8")
    if LOC_GEO.exists() and LOC_GEO.read_bytes() == out:
        return 0
    if LOC_GEO.exists():
        bb.backup(LOC_GEO)
    LOC_GEO.write_bytes(out)
    return 1


def _patch(p, marker, old, new):
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    if marker in text:
        return 0
    if text.count(old) != 1:
        raise SystemExit(f"✘ {p.name}: หา «{old[:80]}» เจอ {text.count(old)} ครั้ง — ไม่แก้")
    bb.backup(p)
    p.write_bytes(text.replace(old, new).replace("\n", nl).encode("utf-8"))
    return 1


def wire_loc():
    """player.entity.json: geometry alias + render controller (ถือกีตาร์) / mb_player.rc.json: controller.render.mb_guitar_loc"""
    ent = RP / "entity/player.entity.json"
    rc = RP / "render_controllers/mb_player.rc.json"
    n = _patch(ent, '"mb_guitar_loc": "geometry.mb_guitar_loc"', '        "mb_bow_loc": "geometry.mb_bow_loc",\n',
               '        "mb_bow_loc": "geometry.mb_bow_loc",\n        "mb_guitar_loc": "geometry.mb_guitar_loc",\n')
    cond = "!variable.is_first_person && !variable.map_face_icon && !variable.is_paperdoll && (variable.mb_hold_axe ?? 0.0)"
    old = f'          "controller.render.mb_axe_loc": "{cond}"\n        }}\n'
    n += _patch(ent, '"controller.render.mb_guitar_loc"', old,
                old.rstrip("\n") + ",\n        {\n          \"controller.render.mb_guitar_loc\": \""
                + cond.replace("mb_hold_axe", "mb_hold_guitar") + "\"\n        }\n")
    old = ('    "controller.render.mb_axe_loc": {\n      "geometry": "Geometry.mb_axe_loc",\n      "materials": [\n        {\n'
           '          "*": "Material.default"\n        }\n      ],\n      "textures": [ "Texture.mb_axe" ]\n    }\n')
    n += _patch(rc, '"controller.render.mb_guitar_loc"', old,
                old.rstrip("\n") + ',\n    "controller.render.mb_guitar_loc": {\n      "geometry": "Geometry.mb_guitar_loc",\n'
                '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
                '      "textures": [ "Texture.mb_guitar" ]\n    }\n')
    import jsonc
    jsonc.load(str(ent)), jsonc.load(str(rc))
    return n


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
    t = write_wind_texture()
    g = write_loc_geo()
    w = wire_loc()
    bb.say(f"ลายเสี้ยวลม mb_gt_wind_arc.png (เขียน {t}) / geometry.mb_guitar_loc (เขียน {g}) {LOCATORS} / ต่อสาย entity + RC {w} จุด")
    if bb.KEPT:
        bb.say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(bb.KEPT)}")


if __name__ == "__main__":
    main()

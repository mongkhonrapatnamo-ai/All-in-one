# -*- coding: utf-8 -*-
"""
build_bow.py — ธนู (mb:bow "Pink Bow") เข้าแพ็ก EpicFight - YKatana - Scythe  (18 ต.ค. 2026)
  ผู้ใช้: "ทำอนิเมชั่นให้หน่อย จะมีธนูเป็นอันใหม่" + รายการสกิล (แปะ) + "แยกส่วนกันแล้ว arrow กับ bow อยากให้มันยิงได้จริงด้วย"
        + @Downloads/subncx_layers (1).bbmodel "อันนี้ธนู" + "ทำให้ตำแหน่ง sec 1 ตรงกันกับ sec2"
  ตอบคำถาม: ลูกธนูปกติ 20 = การยิงปกติ / ไม่ต้องใช้ลูกธนูในกระเป๋า / คลิกซ้ายไม่มีท่าตี (ต่อยแบบถือของทั่วไป)
  ยังไม่เข้าตู้เสื้อผ้า / ยังไม่ทำแพ็ก No Animation (ผู้ใช้: "จะเป็นอันหลักนะ")

  ไฟล์ต้นทาง: bow + prompt/bow-fixed.bbmodel (tools/bow_mirror_fix.py) -> tools/bow_models.py (โครง/ขนาด) + tools/bow_anims.py (ท่า)
  ท่า: เดิน/ยืน/วิ่ง = ชุดถือของทั่วไป (_g แบบธนูของเกม) / ง้าง = เลเยอร์แขน (เดินไปง้างไปได้) / สกิล = mb:skill 28, 29
       ไฟล์ท่า RP/animations/Bow-EpicFight.animation.json — มีไฟล์แล้วไม่เขียนทับ (แก้ใน bow-model.bbmodel แล้ว Save All ได้)
  ยิง: BP/scripts/bow.js (ตัวเลขใน CFG) / ลูกธนู mb:bow_arrow / _blast / _stun (projectile ชนแล้วหาย)
รันซ้ำได้ — ไฟล์ที่มีหัว "สร้างโดย tools/build_bow.py" เขียนใหม่ / ไม่มีหัว (ผู้ใช้แก้) ไม่ทับ / ไฟล์กลางแก้แบบแทนข้อความ
  ต้องรัน tools/build_lance_throw.py ก่อน (ใช้ animations/mb_projectiles + render controller mb_projectile ร่วมกัน)
"""
import copy
import io
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import ac_chain  # noqa: E402
import bbjson  # noqa: E402
import bow_models as bm  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
CLIP = "animation.player_Epic_Fight."
MARK = "สร้างโดย tools/build_bow.py"
BACKUP = WORK / "_backup" / f"bow_{time.strftime('%Y%m%d-%H%M%S')}"
ITEM, NAME = "mb:bow", "Pink Bow"
SKILLS = {28: "Skill-Bow-1", 29: "Skill-Bow-2"}
SKILL_MAX = 29
# ลูกธนูที่ยิงออกไป = ขนาดเดียวกับลูกที่พาดสาย (bow_anims.ARROW_LEN / ARROW_W)
SKIN = WORK / "bow + prompt" / "skin.png"   # (18 ต.ค. ค่ำ) สกินตัวคนใน rig ธนู (ผู้ใช้ส่งมา) — ไม่มีไฟล์ = ใช้ตัวคนของ scythe-model
RC_COND = "!variable.is_first_person && !variable.map_face_icon && !variable.is_paperdoll"
ANIM_FILE = RP / "animations/Bow-EpicFight.animation.json"
KEPT, LOG = [], []


def say(m):
    LOG.append(m)
    print(m)


def backup(p):
    p = Path(p)
    if not p.exists():
        return
    dst = BACKUP / p.relative_to(WORK)
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)


def read(p):
    raw = p.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), ("\r\n" if "\r\n" in raw else "\n")


def write(p, text, nl="\n"):
    p.write_bytes(text.replace("\n", nl).encode("utf-8"))


def ours(p):
    return not p.exists() or MARK in p.read_text(encoding="utf-8", errors="replace")[:400]


def jdump(p, data, header):
    if not ours(p):
        KEPT.append(p.relative_to(PACK).as_posix())
        return False
    head = "".join(f"// {h}\n" for h in [f"{MARK} — {header[0]}"] + list(header[1:]))
    out = (head + json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if p.exists() and p.read_bytes() == out:
        return True
    backup(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(out)
    return True


def write_png(p, img):
    """ไม่มี = เขียน / เท่าเดิม = ข้าม / ต่าง = ผู้ใช้แก้แล้ว -> ไม่ทับ (ลบไฟล์ลงถังขยะแล้วรันใหม่ถ้าอยากได้ของใหม่)"""
    buf = io.BytesIO()
    img.save(buf, "PNG")
    data = buf.getvalue()
    if p.exists():
        if p.read_bytes() != data:
            KEPT.append(p.relative_to(PACK).as_posix())
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def patch(p, marker, old, new, count=1):
    text, nl = read(p)
    if marker in text:
        return 0
    n = text.count(old)
    if n != count:
        raise SystemExit(f"✘ {p.name}: หา «{old[:110]}» เจอ {n} ครั้ง (ต้อง {count}) — ไม่แก้ ดูไฟล์ก่อน")
    backup(p)
    write(p, text.replace(old, new), nl)
    if p.suffix == ".json":
        jsonc.load(str(p))
    return 1


# ═════════════════════════════ 1. ลาย / ไอคอน ═════════════════════════════

def particle_textures():
    """ลาย particle สีขาว (ย้อมสีใน particle) — glow / star / streak"""
    from PIL import Image, ImageDraw, ImageFilter
    out = {}
    n = 32
    g = Image.new("RGBA", (n, n), (255, 255, 255, 0))
    px = g.load()
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2)
            a = max(0.0, 1 - r) ** 1.8
            px[x, y] = (255, 255, 255, int(255 * a))
    out["mb_bow_glow"] = g
    s = Image.new("RGBA", (n, n), (255, 255, 255, 0))
    d = ImageDraw.Draw(s)
    c = n / 2 - 0.5
    for ang in (0, 90):
        a = math.radians(ang)
        pts = []
        for k in range(4):
            t = a + k * math.pi / 2
            rr = 15 if k % 2 == 0 else 2.2
            pts.append((c + rr * math.cos(t), c + rr * math.sin(t)))
        d.polygon(pts, fill=(255, 255, 255, 255))
    s = Image.alpha_composite(s.filter(ImageFilter.GaussianBlur(1.2)), s)
    out["mb_bow_star"] = s
    w, h = 64, 8
    st = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    px = st.load()
    for y in range(h):
        for x in range(w):
            along = x / (w - 1)                         # 0 = หาง / 1 = หัว
            across = 1 - abs(y - h / 2 + 0.5) / (h / 2)
            a = (along ** 1.5) * max(0.0, across) ** 1.5
            px[x, y] = (255, 255, 255, int(255 * a))
    out["mb_bow_streak"] = st
    return out


def build_assets():
    tex, _t = bm.texture()
    write_png(RP / "textures/attachables/bow.png", tex)
    raw = bm.bones_raw()
    body = [b for b in raw if b["name"] != "bow_arrow"]
    rest = bm.rest_world(body)
    G = bm.GRIP
    icon_mesh = rest.transformed(lambda p: [float(p[i] - G[i]) for i in range(3)])
    icon_mesh.texture = tex
    import weapons5_models as wm
    icon = wm.render_icon_png("bow", icon_mesh, rot=(0, 0, -40))
    write_png(RP / "textures/items/bow.png", icon)
    for k, img in particle_textures().items():
        write_png(RP / f"textures/particle/{k}.png", img)
    p = RP / "textures/item_texture.json"
    old = '"lance": { "textures": "textures/items/lance" }   // อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)'
    if patch(p, '"bow": { "textures"', old,
             old.replace("   //", ",\n    \"bow\": { \"textures\": \"textures/items/bow\" }   // (18 ต.ค.) ธนู tools/build_bow.py /")):
        say("  item_texture.json: + bow")
    say("  ลาย: attachables/bow.png (2048 จาก bbmodel) / items/bow.png (วาดจากโมเดล) / particle mb_bow_glow, _star, _streak")


# ═════════════════════════════ 2. โมเดล ═════════════════════════════

def build_geometry():
    import bow_anims as ba
    bones = ba.player_bones()
    out = []
    for b in bones:
        if "mesh" in b:
            out.append(bm.poly_bone(b))
        else:
            out.append({k: v for k, v in b.items()})
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_player_bow", "texture_width": 2048, "texture_height": 2048,
                        "visible_bounds_width": 14, "visible_bounds_height": 14, "visible_bounds_offset": [0, 3.5, 0]},
        "bones": out}]}
    jdump(RP / "models/entity/mb_player_bow.geo.json", geo,
          ["geometry.mb_player_bow = โครงตัว (ไม่มีเมช) + ธนูในมือขวา",
           f"bow_hand (มุมตั้งต้น {ba.HAND_ROT}) > bow_grip (ข้อมือ — คีย์ในท่า) > bow > bow_main > bow_riser > bow_up / bow_dn (ปีก) + bow_arrow (ลูกพาดสาย)",
           f"เมชจาก bow + prompt/bow-fixed.bbmodel ย่อ {bm.SCALE} — tools/bow_models.py / มุมของกลุ่มเท่าไฟล์ผู้ใช้",
           "ลูกพาดสาย (bow_arrow) = ที่ผู้ใช้แก้ใน bow-model.bbmodel (ตำแหน่ง + ก้านยาว — bow_models.rig_arrow) ถ้ามี rig"])
    # ตอนเก็บ (มือซ้าย = สะพายหลังเฉียง) — binding offhand-back: พิกัดไฟล์ = ในเกม + 12 แกน y (แบบโล่)
    raw = bm.bones_raw()
    rest = bm.rest_world([b for b in raw if b["name"] != "bow_arrow"])
    a = math.radians(-35)
    ca, sa = math.cos(a), math.sin(a)
    G = bm.GRIP

    def back(p):
        x, y, z = (p[0] - G[0]) * bm.SCALE, (p[1] - G[1]) * bm.SCALE, (p[2] - G[2]) * bm.SCALE
        return [round(x * ca - y * sa, 5) + 0.0, round(x * sa + y * ca + 30.0, 5) + 0.0, round(z + 2.7, 5) + 0.0]
    bk = rest.transformed(back)
    att = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_bow_attach", "texture_width": 2048, "texture_height": 2048,
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "bow-offhand", "pivot": [0, 30, 2.7], "binding": "'offhand-back'", "poly_mesh": bk.to_poly_mesh()}]}]}
    jdump(RP / "models/entity/mb_bow_attach.geo.json", att,
          ["ธนูตอนใส่มือซ้าย = สะพายหลังเฉียง 35° (แบบโล่ binding offhand-back)",
           "ปรับตำแหน่งเองได้: แก้ไฟล์นี้แล้วลบบรรทัดแรกออก -> สคริปต์จะไม่เขียนทับ"])
    # ลูกธนูที่ยิง: ปลาย +y -> -z (แบบ geometry.arrow ของเกม) ปลายอยู่หน้าจุดศูนย์ 1 px
    ra = bm.rig_arrow() if ba.ARROW_FROM_RIG else None
    if ra is not None:                    # (19 ต.ค. ดึก) ลูกที่ผู้ใช้แก้ใน rig (ก้านยาวขึ้น) — ขนาดจริงแล้ว ไม่ย่อซ้ำ
        ar, sl, sw = ra["mesh"], 1.0, 1.0
    else:
        ar, sl, sw = next(b for b in raw if b["name"] == "bow_arrow")["mesh"], ba.ARROW_LEN, ba.ARROW_W
    P = np.array(ar.positions, float)
    cx, cz, ytip = float(np.median(P[:, 0])), float(np.median(P[:, 2])), float(P[:, 1].max())
    alen = float(P[:, 1].max() - P[:, 1].min()) * sl
    # หมุนรอบก้าน (x, y) -> (y, -x) ตามที่ผู้ใช้แก้ไฟล์นี้ใน Blockbench (18 ต.ค. — ให้ขนนก/หัวลูกหันเหมือนลูกที่พาดสาย)
    fly = ar.transformed(lambda p: [round((p[2] - cz) * sw, 5) + 0.0, round(-(p[0] - cx) * sw, 5) + 0.0, round((ytip - p[1]) * sl - 1.0, 5) + 0.0])
    proj = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_bow_arrow", "texture_width": 2048, "texture_height": 2048,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "body", "pivot": [0, 0, 0], "poly_mesh": fly.to_poly_mesh()}]}]}
    jdump(RP / "models/entity/mb_bow_arrow.geo.json", proj,
          [f"ลูกธนูที่ยิงออกไป = เมชเดียวกับลูกที่พาดสาย (ยาว {alen:.1f} px{' จาก rig ของผู้ใช้' if ra else ''}) ปลายชี้ -z แบบลูกธนูของเกม"])
    say(f"  โมเดล: mb_player_bow ({len(out)} bone) / mb_bow_attach (สะพายหลัง) / mb_bow_arrow (ลูกที่ยิง)")


def build_attachable():
    jdump(RP / "attachables/mb_bow.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": ITEM, "item": {ITEM: "query.owner_identifier == 'minecraft:player'"},
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
        "textures": {"default": "textures/attachables/bow", "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": "geometry.mb_bow_attach"},
        "animations": {"invis": "animation.mb.bow_invis"},
        "scripts": {"animate": [{"invis": "q.is_invisible || c.item_slot == 'main_hand' || c.is_first_person"}]},
        "render_controllers": ["controller.render.mb_weapon"]}}},
        [f"{NAME}: มือหลัก = ตัวละครวาดเอง (mb_player_bow) / มือซ้าย = สะพายหลัง (mb_bow_attach)"])


# ═════════════════════════════ 3. particle ═════════════════════════════

def _fade(c0, c1, a0=1.0, a1=0.0):
    """สี c0 -> c1 + alpha a0 -> a1 ตามอายุ"""
    u = "(v.particle_age / v.particle_lifetime)"
    return {"color": [f"math.lerp({c0[i]}, {c1[i]}, {u})" for i in range(3)] + [f"math.lerp({a0}, {a1}, {u})"]}


def _mix(c0, c1, a="v.particle_random_1", fade=True):
    """สุ่มสีระหว่าง c0 กับ c1 ต่ออนุภาค + จางตามอายุ"""
    u = "(v.particle_age / v.particle_lifetime)"
    return {"color": [f"math.lerp({c0[i]}, {c1[i]}, {a})" for i in range(3)] + [f"1.0 - {u}" if fade else 1.0]}


def _uv(w, h):
    return {"texture_width": w, "texture_height": h, "uv": [0, 0], "uv_size": [w, h]}


def _pe(ident, tex, comps, material="particles_blend"):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": ident, "basic_render_parameters": {"material": material, "texture": tex}},
        "components": comps}}


WHITE, PINK, HOTPINK = (1.0, 1.0, 1.0), (1.0, 0.55, 0.85), (1.0, 0.35, 0.7)
GOLD, PURPLE, VIOLET = (1.0, 0.8, 0.3), (0.72, 0.35, 1.0), (1.0, 0.5, 0.95)
DIR = ("v.mag = math.sqrt(v.dir_x * v.dir_x + v.dir_y * v.dir_y + v.dir_z * v.dir_z); v.fx = v.mag > 0.01 ? v.dir_x / v.mag : 0.0; "
       "v.fy = v.mag > 0.01 ? v.dir_y / v.mag : 0.0; v.fz = v.mag > 0.01 ? v.dir_z / v.mag : 1.0;")
# (20 ต.ค.) ลาย particle อยู่โฟลเดอร์ย่อยตามอาวุธ (tools/packpaths.py) -> textures/particle/bow/... / spear/...
GLOW, STAR, STREAK, BOLT = (_pp.ref_texture("textures/particle/mb_bow_glow"), _pp.ref_texture("textures/particle/mb_bow_star"),
                            _pp.ref_texture("textures/particle/mb_bow_streak"), _pp.ref_texture("textures/particle/bolt_arcs_texture"))


def particles():
    P = {}
    # ยิงปกติ: แรงพุ่งสีขาวชมพู (เส้นพุ่งไปทางยิง)
    P["mb_bow_shot_burst"] = _pe("mb:bow_shot_burst", STREAK, {
        "minecraft:emitter_initialization": {"creation_expression": DIR},
        "minecraft:emitter_rate_instant": {"num_particles": 26},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_point": {
            "offset": ["(v.particle_random_1 - 0.5) * 0.3", "(v.particle_random_2 - 0.5) * 0.3", "(v.particle_random_3 - 0.5) * 0.3"],
            "direction": ["v.fx + (v.particle_random_2 - 0.5) * 0.45", "v.fy + (v.particle_random_3 - 0.5) * 0.45",
                          "v.fz + (v.particle_random_1 - 0.5) * 0.45"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.38)"},
        "minecraft:particle_initial_speed": "math.random(9, 20)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 6},
        "minecraft:particle_appearance_billboard": {"size": ["0.45 + v.particle_random_4 * 0.8", "0.05 + v.particle_random_4 * 0.04"],
                                                   "facing_camera_mode": "lookat_direction", "uv": _uv(64, 8)},
        "minecraft:particle_appearance_tinting": _fade(WHITE, PINK)})
    P["mb_bow_shot_flash"] = _pe("mb:bow_shot_flash", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.18},
        "minecraft:particle_appearance_billboard": {"size": ["1.3 * (1.0 - v.particle_age / v.particle_lifetime)",
                                                             "1.3 * (1.0 - v.particle_age / v.particle_lifetime)"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _fade(WHITE, PINK, 0.9, 0.0)})
    # หางลูกธนู (ผูกกับลูก — ลูกพาไป ตัวอนุภาคค้างกลางอากาศ)
    trail_common = {
        "minecraft:emitter_local_space": {"position": False, "rotation": False},
        "minecraft:emitter_lifetime_expression": {"activation_expression": 1, "expiration_expression": 0},
        "minecraft:emitter_shape_point": {"offset": [0, 0, 0]}}
    P["mb_bow_trail_normal"] = _pe("mb:bow_trail_normal", GLOW, dict(trail_common, **{
        "minecraft:emitter_rate_steady": {"spawn_rate": 70, "max_particles": 40},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.25},
        "minecraft:particle_appearance_billboard": {"size": ["0.16 * (1.0 - v.particle_age / v.particle_lifetime)",
                                                             "0.16 * (1.0 - v.particle_age / v.particle_lifetime)"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _fade(WHITE, PINK, 0.9, 0.0)}))
    P["mb_bow_trail_blast"] = _pe("mb:bow_trail_blast", STAR, dict(trail_common, **{
        "minecraft:emitter_rate_steady": {"spawn_rate": 70, "max_particles": 60},
        "minecraft:emitter_shape_sphere": {"radius": 0.08, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.55)"},
        "minecraft:particle_initial_speed": "math.random(0.3, 1.2)",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-200, 200)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -2.5, 0], "linear_drag_coefficient": 1.5},
        "minecraft:particle_appearance_billboard": {"size": ["(0.1 + v.particle_random_2 * 0.12) * (1.0 - v.particle_age / v.particle_lifetime)",
                                                             "(0.1 + v.particle_random_2 * 0.12) * (1.0 - v.particle_age / v.particle_lifetime)"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _mix(GOLD, HOTPINK)}))
    del P["mb_bow_trail_blast"]["particle_effect"]["components"]["minecraft:emitter_shape_point"]
    P["mb_bow_trail_stun"] = _pe("mb:bow_trail_stun", BOLT, dict(trail_common, **{
        "minecraft:emitter_rate_steady": {"spawn_rate": 45, "max_particles": 24},
        "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.08, 0.18)"},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        "minecraft:particle_appearance_billboard": {"size": ["0.35 + v.particle_random_2 * 0.35", "0.35 + v.particle_random_2 * 0.35"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(64, 64)},
        "minecraft:particle_appearance_tinting": _mix(PURPLE, VIOLET)}), material="particles_add")
    del P["mb_bow_trail_stun"]["particle_effect"]["components"]["minecraft:emitter_shape_point"]
    # สกิล 1 โดน: ประกายไฟสีทองชมพู (กระจายทรงกลม + วงขยายตามพื้นถึง ~6 บล็อก + แฟลช)
    P["mb_bow_blast"] = _pe("mb:bow_blast", STAR, {
        "minecraft:emitter_rate_instant": {"num_particles": 90},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_sphere": {"radius": 0.4, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.2)"},
        "minecraft:particle_initial_speed": "math.random(5, 14)",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-300, 300)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -6, 0], "linear_drag_coefficient": 3.0},
        "minecraft:particle_appearance_billboard": {"size": ["(0.22 + v.particle_random_2 * 0.25) * (1.0 - v.particle_age / v.particle_lifetime * 0.7)",
                                                             "(0.22 + v.particle_random_2 * 0.25) * (1.0 - v.particle_age / v.particle_lifetime * 0.7)"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _mix(GOLD, HOTPINK)}, material="particles_add")
    P["mb_bow_blast_ring"] = _pe("mb:bow_blast_ring", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 72},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_disc": {"radius": 0.5, "plane_normal": [0, 1, 0], "surface_only": True, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.0)"},
        "minecraft:particle_initial_speed": 13.8,
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.3},     # ไปได้ราว 13.8 / 2.3 = 6 บล็อก (= รัศมีดาเมจ)
        "minecraft:particle_appearance_billboard": {"size": [0.55, 0.55], "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _fade(HOTPINK, GOLD, 1.0, 0.0)}, material="particles_add")
    P["mb_bow_blast_flash"] = _pe("mb:bow_blast_flash", GLOW, {
        "minecraft:emitter_rate_instant": {"num_particles": 2},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.3},
        "minecraft:particle_appearance_billboard": {"size": ["4.5 * (1.0 - v.particle_age / v.particle_lifetime)",
                                                             "4.5 * (1.0 - v.particle_age / v.particle_lifetime)"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _fade(GOLD, HOTPINK, 0.9, 0.0)}, material="particles_add")
    # สกิล 2: สายฟ้าสีม่วงออกชมพู (ตอนยิง + ตอนโดน)
    P["mb_bow_stun_launch"] = _pe("mb:bow_stun_launch", BOLT, {
        "minecraft:emitter_initialization": {"creation_expression": DIR},
        "minecraft:emitter_rate_steady": {"spawn_rate": 90, "max_particles": 30},
        "minecraft:emitter_lifetime_once": {"active_time": 0.3},
        "minecraft:emitter_shape_point": {"offset": ["v.fx * v.particle_random_1 * 2.5 + (v.particle_random_2 - 0.5) * 0.9",
                                                    "v.fy * v.particle_random_1 * 2.5 + (v.particle_random_3 - 0.5) * 0.9",
                                                    "v.fz * v.particle_random_1 * 2.5 + (v.particle_random_4 - 0.5) * 0.9"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.08, 0.2)"},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        "minecraft:particle_appearance_billboard": {"size": ["0.6 + v.particle_random_3 * 0.8", "0.6 + v.particle_random_3 * 0.8"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(64, 64)},
        "minecraft:particle_appearance_tinting": _mix(PURPLE, VIOLET)}, material="particles_add")
    P["mb_bow_stun_hit"] = _pe("mb:bow_stun_hit", BOLT, {
        "minecraft:emitter_rate_steady": {"spawn_rate": 70, "max_particles": 30},
        "minecraft:emitter_lifetime_once": {"active_time": 0.4},
        "minecraft:emitter_shape_sphere": {"radius": 0.9, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.08, 0.2)"},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        "minecraft:particle_appearance_billboard": {"size": ["0.7 + v.particle_random_3 * 0.9", "0.7 + v.particle_random_3 * 0.9"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(64, 64)},
        "minecraft:particle_appearance_tinting": _mix(PURPLE, VIOLET)}, material="particles_add")
    # ยิงปกติโดน: ประกายเล็ก ๆ สีขาวชมพู
    P["mb_bow_hit"] = _pe("mb:bow_hit", STAR, {
        "minecraft:emitter_rate_instant": {"num_particles": 14},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.18, 0.32)"},
        "minecraft:particle_initial_speed": "math.random(2.5, 6)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 5},
        "minecraft:particle_appearance_billboard": {"size": ["0.14 + v.particle_random_2 * 0.12", "0.14 + v.particle_random_2 * 0.12"],
                                                   "facing_camera_mode": "rotate_xyz", "uv": _uv(32, 32)},
        "minecraft:particle_appearance_tinting": _mix(WHITE, PINK)}, material="particles_add")
    for k, d in P.items():
        jdump(RP / f"particles/{k}.particle.json", d, [f"particle ของธนู ({k})"])
    say(f"  particle: {len(P)} ตัว (mb:bow_*)")


# ═════════════════════════════ 4. ลูกธนู (entity) ═════════════════════════════

ARROWS = {
    "normal": ("mb:bow_arrow", "mb:bow_trail_normal", 0.05, "ลูกธนูปกติ (ยิงปกติ ดาเมจ 20)"),
    "blast": ("mb:bow_arrow_blast", "mb:bow_trail_blast", 0.05, "ลูกธนูระเบิด (สกิล 1)"),
    "stun": ("mb:bow_arrow_stun", "mb:bow_trail_stun", 0.03, "ลูกธนูสายฟ้า (สกิล 2)"),
}


def build_entities():
    for need in (RP / "animations/mb_projectiles.animation.json", RP / "render_controllers/mb_projectile.rc.json"):
        if not need.exists():
            raise SystemExit(f"✘ ไม่มี {need.name} — รัน python tools/build_lance_throw.py ก่อน")
    for kind, (ident, trail, grav, note) in ARROWS.items():
        fname = ident.split(":")[1]
        jdump(BP / f"entities/{fname}.json", {"format_version": "1.16.0", "minecraft:entity": {
            "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                            "runtime_identifier": "minecraft:arrow"},
            "components": {
                "minecraft:collision_box": {"width": 0.25, "height": 0.25},
                "minecraft:projectile": {"on_hit": {"remove_on_hit": {}}, "gravity": grav, "power": 3.0, "inertia": 0.99,
                                         "liquid_inertia": 0.6, "uncertainty_base": 0, "uncertainty_multiplier": 0,
                                         "anchor": 1, "offset": [0, -0.1, 0]},
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                "minecraft:conditional_bandwidth_optimization": {"default_values": {
                    "max_optimized_distance": 80.0, "max_dropped_ticks": 7, "use_motion_prediction_hints": True}},
                "minecraft:type_family": {"family": ["projectile", "arrow", "mb_bow_arrow"]}}}},
            [f"{note} — ชนอะไรก็หาย ดาเมจ/ผลทำใน BP/scripts/bow.js", "runtime arrow = เกมหมุนทิศตามที่บิน"])
        jdump(RP / f"entity/{fname}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": ident, "materials": {"default": "entity_alphatest"}, "textures": {"default": "textures/attachables/bow"},
            "geometry": {"default": "geometry.mb_bow_arrow"},
            "particle_effects": {"trail": trail},
            "animations": {"fly": "animation.mb.projectile_fly", "trail": "animation.mb.bow_arrow_trail"},
            "scripts": {"animate": ["fly", "trail"]},
            "render_controllers": ["controller.render.mb_projectile"]}}},
            [f"{note} — หมุนตามทิศแบบลูกธนูของเกม + หาง {trail}"])
    anim = {"format_version": "1.8.0", "animations": {
        "animation.mb.bow_arrow_trail": {"animation_length": 0.05, "particle_effects": {"0.0": {"effect": "trail"}}},
        "animation.mb.bow_invis": {"loop": True, "bones": {"bow-offhand": {"scale": 0}}}}}
    jdump(RP / "animations/mb_bow.animation.json", anim, ["ธนู: หางลูกธนู (ปล่อย emitter ครั้งเดียวผูกกับลูก) / ซ่อนตอนถือมือหลัก"])
    say("  ลูกธนู: mb:bow_arrow / _blast / _stun (BP + RP) + animations/mb_bow.animation.json")


# ═════════════════════════════ 5. ท่า ═════════════════════════════

def build_clips():
    import bow_anims as ba
    if ANIM_FILE.exists() and "--anims" in sys.argv:          # ทำท่าใหม่ทั้งไฟล์ (สำรองของเดิมก่อน)
        backup(ANIM_FILE)
        ANIM_FILE.unlink()
        say(f"  ท่า: --anims = ทำ {ANIM_FILE.name} ใหม่ (ของเดิมสำรองไว้)")
    if ANIM_FILE.exists():
        have = jsonc.load(str(ANIM_FILE))["animations"]
        need = ["Bow-Aim", "Bow-Aim-End"] + list(SKILLS.values())
        miss = [n for n in need if CLIP + n not in have]
        if miss:
            raise SystemExit(f"✘ {ANIM_FILE.name} ขาดท่า {miss} — ลบไฟล์ (ลงถังขยะ) แล้วรันใหม่ หรือเพิ่มท่าเอง")
        say(f"  ท่า: {ANIM_FILE.name} มีอยู่แล้ว ไม่เขียนทับ (แก้ใน bow-model.bbmodel ได้)")
        return have
    rig = ba.BowRig()
    clips = ba.design(rig, log=say)
    bad = ba.check(rig, clips, log=say)
    data = {"format_version": "1.8.0", "animations": {CLIP + k: v for k, v in clips.items()}}
    bbjson.dump_file(ANIM_FILE, data)
    say(f"  ท่า: {ANIM_FILE.name} {len(clips)} ท่า ({', '.join(clips)}) — ตรวจทุกเฟรม {'ผ่าน' if not bad else f'มีเตือน {bad} ท่า'}")
    return data["animations"]


def build_move_clips():
    """(19 ต.ค.) ท่าเคลื่อนไหวของธนู = สำเนาชุดมือเปล่า + แขนขวาถือธนู (tools/bow_moves.py) -> Bow-Move-EpicFight.animation.json"""
    import bow_anims as ba
    import bow_moves as bmv
    p = bmv.MOVE_FILE
    if p.exists() and "--anims" in sys.argv:
        backup(p)
        p.unlink()
    if p.exists():
        have = jsonc.load(str(p))["animations"]
        miss = [b for _a, _n, b in bmv.move_aliases() if CLIP + b not in have]
        if miss:
            raise SystemExit(f"✘ {p.name} ขาดท่า {miss} — ลบไฟล์ (ลงถังขยะ) แล้วรันใหม่ หรือเพิ่มท่าเอง")
        say(f"  ท่าเคลื่อนไหว: {p.name} มีอยู่แล้ว ไม่เขียนทับ")
        return have
    clips = bmv.movement_set()
    bad = bmv.check_move(ba.BowRig(), clips, log=say)
    data = {"format_version": "1.8.0", "animations": {CLIP + k: v for k, v in clips.items()}}
    bbjson.dump_file(p, data)
    say(f"  ท่าเคลื่อนไหว: {p.name} {len(clips)} ท่า (สำเนาชุดมือเปล่า + แขนขวาถือธนู) — ธนูชนขา/พื้น {'ไม่มี' if not bad else f'เตือน {bad} ท่า'}")
    return data["animations"]


def patch_moves():
    """(19 ต.ค.) ธนู = "มือเปล่า" (ตี/โดนตีชุด _n) + ทุกช่องท่าเคลื่อนไหว _n มีคู่ _bw (คลิปธนู)"""
    import bow_moves as bmv
    import re
    n = 0
    p = RP / "entity/player.entity.json"
    old = '"v.mb_global = !v.mb_ef_weapon && v.mb_has_item;",'
    n += patch(p, "v.mb_has_item && !v.mb_hold_bow", old,
               '"v.mb_global = !v.mb_ef_weapon && v.mb_has_item && !v.mb_hold_bow;",   // (19 ต.ค.) ธนู = มือเปล่า: ตีแบบไม่มีของในมือ (ผู้ใช้สั่ง) + ท่าเคลื่อนไหว _bw')
    text, nl = read(p)
    moves = bmv.move_aliases()
    if f'"{moves[0][0][:-2]}_bw"' not in text:
        add = "".join(f',\n        "{a[:-2]}_bw": "{CLIP}{bow}"' for a, _n, bow in moves)
        anchor = f'"mb.skill_bow_2": "{CLIP}{SKILLS[29]}"'
        if text.count(anchor) != 1:
            raise SystemExit("✘ player.entity.json: หา alias mb.skill_bow_2 ไม่เจอ")
        backup(p)
        write(p, text.replace(anchor, anchor + add), nl)
        jsonc.load(str(p))
        n += 1
    p = RP / "animation_controllers/mb_player_body.ac.json"
    text, nl = read(p)
    names = "|".join(re.escape(a[:-2]) for a, _n, _b in moves)
    pat = re.compile(r'(?P<ind>[ \t]*)\{\n(?P<inn>[ \t]*)"(?P<a>' + names + r')_n": "v\.mb_w_n"\n(?P=ind)\}')
    text2, c = pat.subn(lambda m: (f'{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}_n": "(v.mb_w_n) * (1.0 - v.mb_hold_bow)"\n{m.group("ind")}}},'
                                   f'\n{m.group("ind")}{{\n{m.group("inn")}"{m.group("a")}_bw": "(v.mb_w_n) * v.mb_hold_bow"\n{m.group("ind")}}}'), text)
    if c:
        backup(p)
        write(p, text2, nl)
        jsonc.load(str(p))
        n += c
    say(f"  ท่าเคลื่อนไหวธนู: แก้ {n} จุด (v.mb_global ไม่นับธนู / alias _bw {len(moves)} ตัว / ช่อง _n -> คู่ _bw {c} ช่อง)")


def clip_len(c):
    return float(c.get("animation_length") or 0)


# ═════════════════════════════ 6. ไฟล์กลาง RP ═════════════════════════════

def patch_entity(lens):
    p = RP / "entity/player.entity.json"
    n = 0
    n += patch(p, '"mb_bow": "textures/attachables/bow"', '"mb_lance": "textures/attachables/lance",',
               '"mb_lance": "textures/attachables/lance",\n        "mb_bow": "textures/attachables/bow",')
    n += patch(p, '"mb_player_bow": "geometry.mb_player_bow"', '"mb_player_lance": "geometry.mb_player_lance",',
               '"mb_player_lance": "geometry.mb_player_lance",\n        "mb_player_bow": "geometry.mb_player_bow",')
    old = "\"v.mb_hold_lance = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:lance');\","
    n += patch(p, "v.mb_hold_bow =", old, old +
               "\n          // (18 ต.ค.) ธนู (tools/build_bow.py): ท่าเดินแบบถือของทั่วไป (_g) + เลเยอร์แขนตอนง้าง / สกิล 28-29"
               "\n          \"v.mb_hold_bow = q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:bow');\",")
    old = "\"v.mb_shield_up = v.mb_hold_shield && q.is_using_item && !q.is_sneaking && !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack;\","
    n += patch(p, "v.mb_bow_aim =", old, old +
               "\n          // (18 ต.ค.) ธนู: กดค้าง (ไม่ย่อ) = ง้าง (เลเยอร์แขน hold_bw) — ย่อ+ค้าง = สกิล 2 / ระหว่างตี-สกิลไม่ง้าง"
               "\n          \"v.mb_bow_aim = v.mb_hold_bow && q.is_using_item && !q.is_sneaking && !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack;\",")
    old = "!v.mb_ef_weapon && !variable.melee_spear_equipped;\","
    n += patch(p, "!variable.melee_spear_equipped && !v.mb_hold_bow;", old,
               "!v.mb_ef_weapon && !variable.melee_spear_equipped && !v.mb_hold_bow;\",")
    anchor = f'"mb.shield_block_end": "{CLIP}Shield-Block-End"'
    add = (f',\n        "mb.bow_aim": "{CLIP}Bow-Aim",\n        "mb.bow_aim_end": "{CLIP}Bow-Aim-End"' +
           "".join(f',\n        "mb.skill_bow_{i}": "{CLIP}{c}"' for i, c in enumerate(SKILLS.values(), 1)))
    n += patch(p, '"mb.bow_aim"', anchor, anchor + add)
    old = f'"controller.render.mb_player_lance": "{RC_COND} && (variable.mb_hold_lance ?? 0.0)"\n        }},'
    n += patch(p, '"controller.render.mb_player_bow"', old,
               old + f'\n        {{\n          "controller.render.mb_player_bow": "{RC_COND} && (variable.mb_hold_bow ?? 0.0)"\n        }},')
    say(f"  player.entity.json: แก้ {n} จุด")


def patch_rc():
    p = RP / "render_controllers/mb_player.rc.json"
    old = '"controller.render.mb_axe_loc": {'
    vis = "v.mb_bow_aim || (v.mb_in_skill && v.mb_skill_cur >= 28.0 && v.mb_skill_cur <= 29.0)"
    new = ('"controller.render.mb_player_bow": {\n      "geometry": "Geometry.mb_player_bow",\n'
           f'      "part_visibility": [ {{ "*": true }}, {{ "bow_arrow": "{vis}" }} ],\n'
           '      "materials": [\n        {\n          "*": "Material.default"\n        }\n      ],\n'
           '      "textures": [ "Texture.mb_bow" ],\n      "is_hurt_color": {}\n    },\n    ' + old)
    if patch(p, '"controller.render.mb_player_bow"', old, new):
        say("  mb_player.rc.json: + mb_player_bow (ลูกพาดสายโชว์ตอนง้าง/สกิลธนู)")


def patch_ac(lens):
    p = RP / "animation_controllers/mb_player_body.ac.json"
    n = 0
    old = '"mb.skill_shield_3": "v.mb_skill_cur == 27.0"\n            }'
    ind = "            "
    new = old + "".join(f',\n{ind}{{\n{ind}  "mb.skill_bow_{i}": "v.mb_skill_cur == {v}.0"\n{ind}}}' for i, v in enumerate(SKILLS, 1))
    n += patch(p, '"mb.skill_bow_1"', old, new)
    text, nl = read(p)
    text2, ch = ac_chain.patch_skill_lens(text, {v: lens[c] for v, c in SKILLS.items()})
    if ch:
        backup(p)
        write(p, text2, nl)
        n += 1
    jsonc.load(str(p))
    say(f"  mb_player_body.ac.json: แก้ {n} จุด (state skill: Skill-Bow-1/2 = mb:skill 28/29 + ความยาว)")
    p = RP / "animation_controllers/mb_arm_layer.ac.json"
    text, nl = read(p)
    if '"hold_bw"' in text:
        return
    old = '{ "hold_ms": "v.mb_shield_up" },\n'
    if text.count(old) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: หาทางเข้า hold_ms ไม่เจอ")
    text = text.replace(old, old + '            { "hold_bw": "v.mb_bow_aim" },\n')
    old = '        // (8 ต.ค.) โล่ Aegis: ยกกัน'
    if text.count(old) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: หา state hold_ms ไม่เจอ")
    sts = ('        // (18 ต.ค.) ธนู: ง้าง (tools/build_bow.py) — คลิปทับตัวบน (override) ขาเดินตามท่าเดิน / ปล่อย = end_bw 0.25 วิ\n'
           '        "hold_bw": {\n          "animations": [ { "mb.bow_aim": "1.0" } ],\n          "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
           '          "transitions": [ { "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }, { "end_bw": "!v.mb_bow_aim" } ],\n'
           '          "blend_transition": 0.15\n        },\n'
           '        "end_bw": {\n          "animations": [ { "mb.bow_aim_end": "1.0" } ],\n          "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
           '          "transitions": [ { "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }, { "hold_bw": "v.mb_bow_aim" }, '
           f'{{ "off": "q.life_time - v.mb_sh >= {lens["Bow-Aim-End"]:g}" }} ],\n'
           '          "blend_transition": 0.2\n        },\n')
    text = text.replace(old, sts + old)
    backup(p)
    write(p, text, nl)
    jsonc.load(str(p))
    say("  mb_arm_layer.ac.json: + hold_bw / end_bw (ง้างธนู)")


# ═════════════════════════════ 7. BP ═════════════════════════════

def build_bp():
    item = {"format_version": "1.20.60", "minecraft:item": {
        "description": {"identifier": ITEM, "menu_category": {"category": "equipment", "group": "itemGroup.name.bow"}},
        "components": {
            "minecraft:icon": "bow",
            "minecraft:display_name": {"value": NAME},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:max_stack_size": 1,
            "minecraft:hand_equipped": True,
            "minecraft:allow_off_hand": True,
            "minecraft:use_modifiers": {"use_duration": 99999, "movement_modifier": 1},
            "minecraft:food": {"can_always_eat": True}}}}
    jdump(BP / "items/bow.json", item, [f"{NAME} — ยิงด้วยสคริปต์ (BP/scripts/bow.js) ไม่ใช้ลูกธนูในกระเป๋า / ตีธรรมดา = ต่อยแบบถือของ",
                                        "use_modifiers + food = ปุ่ม 'กดค้าง' (ง้าง / สกิล 2) (q.is_using_item) — ต้องมีสองตัวนี้ (ดู onimaru_kunitsuna.json)"])
    n = 0
    p = BP / "entities/player.json"
    n += patch(p, f'"range": [ 0, {SKILL_MAX} ]', '"mb:skill": { "type": "int", "range": [ 0, 27 ]',
               f'"mb:skill": {{ "type": "int", "range": [ 0, {SKILL_MAX} ]')
    p = BP / "animation_controllers/mb_input.ac.json"
    q = f"q.is_item_name_any('slot.weapon.mainhand', 0, '{ITEM}')"
    old = "{ \"sh_block\": \"q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:aegis_shield') && !q.is_sneaking && q.is_using_item\" }"
    n += patch(p, '"bw_1"', old, old + f',\n\n            {{ "bw_1": "{q} && q.is_sneaking && (variable.attack_time ?? 0.0) > 0.0" }},\n'
                                       f'            {{ "bw_2": "{q} && q.is_sneaking && q.is_using_item" }}')
    old = ('"sh_block": {\n          "on_entry": [ "/tag @s add mbs_block" ],\n          "on_exit": [ "/tag @s remove mbs_block" ],\n'
           '          "transitions": [ { "default": "!q.is_using_item || q.is_sneaking" } ]\n        }')
    n += patch(p, 'add mbc_bow1"', old, old + ',\n\n        // ---- (18 ต.ค.) ธนู (tools/build_bow.py) — ไม่มีสกิล 3 ----\n'
               '        "bw_1": {\n          "on_entry": [ "/tag @s add mbc_bow1" ],\n'
               '          "transitions": [ { "default": "(variable.attack_time ?? 0.0) <= 0.0" } ]\n        },\n'
               '        "bw_2": {\n          "on_entry": [ "/tag @s add mbc_bow2" ],\n'
               '          "transitions": [ { "default": "!q.is_using_item" } ]\n        }')
    p = BP / "scripts/main.js"
    old = 'import "./skills/lance_throw";    // (18 ต.ค.) หอก Lance ปาแบบตรีศูล ปักแล้วเดินไปเก็บ (tools/build_lance_throw.py)'
    n += patch(p, 'import "./skills/bow"', old, old + '\nimport "./skills/bow";            // (18 ต.ค.) ธนู Pink Bow: ยิงจริง + สกิล 2 ตัว (tools/build_bow.py)')
    p = BP / "scripts/offhand_guard.js"
    old = '"mb:aegis_shield", "mb:lance"]);'
    n += patch(p, '"mb:lance", "mb:bow"]', old, '"mb:aegis_shield", "mb:lance", "mb:bow"]);')
    p = BP / "scripts/lore.js"
    old = '    // (18 ต.ค.) หอก Lance ไม่มีสกิล — ปาได้แบบตรีศูล (lance_throw.js)'
    add = ('    // (18 ต.ค.) ธนู Pink Bow (bow.js — tools/build_bow.py)\n'
           '    ["mb:bow", {\n        color: "§d",\n        title: "Pink Bow",\n'
           '        intro: ["§fยิงปกติ §7คลิกขวาค้างง้าง แล้วปล่อย", "§8 ลูกธนูปกติ ดาเมจ 20 (ง้างสุด 0.6 วิ) + แรงพุ่งสีขาวชมพู", ""],\n'
           '        skills: [\n'
           '            { id: "bow1", name: "ธนูระเบิด", how: "Sneak + Click", note: "ดาเมจ 18 ทุกตัวรอบจุดที่โดน 6 บล็อก + ประกายไฟสีทองชมพู" },\n'
           '            { id: "bow2", name: "ธนูสายฟ้า", how: "Sneak + Hold", note: "ดาเมจ 8 + สตั้น 2 วิ สโลว์ถึง 4 วิ + สายฟ้าสีม่วงชมพู" },\n'
           '        ],\n    }],\n')
    n += patch(p, '["mb:bow", {', old, add + old)
    say(f"  BP: items/bow.json + แก้ {n} จุด (player.json mb:skill 0-{SKILL_MAX} / mb_input bw_1, bw_2 / main.js / offhand_guard / lore)")


# ═════════════════════════════ 8. rig Blockbench ═════════════════════════════

def build_rig(force=False):
    """bow-model.bbmodel: ฐาน scythe-model.bbmodel ของผู้ใช้ (ตัวคน) + กลุ่มธนูจาก mb_player_bow + ท่าธนูฝัง path (Save All เขียนกลับ)"""
    import base64
    import uuid as _uuid
    from io import BytesIO
    from PIL import Image
    import build_axe_rig as bar
    import build_spear_rig as bsr
    import build_weapons5_rigs as bwr
    out = PACK / "bow-model.bbmodel"
    if out.exists() and not force:
        say(f"  rig: มี {out.name} อยู่แล้ว ไม่ทับ (อาจแก้ต่อไปแล้ว) — สร้างใหม่: python tools/build_bow.py --rig")
        return
    backup(out)
    d = json.loads((PACK / "scythe-model.bbmodel").read_text(encoding="utf-8"))
    res_w, res_h = d["resolution"]["width"], d["resolution"]["height"]
    half = res_w // 2
    groups = {g["uuid"]: g for g in d["groups"]}
    elems = {e["uuid"]: e for e in d["elements"]}
    # ถอดเคียว (bone3 > bone / bone2 ทั้งกลุ่ม) — แม่แบบกลุ่มใหม่ = กลุ่ม bone3 ของ rig
    tpl = copy.deepcopy(next(g for g in d["groups"] if g["name"] == "bone3"))
    for gname in ("bone3", "bone2"):
        node = bar.find(d["outliner"], groups, gname)
        if node is not None:
            bar.drop_subtree(d, groups, node)
    geo = jsonc.load(str(RP / "models/entity/mb_player_bow.geo.json"))["minecraft:geometry"][0]["bones"]
    bow = [b for b in geo if b["name"].startswith("bow")]
    nodes = {}
    for b in bow:
        pv, rt = b.get("pivot", [0, 0, 0]), b.get("rotation", [0, 0, 0])
        g = dict(copy.deepcopy(tpl), name=b["name"], origin=[-pv[0], pv[1], pv[2]], rotation=[-rt[0], -rt[1], rt[2]],
                 uuid=str(_uuid.uuid4()), color=6, isOpen=False, children=[])
        d["groups"].append(g)
        node = {"uuid": g["uuid"], "isOpen": False, "children": []}
        if b.get("poly_mesh"):
            mesh = bsr.poly_to_mesh(b["poly_mesh"], half, 0, b["name"], u_off=half)
            if res_h != half:
                for f in mesh["faces"].values():
                    for vid, uv in f["uv"].items():
                        f["uv"][vid] = [uv[0], uv[1] * res_h / half]
            d["elements"].append(mesh)
            node["children"].append(mesh["uuid"])
        nodes[b["name"]] = node
        parent = nodes.get(b.get("parent"))
        if parent is not None:
            parent["children"].append(node)
        else:
            pnode = bar.find(d["outliner"], groups, b["parent"])
            if pnode is None:
                raise SystemExit(f"✘ rig ฐานไม่มี group {b['parent']}")
            pnode.setdefault("children", []).append(node)
    # atlas: ครึ่งซ้าย = ตัวคนของผู้ใช้ / ครึ่งขวา = ลายธนู
    t0 = d["textures"][0]
    atlas = Image.open(BytesIO(base64.b64decode(t0["source"].split(",", 1)[1]))).convert("RGBA")
    wimg = Image.open(RP / "textures/attachables/bow.png").convert("RGBA").resize((atlas.width // 2, atlas.height), Image.LANCZOS)
    img = atlas.copy()
    if SKIN.exists():               # ตัวคน: ลาย uv 0..64 ของ atlas (สกิน 64x64 ขยายตามสัดส่วน atlas / uv)
        k = atlas.width // res_w
        skin = Image.open(SKIN).convert("RGBA").resize((64 * k, 64 * k), Image.NEAREST)
        img.paste(Image.new("RGBA", (atlas.width // 2, atlas.height), (0, 0, 0, 0)), (0, 0))
        img.paste(skin, (0, 0))
    img.paste(Image.new("RGBA", wimg.size, (0, 0, 0, 0)), (atlas.width // 2, 0))
    img.paste(wimg, (atlas.width // 2, 0))
    buf = BytesIO()
    img.save(buf, "PNG")
    t0.update({"name": "bow-rig-atlas.png", "relative_path": "", "saved": True, "internal": True, "uuid": bsr.uuid(),
               "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")})
    d["textures"] = [t0]
    import bow_moves as bmv
    c = {"sources": [(ANIM_FILE.name, None), (bmv.MOVE_FILE.name, None)]}
    d["animations"] = bwr.embed_clips(d, c)
    d["name"] = out.stem
    d["model_identifier"] = "mb_bow_anim_rig"
    out.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    say(f"  rig: {out.name} (ฐาน scythe-model ของผู้ใช้ — ถอดเคียว ใส่ธนู {len(bow)} กลุ่ม / ท่า {len(d['animations'])} ท่า ตรวจไป-กลับตรง)")


def main():
    # (23 ต.ค. 21:20) ธนูเก่า Pink Bow เลิกใช้ — ธนูตอนนี้ = sci-fi (tools/scifi_bow_install.py) / rig เดิมย้ายไป _backup แล้ว
    #   รันตัวนี้ = ทับไฟล์ธนู sci-fi ในแพ็ก (โมเดล / ท่า / ลาย) -> ไม่ให้รัน (ยังใช้เป็นไลบรารีได้: import build_bow as bb)
    if "--old-bow" not in sys.argv:
        raise SystemExit("✘ build_bow.py = เครื่องมือธนูเก่า (Pink Bow) เลิกใช้ 23 ต.ค. — ธนูตอนนี้ใช้ tools/scifi_bow_install.py (ถ้าจำเป็นจริง ๆ ใส่ --old-bow)")
    say(f"แพ็ก: {PACK}")
    build_assets()
    build_geometry()
    build_attachable()
    particles()
    build_entities()
    clips = build_clips()
    build_move_clips()
    lens = {k.replace(CLIP, ""): clip_len(v) for k, v in clips.items()}
    patch_entity(lens)
    patch_moves()
    patch_rc()
    patch_ac(lens)
    build_bp()
    build_rig(force="--rig" in sys.argv)
    if KEPT:
        say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(KEPT)}")
    if BACKUP.exists():
        say(f"สำรองไฟล์ก่อนแก้: {BACKUP}")
    say("เสร็จ")


if __name__ == "__main__":
    main()

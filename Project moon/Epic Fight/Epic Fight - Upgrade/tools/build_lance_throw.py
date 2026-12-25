# -*- coding: utf-8 -*-
"""
build_lance_throw.py — หอก Lance (mb:lance) ปาได้แบบตรีศูล + ใช้ท่าตรีศูล  (18 ต.ค. 2026)
  ผู้ใช้: "ของ spear ที่ไม่ใช่ dark spear ให้มันสามารถปาได้เหมือน trident แล้วก็ใช้อนิเมชั่นของ trident เลย"
  ตอบคำถาม: ปาแล้ว "ปักอยู่ที่ตก เดินไปเก็บ" (แบบตรีศูลปกติ ไม่มี Loyalty)

  ปุ่ม: คลิกขวาค้าง (ง้าง) >= 0.5 วิ แล้วปล่อย = ปา (ไอเทมมี use_modifiers + food อยู่แล้ว — ปุ่ม "กดค้าง" ของระบบ)
  ท่า: ง้าง/ปล่อย = Hold-Attack-Trident / -End (ท่าตรีศูลของแพ็ก) — สำเนาชื่อ Hold-Attack-Lance(-End) ต่างแค่คีย์ bone หอก
       (ตรีศูลวาดตามมือของเกม ท่าเลยไม่มีคีย์อาวุธ -> หอกในมือชี้เฉียงลงทะลุหัว -> คีย์ bone ให้หอกชี้ไปข้างหน้าเหนือหัว)
       ไฟล์ animations/Lance-Throw-EpicFight.animation.json — แก้ท่าเองได้ (มีไฟล์แล้วสคริปต์ไม่เขียนทับ)
  ของที่บิน: mb:thrown_lance (projectile, runtime arrow, ชนบล็อกแล้วปักแบบตรีศูล [20 ต.ค.] — สคริปต์ทำดาเมจ) / หมุนตามทิศแบบลูกธนูของเกม
  ของที่ปัก: mb:lance_stuck (หุ่นนิ่ง เอียงตามทิศที่บินมา) — เจ้าของเดินเข้าใกล้ = ได้หอกคืน (ไอเทมชิ้นเดิม enchant ครบ)
             ไม่เก็บใน 60 วิ = กลายเป็นไอเทมบนพื้น / โหมดสร้างสรรค์: ไม่เสียหอก หอกที่ปักหายเองใน 3 วิ
  สคริปต์: BP/scripts/lance_throw.js (ตัวเลขใน CFG)
รันซ้ำได้ — ไฟล์ที่มีหัว "สร้างโดย tools/build_lance_throw.py" เขียนใหม่ได้ / ไม่มีหัว (ผู้ใช้แก้) ไม่ทับ / ไฟล์กลางแก้แบบแทนข้อความ
"""
import copy
import json
import math
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import bbjson  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
CLIP = "animation.player_Epic_Fight."
MARK = "สร้างโดย tools/build_lance_throw.py"
BACKUP = WORK / "_backup" / f"lance_throw_{time.strftime('%Y%m%d-%H%M%S')}"
KEPT, LOG = [], []

# ท่าตรีศูลของหอก: คีย์ bone (หอกในมือ — แกน +y = ปลาย) ที่ทำให้หอกชี้ไปข้างหน้าเหนือหัว (แก้ IK เทียบท่า Hold-Attack-Trident)
#   0.0 = ค่าท่ายืนหอก (Stand-Lance) / 0.25 = ปลายเชิดขึ้น ~45° / 0.5 = ขนานพื้นเชิดนิด ๆ ชี้หน้า (ตรวจทุกเฟรม: ชี้ไปข้างหน้าตลอดทาง)
HOLD_KEYS = {"0.0": [0, 0, -30], "0.25": [13.3, 7.4, -62.9], "0.5": [93.1, 49.5, -122.1]}
END_KEYS = {"0.0": [93.1, 49.5, -122.1], "0.2": [0, 0, -30]}


def say(m):
    LOG.append(m)
    print(m)


def backup(p):
    p = Path(p)
    if not p.exists():
        return
    rel = p.relative_to(WORK)
    dst = BACKUP / rel
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)


def ours(p):
    return not p.exists() or MARK in p.read_text(encoding="utf-8")[:400]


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


def read(p):
    """(ข้อความ \\n ล้วน, ขึ้นบรรทัดเดิมของไฟล์) — เขียนกลับด้วยแบบเดิม (CRLF / LF)"""
    raw = p.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), ("\r\n" if "\r\n" in raw else "\n")


def write(p, text, nl):
    p.write_bytes(text.replace("\n", nl).encode("utf-8"))


def patch(p, marker, old, new, count=1):
    text, nl = read(p)
    if marker in text:
        return 0
    n = text.count(old)
    if n != count:
        raise SystemExit(f"✘ {p.name}: หา «{old[:100]}» เจอ {n} ครั้ง (ต้อง {count}) — ไม่แก้ ดูไฟล์ก่อน")
    backup(p)
    write(p, text.replace(old, new), nl)
    jsonc.load(str(p)) if p.suffix == ".json" else None
    return 1


# ═════════════════════════════ โมเดล ═════════════════════════════

def lance_poly():
    """เมชหอกจากโมเดลในเกม (mb_player_lance bone 'bone' — แกน +y = ปลาย) -> (positions, poly_mesh เดิม)"""
    g = jsonc.load(str(RP / "models/entity/mb_player_lance.geo.json"))["minecraft:geometry"][0]
    b = next(x for x in g["bones"] if x["name"] == "bone")
    return g["description"], b["poly_mesh"]


def flying_mesh(pm, tip_ahead=3.0):
    """แกนยาว +y -> -z (ปลายชี้ -z แบบ geometry.arrow ของเกม) / ปลายอยู่หน้าจุดศูนย์ (entity) tip_ahead px
    (x, y, z) -> (x - cx, z - cz, ytip - y - tip_ahead) = หมุน (x, z, -y) (det +1) + เลื่อน"""
    P = pm["positions"]
    xs, ys, zs = [p[0] for p in P], [p[1] for p in P], [p[2] for p in P]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    ytip = max(ys)
    out = copy.deepcopy(pm)
    out["positions"] = [[round(p[0] - cx, 4), round(p[2] - cz, 4), round(ytip - p[1] - tip_ahead, 4)] for p in P]
    out["normals"] = [[n[0], n[2], -n[1]] for n in pm["normals"]]
    return out, max(ys) - min(ys)


def build_models():
    desc, pm = lance_poly()
    fly, L = flying_mesh(pm)
    tw, th = desc["texture_width"], desc["texture_height"]
    for ident, fname, note in (("geometry.mb_thrown_lance", "mb_thrown_lance", "หอกตอนบิน (ปลายชี้ -z แบบลูกธนูของเกม)"),
                               ("geometry.mb_lance_stuck", "mb_lance_stuck", "หอกที่ปักพื้น (ปลายจม 3 px)")):
        geo = {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": ident, "texture_width": tw, "texture_height": th,
                            "visible_bounds_width": 6, "visible_bounds_height": 6, "visible_bounds_offset": [0, 0, 0]},
            "bones": [{"name": "body", "pivot": [0, 0, 0], "poly_mesh": fly}]}]}
        jdump(RP / f"models/entity/{fname}.geo.json", geo, [f"{note} — เมชจาก mb_player_lance (ยาว {L:.1f})"])
    say(f"  โมเดล: mb_thrown_lance / mb_lance_stuck (ยาว {L:.1f} px)")


# ═════════════════════════════ entity ═════════════════════════════

def build_entities():
    fly = {"format_version": "1.16.0", "minecraft:entity": {
        "description": {"identifier": "mb:thrown_lance", "is_spawnable": False, "is_summonable": True,
                        "is_experimental": False, "runtime_identifier": "minecraft:arrow"},
        "components": {
            # (19 ต.ค.) ผู้ใช้: "hitbox ของหอกที่ปามันเล็กไปหน่อย" 0.25 -> 0.5 (+ lance_throw.js ตรวจตามแนวบินเอง CFG.hitRadius)
            "minecraft:collision_box": {"width": 0.5, "height": 0.5},
            # (20 ต.ค. บ่าย) ผู้ใช้: "ปาแล้วจมดิน แล้วก็มันไม่ตกตามเหมือน trident เวลาโดนพื้นมันจะปัก"
            #   -> เลียน minecraft:thrown_trident ของเกม (BP vanilla): stick_in_ground (เกมหยุดหอกที่ผิวบล็อกเอง แทน remove_on_hit
            #      ที่หอกหายแล้วสคริปต์เดาจุดปักเอง) / gravity 0.05 -> 0.1 (ตกโค้งเท่าตรีศูล) / liquid_inertia 0.99 / เสียงชนพื้นของตรีศูล
            #   เอา conditional_bandwidth_optimization ออก (ลูกธนู/ตรีศูลของเกมไม่มี — max_dropped_ticks 7 = เครื่องเล่นเดาทางบินต่อจนจมพื้นก่อนหยุด)
            #   หอกปักแล้วสคริปต์เปลี่ยนเป็น mb:lance_stuck ตรงจุดเดิม (ปักค้างไม่หาย — ลูกธนูของเกมที่ปักหายเองใน 1 นาที)
            "minecraft:projectile": {
                "on_hit": {"stick_in_ground": {"shake_time": 0}},
                "gravity": 0.1, "power": 2.5, "inertia": 0.99, "liquid_inertia": 0.99,
                "uncertainty_base": 0, "uncertainty_multiplier": 0, "anchor": 1, "offset": [0, -0.1, 0],
                "hit_sound": "item.trident.hit", "hit_ground_sound": "item.trident.hit_ground"},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:type_family": {"family": ["projectile", "mb_lance"]}}}}
    jdump(BP / "entities/thrown_lance.json", fly,
          ["หอก Lance ตอนบิน — ชนบล็อก = ปัก (stick_in_ground แบบตรีศูลของเกม) แล้วสคริปต์เปลี่ยนเป็น mb:lance_stuck",
           "ดาเมจ / โดนตัวแล้วเด้งตกพื้น ทำใน BP/scripts/skills/lance_throw.js",
           "runtime arrow = เกมหมุนทิศตามที่บิน (q.target_x/y_rotation แบบลูกธนู)"])
    stuck = {"format_version": "1.16.0", "minecraft:entity": {
        "description": {"identifier": "mb:lance_stuck", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {
                            "mb:yaw": {"type": "float", "range": [-720.0, 720.0], "default": 0.0, "client_sync": True},
                            "mb:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 60.0, "client_sync": True}}},
        "components": {
            "minecraft:collision_box": {"width": 0.3, "height": 0.3},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:persistent": {},
            "minecraft:type_family": {"family": ["inanimate", "mb_lance"]}}}}
    jdump(BP / "entities/lance_stuck.json", stuck,
          ["หอก Lance ที่ปักอยู่ — หุ่นนิ่ง (ไม่โดนดาเมจ ไม่ตก) เจ้าของเดินเข้าใกล้ = เก็บคืน (BP/scripts/lance_throw.js)",
           "mb:yaw / mb:pitch = ทิศที่บินมา (องศาแบบเกม) ฝั่ง RP เอียงหอกตามนี้"])
    common = {"materials": {"default": "entity_alphatest"}, "textures": {"default": "textures/attachables/lance"},
              "render_controllers": ["controller.render.mb_projectile"]}
    jdump(RP / "entity/thrown_lance.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": dict(
        {"identifier": "mb:thrown_lance", "geometry": {"default": "geometry.mb_thrown_lance"},
         "animations": {"fly": "animation.mb.projectile_fly"}, "scripts": {"animate": ["fly"]}}, **common)}},
        ["หอก Lance ตอนบิน — หมุนตามทิศแบบ animation.arrow.move ของเกม"])
    jdump(RP / "entity/lance_stuck.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": dict(
        {"identifier": "mb:lance_stuck", "geometry": {"default": "geometry.mb_lance_stuck"},
         "animations": {"stuck": "animation.mb.lance_stuck"}, "scripts": {"animate": ["stuck"]}}, **common)}},
        ["หอก Lance ที่ปักอยู่ — เอียงตาม property mb:yaw / mb:pitch"])
    anim = {"format_version": "1.8.0", "animations": {
        # ตามแบบ animation.arrow.move ของเกม (geometry ปลายชี้ -z)
        "animation.mb.projectile_fly": {"loop": True, "bones": {"body": {
            "rotation": ["-q.target_x_rotation", "-q.target_y_rotation", 0.0]}}},
        # หุ่นนิ่ง: x = ก้ม (+ ปลายลง) / y = หันแบบ yaw ของเกม หักลบที่เกมหมุนตัวให้ (สคริปต์ตั้ง rotation ตัวเป็น 0 ไว้แล้ว)
        "animation.mb.lance_stuck": {"loop": True, "bones": {"body": {
            "rotation": ["q.property('mb:pitch')", "q.property('mb:yaw') - q.body_y_rotation", 0.0]}}}}}
    jdump(RP / "animations/mb_projectiles.animation.json", anim,
          ["ท่าของ projectile (หอก Lance / ลูกธนู) — bone ชื่อ body"])
    rc = {"format_version": "1.10.0", "render_controllers": {"controller.render.mb_projectile": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}}
    jdump(RP / "render_controllers/mb_projectile.rc.json", rc, ["render controller กลางของ projectile (หอก Lance / ลูกธนู)"])
    say("  entity: mb:thrown_lance (บิน) / mb:lance_stuck (ปัก) — BP + RP + animations/mb_projectiles + mb_projectile.rc")


# ═════════════════════════════ ท่าตรีศูลของหอก ═════════════════════════════

def all_clips():
    out = {}
    for f in (RP / "animations").glob("*.json"):
        for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
            out.setdefault(k, (f.name, c))
    return out


def build_clips():
    p = RP / "animations/Lance-Throw-EpicFight.animation.json"
    if p.exists():
        say(f"  ท่า: {p.name} มีอยู่แล้ว ไม่เขียนทับ (แก้ท่าเองได้)")
        return
    clips = all_clips()
    hold = copy.deepcopy(clips[CLIP + "Hold-Attack-Trident"][1])
    end = copy.deepcopy(clips[CLIP + "Hold-Attack-Trident-End"][1])
    hold["bones"]["bone"] = {"rotation": dict(HOLD_KEYS)}
    end["bones"]["bone"] = {"rotation": dict(END_KEYS)}
    data = {"format_version": "1.8.0", "animations": {CLIP + "Hold-Attack-Lance": hold, CLIP + "Hold-Attack-Lance-End": end}}
    bbjson.dump_file(p, data)
    say(f"  ท่า: {p.name} (Hold-Attack-Lance / -End = ท่าตรีศูล + คีย์ bone หอก)")


# ═════════════════════════════ ไฟล์กลาง ═════════════════════════════

def patch_entity():
    p = RP / "entity/player.entity.json"
    n = 0
    old = "\"v.mb_trident = q.is_item_name_any('slot.weapon.mainhand', 0, 'minecraft:trident');\","
    n += patch(p, "'minecraft:trident', 'mb:lance'", old,
               "\"v.mb_trident = q.is_item_name_any('slot.weapon.mainhand', 0, 'minecraft:trident', 'mb:lance');\",   // (18 ต.ค.) หอก Lance ปาแบบตรีศูล (tools/build_lance_throw.py)")
    old = f'"mb.trident_hold": "{CLIP}Hold-Attack-Trident",'
    n += patch(p, '"mb.trident_hold_ln"', old, old + f'\n        "mb.trident_hold_ln": "{CLIP}Hold-Attack-Lance",\n        "mb.trident_end_ln": "{CLIP}Hold-Attack-Lance-End",')
    say(f"  player.entity.json: แก้ {n} จุด (v.mb_trident นับหอก Lance / alias mb.trident_hold_ln, mb.trident_end_ln)")


def patch_ac():
    p = RP / "animation_controllers/mb_player_body.ac.json"
    n = 0
    for st, a in (("trident_hold", "mb.trident_hold"), ("trident_end", "mb.trident_end")):
        old = f'"{st}": {{\n          "animations": [\n            {{\n              "{a}": "1.0"\n            }}\n          ],'
        new = (f'"{st}": {{\n          "animations": [\n            {{\n              "{a}": "1.0 - v.mb_hold_lance"\n            }},\n'
               f'            {{\n              "{a}_ln": "v.mb_hold_lance"\n            }}\n          ],')
        n += patch(p, f'"{a}_ln": "v.mb_hold_lance"', old, new)
    # stand_drawn (ตระกูลดาบถืออาวุธตลอด — หอก Lance ยืนอยู่ state นี้) ยังไม่มีทางเข้าท่าตรีศูล
    import build_dark_spear as bds
    text, nl = read(p)
    a, b = bds._state_span(text, "stand_drawn")
    blk = text[a:b]
    if '"trident_hold": "v.mb_trident_draw"' not in blk:
        old = '{\n              "swim_start": "v.mb_swim"\n            },'
        if blk.count(old) != 1:
            raise SystemExit("✘ mb_player_body.ac.json: stand_drawn หา swim_start ไม่เจอ")
        blk = blk.replace(old, old + '\n            {\n              "trident_hold": "v.mb_trident_draw"\n            },')
        backup(p)
        write(p, text[:a] + blk + text[b:], nl)
        n += 1
    jsonc.load(str(p))
    say(f"  mb_player_body.ac.json: แก้ {n} จุด (ท่าตรีศูล: หอก Lance ใช้คลิป _ln / stand_drawn -> trident_hold)")


def patch_bp():
    p = BP / "scripts/main.js"
    old = 'import "./skills/demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ (7 ต.ค.)'
    if patch(p, '"./skills/lance_throw"', old,
             old + '\nimport "./skills/lance_throw";    // (18 ต.ค.) หอก Lance ปาแบบตรีศูล ปักแล้วเดินไปเก็บ (tools/build_lance_throw.py)'):
        say("  main.js: + lance_throw")
    p = BP / "scripts/lore.js"
    old = '    ["mb:aegis_shield", {'
    add = ('    // (18 ต.ค.) หอก Lance ไม่มีสกิล — ปาได้แบบตรีศูล (lance_throw.js)\n'
           '    ["mb:lance", {\n        color: "§f",\n        title: "Spear",\n'
           '        intro: ["§fปาหอก §7คลิกขวาค้าง 0.5 วิ แล้วปล่อย", "§8 ปาแบบตรีศูล ดาเมจ 15 / ปักที่ตก เดินไปเก็บคืน"],\n'
           '        skills: [],\n    }],\n')
    if patch(p, '["mb:lance", {', old, add + old):
        say("  lore.js: + mb:lance (คำอธิบายการปา)")
    lore_intro()


def lore_intro():
    """lore.js: รองรับ intro (บรรทัดอธิบายก่อนสกิล) + อาวุธที่ไม่มีสกิลไม่ขึ้นแถบคูลดาวน์"""
    p = BP / "scripts/lore.js"
    n = 0
    n += patch(p, "weapon.intro", "    const lines = [];\n    for (const s of weapon.skills) {",
               "    const lines = [...(weapon.intro ?? [])];   // (18 ต.ค.) บรรทัดอธิบายก่อนสกิล (ธนู / หอกปา)\n    for (const s of weapon.skills) {")
    n += patch(p, "if (!weapon || !weapon.skills.length) continue;", "        if (!weapon) continue;\n        // มีข้อความสด",
               "        if (!weapon || !weapon.skills.length) continue;\n        // มีข้อความสด")
    if n:
        say("  lore.js: รองรับ intro / ไม่มีสกิล = ไม่ขึ้นแถบคูลดาวน์")


def main():
    say(f"แพ็ก: {PACK}")
    build_models()
    build_entities()
    build_clips()
    patch_entity()
    patch_ac()
    patch_bp()
    if KEPT:
        say(f"ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ: {', '.join(KEPT)}")
    if BACKUP.exists():
        say(f"สำรองไฟล์ก่อนแก้: {BACKUP}")
    say("เสร็จ")


if __name__ == "__main__":
    main()

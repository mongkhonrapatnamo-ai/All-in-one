r"""
armorfollow.py — ชิ้นที่ใช้สกินผู้เล่น (หน้าอก mesh ฯลฯ) "เปลี่ยนตามเกราะที่ใส่"
================================================================
ปัญหาที่เห็นในเกม (ทดสอบแล้ว): ชิ้นสกินที่นูนออกมา (เช่นหน้าอก) ตอนใส่เกราะของเกม มันทะลุเกราะออกมาเป็นสีสกิน
วิธีแก้: ตอนใส่เกราะในช่องที่ทับตัวส่วนนั้นอยู่ -> วาดชิ้นสกินด้วย "รูปเกราะของเกม" (textures/models/armor/iron_1 ...) แทนรูปสกิน
  - UV ของชิ้นสกินทำไว้ตามสกิน 64x64 ส่วนรูปเกราะเป็น 64x32 -> ทำโมเดลอีกชุดที่แปลง UV ให้ตรงตำแหน่งเดียวกันในรูปเกราะ
  - แยกชิ้นเป็นกลุ่มตามส่วนของตัว: อก/แขน = เกราะอก(layer 1) · ขา = เกราะขา(layer 2) · หัว = หมวก(layer 1)
  - เช็คชนิดเกราะด้วยชื่อไอเทม: q.is_item_name_any('slot.armor.chest', 0, 'minecraft:iron_chestplate', ...)
ทำได้กับเกราะของเกมที่รู้ชื่อ (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง) — เกราะจากแอดออนอื่นใช้รูปของมันเอง ที่นี่ไม่รู้ว่าอยู่ตรงไหนของรูป
  (เกราะนั้นยังบังชิ้นสกินอยู่ดี เหมือนเดิม)
"""
import copy

from bbmodel import skin_part_of

# วัสดุ: (ชื่อไฟล์รูปใน textures/models/armor, คำนำหน้าชื่อไอเทม)
MATERIALS = [("cloth", "leather"), ("chain", "chainmail"), ("iron", "iron"), ("gold", "golden"),
             ("diamond", "diamond"), ("netherite", "netherite"), ("copper", "copper")]

# กลุ่ม -> (ช่องเกราะ, ท้ายชื่อไอเทม, layer ของรูปเกราะ)
GROUPS = {
    "chest": ("slot.armor.chest", "chestplate", 1),
    "legs": ("slot.armor.legs", "leggings", 2),
    "head": ("slot.armor.head", "helmet", 1),
}
PART_GROUP = {"body": "chest", "rightArm": "chest", "leftArm": "chest", "rightLeg": "legs", "leftLeg": "legs",
              "head": "head"}
LEATHER_TINT = (0.627, 0.396, 0.251)           # สีเริ่มต้นของเกราะหนังที่ไม่ได้ย้อม


def tex_key(mat, layer):
    return f"aw_ar_{mat}_{layer}"


def texture_defs(groups):
    """{ชื่อ texture ใน entity: path} ของรูปเกราะที่กลุ่มพวกนี้ใช้"""
    out = {}
    for g in groups:
        layer = GROUPS[g][2]
        for mat, _ in MATERIALS:
            out[tex_key(mat, layer)] = f"textures/models/armor/{mat}_{layer}"
    if "head" in groups:
        out[tex_key("turtle", 1)] = "textures/models/armor/turtle_1"
    return out


def var_name(g):
    return f"v.aw_ar_{g}"


def index_expr(g):
    """molang: ใส่เกราะอะไรอยู่ในช่องนี้ -> เลข 1.. (ตามลำดับ MATERIALS) / 0 = ไม่ได้ใส่หรือเกราะอื่น"""
    slot, suffix, _ = GROUPS[g]
    expr = "0"
    items = [(i + 1, f"minecraft:{pre}_{suffix}") for i, (_, pre) in enumerate(MATERIALS)]
    if g == "head":
        items.append((len(MATERIALS) + 1, "minecraft:turtle_helmet"))
    for i, name in reversed(items):
        expr = f"(q.is_item_name_any('{slot}', 0, '{name}') ? {i} : {expr})"
    # q.is_item_name_any ฟ้อง error ตอนไม่มีตัวละคร (เช่นพรีวิวผู้เล่นในเมนู) แต่ q.equipped_item_any_tag ไม่ฟ้อง
    # -> เช็คก่อนว่ามีเกราะใส่อยู่ไหม (ไม่มีตัวละคร = ไม่มี) แล้วค่อยหาว่าเป็นเกราะอะไร (ternary ไม่คำนวณฝั่งที่ไม่เลือก)
    return f"(q.equipped_item_any_tag('{slot}', 'minecraft:is_armor') ? {expr} : 0)"


def array_textures(g):
    """Array.ar: ตำแหน่ง 0 = (ไม่ใช้) แล้วตามด้วยรูปเกราะแต่ละวัสดุของ layer นั้น"""
    layer = GROUPS[g][2]
    arr = ["Texture.default"] + [f"Texture.{tex_key(m, layer)}" for m, _ in MATERIALS]
    if g == "head":
        arr.append(f"Texture.{tex_key('turtle', 1)}")
    return arr


def color_expr(g):
    """เกราะหนังใส่สีน้ำตาลเริ่มต้น (รูป cloth เป็นสีเทา ต้องย้อม) — อย่างอื่นสีปกติ"""
    v = var_name(g)
    return {c: f"({v} == 1) ? {LEATHER_TINT[k]} : 1.0" for k, c in enumerate("rgb")} | {"a": 1.0}


# ─────────────────────────────────────────────────────────────
# แยกกลุ่ม + แปลง UV
# ─────────────────────────────────────────────────────────────
def _group_of_point(p):
    return PART_GROUP[skin_part_of(p)]


def _remap_px(u, y):
    """จุดบนรูปสกิน 64x64 (pixel, y ลงล่าง) -> จุดที่ตรงกันบนรูปเกราะ 64x32"""
    if y >= 48:
        if u < 16:
            return u, y - 32                # กางเกงชั้นนอกซ้าย
        if u < 32:
            return u - 16, y - 32           # ขาซ้าย
        if u < 48:
            return u + 8, y - 32            # แขนซ้าย
        return u - 8, y - 32                # แขนเสื้อซ้าย
    if y >= 32:
        return u, y - 16                    # ชั้นนอก (แขน/ขาขวา/เสื้อ) -> ชั้นในที่ตรงกัน
    return u, y


def _to_armor_uvs(bones):
    """เปลี่ยน UV ของทุก bone ให้ใช้กับรูปเกราะ (แก้ในที่)"""
    for b in bones:
        pm = b.get("poly_mesh")
        if pm and pm.get("uvs"):
            new = []
            for u, v in pm["uvs"]:
                px, py = _remap_px(u * 64, (1 - v) * 64)
                new.append([round(px / 64, 6), round(1 - py / 32, 6)])
            pm["uvs"] = new
        for c in b.get("cubes") or []:
            uv = c.get("uv")
            if isinstance(uv, list) and len(uv) == 2:
                c["uv"] = list(_remap_px(uv[0], uv[1]))
            elif isinstance(uv, dict):
                for fd in uv.values():
                    if isinstance(fd, dict) and "uv" in fd:
                        fd["uv"] = list(_remap_px(fd["uv"][0], fd["uv"][1]))


def split(skin_bones):
    """bones ของชิ้นสกิน -> {กลุ่ม: bones เฉพาะส่วนที่อยู่ในกลุ่มนั้น} (ยังเป็น UV แบบสกิน)"""
    groups = {}
    for g in GROUPS:
        part_bones, used = [], False
        for b in skin_bones:
            nb = {k: v for k, v in b.items() if k not in ("cubes", "poly_mesh")}
            pm = b.get("poly_mesh")
            if pm and pm.get("polys") and pm.get("positions"):
                # ทั้ง mesh ของ bone นี้ไปกลุ่มเดียว (ดูจากจุดกลางของ mesh) — แยกทีละหน้าจะฉีกชิ้นที่ติดกันออกเป็นคนละกลุ่ม
                pos = pm["positions"]
                c = [sum(p[k] for p in pos) / len(pos) for k in range(3)]
                if _group_of_point(c) == g:
                    nb["poly_mesh"] = copy.deepcopy(pm)
                    used = True
            cubes = []
            for c in b.get("cubes") or []:
                o, s = c.get("origin"), c.get("size")
                ctr = [o[k] + s[k] / 2 for k in range(3)] if o and s else [0, 18, 0]
                if _group_of_point(ctr) == g:
                    cubes.append(copy.deepcopy(c))
            if cubes:
                nb["cubes"] = cubes
                used = True
            part_bones.append(nb)
        if used:
            groups[g] = part_bones
    return groups


def make(sid, skin_bones, geo_file):
    """-> (รายการ geometry ที่ต้องเขียนลงไฟล์, {กลุ่ม: {"plain": id, "armor": id}})
    geo_file(identifier, bones, tw, th) -> dict ของ 1 geometry (เหมือน builder._geo_file ที่ดึงเฉพาะตัวโมเดล)"""
    docs, info = [], {}
    for g, bones in split(skin_bones).items():
        plain_id, armor_id = f"{sid}.{g}", f"{sid}.{g}.armor"
        a_bones = copy.deepcopy(bones)
        _to_armor_uvs(a_bones)
        docs.append(geo_file(plain_id, bones, 64, 64)["minecraft:geometry"][0])
        docs.append(geo_file(armor_id, a_bones, 64, 32)["minecraft:geometry"][0])
        info[g] = {"plain": plain_id, "armor": armor_id}
    return docs, info

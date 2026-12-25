r"""
armorfollow.py — ชิ้นที่ใช้สกินผู้เล่น (หน้าอก mesh ฯลฯ) "เปลี่ยนตามเกราะที่ใส่"
================================================================
ปัญหาที่เห็นในเกม (ทดสอบแล้ว): ชิ้นสกินที่นูนออกมา (เช่นหน้าอก) ตอนใส่เกราะของเกม มันทะลุเกราะออกมาเป็นสีสกิน
วิธีแก้: ตอนใส่เกราะในช่องที่ทับตัวส่วนนั้นอยู่ -> วาดชิ้นสกินด้วย "รูปเกราะของเกม" (textures/models/armor/iron_1 ...) แทนรูปสกิน
  - UV ของชิ้นสกินทำไว้ตามสกิน 64x64 ส่วนรูปเกราะเป็น 64x32 -> ทำโมเดลอีกชุดที่แปลง UV ให้ตรงตำแหน่งเดียวกันในรูปเกราะ
  - แยกชิ้นเป็นกลุ่มตามส่วนของตัว: อก/แขน = เกราะอก(layer 1) · ขา = เกราะขา(layer 2) · หัว = หมวก(layer 1)
  - เช็คชนิดเกราะด้วยชื่อไอเทม: q.is_item_name_any('slot.armor.chest', 0, 'minecraft:iron_chestplate', ...)
ทำได้กับเกราะของเกมที่รู้ชื่อ (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง) — เกราะจากแอดออนอื่นต้องบอกเองใน skin_follow_items
  ("layout": "armor" = รูปแบบเกราะของเกม 64x32 / "skin" = วาดแบบสกิน)
"""
import copy
import math

from bbmodel import SKIN_PARTS, _rotate, _rx, _ry, _rz, skin_part_of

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


def ext_armor(g, extra):
    """เกราะจากแอดออนอื่นที่วาดแบบรูปเกราะ 64x32 (skin_follow_items ที่ "layout": "armor") ของช่องที่ทับกลุ่มนี้"""
    return [o for o in extra or () if o["slot"] == GROUPS[g][0]]


def texture_defs(groups, extra=None):
    """{ชื่อ texture ใน entity: path} ของรูปเกราะที่กลุ่มพวกนี้ใช้"""
    out = {}
    for g in groups:
        layer = GROUPS[g][2]
        for mat, _ in MATERIALS:
            out[tex_key(mat, layer)] = f"textures/models/armor/{mat}_{layer}"
        for i, o in enumerate(ext_armor(g, extra), 1):
            out[f"aw_xa_{g}_{i}"] = o["tex"]
    if "head" in groups:
        out[tex_key("turtle", 1)] = "textures/models/armor/turtle_1"
    return out


def var_name(g):
    return f"v.aw_ar_{g}"


# ─────────────────────────────────────────────────────────────
# ชุดที่วาดแบบสกิน (เช่นเสื้อ V1 ที่ใช้รูปสกิน 512 วางลายตามตำแหน่งสกิน) -> ชิ้นสกินใช้ลายชุดนั้นแทน
#   ชุดในแอดออนเดียวกัน: หาให้เอง / ชุดจากแอดออนอื่น: ใส่ใน "skin_follow_items" (ID ไอเทม + ที่อยู่รูป)
# ─────────────────────────────────────────────────────────────
SKIN_UV = {(0, 0): "head", (32, 0): "head", (16, 16): "body", (16, 32): "body", (40, 16): "rightArm", (40, 32): "rightArm",
           (32, 48): "leftArm", (48, 48): "leftArm", (0, 16): "rightLeg", (0, 32): "rightLeg", (16, 48): "leftLeg",
           (0, 48): "leftLeg"}
OFFHAND = "slot.weapon.offhand"      # ชุดใส่ช่องโล่ (items.KINDS["offhand"])
SLOT_GROUPS = {"slot.armor.head": ["head"], "slot.armor.chest": ["chest"], "slot.armor.legs": ["legs"],
               "slot.armor.feet": ["legs"]}


def outfit_groups(bones, tw, th):
    """โมเดลเป็น "ชุดแบบสกิน" ไหม (ลูกบาศก์วาง UV ตรงตำแหน่งสกิน 64x64) -> กลุ่มที่ชุดนี้คลุม เช่น ["chest", "legs"]"""
    if not tw or tw != th:
        return []
    parts = set()
    for b in bones:
        for c in b.get("cubes") or []:
            uv = c.get("uv")
            if isinstance(uv, list) and len(uv) == 2:
                p = SKIN_UV.get((round(uv[0] * 64 / tw), round(uv[1] * 64 / th)))
                if p:
                    parts.add(p)
    if len(parts) < 2:                       # บังเอิญตรง 1 ชิ้น ไม่นับ
        return []
    return sorted({PART_GROUP[p] for p in parts})


def outfit_var(g):
    return f"v.aw_ok_{g}"


def outfit_pre(g, outfits):
    """molang ใน pre_animation: ใส่ชุดแบบสกินชิ้นไหนอยู่ -> v.aw_ok_<กลุ่ม> = 1.. (0 = ไม่ได้ใส่)
    เช็ค tag minecraft:is_armor ก่อน (q.is_item_name_any ฟ้อง error ตอนไม่มีตัวละคร เช่นพรีวิวในเมนู)"""
    v = outfit_var(g)
    out = [f"{v} = 0;"]
    by_slot = {}
    for i, o in enumerate(outfits, 1):
        by_slot.setdefault(o["slot"], []).append((i, o["item"]))
    for slot, lst in by_slot.items():
        chain = "0"
        for i, item in reversed(lst):
            chain = f"(q.is_item_name_any('{slot}', 0, '{item}') ? {i} : {chain})"
        out.append(f"{v} = ({v} == 0 && q.equipped_item_any_tag('{slot}', 'minecraft:is_armor')) ? {chain} : {v};")
    return out


def _vanilla_count(g):
    return len(MATERIALS) + (1 if g == "head" else 0)


def index_expr(g, extra=None):
    """molang: ใส่เกราะอะไรอยู่ในช่องนี้ -> เลข 1.. (ตามลำดับ MATERIALS แล้วต่อด้วยเกราะแอดออนอื่น) / 0 = ไม่ได้ใส่หรือเกราะอื่น"""
    slot, suffix, _ = GROUPS[g]
    expr = "0"
    items = [(i + 1, f"minecraft:{pre}_{suffix}") for i, (_, pre) in enumerate(MATERIALS)]
    if g == "head":
        items.append((len(MATERIALS) + 1, "minecraft:turtle_helmet"))
    n = _vanilla_count(g)
    items += [(n + i, o["item"]) for i, o in enumerate(ext_armor(g, extra), 1)]
    for i, name in reversed(items):
        expr = f"(q.is_item_name_any('{slot}', 0, '{name}') ? {i} : {expr})"
    # q.is_item_name_any ฟ้อง error ตอนไม่มีตัวละคร (เช่นพรีวิวผู้เล่นในเมนู) แต่ q.equipped_item_any_tag ไม่ฟ้อง
    # -> เช็คก่อนว่ามีเกราะใส่อยู่ไหม (ไม่มีตัวละคร = ไม่มี) แล้วค่อยหาว่าเป็นเกราะอะไร (ternary ไม่คำนวณฝั่งที่ไม่เลือก)
    return f"(q.equipped_item_any_tag('{slot}', 'minecraft:is_armor') ? {expr} : 0)"


def array_textures(g, extra=None):
    """Array.ar: ตำแหน่ง 0 = (ไม่ใช้) แล้วตามด้วยรูปเกราะแต่ละวัสดุของ layer นั้น + เกราะแอดออนอื่น"""
    layer = GROUPS[g][2]
    arr = ["Texture.default"] + [f"Texture.{tex_key(m, layer)}" for m, _ in MATERIALS]
    if g == "head":
        arr.append(f"Texture.{tex_key('turtle', 1)}")
    arr += [f"Texture.aw_xa_{g}_{i}" for i in range(1, len(ext_armor(g, extra)) + 1)]
    return arr


def color_expr(g, v=None):
    """เกราะหนังใส่สีน้ำตาลเริ่มต้น (รูป cloth เป็นสีเทา ต้องย้อม) — อย่างอื่นสีปกติ"""
    v = v or var_name(g)
    return {c: f"({v} == 1) ? {LEATHER_TINT[k]} : 1.0" for k, c in enumerate("rgb")} | {"a": 1.0}


# ─────────────────────────────────────────────────────────────
# แยกกลุ่ม + แปลง UV
# ─────────────────────────────────────────────────────────────
def _group_of_point(p):
    return PART_GROUP[skin_part_of(p)]


def _turn(p, rot, pivot):
    """หมุนจุดรอบ pivot ตามมุมแบบ Bedrock (ในไฟล์เก็บเป็น [-x, -y, z] ของ Blockbench หมุนแบบ ZYX)"""
    if not rot or not any(rot):
        return p
    piv = pivot or [0, 0, 0]
    v = _rotate([p[k] - piv[k] for k in range(3)], [-rot[0], -rot[1], rot[2]], "ZYX")
    return [v[k] + piv[k] for k in range(3)]


def _world(p, bone, by):
    """จุดในโมเดล -> ตำแหน่งจริงบนตัว (หมุนตาม bone นี้ แล้วตามแม่ทุกชั้น)
    จำเป็นกับโมเดลที่ปั้นไว้ที่อื่นแล้วหมุนมาวาง เช่นหน้าอก edge: ลูกบาศก์อยู่ระดับหัว (y 29, z 11) หมุน 42° ลงมาอยู่ที่อก
    ถ้าดูตำแหน่งก่อนหมุน จะนับเป็นส่วนหัว -> ไปตามหมวกแทนเกราะอก (เจอในเกม: ใส่เกราะเพชรแล้วหน้าอกไม่เปลี่ยน)"""
    n = 0
    while bone is not None and n < 64:
        p = _turn(p, bone.get("rotation"), bone.get("pivot"))
        bone = by.get(bone.get("parent"))
        n += 1
    return p


def _cube_corners(c):
    """มุมทั้ง 8 ของลูกบาศก์ (รวม inflate + การหมุนของลูกบาศก์เอง) ยังไม่รวมการหมุนของ bone — [] ถ้าไม่มีขนาด"""
    o, s = c.get("origin"), c.get("size")
    if not (o and s):
        return []
    i = c.get("inflate") or 0
    return [_turn([o[0] - i + dx * (s[0] + 2 * i), o[1] - i + dy * (s[1] + 2 * i), o[2] - i + dz * (s[2] + 2 * i)],
                  c.get("rotation"), c.get("pivot"))
            for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]


def _center(pts):
    return [sum(p[k] for p in pts) / len(pts) for k in range(3)]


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
            # ดูช่องของรูปจากจุดกลางของหน้า ไม่ใช่ทีละจุด: จุดบนขอบช่อง (v = 32 ก้นลำตัว) ไม่งั้นโดนนับเป็นอีกช่อง ลายยืดเละ
            shift = {}
            for poly in pm.get("polys") or []:
                pts = [pm["uvs"][q[2]] for q in poly]
                cu, cy = sum(p[0] for p in pts) / len(pts) * 64, sum(1 - p[1] for p in pts) / len(pts) * 64
                mu, my = _remap_px(cu, cy)
                for q in poly:
                    shift.setdefault(q[2], (mu - cu, my - cy))
            new = []
            for i, (u, v) in enumerate(pm["uvs"]):
                if i in shift:
                    px, py = u * 64 + shift[i][0], (1 - v) * 64 + shift[i][1]
                else:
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
    by = {b["name"]: b for b in skin_bones}
    for g in GROUPS:
        part_bones, used = [], False
        for b in skin_bones:
            nb = {k: v for k, v in b.items() if k not in ("cubes", "poly_mesh")}
            pm = b.get("poly_mesh")
            if pm and pm.get("polys") and pm.get("positions"):
                # ทั้ง mesh ของ bone นี้ไปกลุ่มเดียว (ดูจากจุดกลางของ mesh) — แยกทีละหน้าจะฉีกชิ้นที่ติดกันออกเป็นคนละกลุ่ม
                if _group_of_point(_world(_center(pm["positions"]), b, by)) == g:
                    nb["poly_mesh"] = copy.deepcopy(pm)
                    used = True
            cubes = []
            for c in b.get("cubes") or []:
                pts = _cube_corners(c)
                ctr = _world(_center(pts), b, by) if pts else [0, 18, 0]
                if _group_of_point(ctr) == g:
                    cubes.append(copy.deepcopy(c))
            if cubes:
                nb["cubes"] = cubes
                used = True
            part_bones.append(nb)
        if used:
            groups[g] = part_bones
    return groups


# ─────────────────────────────────────────────────────────────
# ชิ้นที่ "นูนออกนอกเกราะ" ของชุดที่มีรูปของตัวเอง (เช่นหน้าอก mesh ในชุด V3 ที่ใส่ช่องรองเท้า)
#   ปัญหา (เห็นในเกม): ใส่เกราะอกทองแดงทับ -> หน้าอกโผล่ทะลุเกราะเป็นลายชุดเดิม (เกราะพองออกแค่ 1 หน่วย หน้าอกนูน 4)
#   วิธีแก้: แยกชิ้นนูนเป็นโมเดลของมันเอง ตอนช่องที่ทับส่วนนั้นมีของใส่อยู่ -> วาดด้วยลายของที่ใส่ทับแทน
#     อก/แขน <- ช่องเสื้อ · ขา <- ช่องกางเกง · หัว <- ช่องหมวก (ช่องของตัวเองไม่นับ — มันอยู่ชั้นนอกสุดแล้ว)
#     เกราะของเกม = รูปเกราะ (แปลง UV แบบชิ้นสกิน) / ชุดแบบสกิน (ในแอดออนนี้ หรือใส่ใน skin_follow_items) = รูปชุดนั้น
# ─────────────────────────────────────────────────────────────
PART_INFLATE = {"head": 1.0, "body": 1.0, "rightArm": 1.0, "leftArm": 1.0, "rightLeg": 0.5, "leftLeg": 0.5}
POKE_MAX = 5.0
SLOT_GROUP = {"slot.armor.head": "head", "slot.armor.chest": "chest", "slot.armor.legs": "legs"}


def _points(b, by):
    """ทุกจุดของ bone นี้ ในตำแหน่งจริงบนตัว (หมุนแล้ว)"""
    pts = list((b.get("poly_mesh") or {}).get("positions") or [])
    for c in b.get("cubes") or []:
        pts += _cube_corners(c)
    return [_world(p, b, by) for p in pts]


def poke_bones(bones, own_slot):
    """-> {กลุ่ม: [ชื่อ bone]} bone ที่มีชิ้นนูนออกนอกเกราะของเกม (เกราะพองออก 1 / กางเกง 0.5) — ไม่นับกลุ่มของช่องตัวเอง"""
    by = {b["name"]: b for b in bones}
    out = {}
    for b in bones:
        pts = _points(b, by)
        if not pts:
            continue
        part = skin_part_of(_center(pts))
        g = PART_GROUP[part]
        if g == SLOT_GROUP.get(own_slot):
            continue
        box, inf = SKIN_PARTS[part], PART_INFLATE[part] + 0.05
        over = max(max(box[k][0] - p[k], p[k] - box[k][1]) for p in pts for k in range(3)) - inf
        # นูนนิดหน่อย = ชิ้นที่ติดตัว (หน้าอก) / ยื่นไกลเกิน POKE_MAX = ของประดับ (ผ้าคลุม ปีก กระโปรง) ต้องคงลายเดิม ไม่เปลี่ยนเป็นลายเกราะ
        if 0 < over <= POKE_MAX:
            out.setdefault(g, []).append(b["name"])
    return out


# ─────────────────────────────────────────────────────────────
# 🧩 หน้าอกพอดีตัว: ชิ้น mesh ที่ใช้สกินผู้เล่นและนูนหน้าอก — แก้ตอนสร้างแอดออน ไฟล์ Blockbench ไม่ถูกแตะ
#   ปัญหา 1 โผล่: จุดที่เลยไหล่/หลัง/ข้างตัว ทะลุออกมาให้เห็น (โมเดล frog เจอขีดดำบนไหล่ เพราะหน้าที่โผล่ใช้ลายแถวบนลำตัว v16-20)
#     -> ดึงจุดพวกนั้นกลับเข้าในตัว (ปลายอกด้านหน้าไม่ถูกแตะ)
#   ปัญหา 2 ลายซ้อน: UV ใต้อกเลยแถวที่ตัวเริ่มโผล่ -> เส้นบนชุดเห็นสองเส้น
#     -> ใช้ลายของแถวที่ตรงกับตัว: u = 24 + x, v = 44 - y ที่ขอบติดตัว (ชั้นนอกของสกิน v บวก 16) ต่อกับตัวเนียนทุกมุม กระจายแถวตามความโค้งของอก
#   เฉพาะชิ้นที่นูนหน้าอกจริง ๆ (เช่นโมเดลเอวที่แทนทั้งตัว ไม่เข้าเงื่อนไข ลาย UV เดิมถูกอยู่แล้ว)
# ─────────────────────────────────────────────────────────────
FIT_FRONT = -2.6                        # นูนพ้นหน้าลำตัว (z -2) เกินนี้ = หน้าอก
FIT_LIMIT = {"x": 3.98, "top": 23.98, "back": 1.98}
ZIP_COS = math.cos(math.radians(35))    # ขอบเปิดสองเส้นทำมุมแคบกว่านี้ = รอยแยก


def _unworld(p, bone, by):
    """กลับจากตำแหน่งจริงบนตัว -> พิกัดในโมเดล (ย้อน _world: แม่ชั้นนอกสุดก่อน)"""
    chain, n = [], 0
    while bone is not None and n < 64:
        chain.append(bone)
        bone = by.get(bone.get("parent"))
        n += 1
    for b in reversed(chain):
        r = b.get("rotation")
        if r and any(r):
            piv = b.get("pivot") or [0, 0, 0]
            v = [p[k] - piv[k] for k in range(3)]
            v = _rx(_ry(_rz(v, -r[2]), r[1]), r[0])          # ย้อนลำดับของ _turn
            p = [v[k] + piv[k] for k in range(3)]
    return p


def _poly_row(pm, poly):
    """จุดกลางของหน้าบนรูปสกิน (หน่วย 64) -> (u, v)"""
    pts = [pm["uvs"][q[2]] for q in poly]
    return sum(u for u, _ in pts) / len(pts) * 64, sum(1 - v for _, v in pts) / len(pts) * 64


def _zip_slits(pm, bone, by):
    """ปิดรอยแยกแคบ ๆ ใน mesh (เจอใน mon: สองหน้าใต้อกเริ่มจุดกลางเดียวกัน แต่ปลายคนละจุด ห่าง 0.4 -> มองจากล่างเห็นตัวขาวลอดเป็นเส้น)
    หาจากขอบเปิด: จุดที่ขอบเปิดสองเส้นทำมุมแคบ = ปากรอยแยก -> รวมปลายสองเส้นเข้าด้วยกัน (ปลายที่อยู่หลังกว่าเลื่อนมาหาตัวหน้า)
    ขอบเปิดปกติของชิ้นงานทำมุมกว้าง ไม่โดนแตะ / แยกชั้นใน-ชั้นนอกของสกิน ไม่รวมข้ามกัน"""
    key = lambda i: tuple(round(c, 3) for c in pm["positions"][i])  # noqa: E731
    closed = 0
    for outer in (False, True):
        polys = [p for p in pm["polys"] if (_poly_row(pm, p)[1] >= 32) == outer]
        for _ in range(16):
            count = {}
            for poly in polys:
                ks = [key(q[0]) for q in poly]
                for a, b in zip(ks, ks[1:] + ks[:1]):
                    if a != b:
                        e = frozenset((a, b))
                        count[e] = count.get(e, 0) + 1
            near = {}
            for e, n in count.items():
                if n == 1:
                    a, b = tuple(e)
                    near.setdefault(a, set()).add(b)
                    near.setdefault(b, set()).add(a)
            hit = None
            for c, nb in near.items():
                if len(nb) != 2:
                    continue
                a, b = tuple(nb)
                va, vb = [a[k] - c[k] for k in range(3)], [b[k] - c[k] for k in range(3)]
                la, lb = math.sqrt(sum(x * x for x in va)), math.sqrt(sum(x * x for x in vb))
                if la and lb and sum(x * y for x, y in zip(va, vb)) / (la * lb) > ZIP_COS:
                    hit = (a, b)
                    break
            if not hit:
                break
            a, b = hit
            back, front = (a, b) if _world(list(a), bone, by)[2] > _world(list(b), bone, by)[2] else (b, a)
            for i in range(len(pm["positions"])):
                if key(i) == back:
                    pm["positions"][i] = list(front)
            closed += 1
    return closed


def fit_body(skin_bones):
    """ดึงหน้าอก mesh เข้าในตัว + ปิดรอยแยก + ใช้ลายข้างหลังมัน -> (จำนวนชิ้น, จำนวนจุดที่ดึงกลับ) (แก้ในที่)"""
    by = {b["name"]: b for b in skin_bones}
    pieces = moved = 0
    for b in skin_bones:
        pm = b.get("poly_mesh")
        if not (pm and pm.get("polys") and pm.get("positions")):
            continue
        world = [_world(p, b, by) for p in pm["positions"]]
        if min(p[2] for p in world) >= FIT_FRONT or skin_part_of(_center(world)) != "body":
            continue
        pieces += 1
        if _zip_slits(pm, b, by):
            world = [_world(p, b, by) for p in pm["positions"]]
        for i, p in enumerate(world):
            # ข้างตัว: ดึงเฉพาะจุดที่อยู่ระดับลำตัว (ทะลุเข้าแขน) — จุดด้านหน้าลำตัวกว้างเกินได้ เป็นทรงหน้าอก ไม่ได้ทะลุอะไร
            x = max(-FIT_LIMIT["x"], min(FIT_LIMIT["x"], p[0])) if p[2] > -2 else p[0]
            q = [x, min(FIT_LIMIT["top"], p[1]), min(FIT_LIMIT["back"], p[2])]
            if q != p:
                moved += 1
                world[i] = q
                pm["positions"][i] = [round(c, 5) for c in _unworld(q, b, by)]
        front = [p[1] for p in world if p[2] < -2] or [p[1] for p in world]
        mid = (max(front) + min(front)) / 2
        for poly in pm["polys"]:
            cu, cv = _poly_row(pm, poly)
            if not (16 <= cu <= 40 and 16 <= cv <= 48):      # หน้าที่ตั้งใจชี้ไปตรงใสของรูป (ซ่อนหน้านั้น) -> คงไว้
                continue
            layer = 16 if cv >= 32 else 0
            for q in poly:
                x, y, z = world[q[0]]
                # แถวลายตามความโค้ง ไม่ใช่ความสูงตรง ๆ: ใต้อกที่เกือบแบนราบ ความสูงแทบไม่เปลี่ยน ถ้าใช้ความสูง ลายจะยืดเป็นแผ่น (แถบ/โบว์ในชุด)
                #   ใช้มุมรอบกลางอก: ตรงขอบที่ติดตัว (นูน 0) ได้ความสูงจริงพอดี ลายต่อกับตัวเนียน / ยิ่งนูน ยิ่งกระจายแถวสม่ำเสมอ
                dy, depth = y - mid, max(0.0, -2 - z)
                row = mid + math.hypot(dy, depth) * math.atan2(dy, depth) / (math.pi / 2) if dy or depth else mid
                # UV แยกของใครของมัน: โมเดลจาก .json ใช้จุด UV ร่วมกันหลายหน้า ถ้าเขียนทับ ลายจะเพี้ยนจากตำแหน่ง (เกิดใน mb_chest)
                pm["uvs"].append([round((24 + x) / 64, 6), round(1 - (44 - row + layer) / 64, 6)])
                q[2] = len(pm["uvs"]) - 1
    return pieces, moved


# ─────────────────────────────────────────────────────────────
# โมเดลที่เปลี่ยนทรงลำตัว (เช่นเอวคอด): ชุดที่ใส่ทับเป็นกล่องลำตัวตรง ๆ -> กล่องนั้นบังเอิญมิด เหมือนเอวไม่ตามชุด
#   วิธีแก้: ตอนใส่โมเดลทรงตัว ชุดสลับไปใช้โมเดลที่ไม่มีกล่องลำตัว -> เหลือเอวที่วาดด้วยลายชุดนั้นแทน (ชิ้นสกินใช้ลายชุดอยู่แล้ว)
# ─────────────────────────────────────────────────────────────
def _spans(pts):
    return [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]


def is_body_shape(skin_bones):
    """ชิ้นสกินเป็น mesh ทรงลำตัวเต็ม (มีทั้งหน้าและหลัง สูงเกือบเท่าตัว) ไหม — หน้าอกอย่างเดียวไม่นับ"""
    by = {b["name"]: b for b in skin_bones}
    limbs = {"head", "rightArm", "leftArm", "rightLeg", "leftLeg"}

    def on_limb(b):                 # ชิ้นที่ติดหัว/แขน/ขา ไม่ใช่ลำตัว (แขนเสื้อบาน 2 ข้างรวมกันกว้างเท่าตัว -> เคยนับผิด)
        n = 0
        while b is not None and n < 64:
            if b["name"] in limbs:
                return True
            b, n = by.get(b.get("parent")), n + 1
        return False
    pts = [_world(p, b, by) for b in skin_bones if not on_limb(b)
           for p in (b.get("poly_mesh") or {}).get("positions") or []]
    if not pts:
        return False
    sx, sy, _ = _spans(pts)
    xs = [p[0] for p in pts]
    return (sy >= 9 and sx >= 6 and min(xs) < -2 and max(xs) > 2
            and min(p[2] for p in pts) < -1 and max(p[2] for p in pts) > 1)


def stretched_limbs(skin_bones):
    """แขน/ขาที่ชิ้นสกินยาวกว่า 12 ช่อง (เช่นแขนเสื้อบาน) -> [(ชื่อ, ความยาว)] — ลาย 12 ช่องถูกยืดตาม"""
    by = {b["name"]: b for b in skin_bones}
    limbs = ("rightArm", "leftArm", "rightLeg", "leftLeg")
    spans = {}
    for b in skin_bones:
        top, n = b, 0
        while top is not None and top["name"] not in limbs and n < 64:
            top, n = by.get(top.get("parent")), n + 1
        if top is None or top["name"] not in limbs:
            continue
        pts = [_world(p, b, by) for p in (b.get("poly_mesh") or {}).get("positions") or []]
        pts += [_world(p, b, by) for c in b.get("cubes") or [] for p in _cube_corners(c)]
        if pts:
            lo, hi = spans.get(top["name"], (1e9, -1e9))
            spans[top["name"]] = (min(lo, min(p[1] for p in pts)), max(hi, max(p[1] for p in pts)))
    return [(n, round(hi - lo, 1)) for n, (lo, hi) in spans.items() if hi - lo > 13]


def without_body(bones):
    """สำเนา bones ที่เอากล่องลำตัวออก (ลูกบาศก์ขนาดเท่าตัว + mesh แบนเท่าตัว) -> (bones, จำนวนที่เอาออก)"""
    by = {b["name"]: b for b in bones}
    out, removed = [], 0
    for b in bones:
        nb = dict(b)
        keep = []
        for c in b.get("cubes") or []:
            s = c.get("size") or [0, 0, 0]
            whole = abs(s[0] - 8) < 0.1 and abs(s[1] - 12) < 0.1 and abs(s[2] - 4) < 0.1
            pts = _cube_corners(c)
            if whole and pts and skin_part_of(_world(_center(pts), b, by)) == "body":
                removed += 1
            else:
                keep.append(c)
        if b.get("cubes"):
            nb["cubes"] = keep
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            pts = [_world(p, b, by) for p in pm["positions"]]
            sx, sy, _ = _spans(pts)
            if sy >= 9 and sx >= 6 and min(p[2] for p in pts) >= FIT_FRONT and skin_part_of(_center(pts)) == "body":
                nb.pop("poly_mesh")
                removed += 1
        out.append(nb)
    return out, removed


def split_cover(bones, names):
    """-> (bones ที่เอาชิ้นของ names ออก, bones ที่เหลือแต่ชิ้นของ names — bone อื่นเหลือแต่โครงไว้ให้อนิเมชั่นขยับตาม)"""
    names = set(names)
    rest, only = [], []
    for b in bones:
        frame = {k: v for k, v in b.items() if k not in ("cubes", "poly_mesh")}
        if b["name"] in names:
            rest.append(frame)
            only.append(copy.deepcopy(b))
        else:
            rest.append(b)
            only.append(frame)
    return rest, only


def armor_copy(bones, tw, th):
    """สำเนา bones ที่ UV ชี้ตำแหน่งเดียวกันบนรูปเกราะของเกม 64x32 (ชุดวาดแบบสกินขนาดไหนก็ได้ -> ย่อเป็น 64 ก่อน)"""
    a = copy.deepcopy(bones)
    fx, fy = 64 / tw, 64 / th
    for b in a:
        pm = b.get("poly_mesh")
        if pm and pm.get("uvs") and not pm.get("normalized_uvs"):
            pm["uvs"] = [[u / tw, 1 - v / th] for u, v in pm["uvs"]]
            pm["normalized_uvs"] = True
        for c in b.get("cubes") or []:
            uv = c.get("uv")
            if isinstance(uv, list) and len(uv) == 2:
                c["uv"] = [uv[0] * fx, uv[1] * fy]
            elif isinstance(uv, dict):
                for fd in uv.values():
                    if isinstance(fd, dict) and "uv" in fd:
                        fd["uv"] = [fd["uv"][0] * fx, fd["uv"][1] * fy]
                        if "uv_size" in fd:
                            fd["uv_size"] = [fd["uv_size"][0] * fx, fd["uv_size"][1] * fy]
    _to_armor_uvs(a)
    return a


def cover_vars(g):
    return f"v.aw_cv_ok_{g}", f"v.aw_cv_ar_{g}"


def cover_pre(g, outfits, extra=None):
    """pre_animation ของ attachable: ช่องที่ทับกลุ่มนี้ใส่ชุดแบบสกินชิ้นไหน (ok) / เกราะอะไร (ar) — 0 = ไม่ได้ใส่"""
    ok, ar = cover_vars(g)
    slot = GROUPS[g][0]
    # ชุดใส่ช่องโล่ (slot.weapon.offhand) ก็ทับกลุ่มนี้ได้ (8 พ.ย. 2026)
    lst = [o for o in outfits if o["slot"] in (slot, OFFHAND) and g in o["groups"]]
    if not lst:
        return lst, [f"{ok} = 0;", f"{ar} = {index_expr(g, extra)};"]
    lines = [f"{ok} = 0;"]
    for s in (slot, OFFHAND):
        chain = "0"
        for i, o in reversed([(i, o) for i, o in enumerate(lst, 1) if o["slot"] == s]):
            chain = f"(q.is_item_name_any('{s}', 0, '{o['item']}') ? {i} : {chain})"
        if chain != "0":
            lines.append(f"{ok} = ({ok} == 0 && q.equipped_item_any_tag('{s}', 'minecraft:is_armor')) ? {chain} : {ok};")
    return lst, lines + [f"{ar} = {ok} > 0 ? 0 : {index_expr(g, extra)};"]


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

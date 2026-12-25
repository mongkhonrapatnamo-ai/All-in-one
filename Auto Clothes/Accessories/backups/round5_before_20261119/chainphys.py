r"""
chainphys.py — ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ  แบบเทมเพลตแอดออนใหม่ (ssrskin / ssr_tk81)
================================================================
แกะจากเทมเพลต D:\มั่วเลย\figura tutorial\เทมเพลสแอดออน (ทดสอบในเกมจริงแล้ว) — ใส่แค่ "โค้ด" ส่วนที่เลือกว่าตรงไหนขยับ
ผู้ใช้เป็นคนจัดใน Blockbench เอง โดยตั้งชื่อ group (bone) ตามนี้:

  [1] ผมฟิสิกส์  (ในเทมเพลตคืออนิเมชั่น "cape")
        group ราก ชื่อขึ้นต้นด้วย  hair / physics / cape / tail   เช่น  hair_back, hair_front, cape
        ลูก ๆ ที่ซ้อนอยู่ข้างใน (part1 > part2 > part3 ...) = ปล้องของผม ยิ่งลึกยิ่งปลิวช้ากว่า (เป็นคลื่น)
        - ราก: กางออกตามความเร็วเดิน  rotation X = lerp(0, flare, q.cape_flap_amount)   (เทมเพลต: 0 -> 70)
        - ปล้อง: X = q.cape_flap_amount * cos(phase - q.modified_distance_moved * 18) * wave
                 Z = q.modified_move_speed * sin(q.body_y_rotation - q.head_y_rotation(0)) * sway  (หันตัว -> ผมแกว่งข้าง)
          phase เพิ่มทีละ ~22 ต่อปล้อง, sway เพิ่มทีละปล้อง (7 -> 16) เหมือนเทมเพลต
        - ผมด้านหลัง (z > 0) กางไปข้างหลัง / ผมด้านหน้า (z < 0) กางไปข้างหน้า (ดูจากตำแหน่งลูกบาศก์)

  [2] ตากระพริบ  (ในเทมเพลตคืออนิเมชั่น "eye")
        group ชื่อ  blink / eyelid / eye / eyes  (หรือ blink_xxx, eye_l, eye_r ...)
        ใส่ "หนังตา" (ลูกบาศก์สีผิว) ไว้เหนือตา -> ทุก 3.3 วิ เลื่อนลง 0.8 หน่วยแล้วกลับ  (เทมเพลต: 0.7s -> 0.9s -> 1.2s)
        เลื่อนผิดทาง/อยากเร็วช้าเอง -> ตั้ง "blink": {"move": [0, -0.8, 0], "every": 3.3 ...}

ใช้ได้ทั้งของที่ใส่ (หมวก/เสื้อ/กางเกง/รองเท้า) และชุดในตู้เสื้อผ้า
"""
import json
import math
import re

ROOT_RE = re.compile(r"^(hair|physics|phys|cape|tail)", re.I)
BLINK_RE = re.compile(r"^(blink|eyelids?|eyes?)(_.*|\d*)$", re.I)

DEFAULT_HAIR = {"enabled": True, "version": "v1", "flare": 30.0, "wave": 13.0, "sway": 7.0,
                "style": "v3", "lag": 1.0}      # style / lag ใช้กับ V3 (ผมสไลซ์): สูตรขยับ v3/v1/v2, ความหน่วง (มาก = ช้า/นุ่ม)
HAIR_VERSIONS = ("v1", "v2", "v3")  # v1 = เทมเพลต ssr_tk81 / v2 = สปริงแบบ Dragonnixshop (hairv2.py) / v3 = ผมสไลซ์ หน่วงทีละปล้อง (hairv3.py)
DEFAULT_BLINK = {"enabled": True, "move": [0.0, -0.8, 0.0], "every": 3.3, "at": 0.7, "close": 0.2, "open": 0.3}


def fmt(x):
    x = round(float(x), 4)
    r = repr(int(x)) if x == int(x) else repr(x)
    return f"({r})" if x < 0 else r


def _num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def clean_hair(raw, warns=None, where="hair_physics"):
    """true/false หรือ {"flare","wave","sway"} -> dict ที่ใช้ได้เสมอ"""
    out = dict(DEFAULT_HAIR)
    if isinstance(raw, bool):
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if raw is not None and warns is not None:
            warns.append(f"{where} ต้องเป็น true/false หรือ {{ ... }}")
        return out
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    ver = str(raw.get("version", "v1")).lower()
    if ver in HAIR_VERSIONS:
        out["version"] = ver
    elif warns is not None:
        warns.append(f"{where}.version ต้องเป็น \"v1\" / \"v2\" / \"v3\"")
    sty = str(raw.get("style", "v3")).lower()          # V3 (ผมสไลซ์): ใช้สูตรขยับแบบไหน
    if sty in ("v1", "v2", "v3"):
        out["style"] = sty
    elif warns is not None:
        warns.append(f"{where}.style ต้องเป็น \"v1\" / \"v2\" / \"v3\"")
    for k, lo, hi in (("flare", 0, 90), ("wave", 0, 60), ("sway", 0, 40), ("lag", 0.3, 4)):
        v = raw.get(k)
        if _num(v, lo, hi):
            out[k] = float(v)
        elif v is not None and warns is not None:
            warns.append(f"{where}.{k} ต้องเป็นเลข {lo}-{hi}")
    return out


def clean_blink(raw, warns=None, where="blink"):
    out = {**DEFAULT_BLINK, "move": list(DEFAULT_BLINK["move"])}
    if isinstance(raw, bool):
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if raw is not None and warns is not None:
            warns.append(f"{where} ต้องเป็น true/false หรือ {{ ... }}")
        return out
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    mv = raw.get("move")
    if isinstance(mv, list) and len(mv) == 3 and all(_num(x, -50, 50) for x in mv):
        out["move"] = [float(x) for x in mv]
    elif mv is not None and warns is not None:
        warns.append(f"{where}.move ต้องเป็นเลข 3 ตัว เช่น [0, -0.8, 0]")
    for k, lo, hi in (("every", 0.5, 60), ("at", 0, 59), ("close", 0.02, 3), ("open", 0.02, 3)):
        v = raw.get(k)
        if _num(v, lo, hi):
            out[k] = float(v)
        elif v is not None and warns is not None:
            warns.append(f"{where}.{k} ต้องเป็นเลข {lo}-{hi}")
    return out


def _cube_z(b):
    """ค่า z กลางของลูกบาศก์/mesh ใน bone (พิกัดโมเดล) — ใช้ดูว่าผมอยู่ด้านหน้าหรือหลัง"""
    zs = []
    for c in b.get("cubes") or []:
        o, s = c.get("origin"), c.get("size")
        if o and s:
            zs.append(o[2] + s[2] / 2)
    pm = b.get("poly_mesh")
    if pm and pm.get("positions"):
        zs += [p[2] for p in pm["positions"]]
    return zs


def _mat(rot):
    """มุม [x, y, z] องศา -> เมทริกซ์ 3x3 (ลำดับ ZYX เหมือน Bedrock)"""
    ax, ay, az = (math.radians(v) for v in rot)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]  # noqa: E731
    return mul(rz, mul(ry, rx))


def _x_flip(by, name):
    """แกน X ของ bone ในสภาพ 'ไม่ขยับ' ชี้กลับด้านหรือเปล่า (เช่นราก rotation [180,0,180] ของเทมเพลต = พลิก)
    -> +1 ปกติ / -1 กลับด้าน (ต้องกลับเครื่องหมายการกางของผม)"""
    return _flips(by, name)[0]


def _flips(by, name):
    """(แกน X, แกน Z) ของ bone กลับด้านไหม -> (+1/-1, +1/-1)
    รากที่หมุน [180,0,180] (เทมเพลต / ผมหน้าที่ก๊อปจากเทมเพลต) = ทั้ง X และ Z กลับด้าน
    -> ท่าเดียวกันจะไปคนละทางกับผมที่ไม่ได้พลิก (ผมหน้ากับผมหลังแกว่งสวนกัน — เจอในโมเดลจริง) ต้องกลับเครื่องหมายให้"""
    chain, cur, n = [], by.get(name), 0
    while cur is not None and n < 64:
        if cur.get("rotation"):
            chain.append(cur["rotation"])
        cur = by.get(cur.get("parent"))
        n += 1
    m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for rot in chain:                         # ใกล้ตัวมาก่อน -> คูณเข้าทางซ้าย (แม่อยู่ด้านนอก)
        r = _mat(rot)
        m = [[sum(r[i][k] * m[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return (-1 if m[0][0] < -0.3 else 1), (-1 if m[2][2] < -0.3 else 1)


def _neg(expr, s):
    if s >= 0:
        return expr
    return f"-({expr})" if isinstance(expr, str) else -expr


def world_fix(tpl, bones, name_map):
    """อนิเมชั่นของเทมเพลต (cape ผมหน้า / cape2 ผมหลัง) บนรากที่พลิก 180° -> กลับเครื่องหมาย X/Z
    ให้แกว่ง "ทางเดียวกันในโลก" กับผมที่ไม่ได้พลิก (เช่นผมหลัง group hair ทั่วไป)"""
    by = {b["name"]: b for b in bones}
    prefix = ""
    for key in name_map:
        if key.endswith("capessrtk81") and (key == "capessrtk81" or key[:-11].endswith("_")):
            prefix = key[:-11]
            break
    out = []
    for short, data in tpl:
        root = {"cape": "capessrtk81", "cape2": "capessrtk812"}.get(short)
        new_root = name_map.get(prefix + root) if root else None
        if new_root in by:
            fx, fz = _flips(by, new_root)
            # ผมหน้า: แกว่งน้อยลง (ของเทมเพลต 8 ปล้อง x 13° รวมกันเกือบ 90° ปลายผมชี้ขนานพื้น / ทะลุหน้า)
            sx, sz = (FRONT_X, FRONT_Z) if short == "cape" else (1, 1)
            nb = {}
            for b, ch in data["bones"].items():
                ch = dict(ch)
                rot = ch.get("rotation")
                if isinstance(rot, list) and len(rot) == 3:
                    ch["rotation"] = [_scale(_neg(rot[0], fx), sx), rot[1], _scale(_neg(rot[2], fz), sz)]
                nb[b] = ch
            data = {**data, "bones": nb}
        out.append((short, data))
    return out


FRONT_X = 0.25     # ผมหน้า แกว่งหน้า-หลัง 25% ของผมหลัง (ทางเดียวกัน — ทดสอบในจอ 3D: หมุนปล้องแรกเท่ากัน รากพลิกไปคนละทาง)
FRONT_Z = 0.6      # ผมหน้า แกว่งข้าง 60%


def _scale(expr, k):
    if k == 1:
        return expr
    return f"({expr}) * {fmt(k)}" if isinstance(expr, str) else round(expr * k, 4)


def find_chains(bones, orig_of):
    """bones = bone ที่ซ่อมแล้ว, orig_of(new) = ชื่อเดิมใน Blockbench
    -> [{"root", "links": [ชื่อปล้อง ตามลำดับ], "sign": +1 หลัง / -1 หน้า}]"""
    by = {b["name"]: b for b in bones}
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    std = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}

    def is_root(n):
        if n in std or not ROOT_RE.match(orig_of(n) or n):
            return False
        p = by[n].get("parent")
        return not (p in by and p not in std and ROOT_RE.match(orig_of(p) or p))   # แม่เป็นผม -> ไม่ใช่ราก

    out = []
    for b in bones:
        n = b["name"]
        if not is_root(n):
            continue
        links, stack = [], list(reversed(kids.get(n, [])))
        while stack:                      # DFS ตามลำดับที่จัดใน Blockbench
            c = stack.pop()
            if c in std:
                continue
            links.append(c)
            stack.extend(reversed(kids.get(c, [])))
        zs = _cube_z(b)
        for l in links:
            zs += _cube_z(by[l])
        front = bool(zs) and sum(zs) / len(zs) < -0.5
        fx, fz = _flips(by, n)
        # ผมหน้า: เดินแล้วไม่กางไปข้างหน้า (เดิมกางสวนกับผมหลัง ดูไปคนละทาง) — แค่แกว่งตามคลื่นเดียวกับผมหลัง
        out.append({"root": n, "links": links, "sign": 0 if front else fx, "fx": fx, "fz": fz, "front": front})
    return out


def find_blink(bones, orig_of):
    from smoothhead import LOOK_RE         # eye2 = ตาดำที่มองตาม (แบบ Plateen) ไม่ใช่หนังตา
    std = {"head", "hat"}
    return [b["name"] for b in bones if b["name"] not in std and BLINK_RE.match(orig_of(b["name"]) or b["name"])
            and not LOOK_RE.match(orig_of(b["name"]) or b["name"])]


def hair_animation(chains, cfg):
    """-> {"loop": True, "bones": {...}} หรือ None"""
    bones = {}
    flap = "q.cape_flap_amount"
    for ch in chains:
        if not ch["links"]:               # group เดียวโดด ๆ (ไม่มีปล้องซ้อน) ไม่ใช่โซ่ -> ไม่ขยับ (ไม่ไปทับโมเดลที่ตั้งชื่อ hair ไว้เฉย ๆ)
            continue
        s = ch["sign"]
        bones[ch["root"]] = {"rotation": [f"{fmt(s)} * math.lerp(0, {fmt(cfg['flare'])}, {flap})", 0, 0]}
        for i, name in enumerate(ch["links"]):
            phase = 22 * i
            sway = min(cfg["sway"] + 1.5 * i, cfg["sway"] * 2.3)
            x = f"{flap} * math.cos({phase} - q.modified_distance_moved * 18) * {fmt(cfg['wave'])}"
            z = (f"q.modified_move_speed * math.sin(q.body_y_rotation - q.head_y_rotation(0)) * {fmt(sway)}"
                 f" + {fmt(LATERAL_SIGN * (LATERAL_ROOT / 4 if i == 0 else LATERAL_PER_JOINT))} * {LATERAL}")   # + เดินข้าง: ผมไปทางตรงข้าม
            # รากพลิก 180° -> กลับเครื่องหมาย ให้แกว่งทางเดียวกันในโลกกับผมเส้นอื่น
            sx, sz = (FRONT_X, FRONT_Z) if ch.get("front") else (1, 1)
            bones[name] = {"rotation": [_scale(_neg(x, ch.get("fx", 1)), sx), 0, _scale(_neg(z, ch.get("fz", 1)), sz)]}
    return {"loop": True, "bones": bones} if bones else None


# ความเร็วเดินไปทางขวา(+)/ซ้าย(-) ของตัวผู้เล่น (ตามทิศที่ตัวหัน) — ไว้ให้ผมแกว่ง "ตรงข้ามทิศที่เดินข้าง"
#   (เทมเพลตเดิมแกว่งตามการหันตัวอย่างเดียว เดินข้างแล้วผมไม่ไปทางตรงข้าม)
LATERAL = ("((math.sin(q.body_y_rotation) * q.movement_direction(2) + math.cos(q.body_y_rotation) "
           "* q.movement_direction(0)) * q.modified_move_speed)")
# True = ใช้โค้ดของเทมเพลตแอดออน (หน้าskin / หลังskin) "ตัวจริง" ไม่ต่อเติมอะไรเลย (ผู้ใช้สั่ง: ต้องเหมือนเทมเพลตเป๊ะ)
# False = ใส่ตัวหน่วงให้นุ่ม + แกว่งตามเดินข้าง (ด้านล่าง) — ของเดิมที่ทำเพิ่ม เปิดกลับมาได้ถ้าต้องการ
EXACT_TEMPLATE = True       # V1 = เทมเพลตตัวจริง (ซ่อมแล้ว: แผ่นผมซ้อนปล้องแบบเทมเพลตใน hairv2.overlap_slices) / แบบมีสปริงจริงไปใช้ V2
LATERAL_SIGN = 1.0          # ทดสอบในเกมแล้วปรับให้ "เดินซ้าย ผมไปขวา / เดินขวา ผมไปซ้าย"
# ผมเดินข้างแกว่งแรง แต่ "เนียน" ไม่ขาดเป็นท่อน — แยกการแกว่งเป็น 2 ส่วน:
#   [ราก] แกว่งทั้งแผงพร้อมกันเป็นก้อนเดียว (ไม่มีรอยแยกระหว่างปล้อง) = แรงหลัก
#   [ปล้อง] ปล้องละน้อย ๆ ให้ปลายผมโค้ง/พริ้ว (ปล้องหมุนแกน Z สัมพัทธ์กับปล้องแม่ ถ้าหมุนต่อปล้องมาก ขอบซ้าย-ขวาของแผ่นจะแยกเป็นลิ่ม)
LATERAL_ROOT = 26.0         # องศาที่ราก ต่อความเร็วข้าง 1 หน่วย
LATERAL_PER_JOINT = 4.5     # องศาต่อปล้อง
SMOOTH_DIV = 9.0            # ค่าหน่วงของค่าที่ใช้ขับผม (ยิ่งมากยิ่งนุ่ม/ช้า; 12 = แบบ Figura) — ผมไม่กระตุกตอนเปลี่ยนทิศ/เริ่ม-หยุดเดิน


def _smooth_vars(vp):
    return f"{vp}flap", f"{vp}lat"


def state_animations(vp, bone):
    """ตัวเก็บค่าที่หน่วงไว้ (ข้ามเฟรมด้วย anim_time_update — attachable จำ v.* ข้ามเฟรมไม่ได้) ต้องเล่นก่อนอนิเมชั่นผม"""
    import smoothhead as SH
    flap_v, lat_v = _smooth_vars(vp)
    return [("hs_flap", SH.state_animation(SH.lag_state("q.cape_flap_amount", SMOOTH_DIV), bone, flap_v)),
            ("hs_lat", SH.state_animation(SH.lag_state(LATERAL, SMOOTH_DIV), bone, lat_v))]


def _with_lateral(bones, vp):
    """อนิเมชั่นผมของเทมเพลต: ใช้ค่าที่หน่วงแล้ว (นุ่ม) แทน q.cape_flap_amount ตรง ๆ + แกว่งตามเดินข้าง (ราก = ก้อนเดียว, ปล้อง = น้อย ๆ)"""
    flap_v, lat_v = _smooth_vars(vp)
    out = {}
    for name, ch in bones.items():
        ch = json.loads(json.dumps(ch))
        rot = ch.get("rotation")
        if isinstance(rot, list) and len(rot) == 3:
            rot[0] = re.sub(r"query\.cape_flap_amount|q\.cape_flap_amount", flap_v, str(rot[0]))
            rot[2] = re.sub(r"query\.cape_flap_amount|q\.cape_flap_amount", flap_v, str(rot[2]))
            if name.lower().endswith(("capessrtk81", "capessrtk812")):
                rot[2] = f"{fmt(LATERAL_SIGN * LATERAL_ROOT)} * {lat_v}"
            else:
                rot[2] = f"({rot[2]}) + {fmt(LATERAL_SIGN * LATERAL_PER_JOINT)} * {lat_v}"
        out[name] = ch
    return out


def template_parts(name_map):
    """{ส่วนของเทมเพลต (cape / cape2 / eye): {ชื่อ bone เดิม ตัวเล็ก ที่ส่วนนั้นขยับ}} เฉพาะส่วนที่มีโครงอยู่ในโมเดล"""
    import tplinject
    tpl = tplinject.template_animations()
    prefix = None
    for root in ("capessrtk81", "capessrtk812"):
        for key in name_map:
            if key.endswith(root) and (key == root or key[:-len(root)].endswith("_")):
                prefix = key[:-len(root)]
                break
        if prefix is not None:
            break
    pre = prefix or ""
    out = {}
    for short, anim in tpl.items():
        names = {pre + b.lower() for b in anim["bones"]}
        if short in ("cape", "cape2") and prefix is None:
            continue
        if (pre + ("capessrtk81" if short == "cape" else "capessrtk812" if short == "cape2" else "eye")) in name_map:
            out[short] = names
    return out


def template_anims(name_map, hair_on, blink_on, blink_default=True, vp="v.aw_hs_", state_bone="head", skip=()):
    """โมเดลมีโครงของเทมเพลตเป๊ะ (bone ชื่อ capessrtk81 / capessrtk812 / eye) -> ใช้อนิเมชั่น "ตัวจริง" ของเทมเพลต
    (ตัดสูตรออกมาแบบไม่แก้สักตัวเลข) แค่เปลี่ยนชื่อ bone ให้ตรงกับชื่อที่โปรแกรมตั้งใหม่
    คืน ([(ชื่อสั้น, อนิเมชั่น)], handled = ชื่อ bone (เดิม ตัวเล็ก) ที่เทมเพลตดูแลอยู่ — ตัวสร้างอนิเมชั่นทั่วไปต้องข้าม)"""
    import tplinject
    tpl = tplinject.template_animations()
    # ชื่อ bone อาจมีคำนำหน้า (เช่นเปิดแพ็กที่โปรแกรมสร้างใน Blockbench แล้วได้ "model_50_copy_capessrtk81") -> หาคำนำหน้าจาก bone ราก
    prefix = None
    for root in ("capessrtk81", "capessrtk812"):
        for key in name_map:
            if key.endswith(root) and (key == root or key[:-len(root)].endswith("_")):
                prefix = key[:-len(root)]
                break
        if prefix is not None:
            break
    pre = prefix or ""
    present = {"cape": prefix is not None and pre + "capessrtk81" in name_map,
               "cape2": prefix is not None and pre + "capessrtk812" in name_map,
               "eye": (pre + "eye") in name_map and blink_default}
    out, handled = [], set()
    for short, anim in tpl.items():
        if not present.get(short) or short in skip:      # skip = ส่วนที่ผู้ใช้ทำอนิเมชั่นของตัวเองไว้ใน Blockbench แล้ว -> ไม่ยุ่ง
            continue
        handled.update(pre + b.lower() for b in anim["bones"])
        on = blink_on if short == "eye" else hair_on
        if not on:
            continue
        src_bones = (_with_lateral(anim["bones"], vp) if (short in ("cape", "cape2") and not EXACT_TEMPLATE)
                     else anim["bones"])
        bones = {name_map[pre + b.lower()]: v for b, v in src_bones.items() if pre + b.lower() in name_map}
        if bones:
            out.append((short, {**{k: v for k, v in anim.items() if k != "bones"}, "bones": bones}))
    if not EXACT_TEMPLATE and any(s in ("cape", "cape2") for s, _ in out):
        out = state_animations(vp, state_bone) + out        # ตัวเก็บค่าหน่วงต้องเล่นก่อนอนิเมชั่นผม
    return out, {h for h in handled if h in name_map}


def blink_animation(names, cfg):
    t0 = cfg["at"]
    t1 = t0 + cfg["close"]
    t2 = t1 + cfg["open"]
    length = max(cfg["every"], t2 + 0.1)
    mv = cfg["move"]
    keys = {"0.0": [0, 0, 0]} if t0 > 0 else {}
    keys[f"{t0:g}"] = [0, 0, 0]
    keys[f"{t1:g}"] = mv
    keys[f"{t2:g}"] = [0, 0, 0]
    return {"loop": True, "animation_length": round(length, 3),
            "bones": {n: {"position": dict(keys)} for n in names}}

r"""
chestbounce.py — หน้าอกเด้ง (แบบ Figura SquAPI.bewb)
================================================================
ต้นฉบับ: ตัวอย่างโมเดลและสกิน\Bouncy Chest\SquAPI.lua  ->  squapi.bewb(element, doidle, bendability, stiff, bounce)
  ทุกเฟรม (events.Render):
    target = doidle ? sin(worldtime / 8) * 2 * bendability : 0          (worldtime = tick, sin แบบเรเดียน)
    ย่อ (STANDING -> CROUCHING): vel += bendability   / ลุก: vel -= bendability
    ถ้า -30 < pos < 25:  vel -= yvel / 2 * bendability ;  vel -= forwardvel / 3 * bendability   (ความเร็วหน่วย บล็อก/tick)
    doBounce: dif = target - pos ; vel += (dif - vel * stiff) * stiff ; pos = pos + vel + dif * bounce
    element:setOffsetRot(pos, 0, 0)
  ค่าเริ่ม: stiff 0.025, bounce 0.06, bendability 0.25 (คำอธิบายในไฟล์แนะนำ 2)

ใน Bedrock (ตู้เสื้อผ้า = ตัวผู้เล่น): ตัวแปร v.* ของผู้เล่นจำข้ามเฟรมได้ -> เขียนสปริงเดียวกันบรรทัดต่อบรรทัดใน pre_animation
  (แบบเดียวกับ PHYS_VARS ของ wardrobe.py ที่ใช้อยู่แล้ว) แล้วอนิเมชั่นหมุน bone หน้าอกตามค่า pos
  worldtime/8 เรเดียน = q.life_time * 20 / 8 เรเดียน = q.life_time * 143.2394 องศา (Molang ใช้องศา)
  yvel (บล็อก/tick) = q.vertical_speed / 20 · forwardvel = ความเร็วตามทิศที่ตัวหัน / 20

หา bone หน้าอก (ตามลำดับ):
  [1] ไฟล์ Figura .lua ข้างโมเดลที่เรียก squapi.bewb(models.<โมเดล>.<ทาง>.<bone>, ...) -> ใช้ bone นั้น + ค่าที่ใส่ไว้
  [2] group ชื่อ bewb / boob / breast / bust / oppai / chest_bounce ...
  [3] อัตโนมัติ: ชิ้นที่นูนออกหน้าลำตัวระดับอก (แบบเดียวกับ 🧩 หน้าอกพอดีตัว) เช่น bone3 ของ model 16
จุดหมุน: Blockbench มักวาง pivot ไว้ไกล (model 16: [0,-1,0] ใต้เท้า) หมุนแล้วทั้งก้อนจะเหวี่ยงรอบจุดนั้น
  -> ย้าย pivot มาที่โคนอก (ขอบบนที่ติดหน้าลำตัว) ในแพ็กเท่านั้น (bone ไม่มีมุมหมุนเอง ท่าตอนนิ่งเลยไม่เปลี่ยน)
"""
import re

import armorfollow as AF

BEWB_RE = re.compile(r"^(bewbs?|boobs?|breasts?|bust|oppai|tits?|chest_?(bounce|jiggle|physics)|bounce_?chest)(_.*|\d*)$",
                     re.I)
STD = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}
DEFAULT = {"enabled": True, "idle": True, "bend": 2.0, "stiff": 0.025, "bounce": 0.06}
LIMITS = {"bend": (0.0, 10.0), "stiff": (0.001, 1.0), "bounce": (0.0, 1.0)}
SIGN = -1.0      # Figura pos บวก = ปลายอกขึ้น / แกน X ของ Bedrock บวก = ปลายด้านหน้าลง -> กลับเครื่องหมาย (ทดสอบในเกม)


def fmt(x):
    x = round(float(x), 6)
    r = repr(int(x)) if x == int(x) else repr(x)
    return f"({r})" if x < 0 else r


def clean(raw, warns=None, where="chest_bounce"):
    out = dict(DEFAULT)
    if isinstance(raw, bool):
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if raw is not None and warns is not None:
            warns.append(f"{where} ต้องเป็น true/false หรือ {{ ... }}")
        return out
    for k in ("enabled", "idle"):
        if isinstance(raw.get(k), bool):
            out[k] = raw[k]
    for k, (lo, hi) in LIMITS.items():
        v = raw.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            out[k] = float(v)
        elif v is not None and warns is not None:
            warns.append(f"{where}.{k} ต้องเป็นเลข {lo:g}-{hi:g}")
    return out


# ─────────────────────────────────────────────────────────────
# [1] อ่าน squapi.bewb(...) จากไฟล์ Figura .lua
# ─────────────────────────────────────────────────────────────
BEWB_CALL = re.compile(r"squapi\.bewb\(\s*models\.([\w.\[\]\"']+)\s*(?:,([^)]*))?\)")


def figura_calls(folder):
    """-> [(ชื่อ bone ตัวสุดท้ายของทาง, {idle, bend, stiff, bounce} ที่ใส่ไว้)]"""
    out = []
    if folder is None or not folder.exists():
        return out
    for f in folder.glob("*.lua"):
        if f.name.lower().startswith(("squapi", "squassets")):
            continue
        try:
            text = f.read_text("utf-8", errors="ignore")
        except OSError:
            continue
        text = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", text, flags=re.S)
        for m in BEWB_CALL.finditer(text):
            path = re.split(r"[.\[\]\"']+", m.group(1))
            name = [p for p in path if p][-1]
            args = [a.strip() for a in (m.group(2) or "").split(",")]
            vals = {}
            if args and args[0] in ("true", "false"):
                vals["idle"] = args[0] == "true"
            for k, a in zip(("bend", "stiff", "bounce"), args[1:4]):
                try:
                    vals[k] = float(a)
                except ValueError:
                    pass
            out.append((name, vals))
    return out


# ─────────────────────────────────────────────────────────────
# [2]/[3] หา bone หน้าอกในโมเดล
# ─────────────────────────────────────────────────────────────
def _points(b, by):
    pts = [AF._world(p, b, by) for p in (b.get("poly_mesh") or {}).get("positions") or []]
    for c in b.get("cubes") or []:
        pts += [AF._world(p, b, by) for p in AF._cube_corners(c)]
    return pts


def _is_chest(pts):
    if len(pts) < 3:
        return False
    c = AF._center(pts)
    # นูนหน้า และไม่ไปถึงหลังลำตัว (z +2) — model 16: z -5.2..0.6 (โคนอกฝังเข้าตัวนิดหน่อย)
    return (min(p[2] for p in pts) < AF.FIT_FRONT and max(p[2] for p in pts) < 1.5
            and 14 <= c[1] <= 24.5 and abs(c[0]) < 3.5)


def find(bone_lists, orig_of, figura_names=()):
    """bone_lists = [bones, skin_bones] (ชื่อเดียวกันในหลายรายการ = bone เดียวกัน) -> (ชื่อ bone, เหตุผล)"""
    merged = {}
    for bl in bone_lists:
        for b in bl or []:
            m = merged.setdefault(b["name"], {**b, "poly_mesh": None, "cubes": []})
            if b.get("poly_mesh"):
                m["poly_mesh"] = b["poly_mesh"]
            m["cubes"] = (m.get("cubes") or []) + list(b.get("cubes") or [])
    by = merged
    want = {n.lower() for n in figura_names}
    if want:
        hit = [n for n in by if (orig_of(n) or n).lower() in want or n.lower() in want]
        if hit:
            return hit, "ไฟล์ Figura (squapi.bewb)"
    hit = [n for n in by if n not in STD and BEWB_RE.match(orig_of(n) or n)]
    if hit:
        return _top(hit, by), "ชื่อ group"
    hit = []
    for n, b in by.items():
        if n in STD:
            continue
        # ชิ้นของ bone นี้ + ลูก ๆ ที่ไม่หมุนเอง (ทั้งก้อนอก)
        pts = _points(b, by)
        if _is_chest(pts) and _under_body(n, by):
            hit.append(n)
    return _top(hit, by), "อัตโนมัติ (ชิ้นที่นูนหน้าอก)"


def _under_body(n, by):
    """ติดกับลำตัว (ไม่ใช่ของที่ติดหัว เช่นปอยผมหน้าที่ห้อยลงมาระดับอก — เจอใน Head_pink 4)"""
    cur, k = by.get(n), 0
    while cur is not None and k < 64:
        if cur.get("parent") in ("head", "hat"):
            return False
        if cur.get("parent") == "body":
            return True
        cur = by.get(cur.get("parent"))
        k += 1
    return False


def _top(names, by):
    """ตัด bone ที่มีแม่อยู่ในรายการแล้ว (หมุนแม่ก็พาลูกไปด้วย)"""
    s = set(names)
    out = []
    for n in names:
        cur, k, inside = by.get(by[n].get("parent")), 0, False
        while cur is not None and k < 64:
            if cur["name"] in s:
                inside = True
                break
            cur = by.get(cur.get("parent"))
            k += 1
        if not inside:
            out.append(n)
    return out


def fix_pivots(bone_lists, names):
    """ย้ายจุดหมุนของ bone หน้าอกมาที่โคนอก (ขอบบนที่ติดหน้าลำตัว) — เฉพาะ bone ที่ไม่มีมุมหมุนเอง -> [(ชื่อ, เดิม, ใหม่)]"""
    merged = {}
    for bl in bone_lists:
        for b in bl or []:
            merged.setdefault(b["name"], []).append(b)
    by = {n: bs[0] for n, bs in merged.items()}
    def inside(cn, n):                      # cn คือ n หรือลูกหลานของ n (อกซ้าย/ขวาแยก group ข้างใน)
        cur, k = by.get(cn), 0
        while cur is not None and k < 64:
            if cur["name"] == n:
                return True
            cur = by.get(cur.get("parent"))
            k += 1
        return False

    moved = []
    for n in names:
        pts = []
        for cn, cbs in merged.items():
            if inside(cn, n):
                for b in cbs:
                    pts += _points(b, {**by, cn: b})
        if not pts:
            continue
        rot = by[n].get("rotation")
        if rot and any(rot):
            continue
        bulge = [p for p in pts if p[2] < -2.3] or pts            # ส่วนที่นูนพ้นหน้าลำตัว -> โคนอก = ขอบบนของมัน
        top = max(p[1] for p in bulge)
        cx = sum(p[0] for p in bulge) / len(bulge)
        new = [round(cx, 4), round(top, 4), -2.0]
        old = list(by[n].get("pivot") or [0, 0, 0])
        for b in merged[n]:
            b["pivot"] = list(new)
        moved.append((n, old, new))
    return moved


# ─────────────────────────────────────────────────────────────
# โค้ด Molang (สูตรเดียวกับ squapi.bewb)
# ─────────────────────────────────────────────────────────────
FORWARD = ("((math.cos(q.body_y_rotation) * q.movement_direction(2) - math.sin(q.body_y_rotation) "
           "* q.movement_direction(0)) * q.ground_speed / 20)")


def pre_lines(P, cfg, worn):
    """บรรทัด pre_animation ของตัวผู้เล่น (ทุกเฟรม) — worn = เงื่อนไขว่าใส่ชุดนี้อยู่ (ไม่ได้ใส่ = รีเซ็ตนิ่ง)"""
    b, st, bo = fmt(cfg["bend"]), fmt(cfg["stiff"]), fmt(cfg["bounce"])
    idle = f"math.sin(q.life_time * 143.2394) * {fmt(2 * cfg['bend'])}" if cfg["idle"] else "0"
    return [
        f"{P}pos = ({worn}) ? ({P}pos ?? 0) : 0;",
        f"{P}vel = ({worn}) ? ({P}vel ?? 0) : 0;",
        f"{P}k = q.is_sneaking ? 1 : 0;",
        f"{P}vel = {P}vel + ({P}k - ({P}sn ?? {P}k)) * {b};",            # ย่อ +bend / ลุก -bend
        f"{P}sn = {P}k;",
        f"{P}tg = {idle};",
        f"{P}vel = ({P}pos < 25 && {P}pos > -30) ? ({P}vel - (q.vertical_speed / 20) / 2 * {b} - {FORWARD} / 3 * {b}) : {P}vel;",
        f"{P}dif = {P}tg - {P}pos;",
        f"{P}vel = {P}vel + ({P}dif - {P}vel * {st}) * {st};",
        f"{P}pos = {P}pos + {P}vel + {P}dif * {bo};",
    ]


def animation(names, P):
    return {"loop": True, "bones": {n: {"rotation": [f"{fmt(SIGN)} * {P}pos", 0, 0]} for n in names}}

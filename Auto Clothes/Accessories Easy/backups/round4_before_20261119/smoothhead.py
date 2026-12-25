r"""
smoothhead.py — หัวสมูท + ผมแกว่ง (ยกมาจาก D:\venom\MoonveilBunny_v1.4\bedrock_figura ที่ทดสอบในเกมแล้ว)
================================================================
  [1] SmoothHead   = squapi.smoothHead ของ Figura: หัวค่อย ๆ หันตามมุมมอง (ไม่หันพรวดทันที)
  [2] SwingHead    = swingOnHead ของ Figura: ผม/หู/หางที่ติดหัว แกว่งตามการหัน/เดิน
  [3] look_animation = squapi.eye ของ Figura: ตาดำ (group pupil / iris / eye2 ...) เลื่อนไปทางที่มอง
  ใช้กับหัวอะไรก็ได้ ขอแค่โมเดลมี bone "head" (ตามโครงตัวละครต้นแบบ) — โปรแกรมเปลี่ยนชื่อให้เองตอนซ่อมโมเดล

ทำไมเขียนแบบนี้ (ผลทดสอบในเกมจริง Bedrock 1.26 จาก MoonveilBunny v1.4):
  - ใน attachable (หมวก) ตัวแปร v.* ไม่ถูกจำข้ามเฟรม และค่าใน pre_animation อนิเมชั่นมองไม่เห็น
  - anim_time_update "สะสมค่าข้ามเฟรมได้" (ใช้ได้แค่ q.* / math.*) -> เก็บความจำไว้ใน q.anim_time
  - v.* ที่ตั้งในอนิเมชั่นหนึ่ง ใช้ต่อในอนิเมชั่นถัดไปของเฟรมเดียวกันได้ -> ลำดับใน animate สำคัญ
  - bone head ของหมวกเป็นลูกของหัวผู้เล่น (หมุนเต็มอยู่แล้ว) -> ใส่ Δ = Rv^-1 · T ให้ผลรวม = T
    (ลบมุม Euler ตรง ๆ หัวจะเบี้ยว — ต้องคิดแบบเมทริกซ์)
  - ตู้เสื้อผ้า (อนิเมชั่นอยู่ใน player.entity.json) ต่างจากหมวก: look_at_target ของเกมกับหัวสมูท
    หมุน bone head ตัวเดียวกัน เกม "บวกมุม Euler" กันตรง ๆ -> ใช้ mode="entity" (Δ = เป้าหมาย - มุมเกม)
    ทดสอบในเกม 2026-11-04 (แผ่นระนาบบนหัว ก้ม 60° + ตัวหันห่าง 45°): แบบ Euler แผ่นเรียบ / แบบเมทริกซ์หัวเอียง ~35°
    -> สาเหตุที่หัว/ผมบิดตอนหมุนเมาส์เร็วในตู้เสื้อผ้า
ใช้ได้ทั้งหมวก (attachable, mode="attachable") และตู้เสื้อผ้า (ตัวผู้เล่น, mode="entity")
"""
import math
import re

OFFSET = 1000.0   # เก็บค่าเป็น value+1000 -> anim_time < 1 แปลว่า 'ยังไม่เริ่ม'
BIG = {"loop": True, "animation_length": 100000}


def fmt(x):
    """ตัวเลข -> ข้อความ Molang (ติดลบใส่วงเล็บ กัน parser งง)"""
    x = round(float(x), 6)
    if x == 0:
        x = 0.0
    r = repr(int(x)) if x == int(x) else repr(x)
    return f"({r})" if x < 0 else r


# ─────────────────────────────────────────────────────────────
# เวลา / อัตราหน่วง (ไม่ผูกกับ FPS)
# ─────────────────────────────────────────────────────────────
def rate(div=12.0):
    """ที่ 60fps = 1/div ต่อเฟรม เท่ากับ Figura (m += (x - m)/div) — FPS ไหนก็หน่วงเท่ากัน"""
    keep = fmt(1 - 1 / div)
    return f"(q.delta_time > 0 ? (1 - math.pow({keep}, math.min(q.delta_time, 0.1) * 60)) : {fmt(1 / div)})"


def lag_state(target, div=12.0):
    """anim_time_update: ค่าที่ไล่ตาม target ช้า ๆ (เก็บเป็น target+OFFSET)"""
    o = fmt(OFFSET)
    return (f"q.anim_time < 1 ? ({target} + {o}) : "
            f"(q.anim_time + ({target} + {o} - q.anim_time) * {rate(div)})")


def wrap(x):
    """มุมใด ๆ -> ช่วง [-180, 180]"""
    return f"(({x}) - 360 * math.round(({x}) / 360))"


def lag_state_angle(target, div=12.0):
    """เหมือน lag_state แต่สำหรับมุมที่วนรอบ 360 (ไม่กระตุกตอนข้าม ±180)"""
    o = fmt(OFFSET)
    prev = f"(q.anim_time - {o})"
    nxt = f"({prev} + {wrap(f'{target} - {prev}')} * {rate(div)})"
    return f"q.anim_time < 1 ? ({wrap(target)} + {o}) : ({wrap(nxt)} + {o})"


def state_animation(update, bone, var):
    """อนิเมชั่นตัวเก็บค่า: อ่าน q.anim_time ใส่ตัวแปร var ให้อนิเมชั่นถัดไปใช้ (ไม่ขยับ bone)"""
    return {**BIG, "anim_time_update": update,
            "bones": {bone: {"rotation": [f"{var} = q.anim_time - {fmt(OFFSET)}; return 0;", 0, 0]}}}


# ─────────────────────────────────────────────────────────────
# [1] หัวสมูท
# ─────────────────────────────────────────────────────────────
class SmoothHead:
    """strength = หันตามกี่ส่วนของมุมที่มอง (1 = เต็ม) / tilt = เอียงคอตามการหันซ้าย-ขวา
    delay = ยิ่งมากยิ่งหน่วงนาน (12 = แบบ Figura)
    mode = "attachable" (หมวก: bone เป็นลูกของหัวผู้เล่น -> เมทริกซ์) / "entity" (ตู้เสื้อผ้า: บวกมุมกับ look_at_target)"""

    KEYS = ("state_x", "state_y", "solve", "head")

    def __init__(self, bone="head", tilt=0.2, strength=0.6, delay=20.0, P="v.aw_sh_", mode="attachable"):
        if mode not in ("attachable", "entity"):
            raise ValueError(f"SmoothHead mode: {mode}")
        self.bone, self.tilt, self.strength, self.div, self.H = bone, tilt, strength, max(1.5, delay), P
        self.mode = mode

    # แบบ Figura SquAPI.smoothHead (ตัวอย่างโมเดลและสกิน\hair  Smooth\SquAPI.lua):
    #   headrot = (มุมหัวเทียบตัวของเกม + 180) % 360 - 180      <- ห่อให้อยู่ ±180 ก่อน
    #   mainheadrot += (headrot - mainheadrot) / 12             <- หน่วง "มุมหัวเทียบตัว" (ไม่ใช่ทิศในโลก)
    #   z = yaw * tilt / หัวโมเดล = mainheadrot * strength
    # (2026-11-04 เคยลองหน่วงทิศหัวในโลก (ตัว ± มุมหัว) — ในเกมหัวบิด/หมุนเป็นวงตอนขยับเมาส์ -> กลับมาใช้แบบ Figura)
    def animations(self):
        H, B = self.H, self.bone
        return {
            "state_x": state_animation(lag_state("q.target_x_rotation", self.div), B, f"{H}mx"),
            "state_y": state_animation(lag_state_angle("q.target_y_rotation", self.div), B, f"{H}my"),
            "solve": {**BIG, "bones": {B: {"rotation": [self._solve(), 0, 0]}}},
            "head": {**BIG, "bones": {B: {"rotation": [f"0 - {H}ox", f"0 - {H}oy", f"{H}oz"]}}},
        }

    def _solve(self):
        return self._solve_entity() if self.mode == "entity" else self._solve_attachable()

    def _solve_entity(self):
        """ตัวผู้เล่น: เกมบวก [tx, ty, 0] ของ look_at_target ไว้แล้ว -> ใส่ส่วนต่างให้ผลรวม = (s*mx, s*my, -s*tilt*my)
        (อนิเมชั่น head ใส่ [-ox, -oy, oz])  ไม่มีจุดที่สูตรไม่นิ่ง เลยไม่ต้องค่อย ๆ ปิดตอนตัวหันห่างมุมมอง"""
        H, s, tilt = self.H, self.strength, self.tilt
        return (
            f"{H}tx = q.target_x_rotation; {H}ty = q.target_y_rotation; "
            # ว่ายน้ำ/ร่อน/นอน look_at_target ของเกมไม่ได้ใส่ [tx, ty] -> ไม่ปรับ
            f"{H}g = (q.is_swimming || q.is_gliding || q.is_sleeping) ? 0 : 1; "
            f"{H}ox = {H}g * ({H}tx - {fmt(s)} * {H}mx); "
            f"{H}oy = {H}g * ({H}ty - {fmt(s)} * {H}my); "
            f"{H}oz = {H}g * (0 - {fmt(s * tilt)} * {H}my); "
            f"return 0;"
        )

    def _solve_attachable(self):
        H, s, tilt = self.H, self.strength, self.tilt
        return (
            f"{H}tx = q.target_x_rotation; {H}ty = q.target_y_rotation; "
            # เป้าหมาย T (แกน Blockbench, ZYX): (-s*mx, -s*my, -s*tilt*my)
            f"{H}ta = 0 - {fmt(s)} * {H}mx; {H}tb = 0 - {fmt(s)} * {H}my; {H}tc = 0 - {fmt(s * tilt)} * {H}my; "
            # หัวเดิมของเกม (แกน Blockbench): (-x, -y, 0)
            f"{H}va = 0 - {H}tx; {H}vb = 0 - {H}ty; "
            f"{H}sa = math.sin({H}va); {H}ca = math.cos({H}va); {H}sb = math.sin({H}vb); {H}cb = math.cos({H}vb); "
            f"{H}ta_s = math.sin({H}ta); {H}ta_c = math.cos({H}ta); "
            f"{H}tb_s = math.sin({H}tb); {H}tb_c = math.cos({H}tb); "
            f"{H}tc_s = math.sin({H}tc); {H}tc_c = math.cos({H}tc); "
            # Rv (ZYX, c=0)
            f"{H}r00 = {H}cb; {H}r01 = {H}sa * {H}sb; {H}r02 = {H}ca * {H}sb; "
            f"{H}r10 = 0; {H}r11 = {H}ca; {H}r12 = 0 - {H}sa; "
            f"{H}r20 = 0 - {H}sb; {H}r21 = {H}sa * {H}cb; {H}r22 = {H}ca * {H}cb; "
            # T (ZYX)
            f"{H}t00 = {H}tb_c * {H}tc_c; "
            f"{H}t01 = {H}ta_s * {H}tb_s * {H}tc_c - {H}ta_c * {H}tc_s; "
            f"{H}t02 = {H}ta_c * {H}tb_s * {H}tc_c + {H}ta_s * {H}tc_s; "
            f"{H}t10 = {H}tb_c * {H}tc_s; "
            f"{H}t11 = {H}ta_s * {H}tb_s * {H}tc_s + {H}ta_c * {H}tc_c; "
            f"{H}t12 = {H}ta_c * {H}tb_s * {H}tc_s - {H}ta_s * {H}tc_c; "
            f"{H}t20 = 0 - {H}tb_s; {H}t21 = {H}ta_s * {H}tb_c; {H}t22 = {H}ta_c * {H}tb_c; "
            # D = Rv^T * T (เฉพาะช่องที่ใช้ดึงมุม ZYX)
            f"{H}d00 = {H}r00 * {H}t00 + {H}r10 * {H}t10 + {H}r20 * {H}t20; "
            f"{H}d10 = {H}r01 * {H}t00 + {H}r11 * {H}t10 + {H}r21 * {H}t20; "
            f"{H}d20 = {H}r02 * {H}t00 + {H}r12 * {H}t10 + {H}r22 * {H}t20; "
            f"{H}d21 = {H}r02 * {H}t01 + {H}r12 * {H}t11 + {H}r22 * {H}t21; "
            f"{H}d22 = {H}r02 * {H}t02 + {H}r12 * {H}t12 + {H}r22 * {H}t22; "
            # ว่ายน้ำ/ร่อน/นอน หัวไม่ได้หันตามมุมมอง -> ไม่ปรับ ใช้หัวเดิมของเกม
            # ตัวหันหนีมุมมองเกิน 100° (เช่นเดินข้างแล้วตัวหมุนผ่านด้านหลัง) หัวเดิมของเกมบิดเกือบ 180° -> สูตรแปลงมุมไม่นิ่ง
            #   ค่อย ๆ คืนให้เป็นหัวเดิมของเกม (100° = สมูทเต็ม, 150° = หัวเกมเต็ม) — เจอในเกม 2026-11-04 หัวเอียงวูบตอนกด D -> A
            f"{H}g = (q.is_swimming || q.is_gliding || q.is_sleeping) ? 0 : "
            f"math.clamp((150 - math.abs({wrap(f'{H}ty')})) / 50, 0, 1); "
            f"{H}ox = {H}g * math.atan2({H}d21, {H}d22); "
            f"{H}oy = {H}g * math.atan2(0 - {H}d20, math.sqrt({H}d00 * {H}d00 + {H}d10 * {H}d10)); "
            f"{H}oz = {H}g * math.atan2({H}d10, {H}d00); "
            f"return 0;"
        )


# ─────────────────────────────────────────────────────────────
# [2] ผม/หู/หางที่ติดหัว แกว่ง (swingOnHead)
# ─────────────────────────────────────────────────────────────
class SwingHead:
    """bones = [(ชื่อ bone, dir องศา, (xmin,xmax,ymin,ymax,zmin,zmax))] เหมือนพารามิเตอร์ swingOnHead ของ Figura
    attachable จำความเร็วสปริงข้ามเฟรมไม่ได้ -> ใช้ 'จุดสมดุลของสปริง' ป้อนด้วยค่าที่หน่วงไว้ใน anim_time
    (หันเร็ว -> ผมสะบัดไปทางตรงข้ามแล้วค่อย ๆ กลับ, เดิน -> ผมปลิวไปข้างหลัง)"""

    KEYS = ("yaw", "spd", "solve", "hair")

    def __init__(self, bones, P="v.aw_sw_", gravity=0.1, centrifugal=0.2, yaw_div=8.0, speed_mul=6.0,
                 div=12.0, state_bone="head", strength=1.0, follow=1.0):
        """follow = หัวที่ผมติดอยู่หันตามมุมมองกี่ส่วน (หัวสมูท 0.6) ใช้กับแรงโน้มถ่วงตอนก้ม/เงย ให้ผมห้อยพอดีกับหัวที่เห็น
        ตัวเลข หรือชื่อตัวแปร Molang (ตู้เสื้อผ้า: wardrobe.FOLLOW_VAR คิดทุกเฟรมจากชุดที่ใส่อยู่)"""
        self.P, self.g, self.cf = P, gravity, centrifugal
        self.speed_mul, self.div, self.state_bone = speed_mul, div, state_bone
        self.strength = strength
        self.follow = follow
        self.groups = {}
        for bone, d, lim in bones:
            self.groups.setdefault((float(d), tuple(float(x) for x in lim)), []).append(bone)
        k_s = 60 * math.log(div / (div - 1))
        self.turn_gain = (k_s / 20) / yaw_div / gravity

    def animations(self):
        P, B = self.P, self.state_bone
        yaw = "(q.body_y_rotation + q.target_y_rotation)"
        spd = f"math.min(q.ground_speed / 20 * {fmt(self.speed_mul)}, 3)"
        hair = {}
        solve = self._solve(hair)
        return {
            "yaw": state_animation(lag_state_angle(yaw, self.div), B, f"{P}yaw_s"),
            "spd": state_animation(lag_state(spd, 4.0), B, f"{P}spd_s"),
            "solve": {"loop": True, "bones": {B: {"rotation": [solve, 0, 0]}}},
            "hair": {"loop": True, "bones": hair},
        }

    def _solve(self, hair):
        P, st = self.P, self.strength
        out = (
            f"{P}yaw = q.body_y_rotation + q.target_y_rotation; "
            f"{P}turn = {wrap(f'{P}yaw - {P}yaw_s')} * {fmt(self.turn_gain)}; "
            f"{P}pitch = q.target_x_rotation"
            + ("" if self.follow == 1 else f" * {fmt(self.follow) if isinstance(self.follow, (int, float)) else self.follow}")
            + "; "
            f"{P}n = math.sqrt(q.movement_direction(0) * q.movement_direction(0) "
            f"+ q.movement_direction(2) * q.movement_direction(2)); "
            f"{P}dx = {P}n > 0.001 ? q.movement_direction(0) / {P}n : 0; "
            f"{P}dz = {P}n > 0.001 ? q.movement_direction(2) / {P}n : 0; "
            f"{P}sy = math.sin({P}yaw); {P}cy = math.cos({P}yaw); "
            f"{P}cm = ({P}cy * {P}dz - {P}sy * {P}dx) * {P}spd_s; "
            f"{P}sm = ({P}sy * {P}dz + {P}cy * {P}dx) * {P}spd_s; "
        )
        k = fmt(st / self.g)
        for gi, ((d, lim), names) in enumerate(self.groups.items()):
            p = f"{P}g{gi}"
            sd, cd = math.sin(math.radians(d)), math.cos(math.radians(d))
            xl, xh, _, _, zl, zh = lim
            out += (
                f"{p}_rx = math.clamp({P}pitch + {k} * (0 - {P}cm) "
                f"- {fmt(sd * st)} * {P}turn + {fmt(cd * self.cf * st)} * math.abs({P}turn), {fmt(xl)}, {fmt(xh)}); "
                f"{p}_rz = math.clamp({k} * {P}sm "
                f"- {fmt(cd * st)} * {P}turn - {fmt(sd * self.cf * st)} * math.abs({P}turn), {fmt(zl)}, {fmt(zh)}); "
            )
            for b in names:
                hair[b] = {"rotation": [f"0 - {p}_rx", 0, f"{p}_rz"]}   # Blockbench (x,y,z) -> Bedrock [-x,-y,z]
        return out + "return 0;"


# ─────────────────────────────────────────────────────────────
# [3] ตามองตาม (squapi.eye ของ Figura)
# ─────────────────────────────────────────────────────────────
LOOK_RE = re.compile(r"^(pupils?|iris(es)?|eyeballs?|look|eye2)(_.*|\d*)$", re.I)
# ค่าเริ่มต้นเห็นชัดในเกม (Plateen ตั้ง 0.1 / 0.3 = ขยับแค่ราว 2 พิกเซลของรูป 512 ดูเหมือนไม่ขยับ)
DEFAULT_LOOK = {"enabled": True, "left": 0.5, "right": 0.5, "up": 0.5, "down": 0.5, "flip": False}


def find_look(bones, orig_of):
    """bone ลูกตา/ตาดำ (pupil / iris / eyeball / look / eye2 แบบ Plateen) ที่จะเลื่อนตามทิศที่มอง"""
    return [b["name"] for b in bones if LOOK_RE.match(orig_of(b["name"]) or b["name"])]


def look_animation(names, cfg):
    """squapi.eye: หันหัวไปทางไหน ตาดำเลื่อนไปทางนั้น (เส้นโค้งพาราโบลาผ่าน 3 จุดแบบ Figura)
    ซ้าย-ขวา: หันได้ ±50° -> เลื่อนได้สุด left/right หน่วย · ก้ม-เงย ±90° -> down/up หน่วย
    q.target_y_rotation > 0 = หันขวา (ของตัวละคร) · q.target_x_rotation > 0 = ก้ม
    ทดสอบในเกมแล้ว (หมวก Plateen): หันขวา -> ตาดำไปทางขวาของตัวละคร / เงย -> ตาดำขึ้น"""
    L, R, U, D = cfg["left"], cfg["right"], cfg["up"], cfg["down"]
    s = 1 if cfg.get("flip") else -1
    t = "math.clamp(q.target_y_rotation, -50, 50)"
    p = "math.clamp(0 - q.target_x_rotation, -90, 90)"
    # f(t) = a t² + b t ผ่าน (-50, -L) (0, 0) (50, R)  -> ตำแหน่งในอนิเมชั่น Bedrock แกน x+ = ซ้ายของตัวละคร (เลยคูณ -1)
    x = f"{fmt(s)} * math.clamp({fmt((R - L) / 5000)} * {t} * {t} + {fmt((R + L) / 100)} * {t}, {fmt(-L)}, {fmt(R)})"
    y = f"math.clamp({fmt((U - D) / 16200)} * {p} * {p} + {fmt((U + D) / 180)} * {p}, {fmt(-D)}, {fmt(U)})"
    return {"loop": True, "bones": {n: {"position": [x, y, 0]} for n in names}}


def clean_look(raw, warns=None, where="eye_look"):
    out = dict(DEFAULT_LOOK)
    if isinstance(raw, bool):
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if raw is not None and warns is not None:
            warns.append(f"{where} ต้องเป็น true/false หรือ {{ ... }}")
        return out
    for k in ("enabled", "flip"):
        if isinstance(raw.get(k), bool):
            out[k] = raw[k]
    for k in ("left", "right", "up", "down"):
        v = raw.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 4:
            out[k] = round(float(v), 3)
        elif v is not None and warns is not None:
            warns.append(f"{where}.{k} ต้องเป็นเลข 0-4")
    return out


# ─────────────────────────────────────────────────────────────
# ตั้งค่า (ใช้ร่วมกัน: .item.json ของหมวก / .wardrobe.json ของตู้เสื้อผ้า)
# ─────────────────────────────────────────────────────────────
DEFAULT = {"enabled": False, "strength": 0.6, "tilt": 0.2, "delay": 20}     # delay 12 (แบบ Figura) ผู้ใช้ว่าไวไป -> 20


def clean_settings(raw, warns=None, where="smooth_head"):
    """ตรวจค่า smooth_head -> dict ที่ใช้ได้เสมอ (ค่าผิด = ค่าเริ่มต้น)"""
    out = dict(DEFAULT)
    if raw is True or raw is False:
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if raw is not None and warns is not None:
            warns.append(f"{where} ต้องเป็น {{ ... }}")
        return out
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    for k, lo, hi in (("strength", 0.0, 1.0), ("tilt", -1.0, 1.0), ("delay", 1.5, 120.0)):
        v = raw.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            out[k] = round(float(v), 3)
        elif v is not None and warns is not None:
            warns.append(f"{where}.{k} ต้องเป็นเลข {lo:g}-{hi:g}")
    return out


def clean_swing(raw, warns=None, where="swing"):
    """[{"bone","dir","limits"}] -> [(bone, dir, limits)]"""
    out = []
    if not isinstance(raw, list):
        return out
    for i, e in enumerate(raw):
        if not isinstance(e, dict) or not isinstance(e.get("bone"), str):
            if warns is not None:
                warns.append(f"{where}[{i}] ต้องเป็น {{\"bone\": \"ชื่อ\", \"dir\": 180, \"limits\": [6 ตัวเลข]}}")
            continue
        d = e.get("dir", 180)
        lim = e.get("limits") or [-15, 5, -12, 12, -12, 12]
        if (not isinstance(d, (int, float)) or isinstance(d, bool) or not isinstance(lim, list) or len(lim) != 6
                or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in lim)):
            if warns is not None:
                warns.append(f"{where}[{i}]: dir ต้องเป็นเลข / limits ต้องเป็นตัวเลข 6 ตัว")
            continue
        out.append((e["bone"], float(d), [float(x) for x in lim]))
    return out

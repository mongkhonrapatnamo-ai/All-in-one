r"""
hairv3.py — ผมฟิสิกส์ V3: "ผมสไลซ์" แบบที่คนทำสกิน/แอดออนนิยม (แผ่นผมหั่นเป็นแถวบาง ๆ แถวละ bone ซ้อนกันเป็นโซ่)
================================================================
โครงใน Blockbench (เหมือน V1/V2):  group ราก hair… > part1 > part2 > part3 ...  (ปล้องละ 1 แถว)
  - แถวที่แปะบนกะโหลก ใส่ไว้ในราก (ไม่ขยับ) / ปล้องเริ่มที่คอ
  - แผ่นในปล้องยืดลงไปซ้อนปล้องถัดไป ~2 ปล้อง (UV ไล่ต่อกัน) -> งอแล้วไม่มีรอยแยก

โครงผมสไลซ์เลือก "สูตรขยับ" ได้ 3 แบบ ("hair_physics": {"version": "v3", "style": "v3" / "v1" / "v2"})
  style v3 = สูตรของ V3 เอง: ทุกค่าที่ขับผม "หน่วง" ไว้ (มีความเฉื่อย) แล้วกระจายลงโซ่ ปลายผมตามช้ากว่าโคน
       - เดิน/วิ่ง  -> กางไปข้างหลัง + คลื่นวิ่งจากโคนไปปลาย
       - หันหัว/ตัว -> ผมตามไม่ทัน เอียงไปฝั่งตรงข้าม แล้วเหวี่ยงเลยไปอีกฝั่งนิดหนึ่งก่อนนิ่ง
       - ตก/กระโดด -> ผมลอยขึ้น / ถูกกดลง
       - ก้ม/เงย    -> ผมพยายามห้อยลงตามแรงโน้มถ่วง (คิดตามหัวสมูท: หัวหันแค่ 60% ผมก็ชดเชยแค่นั้น)
       - ย่อ (sneak) -> ตัวโน้มไปหน้า สะโพกยื่นไปหลัง -> ผมกางออกหลบ ไม่ทะลุตัว
       - ยืนเฉย ๆ   -> พริ้วเบา ๆ เหมือนหายใจ
       "lag" = ความหน่วง (1 = ปกติ, มากขึ้น = ผมขยับช้า/นุ่มขึ้น)
  style v1 = สูตรเทมเพลต ssr_tk81 (chainphys.hair_animation) ย่อแรงต่อปล้องตามจำนวนปล้อง (ปล้องเยอะไม่บิดเกิน)
  style v2 = สปริงแบบ Dragonnixshop (hairv2.py): หันหัวแล้วผมเหวี่ยงแล้วแกว่งกลับ
ความจำข้ามเฟรม: style v3 ใช้ anim_time_update (ทำงานทั้งหมวก attachable และตู้เสื้อผ้า) — ดู smoothhead.py
                style v2 ใช้ตัวแปรสปริงใน pre_animation (หมวก: ของ attachable / ตู้เสื้อผ้า: ของตัวผู้เล่น)
"""
import smoothhead as SH

fmt = SH.fmt

STYLES = ("v3", "v1", "v2")
TURN_SIGN = -1.0
LATERAL_SIGN = 1.0
# ค่าหน่วงพื้นฐาน (คูณด้วย "lag") — ยิ่งมากยิ่งช้า/นุ่ม (ผู้ใช้บอกว่าเดิมเร็วไป -> ช้าลงกว่ารุ่นแรกเกือบเท่าตัว)
DIV_FLAP, DIV_FAST, DIV_SLOW, DIV_PITCH, DIV_VS, DIV_LAT, DIV_SNEAK = 12.0, 14.0, 32.0, 16.0, 9.0, 14.0, 6.0
OVERSHOOT = 0.35        # ยิ่งมากยิ่งเหวี่ยงเลยไปอีกฝั่งมากหลังหยุดหัน
PITCH_K = 0.85          # ก้ม/เงย: ชดเชยกี่ส่วนของมุมที่หัวหันจริง (1 = ห้อยตรงเป๊ะ)
FALL_K = 3.0            # ตก: องศาต่อความเร็ว 1 บล็อก/วิ
SNEAK_DEG = 30.0        # ย่อ: กางผมออกจากตัวกี่องศา (ตัวเกมโน้มไปหน้า ~29°)
X_MIN = -6.0            # ผมเข้าหาตัวได้สุดกี่องศา (ติดลบมาก = ทะลุตัว)
# ผมหน้า (โซ่ที่อยู่หน้าหน้าอก z < -0.5): ท่าเดียวกับผมหลังแต่ "กลับทิศหน้า-หลัง" + เบากว่า
#   ผมหลัง: X บวก = ปลายผมไปข้างหลัง ออกห่างหลัง / ผมหน้า: X บวก = ปลายผมเข้าหาหน้าอก = ทะลุตัว (เจอในคลิป 12 พ.ย. 2026)
#   -> ผมหน้าใช้ X ติดลบของผมหลัง (กางไปข้างหน้า ออกห่างตัว) แรง FRONT_K เท่า · ห้ามเข้าหาตัวเกิน -X_MIN องศา
#   ก้ม/เงย (ชดเชยแรงโน้มถ่วง) ไม่กลับทิศ — ผมหน้า/หลังติดหัวเหมือนกัน
FRONT_K = 0.45


def _front(ch):
    return bool(ch.get("front"))

LATERAL = ("((math.sin(q.body_y_rotation) * q.movement_direction(2) + math.cos(q.body_y_rotation) "
           "* q.movement_direction(0)) * q.modified_move_speed)")


def _clamp(x, lo, hi):
    return f"math.clamp({x}, {fmt(lo)}, {fmt(hi)})"


def _sx(ch, x):
    return x if ch.get("fx", 1) == 1 else f"-({x})"


def _sz(ch, z):
    return z if ch.get("fz", 1) == 1 else f"-({z})"


# ─────────────────────────────────────────────────────────────
# style v3
# ─────────────────────────────────────────────────────────────
def _v3(chains, cfg, P, bone, head_follow):
    lag = float(cfg.get("lag", 1.0))
    st = [
        ("fl", SH.lag_state("q.cape_flap_amount", DIV_FLAP * lag)),
        ("ya", SH.lag_state_angle("q.head_y_rotation(0)", DIV_FAST * lag)),
        ("yb", SH.lag_state_angle("q.head_y_rotation(0)", DIV_SLOW * lag)),
        ("pt", SH.lag_state("q.head_x_rotation(0)", DIV_PITCH * lag)),
        ("vs", SH.lag_state(_clamp("q.vertical_speed", -20, 20), DIV_VS * lag)),
        ("lt", SH.lag_state(LATERAL, DIV_LAT * lag)),
        ("sn", SH.lag_state("(q.is_sneaking ? 1 : 0)", DIV_SNEAK * max(0.5, lag))),
    ]
    states = [(f"h3_{k}", SH.state_animation(upd, bone, P + k)) for k, upd in st]
    tA = _clamp(SH.wrap(f"q.head_y_rotation(0) - {P}ya"), -60, 60)
    tD = _clamp(SH.wrap(f"{P}ya - {P}yb"), -60, 60)
    # head_follow: ตัวเลข (หมวก) หรือตัวแปร Molang (ตู้เสื้อผ้า: คิดทุกเฟรมจากชุดที่ใส่อยู่จริง — wardrobe.FOLLOW_VAR)
    follow = (fmt(PITCH_K * head_follow) if isinstance(head_follow, (int, float))
              else f"({fmt(PITCH_K)} * {head_follow})")
    x0 = (f"{P}fl * {fmt(cfg['flare'])} + {_clamp(f'-{P}vs * {fmt(FALL_K)}', -10, 45)}"
          f" - {P}pt * {follow} + {P}sn * {fmt(SNEAK_DEG)}")
    # ผมหน้า: แรงเดิน/ตก/ย่อ กลับทิศ (ไปข้างหน้า) เบากว่า + ชดเชยก้ม/เงยแบบเดียวกัน · ห้ามเข้าหาหน้าอกเกิน -X_MIN
    xf = (f"-({P}fl * {fmt(cfg['flare'])} + {_clamp(f'-{P}vs * {fmt(FALL_K)}', -10, 45)}"
          f" + {P}sn * {fmt(SNEAK_DEG)}) * {fmt(FRONT_K)} - {P}pt * {follow}")
    calc = (f"{P}ta = {tA}; {P}td = {tD}; "
            f"{P}x0 = {_clamp(x0, X_MIN, 80)}; "
            f"{P}xf = {_clamp(xf, -80, -X_MIN)}; "
            f"{P}z0 = {_clamp(f'{fmt(TURN_SIGN * cfg['sway'] * 0.45)} * ({P}ta - {fmt(OVERSHOOT)} * {P}td)', -45, 45)}"
            f" + {fmt(LATERAL_SIGN * 20)} * {P}lt; return 0;")
    bones = {}
    for ch in chains:
        links = ch["links"]
        n = len(links)
        if not n:
            continue
        rest_w = [0.5 + (i / max(1, n - 1)) for i in range(1, n)]
        tot = sum(rest_w) or 1
        wave_amp = cfg["wave"] * 0.4
        fr = _front(ch)
        for i, name in enumerate(links):
            w = i / max(1, n - 1)
            ax = 0.6 if i == 0 else 0.4 * rest_w[i - 1] / tot
            az = 0.45 if i == 0 else 0.55 / max(1, n - 1)
            wk = FRONT_K if fr else 1.0                  # ผมหน้า: คลื่น/พริ้วเบากว่า (แกว่งได้ทั้งสองทาง แต่ไม่แรงจนทะลุ)
            x = (f"{P}{'xf' if fr else 'x0'} * {fmt(ax)}"
                 f" + {P}fl * math.cos({fmt(22 * i)} - q.modified_distance_moved * 18) * {fmt(wave_amp * (0.5 + w) * wk)}"
                 f" + math.sin(q.life_time * {fmt(80 / lag)} - {fmt(25 * i)}) * {fmt((0.35 + 0.5 * w) * wk)}")
            bones[name] = {"rotation": [_sx(ch, x), 0, _sz(ch, f"{P}z0 * {fmt(az * (1 + 0.6 * w))}")]}
    if not bones:
        return [], None
    calc_anim = {**SH.BIG, "bones": {bone: {"rotation": [calc, 0, 0]}}}
    return states + [("h3_calc", calc_anim), ("hair_v3", {"loop": True, "bones": bones})], None


# ─────────────────────────────────────────────────────────────
# style v1 / v2 บนโครงผมสไลซ์
# ─────────────────────────────────────────────────────────────
SNEAK_X = f"(q.is_sneaking ? {fmt(SNEAK_DEG)} : 0)"


def _root_to_first(bones, ch, sneak):
    """ผมสไลซ์: รากมีแถวที่แปะบนกะโหลก -> ห้ามหมุนราก (ผมบนหัวจะลอย) ย้ายการหมุนของรากไปไว้ที่ปล้องแรก (คอ)
    + ย่อแล้วกางหลบ + ไม่ให้ปล้องแรกพับเข้าหาตัวเกิน X_MIN (กันทะลุตัว)"""
    root, first = ch["root"], ch["links"][0]
    rr = (bones.pop(root, None) or {}).get("rotation", [0, 0, 0])
    fr = bones.setdefault(first, {"rotation": [0, 0, 0]})["rotation"]
    add = lambda a, b: b if a in (0, "0") else (a if b in (0, "0") else f"({a}) + ({b})")  # noqa: E731
    x = add(add(fr[0], rr[0]), sneak)
    # ทิศ "เข้าหาตัว": ผมหลัง = X ติดลบ / ผมหน้า = X บวก (กลับอีกทีถ้ารากพลิก) -> กันไม่ให้เข้าหาตัวเกิน X_MIN
    into_neg = (ch.get("fx", 1) == 1) != _front(ch)
    fr[0] = f"math.max({x}, {fmt(X_MIN)})" if into_neg else f"math.min({x}, {fmt(-X_MIN)})"
    fr[1] = add(fr[1], rr[1])
    fr[2] = add(fr[2], rr[2])


# โค้ดผมหลังของเทมเพลต "Hair Physics" (ตัวอย่างโมเดลและสกิน\Hair Physics\81 RP\animations\หลังskin.animation.json)
#   capessrtk812 : x = math.lerp(0, 70, q.cape_flap_amount)
#   part8..14    : x = q.cape_flap_amount * math.cos(PHASE - q.modified_distance_moved * 18) * 13
#                  z = q.modified_move_speed * math.sin(q.body_y_rotation - q.head_y_rotation(0)) * SWAY
TPL_PHASE = (0, 25, 25, 35, 45, 45, 45)
TPL_SWAY = (7, 7, 7, 8, 12, 14, 16)
TPL_FLARE, TPL_WAVE = 70.0, 13.0
TPL_TURN = "q.modified_move_speed * math.sin(q.body_y_rotation - q.head_y_rotation(0))"


def _v1(chains, cfg):
    """สูตรเทมเพลตตัวจริงบนผมสไลซ์: ปล้องของเทมเพลต 7 ปล้อง -> กระจายลงปล้องผมสไลซ์ n ปล้อง
    (ปล้อง i ใช้ค่าของปล้องเทมเพลตที่ตรงกับความสูงเดียวกัน แรงต่อปล้อง x 7/n -> งอรวมทั้งเส้นเท่าเทมเพลต)
    สไลเดอร์: ค่าเริ่ม (กาง 30 / คลื่น 13 / แกว่ง 7) = ตัวเลขของเทมเพลตเป๊ะ"""
    fk = cfg["flare"] / 30.0
    wk = cfg["wave"] / TPL_WAVE
    sk = cfg["sway"] / 7.0
    bones = {}
    for ch in chains:
        links = ch["links"]
        n = len(links)
        if not n:
            continue
        k = len(TPL_PHASE) / n
        fr = _front(ch)
        fs = -FRONT_K if fr else 1.0               # ผมหน้า: กาง/คลื่น/ย่อ กลับทิศ (ออกไปข้างหน้า) และเบากว่า
        bones[ch["root"]] = {"rotation": [f"math.lerp(0, {fmt(TPL_FLARE * fk * fs)}, q.cape_flap_amount)", 0, 0]}
        for i, name in enumerate(links):
            j = min(len(TPL_PHASE) - 1, i * len(TPL_PHASE) // n)
            x = (f"q.cape_flap_amount * math.cos({TPL_PHASE[j]} - q.modified_distance_moved * 18)"
                 f" * {fmt(TPL_WAVE * wk * k * abs(fs))}")
            z = f"{TPL_TURN} * {fmt(TPL_SWAY[j] * sk * k)}"
            bones[name] = {"rotation": [_sx(ch, x), 0, _sz(ch, z)]}
        bones[ch["root"]]["rotation"][0] = _sx(ch, bones[ch["root"]]["rotation"][0])
        _root_to_first(bones, ch, _sx(ch, f"(q.is_sneaking ? {fmt(SNEAK_DEG * fs)} : 0)"))
    if not bones:
        return [], None
    return [("hair_v3v1", {"loop": True, "bones": bones})], None


def _v2(chains, P, head_follow=1.0):
    import hairv2 as HV2
    bones = {}
    for ch in chains:
        if not ch["links"]:
            continue
        bones.update(HV2.back_animation(ch["root"], ch["links"], P, flare_on_container=False,
                                        front=_front(ch), front_k=FRONT_K))
        sk = -FRONT_K if _front(ch) else 1.0
        _root_to_first(bones, ch, _sx(ch, f"(q.is_sneaking ? {fmt(SNEAK_DEG * sk)} : 0)"))
    if not bones:
        return [], None
    return [("hair_v3v2", {"loop": True, "bones": bones})], HV2.scripts(P, head_follow)


def hair_animation(chains, cfg, P, bone, head_follow=1.0):
    """-> ([(ชื่อสั้น, อนิเมชั่น)] ตามลำดับที่ต้องเล่น, สคริปต์สปริง (initialize, pre_animation) หรือ None)
    head_follow = หัวที่ผมติดอยู่หันตามมุมมองกี่ส่วน (หัวสมูท 60% -> 0.6) ใช้ชดเชยก้ม/เงยให้พอดี ไม่ชดเชยเกินจนผมทะลุตัว
                  ตัวเลข หรือชื่อตัวแปร Molang ที่ตั้งไว้ใน pre_animation (ค่าเปลี่ยนตามชุดที่ใส่)"""
    style = cfg.get("style", "v3")
    if style == "v1":
        return _v1(chains, cfg)
    if style == "v2":
        return _v2(chains, P, head_follow)
    return _v3(chains, cfg, P, bone, head_follow)


def player_pre(scripts):
    """(initialize, pre_animation) ของ attachable -> บรรทัด pre_animation ของตัวผู้เล่น (ตู้เสื้อผ้า: v.* จำข้ามเฟรมได้)
    ค่าเริ่มใส่ด้วย ?? (ครั้งแรกยังไม่มีตัวแปร)"""
    init, pre = scripts
    out = []
    for s in init:
        name, val = s.rstrip(";").split("=", 1)
        out.append(f"{name.strip()} = {name.strip()} ?? ({val.strip()});")
    return out + list(pre)

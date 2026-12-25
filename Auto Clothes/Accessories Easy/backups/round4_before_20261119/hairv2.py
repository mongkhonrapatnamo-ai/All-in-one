r"""
hairv2.py — ผมฟิสิกส์ V2 (แกะจากแพ็ก Dragonnixshop) + ตัวซ่อมแผ่นผมให้ไม่ขาด (ใช้กับ V1 ด้วย)
================================================================
ผมฟิสิกส์มี 2 แบบ (เลือกในเว็บ แท็บ ค่าไอเทม > ผมฟิสิกส์ > เวอร์ชัน):
  V1 = เทมเพลตแอดออนเดิม (ssr_tk81: หน้าskin / หลังskin) — ดู chainphys.py
  V2 = แบบ Dragonnixshop: มี "สปริง" จริง (ความเร็ว + แรงดึงกลับ + หน่วง) ขับด้วยการหันหัว
       ผมหลังเลยเหวี่ยงแล้วค่อย ๆ แกว่งกลับ ไม่ใช่แค่ตามมุมทันที + ก้ม/เงยหัวผมตาม
       (ตัวแปรสปริงอยู่ใน scripts.initialize / pre_animation ของ attachable แบบแพ็กต้นฉบับ)

ทำไมผมของเทมเพลตไม่ขาดแต่ของเราขาด (ดูจาก geo ของทั้ง 2 แพ็ก):
  ทั้ง V1 (part1..) และ V2 (back, back2..) แผ่นผมแต่ละปล้อง "สูงกว่าระยะห่างปล้อง ~3 เท่า"
  แล้วเลื่อน UV ตามตำแหน่ง -> ปล้องซ้อนกัน 2 ใน 3 ลายตรงกันทุกพิกเซล พองอปล้องจึงมีแผ่นข้างล่างบังรอยแยกไว้
    V1: ห่าง 2 สูง 6 (uv v 36,37,39,41..)   V2: ห่าง 1 สูง 3 (uv v 16,17,18..)
  -> overlap_slices() ยืดแผ่นของเราลงไปถึงก้นปล้องถัดไปอีก 2 ปล้อง (เฉพาะไฟล์ในแพ็ก ไฟล์ Blockbench ไม่ถูกแก้)
"""
import re

# ─────────────────────────────────────────────────────────────
# [1] ซ่อมแผ่นผม: ซ้อนปล้องแบบเทมเพลต
# ─────────────────────────────────────────────────────────────
FACES_V = ("north", "south", "east", "west")


def _slice_cube(b):
    cs = b.get("cubes") or []
    if len(cs) != 1:
        return None
    c = cs[0]
    s = c.get("size") or [0, 0, 0]
    if len(s) != 3 or min(abs(s[0]), abs(s[2])) > 0.01 or s[1] <= 0:     # ต้องเป็นแผ่นแบน (หนา 0)
        return None
    if c.get("rotation"):
        return None
    return c


def _uv_top(c):
    """(ด้านบนของลายใน UV, อัตรา uv ต่อหน่วยความสูง) ของหน้าที่เห็น"""
    uv = c.get("uv")
    h = c["size"][1]
    if isinstance(uv, list) and len(uv) == 2:                  # box uv (หนา 0): หน้าอยู่ที่ (u, v) สูง h
        return float(uv[1]), 1.0
    if isinstance(uv, dict):
        for f in ("north", "south"):
            fd = uv.get(f)
            if isinstance(fd, dict) and fd.get("uv") and fd.get("uv_size") and abs(fd["uv_size"][1]) > 1e-6:
                return float(fd["uv"][1]), float(fd["uv_size"][1]) / h
    return None


def _chain(by, kids, root):
    """root -> [ปล้องที่มีแผ่นผม ตามลำดับบนลงล่าง] (เดินตามลูกคนเดียวไปเรื่อย ๆ)"""
    out, cur, n = [], root, 0
    while cur is not None and n < 64:
        n += 1
        if _slice_cube(by[cur]) is not None:
            out.append(cur)
        ch = [k for k in kids.get(cur, []) if k in by]
        cur = ch[0] if len(ch) == 1 else (ch[0] if ch else None)
    return out


def overlap_slices(bones, roots, depth=2, tol=0.06):
    """ยืดแผ่นผมในโซ่ (ราก roots) ลงไปซ้อนปล้องถัดไป `depth` ปล้อง แบบเทมเพลต
    ทำเฉพาะเมื่อ UV ของปล้องต่อกันพอดี (ลายตรงกันทุกพิกเซล) -> คืนจำนวนแผ่นที่ยืด"""
    by = {b["name"]: b for b in bones}
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    done = 0
    for root in roots:
        if root not in by:
            continue
        links = _chain(by, kids, root)
        info = []
        for n in links:
            c = _slice_cube(by[n])
            t = _uv_top(c)
            if t is None:
                info = []
                break
            info.append((n, c, c["origin"][1], c["origin"][1] + c["size"][1], t[0], t[1]))
        if len(info) < 3:
            continue
        for i in range(len(info) - 1):
            n, c, bot, top, v0, k = info[i]
            j = min(i + depth, len(info) - 1)
            # ลายต่อเนื่องถึงปล้อง j? (ปล้องถัดไปเริ่ม UV ตรงกับระยะที่ลดลงจริง)
            ok = all(abs((info[m][4] - v0) - k * (top - info[m][3])) <= tol and abs(info[m][5] - k) <= tol
                     for m in range(i + 1, j + 1))
            new_bot = info[j][2]
            if not ok or new_bot >= bot - 1e-6:
                continue
            if j >= i + 2 and bot <= info[i + 2][3] + 1e-6:     # ซ้อนถึงปล้องถัดไป 2 ปล้องอยู่แล้ว (แบบเทมเพลต/ต้นฉบับ) -> ไม่ยุ่ง
                continue
            new_h = top - new_bot
            c["origin"][1] = round(new_bot, 5)
            c["size"][1] = round(new_h, 5)
            uv = c.get("uv")
            if isinstance(uv, dict):
                for f in FACES_V:
                    fd = uv.get(f)
                    if isinstance(fd, dict) and fd.get("uv_size"):
                        sgn = -1 if fd["uv_size"][1] < 0 else 1
                        fd["uv_size"][1] = round(sgn * abs(k) * new_h, 5)
            done += 1
    return done


# ─────────────────────────────────────────────────────────────
# [2] V2: สปริงของ Dragonnixshop
# ─────────────────────────────────────────────────────────────
FRONT_RE = re.compile(r"^f_h_[lr]\d*$", re.I)        # ผมหน้า (f_h_l / f_h_r) ของแพ็กต้นฉบับ


def scripts(P, head_follow=1.0):
    """-> (initialize, pre_animation) ของ attachable — ตัวเลขเท่าแพ็กต้นฉบับ
    head_follow = หัวที่เห็นหันตามมุมมองกี่ส่วน (หัวสมูท 60% -> 0.6 / ตู้เสื้อผ้า: ชื่อตัวแปรที่คิดทุกเฟรม)"""
    k = (f"{round(0.8 * head_follow, 4):g}" if isinstance(head_follow, (int, float))
         else f"0.8 * {head_follow}")
    init = [f"{P}sway = 0;", f"{P}vel = 0;", f"{P}prev = q.head_y_rotation(0);",
            f"{P}sm = q.head_x_rotation(0);", f"{P}pitch = 0;"]
    pre = [
        f"{P}d = q.head_y_rotation(0) - {P}prev;",
        f"{P}d = {P}d > 180 ? {P}d - 360 : ({P}d < -180 ? {P}d + 360 : {P}d);",
        f"{P}d = math.clamp({P}d, -8.0, 8.0);",
        # หันหัว -> ผลักผมไป "ทางตรงข้าม" (ผมตามไม่ทัน): หันขวา d > 0 -> sway ติดลบ -> ผมไปทางซ้าย
        #   (12 พ.ย. 2026 ผู้ใช้เจอ: เดิน/หันซ้าย ผมไปซ้ายด้วย = กลับทิศ — แกน Z บวกของ bone = ปลายผมไปทางขวาของตัว
        #    ตรงกับสูตร V1 เทมเพลต sin(ตัว - หัว) และ V3 TURN_SIGN = -1 ที่ทดสอบในเกมแล้ว)
        f"{P}vel = {P}vel - ({P}d * 0.018);",
        f"{P}vel = {P}vel - ({P}sway * 0.015);",         # สปริงดึงกลับ
        f"{P}vel = {P}vel * 0.88;",                      # หน่วง
        f"{P}sway = math.clamp({P}sway + {P}vel, -4, 4);",
        f"{P}prev = q.head_y_rotation(0);",
        f"{P}sm = math.clamp({P}sm + (q.head_x_rotation(0) - {P}sm) / 25, -30, 30);",
        f"{P}pitch = {P}sm * {k};",                      # ก้ม/เงย -> ผมตาม (หน่วงไว้) เท่าที่หัวที่เห็นหันจริง
    ]
    return init, pre


# ค่าของปล้อง back2..back13 ในแพ็กต้นฉบับ (phase, แอมพลิจูดคลื่น, แกว่งข้าง = สองอนิเมชั่นรวมกัน)
_WAVE = [(0, 4.5, 0.59), (12, 5.5, 0.78), (24, 6.5, 0.97), (36, 7.5, 1.16), (48, 8.5, 1.34), (60, 9.5, 1.53),
         (72, 10.5, 1.72), (84, 11.5, 1.91), (0, 13.5, 1.0), (96, 12.5, 2.0), (0, 14.5, 1.0), (0, 15.5, 1.0)]
FLARE_X = ("-{P}pitch + (-math.clamp(math.lerp(0, -55, q.cape_flap_amount) - (13 * q.modified_move_speed), -70, 0))")


def _wave_x(phase, amp):
    return f"math.clamp(q.cape_flap_amount, 0, 0.55) * math.cos({phase} - q.modified_distance_moved * 18) * {amp}"


# เดินข้าง: ความเร็วไปทางขวา(+)/ซ้าย(-) ของตัว — สูตรเดียวกับ chainphys.LATERAL (V1 ทดสอบในเกม: เดินซ้าย ผมไปขวา)
LATERAL = ("((math.sin(q.body_y_rotation) * q.movement_direction(2) + math.cos(q.body_y_rotation) "
           "* q.movement_direction(0)) * q.modified_move_speed)")
LAT_K = 6.5             # องศาที่ราก ต่อความเร็วข้าง 1 หน่วย (เท่า V1: LATERAL_ROOT / 4)
FLARE_PART = "(-math.clamp(math.lerp(0, -55, q.cape_flap_amount) - (13 * q.modified_move_speed), -70, 0))"


def back_animation(container, links, P, root_y=0, flare_on_container=True, front=False, front_k=0.45):
    """ผมหลัง: container (กลุ่มนอกสุด) + ปล้อง -> bones ของอนิเมชั่น
    flare_on_container=True : รากเทมเพลต V1 (capessrtk812 ไม่มีแผ่น) กาง + แกว่งที่ราก, root_y=180 ชดเชยรากที่พลิก [180,0,180]
    flare_on_container=False: แบบต้นฉบับ (hair = แกว่งข้าง, back = ปล้องแรกกาง)
    front=True: ผมหน้า (อยู่หน้าหน้าอก) — กางตอนเดินกลับทิศไปข้างหน้า (เดิมกางไปหลัง = ทะลุหน้าอก เจอ 12 พ.ย. 2026)
                คลื่นเบาลง front_k เท่า · ก้ม/เงยชดเชยเหมือนเดิม"""
    bones = {}
    if not links:
        return bones
    flare = (f"-{P}pitch - {FLARE_PART} * {round(front_k, 4):g}" if front else FLARE_X.format(P=P))
    wk = front_k if front else 1.0
    side = f"{P}sway * 1.0 + {LAT_K:g} * {LATERAL}"      # หันหัว + เดินข้าง (ผมไปทางตรงข้ามที่เดิน แบบ V1)
    if flare_on_container:
        bones[container] = {"rotation": [flare, root_y, side]}
        rest = links
    else:
        bones[container] = {"rotation": [0, 0, side]}
        bones[links[0]] = {"rotation": [flare, 0, f"{P}sway * 0.32"]}
        rest = links[1:]
    n = len(rest)
    for i, name in enumerate(rest):
        k = 0 if n <= 1 else round(i * (len(_WAVE) - 1) / (n - 1))
        ph, amp, zf = _WAVE[k]
        bones[name] = {"rotation": [_wave_x(ph, round(amp * wk, 4)), 0, f"{P}sway * {zf}"]}
    return bones


def front_animation(root, links, P):
    """ผมหน้า f_h_l: ก้ม/เงยตามหัว + แกว่งข้างทุกปล้องเท่ากัน (เหมือนต้นฉบับ)"""
    bones = {root: {"rotation": [f"-{P}pitch", 0, f"{P}sway * 1.0 + {LAT_K:g} * {LATERAL}"]}}
    for name in links:
        bones[name] = {"rotation": [0, 0, f"{P}sway * 1.0"]}
    return bones


def find_front(bones, orig_of):
    """โซ่ f_h_l / f_h_r -> [(ราก, [ปล้อง])]"""
    by = {b["name"]: b for b in bones}
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    out = []
    for b in bones:
        n = b["name"]
        o = orig_of(n) or n
        if not FRONT_RE.match(o) or re.search(r"\d$", o):
            continue
        links, cur = [], n
        while True:
            ch = [k for k in kids.get(cur, []) if FRONT_RE.match(orig_of(k) or k)]
            if not ch:
                break
            cur = ch[0]
            links.append(cur)
        out.append((n, links))
    return out

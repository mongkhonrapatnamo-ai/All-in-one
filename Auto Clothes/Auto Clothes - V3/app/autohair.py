r"""
autohair.py — (V3) ผมฟิสิกส์อัตโนมัติ "ปอยละโซ่"
================================================================
  ผู้ใช้ (28 ต.ค.): "ทำฟิสิกผม ... มีผมหน้าแล้วผมหลัง ... ผมฟิสิกไม่ให้ไปทับกับตัว"
  ผู้ใช้ (คลิปสอน 31 ต.ค.):
    - ผมหลังมีหลายปอย (เช่น 3 ปอย) แต่ละปอยแกว่งของมันเอง เอียงซ้าย/ขวาก็แกว่งตามที่เอียง
    - จุดหมุนอยู่ "ตรงโคน" ข้างบน ตรงที่ติดหัวเท่านั้น (ไม่ใช่ที่คาง/ที่เท้า)
    - ผมที่เป็น 2 ปอยในแผ่นเดียว (ซ้าย/ขวา) ต้องแยกกัน — อนิเมชั่นผมซ้ายกับผมขวาแยกกัน
    - ผมหน้า ผมข้าง ก็แกว่งด้วย / โบว์ไม่ต้องขยับ ขยับแค่ผม / ไม่มีปอยผมก็ไม่ต้องทำ
  วิธี:
    1) หาชิ้นผม: ใน group ผมที่ผู้ใช้ตั้งชื่อ (hair/physics/cape/tail) หรือชิ้นที่ห้อยจากหัว (ไม่ได้ตั้งชื่อ)
       ไม่เอา: ตัวหัว/ชั้นหมวก, bone ชื่อโบว์/ริบบิ้น/กิ๊บ, ตา (eye/blink)
    2) ดูรูปของแผ่นผม: แถวบนสุดที่มีสี = โคนผม (จุดหมุน) / มีช่องใสคั่นแนวตั้ง = คนละปอย -> หั่นแยก
    3) ปอยที่อยู่นอกหัว (ข้างหัว/หลังหัว/หน้าหน้า) = แกว่งทั้งปอยจากโคน
       ปอยที่ทับหน้า/หัว (หน้าม้า) = ส่วนเหนือคางอยู่กับหัว ส่วนใต้คางแกว่ง (กันทะลุหน้า)
    4) ปอยละโซ่: hair_<หน้า/หลัง>_<l/r/c><n> > ..._1 > ..._2 ... (ปล้องละ ~3.5 หน่วย สูงสุด 5 ปล้อง)
       ปอยที่เอียงไว้ (ลูกบาศก์หมุน) = ปอยแข็ง 1 ปล้อง หมุนจากจุดหมุนที่ผู้ใช้ตั้งไว้ (เอียงเท่าเดิม)
    5) ข้อมูลให้ chainphys: ผมหน้าเดินแล้วไปข้างหลัง (ไม่เกินระยะถึงตัว), หักล้างก้ม/เงย (ปอยที่ไม่อยู่หน้าหน้า)
  ไม่ยุ่ง: โมเดลที่มีเทมเพลต (capessrtk81), group ผมที่มีอนิเมชั่นของผู้ใช้เอง, mesh
"""
import copy
import math
import re

import chainphys as CP

try:
    import numpy as np
except Exception:  # noqa: BLE001 — ไม่มี numpy ก็ยังทำได้ (แค่ไม่ดูรูป)
    np = None

STD = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}
TEMPLATE = re.compile(r"capessrtk81", re.I)
BOW_RE = re.compile(r"(bow|ribbon|โบว์|โบ|กิ๊บ|hairpin|hair_?clip|flower|ดอกไม้)", re.I)
CHIN = 24.0          # คาง (ล่างสุดของหัวผู้เล่น)
HEAD_BOX = ((-4.0, 4.0), (24.0, 32.0), (-4.0, 4.0))
LINK_LEN = 3.5       # ความยาวปล้องโดยประมาณ
MAX_LINKS = 5
ALPHA_MIN = 20


def _rotated(r):
    return bool(r) and any(abs(x) > 1e-6 for x in r)


def _bounds(c):
    o, s, inf = c["origin"], c["size"], float(c.get("inflate") or 0)
    return [o[i] - inf for i in range(3)], [o[i] + s[i] + inf for i in range(3)]


def _in_head(c):
    lo, hi = _bounds(c)
    return all(lo[i] >= HEAD_BOX[i][0] - 0.7 and hi[i] <= HEAD_BOX[i][1] + 0.7 for i in range(3))


def _overlaps_head(lo, hi):
    """ปอยนี้ทับตัวหัว (เช่นหน้าม้าที่แปะหน้า) ไหม — ทับน้อยกว่า 25% ของความกว้าง = อยู่ข้างหัว"""
    for i in (0, 2):
        a, b = HEAD_BOX[i]
        span = hi[i] - lo[i]
        if span < 1e-6:                                  # แผ่นบาง: อยู่ในช่วงหัวไหม
            if not (a - 0.05 <= lo[i] <= b + 0.05):
                return False
            continue
        inside = max(0.0, min(hi[i], b + 0.05) - max(lo[i], a - 0.05))
        if inside / span < 0.25:
            return False
    return True


# ── ดูรูปของแผ่นผม ──────────────────────────────────────────────
def _per_face(c):
    """box uv -> uv รายหน้า (แบบเดียวกับจอ 3D ในเว็บ) — ไว้หั่นแนวนอนได้"""
    uv = c.get("uv", [0, 0])
    if isinstance(uv, dict):
        return copy.deepcopy(uv)
    u, v = float(uv[0]), float(uv[1])
    w, h, d = (max(0.0, float(x)) for x in c["size"])
    lay = {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "west": (u, v + d, d, h),
           "north": (u + d, v + d, w, h), "east": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}
    out = {}
    for f, (fu, fv, fw, fh) in lay.items():
        if fw == 0 and fh == 0:
            continue
        if c.get("mirror"):
            fu, fw = fu + fw, -fw
        out[f] = {"uv": [round(fu, 5), round(fv, 5)], "uv_size": [round(fw, 5), round(fh, 5)]}
    return out


def _face_alpha(tex, sc, faces, face):
    """หน้าของแผ่น -> bool [แถว บน->ล่าง, คอลัมน์ x น้อย->มาก] (north: u ตาม x / south: u กลับทาง)"""
    fd = faces.get(face)
    if not fd or tex is None:
        return None
    (u, v), (w, h) = fd["uv"], fd.get("uv_size") or [0, 0]
    x0, x1 = sorted([u, u + w])
    y0, y1 = sorted([v, v + h])
    sub = tex[int(round(y0 * sc[1])):int(round(y1 * sc[1])), int(round(x0 * sc[0])):int(round(x1 * sc[0])), 3]
    if sub.size == 0:
        return None
    m = sub > ALPHA_MIN
    if w < 0:
        m = m[:, ::-1]
    if h < 0:
        m = m[::-1]
    if face == "south":
        m = m[:, ::-1]
    return m


def _visible(tex, sc, c):
    """แผ่นผม (หนาเกือบ 0 ตามแกน z) -> {"top","bottom": y ที่มีสีจริง, "runs": [(x0,x1) ปอยที่คั่นด้วยช่องใส]} หรือ None"""
    if tex is None or np is None or abs(c["size"][2]) > 0.05 or c["size"][0] <= 0 or c["size"][1] <= 0:
        return None
    faces = _per_face(c)
    ms = [m for m in (_face_alpha(tex, sc, faces, f) for f in ("north", "south")) if m is not None]
    if not ms:
        return None
    hh, ww = max(m.shape[0] for m in ms), max(m.shape[1] for m in ms)
    m = np.zeros((hh, ww), bool)
    for x in ms:                                          # รวมหน้า + หลัง (ปรับให้ขนาดเท่ากัน)
        ry = (np.arange(hh) * x.shape[0] // hh)
        rx = (np.arange(ww) * x.shape[1] // ww)
        m |= x[ry][:, rx]
    if not m.any():
        return {"top": None, "bottom": None, "runs": []}
    (x0, y0, _), (sx, sy, _) = c["origin"], c["size"]
    rows = np.nonzero(m.any(axis=1))[0]
    top = y0 + sy - rows.min() / hh * sy
    bottom = y0 + sy - (rows.max() + 1) / hh * sy
    cols = m.any(axis=0)
    gap_min = max(1, int(round(0.3 / sx * ww)))           # ช่องใสอย่างน้อย ~0.3 หน่วย = คนละปอย
    runs, i = [], 0
    while i < ww:
        if cols[i]:
            j = i
            while j < ww and cols[j]:
                j += 1
            runs.append([i, j])
            i = j
        else:
            i += 1
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < gap_min:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    out = [(x0 + a / ww * sx, x0 + b / ww * sx) for a, b in merged if (b - a) / ww * sx >= 0.25]
    return {"top": top, "bottom": bottom, "runs": out}


def _slice(c, a, b):
    """ลูกบาศก์ c ส่วนที่อยู่ในช่วง y [a, b] (ไม่รวม inflate) -> ลูกบาศก์ใหม่ที่ uv เลื่อนตาม หรือ None"""
    y0, y1 = c["origin"][1], c["origin"][1] + c["size"][1]
    lo, hi = max(a, y0), min(b, y1)
    if hi - lo < 0.01:
        return None
    n = copy.deepcopy(c)
    n["origin"] = [c["origin"][0], lo, c["origin"][2]]
    n["size"] = [c["size"][0], hi - lo, c["size"][2]]
    H = y1 - y0
    uv = c.get("uv", [0, 0])
    if isinstance(uv, dict):                       # uv รายหน้า: หน้าข้างเลื่อนตามสัดส่วน / บน-ล่าง เฉพาะท่อนบนสุด-ล่างสุด
        nu = {}
        for face, fd in uv.items():
            if not isinstance(fd, dict) or "uv" not in fd:
                continue
            if face == "up":
                if hi >= y1 - 0.01:
                    nu[face] = fd
                continue
            if face == "down":
                if lo <= y0 + 0.01:
                    nu[face] = fd
                continue
            u, v = fd["uv"]
            w, h = (fd.get("uv_size") or [0, 0])
            f0, f1 = (y1 - hi) / H, (y1 - lo) / H
            nu[face] = {**fd, "uv": [u, round(v + h * f0, 5)], "uv_size": [w, round(h * (f1 - f0), 5)]}
        n["uv"] = nu
    else:                                          # box uv: เลื่อนทั้งผังลงตามระยะจากขอบบน (หน้าข้างตรงเป๊ะ)
        n["uv"] = [uv[0], round(uv[1] + (y1 - hi), 5)]
    return n


def _slice_x(c, a, b):
    """แผ่นผม c ส่วน x [a, b] -> ลูกบาศก์ใหม่ (uv รายหน้า หั่นตาม) — ไว้แยกปอยซ้าย/ขวาที่อยู่แผ่นเดียวกัน"""
    x0, x1 = c["origin"][0], c["origin"][0] + c["size"][0]
    lo, hi = max(a, x0), min(b, x1)
    W = x1 - x0
    if hi - lo < 0.05 or W <= 0:
        return None
    n = copy.deepcopy(c)
    n["origin"] = [lo, c["origin"][1], c["origin"][2]]
    n["size"] = [hi - lo, c["size"][1], c["size"][2]]
    n.pop("mirror", None)
    nu = {}
    for face, fd in _per_face(c).items():
        u, v = fd["uv"]
        w, h = fd.get("uv_size") or [0, 0]
        if face in ("north", "up", "down"):
            f0, f1 = (lo - x0) / W, (hi - x0) / W
        elif face == "south":
            f0, f1 = (x1 - hi) / W, (x1 - lo) / W
        else:                                       # west/east อยู่ที่ปลายแผ่น
            if (face == "west" and lo <= x0 + 1e-6) or (face == "east" and hi >= x1 - 1e-6):
                nu[face] = fd
            continue
        nu[face] = {**fd, "uv": [round(u + w * f0, 5), v], "uv_size": [round(w * (f1 - f0), 5), h]}
    n["uv"] = nu
    return n


def _uniq(names, base):
    n, i = base, 2
    while n in names:
        n, i = f"{base}_{i}", i + 1
    names.add(n)
    return n


def _front_cap(z, y_top, y_bot):
    """ผมหน้า: เดินแล้วไปข้างหลัง (เข้าหาตัว) ได้ไม่เกินกี่องศาก่อนทะลุหน้า/อก"""
    worst = 90.0
    for y in (y_bot, max(y_bot, 12.0), min(y_top, CHIN), CHIN - 0.01):
        if y >= y_top - 1e-6:
            continue
        surf = -4.0 if y >= CHIN else -2.0              # หน้า (z -4) / อก (z -2)
        d, r = surf - z, y_top - y
        if r <= 0:
            continue
        worst = min(worst, math.degrees(math.asin(max(0.0, min(1.0, d / r)))) if d > 0 else 0.0)
    return round(max(0.0, worst * 0.85), 2)


def apply(bones, orig_of=None, tex=None, uv_size=(64, 64), animated=()):
    """bones (ซ่อมแล้ว) -> (bones ใหม่, ข้อมูล) / ไม่มีอะไรทำ = (bones เดิม, None)
    orig_of(ชื่อใหม่) = ชื่อเดิมใน Blockbench / tex = รูป RGBA (numpy) ไว้ดูโคนผม+ช่องใส / uv_size = ขนาด uv ของโมเดล
    animated = ชื่อ bone (เดิม ตัวเล็ก) ที่อนิเมชั่นของผู้ใช้เองอ้างถึง -> group ผมนั้นไม่ยุ่ง"""
    orig_of = orig_of or (lambda n: n)
    on = lambda n: orig_of(n) or n                                      # noqa: E731
    by = {b["name"]: b for b in bones}
    if "head" not in by:
        return bones, None
    if any(TEMPLATE.search(on(b["name"])) for b in bones):
        return bones, None                         # เทมเพลต ssr_tk81 ใช้อนิเมชั่นของเทมเพลตเอง
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])

    def subtree(n):
        out_, st = [], [n]
        while st:
            x = st.pop()
            out_.append(x)
            st.extend(kids.get(x, []))
        return out_

    def has_rot_between(name, stop):
        cur, n = by.get(name), 0
        while cur is not None and n < 64 and cur["name"] != stop:
            if _rotated(cur.get("rotation")):
                return True
            cur, n = by.get(cur.get("parent")), n + 1
        return False

    # [1] group ผมที่ผู้ใช้ตั้งชื่อเอง (ราก = ไม่มีแม่ที่เป็นผม)
    groups = [b["name"] for b in bones if b["name"] not in STD and CP.ROOT_RE.match(on(b["name"]))
              and not (b.get("parent") in by and b.get("parent") not in STD and CP.ROOT_RE.match(on(b.get("parent"))))]
    animated = {str(a).lower() for a in animated}
    mode = "group" if groups else "auto"
    skip = set()                                     # bone ที่ไม่แตะ (โบว์/ตา)
    for b in bones:
        if b["name"] not in STD and (BOW_RE.search(on(b["name"])) or CP.BLINK_RE.match(on(b["name"]))):
            skip.update(subtree(b["name"]))
    sources = []                                     # (bone, parent ของโซ่ใหม่)
    if groups:
        for g in groups:
            names = [n for n in subtree(g) if n not in skip]
            if any(on(n).lower() in animated for n in names):
                return bones, None                   # ผู้ใช้ทำอนิเมชั่นผมเองแล้ว -> ใช้ของผู้ใช้
            par = by[g].get("parent") or "head"
            for n in names:
                if not has_rot_between(n, par):      # bone ที่หมุนไว้ (ลูกบาศก์อิงแกนที่หมุน) ไม่ย้าย
                    sources.append((n, par))
    else:
        def under_head(name):
            cur, n = by.get(name), 0
            while cur is not None and n < 64:
                if cur["name"] == "head":
                    return True
                if cur["name"] in STD or _rotated(cur.get("rotation")):
                    return False
                cur, n = by.get(cur.get("parent")), n + 1
            return False
        sources = [(b["name"], "head") for b in bones if b["name"] not in skip and under_head(b["name"])]
    if not sources:
        return bones, None

    out = copy.deepcopy(bones)
    oby = {b["name"]: b for b in out}
    sc = (1.0, 1.0)
    if tex is not None and uv_size and uv_size[0] and uv_size[1]:
        sc = (tex.shape[1] / float(uv_size[0]), tex.shape[0] / float(uv_size[1]))
    strands = []                                     # {"cube", "pivot", "attach", "rigid", "par", "top", "bot"}
    for name, par in sources:
        b = oby[name]
        keep = []
        for c in b.get("cubes") or []:
            if (_in_head(c) or not all(isinstance(v, (int, float)) for v in c["origin"] + c["size"])
                    or max(c["size"]) < 0.3):
                keep.append(c)
                continue
            lo, hi = _bounds(c)
            if _rotated(c.get("rotation")):            # ปอยที่เอียงไว้: แกว่งทั้งปอยจากจุดหมุนของลูกบาศก์ (เอียงเท่าเดิม)
                if mode == "auto":
                    keep.append(c)                     # (ไม่ได้ตั้งชื่อ: ลูกบาศก์หมุน = ไม่แน่ใจว่าเป็นผม)
                    continue
                pv = c.get("pivot") or [(lo[0] + hi[0]) / 2, hi[1], (lo[2] + hi[2]) / 2]
                strands.append({"cube": c, "pivot": [round(float(x), 4) for x in pv], "attach": "top", "rigid": True,
                                "par": par, "top": float(pv[1]), "bot": lo[1]})
                continue
            vis = _visible(tex, sc, c)
            if vis is not None and vis["top"] is None:  # ใสทั้งแผ่น
                keep.append(c)
                continue
            pieces = [c]
            if vis and len(vis["runs"]) >= 2:           # 2 ปอยในแผ่นเดียว -> แยกที่กลางช่องใส
                cuts = [c["origin"][0]] + [(vis["runs"][i][1] + vis["runs"][i + 1][0]) / 2
                                           for i in range(len(vis["runs"]) - 1)] + [c["origin"][0] + c["size"][0]]
                pieces = [p for p in (_slice_x(c, cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)) if p]
            for p in pieces:
                pv = _visible(tex, sc, p) if vis else None
                top = p["origin"][1] + p["size"][1]
                bot = p["origin"][1]
                if pv and pv["top"] is not None:
                    top, bot = min(top, pv["top"]), max(bot, pv["bottom"])
                elif pv:
                    keep.append(p)                     # ส่วนนี้ใสหมด
                    continue
                top, bot = float(top), float(bot)
                plo, phi = _bounds(p)
                plo[1], phi[1] = bot, top
                over = _overlaps_head(plo, phi)
                # ไม่ได้ตั้งชื่อ group: ชิ้นที่เริ่มเหนือคางต้องเป็น "แผ่นที่ห้อยลงมา" ถึงจะนับเป็นปอยผม
                #   (ไม่งั้นแว่นตา ปีกหมวก หน้าม้าที่หน้าผาก ต่างหูก้อน ฯลฯ จะแกว่งไปด้วย)
                hanging = (min(abs(p["size"][0]), abs(p["size"][2])) <= 0.05 and bot <= CHIN + 2.0 and top - bot >= 2.5)
                attach = "chin" if (top <= CHIN + 0.01 or over or (mode == "auto" and not hanging)) else "top"
                if attach == "chin":
                    if top > CHIN + 0.01:              # ทับหัว/หน้า: เหนือคางอยู่กับหัว (กันทะลุหน้า)
                        up = _slice(p, CHIN, 1e9)
                        if up:
                            keep.append(up)
                        p = _slice(p, -1e9, CHIN)
                        top = min(top, CHIN)
                    if p is None or top - bot < 0.8:
                        if p is not None:
                            keep.append(p)
                        continue
                piv = [round(float(plo[0] + phi[0]) / 2, 4), round(float(top), 4), round(float(plo[2] + phi[2]) / 2, 4)]
                strands.append({"cube": p, "pivot": piv, "attach": attach, "rigid": False, "par": par,
                                "top": top, "bot": bot})
        b["cubes"] = keep
    if not strands:
        return bones, None

    names = set(oby)
    info = {"chains": [], "pieces": 0, "mode": mode, "consumed": sorted(groups)}
    count = {}
    for s in sorted(strands, key=lambda s: (s["pivot"][2] < -1, s["pivot"][0])):
        c, piv = s["cube"], s["pivot"]
        side = "front" if piv[2] < -1.0 else "back"
        lr = "l" if piv[0] > 1.0 else "r" if piv[0] < -1.0 else "c"   # Bedrock: +x = ซ้ายของตัวละคร
        key = f"{side}_{lr}"
        count[key] = count.get(key, 0) + 1
        root = _uniq(names, f"hair_{key}{count[key]}")
        out.append({"name": root, "parent": s["par"], "pivot": piv})
        if s["rigid"]:
            ln = _uniq(names, f"{root}_1")
            out.append({"name": ln, "parent": root, "pivot": piv, "cubes": [c]})
            links = 1
        else:
            H = max(0.01, s["top"] - s["bot"])
            n = max(1, min(MAX_LINKS, int(math.ceil(H / LINK_LEN - 0.15))))
            band = H / n
            parent, links = root, 0
            for k in range(n):
                top = s["top"] - band * k
                bot = s["top"] - band * (k + 1) if k + 1 < n else -1e9
                seg = _slice(c, bot, 1e9 if k == 0 else top)        # ส่วนใสเหนือโคนอยู่ปล้องแรก
                ln = _uniq(names, f"{root}_{k + 1}")
                out.append({"name": ln, "parent": parent, "pivot": [piv[0], round(top, 4), piv[2]],
                            "cubes": [seg] if seg else []})
                parent, links = ln, links + 1
        info["pieces"] += 1
        lo, hi = _bounds(c)
        ch = {"side": side, "lr": lr, "root": root, "links": links, "cubes": 1, "attach": s["attach"],
              "rigid": s["rigid"], "pivot": piv,
              # หักล้างก้ม/เงย (ผมห้อยตามแรงโน้มถ่วง) — ยกเว้นปอยหน้าหน้าที่ติดเหนือคาง (หักล้างแล้วทะลุหน้าตอนก้ม)
              "comp": not (side == "front" and s["attach"] == "top" and piv[1] > CHIN + 0.5)}
        if side == "front":
            ch["cap"] = _front_cap(min(lo[2], hi[2]), s["top"], s["bot"])
        info["chains"].append(ch)
    for b in out:                                   # bone ว่างที่เหลือ (ชิ้นผมย้ายออกหมด) ยังเก็บไว้ (อนิเมชั่นอื่นอาจอ้างถึง)
        if "cubes" in b and not b["cubes"]:
            b.pop("cubes")
    return out, info

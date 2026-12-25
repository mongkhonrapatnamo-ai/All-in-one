# -*- coding: utf-8 -*-
"""
apply_attack_timing.py — ตั้ง "เวลาเล่น" และ "เวลา skip" ของท่าตีทุกอาวุธ แยกทีละท่า  (1 ต.ค. 2026)
=================================================================================================
  ตารางอยู่ที่:  E:/Project moon/Epic Fight/Epic Fight - Upgrade/attack_timing.json   <- แก้เลขที่นี่ที่เดียว
  แล้วรัน:       python tools/apply_attack_timing.py

  len  = ท่านี้เล่นกี่วินาที (ปกติเท่าความยาวคลิป — ตั้งสั้นกว่า = ตัดท่าก่อนจบ / ยาวกว่า = ค้างเฟรมสุดท้าย)
  skip = ท่าตี (ไม้ N):        กดตีซ้ำแล้ว "ตัดเข้าไม้ถัดไป" ได้ตั้งแต่วินาทีที่เท่าไรของท่านี้ (= len คือต้องเล่นจบก่อน)
         ท่าเก็บท่า (เก็บท่า): เดิน/วิ่ง/ย่อ/กระโดด/ว่ายน้ำ "ตัดท่านี้" ได้ตั้งแต่วินาทีที่เท่าไร (= len คือเล่นจบก่อน)
                              กดตีต่อระหว่างท่าเก็บท่า = ตัดเข้าไม้ถัดไปได้ทันทีเสมอ (เหมือนเดิม)

  เขียนลง: RP/animation_controllers/mb_player_body.ac.json (state attack_*: v.mb_len / v.mb_cut)
           BP/scripts/combo.js (ตัวนับคอมโบฝั่ง server ของขวาน — ต้องตรงกับท่าจริง)
           tools/atkcheck.js (ตัวตรวจความยาวท่าตี)
  รันซ้ำได้ / แก้เฉพาะจุด (ไฟล์มีคอมเมนต์ + ผู้ใช้แก้มือ -> แทนข้อความ ไม่ round-trip json)
  ไม่มีไฟล์ตาราง -> สร้างใหม่จากค่าที่ใช้อยู่ตอนนี้ (พฤติกรรมไม่เปลี่ยน: skip ท่าตี = ครึ่ง len / skip ท่าเก็บท่า = len)
"""
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
RP = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe") / "RP"
BP = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe") / "BP"
TABLE = WORK / "attack_timing.json"
AC = RP / "animation_controllers" / "mb_player_body.ac.json"
COMBO = BP / "scripts" / "combo.js"
ATKCHECK = Path(__file__).resolve().parent / "atkcheck.js"
CLIP = "animation.player_Epic_Fight."

# อาวุธ: (ชื่อในตาราง, เงื่อนไขใน molang, ชื่อคลิปไม้ N, ชื่อคลิปเก็บท่าไม้ N) — ลำดับ = ลำดับเช็กใน molang
# (หอกต้องมาก่อนคาตานะ เพราะถือหอก v.mb_hold_sword ก็เป็นจริงด้วย — เคียว Yume Shirokane 4 ต.ค. ก็เหมือนกัน)
#   (5 ต.ค.) คาตานะ Yume ชุดท่าของตัวเอง (= ชุด 1 ของคาตานะ ไม่มีตีชัก) — ก่อนคาตานะเหมือนกัน
WEAPONS = [
    # (8 ต.ค.) อาวุธชุดใหม่ (tools/build_weapons5.py) — ตัวแปรถือเฉพาะชิ้น ต้องมาก่อน คาตานะ (v.mb_hold_sword) / ขวาน (v.mb_hold_axe)
    ("Reigirisu", "v.mb_hold_reigirisu", "Normal-Attack-Reigirisu-{}", "Normal-Attack-Reigirisu-End-{}"),
    ("กีตาร์", "v.mb_hold_guitar", "Normal-Attack-Guitar-{}", "Normal-Attack-Guitar-End-{}"),
    ("ดาบ Gothic", "v.mb_hold_gothic", "Normal-Attack-Gothic-{}", "Normal-Attack-Gothic-End-{}"),
    ("โล่", "v.mb_hold_shield", "Normal-Attack-Shield-{}", "Normal-Attack-Shield-End-{}"),
    ("หอก Lance", "v.mb_hold_lance", "Normal-Attack-Lance-{}", "Normal-Attack-Lance-End-{}"),
    ("เคียว", "v.mb_hold_scythe", "Normal-Attack-Scythe-{}", "Normal-Attack-Scythe-End-{}"),
    ("หอก", "v.mb_hold_spear", "Normal-Attack-Spear-{}", "Normal-Attack-Spear-End-{}"),
    ("ขวาน", "v.mb_hold_axe", "Normal-Attack-Axe-{}", "Normal-Attack-Axe-End-{}"),
    ("มีดคู่", "v.mb_hold_dagger", "Normal-Attack-Dagger-{}", "Normal-Attack-Dagger-End-{}"),
    ("คาตานะ Yume", "v.mb_hold_ykatana", "Normal-Attack-YKatana-{}", "Normal-Attack-YKatana-End-{}"),
    ("คาตานะ", "v.mb_hold_sword", "Normal-Attack-Sword-{}", "Normal-Attack-Sword-End-{}"),
    ("อาวุธ Minecraft", "v.mb_global", "Global-Attack-{}", "Global-Attack-End-{}"),
    ("มือเปล่า", None, "Normal-Attack-{}", "Normal-Attack-End-{}"),
]
HITS = {"มีดคู่": 4}            # อาวุธที่มีไม้ 4 (ที่เหลือ 3 ไม้)
DRAW = {"คาตานะ": ("Normal-Attack-Sword-1-2", "Normal-Attack-Sword-End-1-2")}   # ตีชัก (ชักดาบแล้วฟัน)

# state -> (ชื่อแถวในตาราง, แถวสำรองถ้าอาวุธนั้นไม่มีท่านี้ — state นั้นไปไม่ถึงอยู่แล้ว)
STATES = {
    "attack_1": ("ไม้ 1", None), "attack_1_end": ("ไม้ 1 เก็บท่า", None),
    "attack_2": ("ไม้ 2", None), "attack_2_end": ("ไม้ 2 เก็บท่า", None),
    "attack_3": ("ไม้ 3", None), "attack_3_end": ("ไม้ 3 เก็บท่า", None),
    "attack_4": ("ไม้ 4", "ไม้ 1"), "attack_4_end": ("ไม้ 4 เก็บท่า", "ไม้ 1 เก็บท่า"),
    "attack_draw": ("ตีชัก", "ไม้ 1"), "attack_draw_end": ("ตีชัก เก็บท่า", "ไม้ 1 เก็บท่า"),
}

README = [
    "ตั้งเวลาท่าตีทุกอาวุธ แยกทีละท่า — แก้เลข เซฟ แล้วดับเบิลคลิก apply_attack_timing.bat (โฟลเดอร์เดียวกับไฟล์นี้) = ใส่เข้าแอดออน + ตรวจ + แพ็ก .mcaddon ให้",
    "len  = ท่านี้เล่นกี่วินาที (ปกติเท่าความยาวคลิป / สั้นกว่า = ตัดท่าก่อนจบ / ยาวกว่า = ค้างเฟรมสุดท้าย)",
    "skip = ท่าตี (ไม้ N): กดตีซ้ำแล้วตัดเข้าไม้ถัดไปได้ตั้งแต่วินาทีที่เท่าไร (ใส่เท่า len = ต้องเล่นจบก่อน / 0 = ตัดได้ทันที)",
    "skip = ท่าเก็บท่า: เดิน/วิ่ง/ย่อ/กระโดด/ว่ายน้ำตัดท่านี้ได้ตั้งแต่วินาทีที่เท่าไร (ใส่เท่า len = เล่นจบก่อน) — กดตีต่อตัดได้ทันทีเสมอ",
    "clip = ชื่อคลิปในไฟล์อนิเมชั่น (ไว้ดูเฉย ๆ ห้ามแก้)",
]


def _num(x):
    return float(x)


def parse_chain(expr):
    """'v.mb_hold_spear ? A : (v.mb_hold_axe ? B : (...(v.mb_global ? E : F)))' -> {cond: value}"""
    out = {}
    rest = expr.strip()
    while True:
        rest = rest.strip()
        while rest.startswith("(") and rest.endswith(")"):
            rest = rest[1:-1].strip()
        m = re.match(r"^(v\.mb_\w+) \? ([0-9.]+) : (.*)$", rest)
        if not m:
            out[None] = _num(re.sub(r"[()\s]", "", rest))
            return out
        out[m.group(1)] = _num(m.group(2))
        rest = m.group(3)


def build_table_from_ac():
    states = jsonc.load(str(AC))["animation_controllers"]["controller.animation.mb_player_body"]["states"]
    lens = {}
    for st in STATES:
        line = next(e for e in states[st]["on_entry"] if e.startswith("v.mb_len = "))
        lens[st] = parse_chain(line[len("v.mb_len = "):-1])
    table = {"อ่านก่อน": README}
    for name, cond, atk, end in WEAPONS:
        rows = {}
        for n in range(1, HITS.get(name, 3) + 1):
            st = f"attack_{n}"
            L, E = lens[st][cond], lens[st + "_end"][cond]
            rows[f"ไม้ {n}"] = {"clip": atk.format(n), "len": L, "skip": round(L * 0.5, 4)}
            rows[f"ไม้ {n} เก็บท่า"] = {"clip": end.format(n), "len": E, "skip": E}
        if name in DRAW:
            L, E = lens["attack_draw"][cond], lens["attack_draw_end"][cond]
            rows["ตีชัก"] = {"clip": DRAW[name][0], "len": L, "skip": round(L * 0.5, 4)}
            rows["ตีชัก เก็บท่า"] = {"clip": DRAW[name][1], "len": E, "skip": E}
        table[name] = rows
    return table


def all_clip_lengths():
    out = {}
    for f in (RP / "animations").glob("*.json"):
        try:
            for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
                ln = c.get("animation_length")
                if ln is None:
                    m = 0.0
                    for b in (c.get("bones") or {}).values():
                        for ch in b.values():
                            if isinstance(ch, dict) and all(re.match(r"^-?\d+(\.\d+)?$", t) for t in ch):
                                m = max([m] + [float(t) for t in ch])
                    ln = m
                out[k.replace(CLIP, "")] = float(ln)
        except Exception:
            pass
    return out


def check_table(table):
    warn, err = [], []
    clips = all_clip_lengths()
    for name, _c, _a, _e in WEAPONS:
        rows = table.get(name)
        if not isinstance(rows, dict):
            err.append(f"ไม่มีอาวุธ «{name}» ในตาราง")
            continue
        need = [f"ไม้ {n}" for n in range(1, HITS.get(name, 3) + 1)]
        need += [r + " เก็บท่า" for r in need] + (["ตีชัก", "ตีชัก เก็บท่า"] if name in DRAW else [])
        for r in need:
            row = rows.get(r)
            if not isinstance(row, dict) or "len" not in row or "skip" not in row:
                err.append(f"{name} / «{r}»: ต้องมี len และ skip")
                continue
            try:
                L, S = float(row["len"]), float(row["skip"])
            except (TypeError, ValueError):
                err.append(f"{name} / {r}: len/skip ต้องเป็นตัวเลข")
                continue
            if L <= 0:
                err.append(f"{name} / {r}: len ต้องมากกว่า 0")
            if S < 0 or S > L + 1e-9:
                warn.append(f"{name} / {r}: skip {S:g} อยู่นอกช่วง 0..len ({L:g}) — เกิน len = ตัดไม่ได้เลยจนท่าจบ")
            cl = clips.get(row.get("clip", ""))
            if cl is None:
                warn.append(f"{name} / {r}: ไม่เจอคลิป {row.get('clip')}")
            elif abs(cl - L) > 1e-3:
                warn.append(f"{name} / {r}: คลิปยาว {cl:g} วิ แต่ตั้ง len {L:g} — " +
                            ("ท่าถูกตัดก่อนจบ" if L < cl else "ค้างเฟรมสุดท้ายรอ"))
    return warn, err


def chain(table, row_name, fallback, field):
    parts = []
    for name, cond, _a, _e in WEAPONS:
        rows = table[name]
        row = rows.get(row_name) or (rows.get(fallback) if fallback else None)
        v = float(row[field])
        parts.append((cond, f"{v:g}"))
    # วงเล็บแบบเดียวกับของเดิม: a ? 1 : (b ? 2 : (c ? 3 : 4))
    expr = parts[-1][1]
    for i, (cond, v) in enumerate(reversed(parts[:-1])):
        expr = f"{cond} ? {v} : {expr}" if i == 0 else f"{cond} ? {v} : ({expr})"
    return expr


def state_span(text, name):
    head = f'\n        "{name}": {{'
    i = text.find(head)
    if i < 0 or text.find(head, i + 1) >= 0:
        raise SystemExit(f"✘ ac: หาหัว state {name} ไม่เจอ/เจอซ้ำ")
    j = i + len(head) - 1
    depth, ins, esc = 0, False, False
    for k in range(j, len(text)):
        c = text[k]
        if ins:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                ins = False
            continue
        if c == '"':
            ins = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j, k + 1
    raise SystemExit(f"✘ ac: state {name} วงเล็บไม่ครบ")


def apply_ac(table):
    text = AC.read_text(encoding="utf-8")
    n = 0
    for st, (row, fb) in STATES.items():
        a, b = state_span(text, st)
        blk = text[a:b]
        new_len = f'"v.mb_len = {chain(table, row, fb, "len")};"'
        new_cut = f'"v.mb_cut = {chain(table, row, fb, "skip")};"'
        m = re.search(r'"v\.mb_len = [^"]*;"', blk)
        if not m:
            raise SystemExit(f"✘ ac: state {st} ไม่มีบรรทัด v.mb_len")
        mc = re.search(r'"v\.mb_cut = [^"]*;"', blk)
        if mc:
            blk2 = blk.replace(mc.group(0), new_cut)
            blk2 = blk2.replace(m.group(0), new_len)
        else:
            ind = blk[blk.rfind("\n", 0, m.start()) + 1:m.start()]
            blk2 = blk.replace(m.group(0), new_len + ",\n" + ind + new_cut)
        if st.endswith("_end"):
            # เดิน/วิ่ง/... ตัดท่าเก็บท่าได้ตั้งแต่ skip (ยังเคารพปุ่มรวม v.mb_end_skip_move ใน player.entity.json)
            blk2 = re.sub(r'"v\.mb_end_skip_move > 0\.0 && (v\.mb_\w+)"',
                          r'"(v.mb_end_skip_move > 0.0 || q.life_time - v.mb_st >= v.mb_cut) && \1"', blk2)
        else:
            # กดตีซ้ำ -> ไม้ถัดไป ได้ตั้งแต่ skip (เดิม = ครึ่งคลิปทุกท่า v.mb_combo_cut)
            blk2 = blk2.replace("q.life_time - v.mb_st >= v.mb_len * v.mb_combo_cut", "q.life_time - v.mb_st >= v.mb_cut")
        if blk2 != blk:
            text = text[:a] + blk2 + text[b:]
            n += 1
    AC.write_text(text, encoding="utf-8")
    jsonc.load(str(AC))
    return n


COMBO_ITEMS = {"ขวาน": "mb:axe", "หอก": "mb:dark_spear",   # อาวุธที่ combo.js นับคอมโบฝั่ง server (ไม้ 3 พิเศษ)
               "กีตาร์": "mb:guitasyckle",                 # (8 ต.ค.) กีตาร์ = ชุดท่าขวาน (21 ต.ค. ไม้ 3 หมุนตัวฟันรอบตัว)
               "โล่": "mb:aegis_shield"}                    # (21 ต.ค.) โล่ ไม้ 3 = ตีพิเศษพุ่ง (combo.js bash)


def _block_span(t, item):
    """ช่วงข้อความของ "<item>": { ... } ใน COMBO ของ combo.js"""
    i = t.find(f'"{item}": {{')
    if i < 0:
        return None
    j = t.index("{", i)
    depth = 0
    for k in range(j, len(t)):
        if t[k] == "{":
            depth += 1
        elif t[k] == "}":
            depth -= 1
            if depth == 0:
                return i, k + 1
    raise SystemExit(f"✘ combo.js: {item} ปิดวงเล็บไม่ครบ")


def apply_combo(table):
    """combo.js (ขวาน + หอก): len / lenE / skip ต่อไม้ = ตาราง (แทนเฉพาะในบล็อกของอาวุธนั้น)"""
    t = COMBO.read_text(encoding="utf-8")
    t2 = t
    for weapon, item in COMBO_ITEMS.items():
        span = _block_span(t2, item)
        if span is None:
            continue
        a, b = span
        t2 = t2[:a] + _apply_combo_block(t2[a:b], table[weapon]) + t2[b:]
    if t2 != t:
        COMBO.write_text(t2, encoding="utf-8")
        return True
    return False


def _apply_combo_block(t, rows):
    L = [float(rows[f"ไม้ {i}"]["len"]) for i in (1, 2, 3)]
    E = [float(rows[f"ไม้ {i} เก็บท่า"]["len"]) for i in (1, 2, 3)]
    S = [float(rows[f"ไม้ {i}"]["skip"]) for i in (1, 2, 3)]
    fmt = lambda xs: "[" + ", ".join(f"{x:g}" for x in xs) + "]"   # noqa: E731
    t2 = re.sub(r"len: \[[^\]]*\],(\s*// ความยาวคลิปตีไม้)", f"len: {fmt(L)},\\1", t, count=1)
    t2 = re.sub(r"lenE: \[[^\]]*\],", f"lenE: {fmt(E)},", t2, count=1)
    if "skip: [" not in t2:
        raise SystemExit("✘ combo.js: บล็อกอาวุธไม่มี skip: [...] — ไฟล์เปลี่ยนไป ดูก่อน")
    return re.sub(r"skip: \[[^\]]*\],", f"skip: {fmt(S)},", t2, count=1)


ATK_SETS = {   # ชื่อชุดใน atkcheck.js -> อาวุธในตาราง
    "มือเปล่า (Normal)": "มือเปล่า", "อาวุธ Minecraft (Global)": "อาวุธ Minecraft", "คาตานะ (Sword)": "คาตานะ",
    "ขวาน mb:axe (Axe)": "ขวาน", "มีดคู่ mb:dagger (Dagger)": "มีดคู่", "Dark Spear mb:dark_spear (Spear)": "หอก",
    "Yume Shirokane mb:yume_shirokane (Scythe)": "เคียว", "Yume Katana mb:yume_katana (YKatana)": "คาตานะ Yume",
    # (8 ต.ค.) อาวุธชุดใหม่ (tools/build_weapons5.py)
    "Reigirisu mb:reigirisu (Reigirisu)": "Reigirisu", "Guitasyckle mb:guitasyckle (Guitar)": "กีตาร์",
    "Gothic Sword mb:gothic_sword (Gothic)": "ดาบ Gothic", "Aegis Shield mb:aegis_shield (Shield)": "โล่",
    "Spear mb:lance (Lance)": "หอก Lance",
}


def apply_atkcheck(table):
    t = ATKCHECK.read_text(encoding="utf-8")
    fmt = lambda xs: "[" + ", ".join(f"{x:g}" for x in xs) + "]"   # noqa: E731
    for label, w in ATK_SETS.items():
        rows = table[w]
        k = HITS.get(w, 3)
        L = [float(rows[f"ไม้ {i}"]["len"]) for i in range(1, k + 1)]
        E = [float(rows[f"ไม้ {i} เก็บท่า"]["len"]) for i in range(1, k + 1)]
        e = f"{E[0]:g}" if len(set(E)) == 1 else fmt(E)
        pat = re.compile(r"('" + re.escape(label) + r"': \{[^\n]*?len: )\[[^\]]*\](, lenE: )(\[[^\]]*\]|[0-9.]+)")
        t, c = pat.subn(lambda m: m.group(1) + fmt(L) + m.group(2) + e, t, count=1)
        if not c:
            print(f"⚠ atkcheck.js: หาชุด {label} ไม่เจอ")
    ATKCHECK.write_text(t, encoding="utf-8")


def dump_table(table):
    """หนึ่งท่า = หนึ่งบรรทัด อ่าน/แก้ง่าย"""
    lines = ["{"]
    keys = list(table)
    for i, k in enumerate(keys):
        comma = "," if i < len(keys) - 1 else ""
        v = table[k]
        if isinstance(v, list):
            lines.append(f"  {json.dumps(k, ensure_ascii=False)}: [")
            lines += [f"    {json.dumps(x, ensure_ascii=False)}{',' if j < len(v) - 1 else ''}" for j, x in enumerate(v)]
            lines.append(f"  ]{comma}")
            continue
        lines.append(f"  {json.dumps(k, ensure_ascii=False)}: {{")
        rk = list(v)
        width = max(len(json.dumps(r, ensure_ascii=False)) for r in rk) + 1
        for j, r in enumerate(rk):
            row = v[r]
            body = ", ".join(f"{json.dumps(f, ensure_ascii=False)}: {json.dumps(row[f], ensure_ascii=False)}" for f in row)
            lines.append(f"    {(json.dumps(r, ensure_ascii=False) + ':').ljust(width + 1)} {{{body}}}{',' if j < len(rk) - 1 else ''}")
        lines.append(f"  }}{comma}")
    lines.append("}")
    return "\n".join(lines) + "\n"


ENTITY = RP / "entity" / "player.entity.json"


def apply_entity():
    """ค่าเริ่มของ v.mb_cut + คอมเมนต์ปุ่มเก่า (v.mb_combo_cut ไม่ใช้กับท่าตีแล้ว)"""
    t = ENTITY.read_text(encoding="utf-8")
    t2 = t
    if '"v.mb_cut = 0.0;"' not in t2:
        if t2.count('"v.mb_len = 0.0;",') != 1:
            raise SystemExit("✘ player.entity.json: หา v.mb_len = 0.0 ไม่เจอ")
        t2 = t2.replace('"v.mb_len = 0.0;",', '"v.mb_len = 0.0;",\n          "v.mb_cut = 0.0;",')
    old = ("// กดตีต่อ = ตัดเข้าไม้ถัดไปได้ตั้งแต่กี่ส่วนของคลิปไม้ปัจจุบัน (0.5 = ครึ่งคลิป / 1.0 = รอไม้นี้จบก่อน)"
           " *** ต้องเท่ากับ cut ใน BP/scripts/combo.js ***")
    if old in t2:
        t2 = t2.replace(old, "// (1 ต.ค.) ไม่ใช้กับท่าตีแล้ว — เวลาเล่น/skip ของท่าตีแยกทีละท่าอยู่ใน attack_timing.json"
                             " (รัน tools/apply_attack_timing.py) -> v.mb_len / v.mb_cut ในตัวคุมท่า")
    if t2 != t:
        ENTITY.write_text(t2, encoding="utf-8")


def main():
    if not TABLE.exists():
        TABLE.write_text(dump_table(build_table_from_ac()), encoding="utf-8")
        print(f"สร้างตาราง {TABLE} จากค่าที่ใช้อยู่ตอนนี้")
    if "--reformat" in sys.argv:
        TABLE.write_text(dump_table(json.loads(TABLE.read_text(encoding="utf-8-sig"))), encoding="utf-8")
    try:
        table = json.loads(TABLE.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"✘ {TABLE.name} เขียนผิดรูปแบบ JSON: {e}")
    warn, err = check_table(table)
    for w in warn:
        print("⚠", w)
    if err:
        for e in err:
            print("✘", e)
        raise SystemExit("✘ ตารางไม่ครบ — ไม่แก้อะไร")
    apply_entity()
    n = apply_ac(table)
    c = apply_combo(table)
    apply_atkcheck(table)
    print(f"mb_player_body.ac.json: แก้ {n} state / combo.js: {'อัปเดต' if c else 'ตรงแล้ว'} / atkcheck.js: อัปเดต")


if __name__ == "__main__":
    main()

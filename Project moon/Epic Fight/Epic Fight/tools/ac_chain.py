# -*- coding: utf-8 -*-
"""
ac_chain.py — แก้ "โซ่ความยาว" ใน mb_player_body.ac.json แบบไม่พังของเดิม  (4 ต.ค. 2026)
=========================================================================================
ใช้ร่วมกัน: build_dark_spear.py (หอก) / build_yume.py (เคียว + คาตานะ Yume) — ต่างคนต่างเติมเลขของตัวเอง
โดยไม่ทับของอีกฝั่ง (ก่อนหน้านี้ build_dark_spear เขียนโซ่ทั้งเส้นจนถึง (0.0) -> ใครเติมต่อท้ายจะโดนทับ/หาไม่เจอ)

  โซ่ความยาวตามอาวุธ:  "v.mb_hold_scythe ? 1.2 : (v.mb_hold_spear ? 0.5 : (<สูตรเดิม>))"
      set_hold_len(expr, "v.mb_hold_spear", 0.5)  -> แก้เลขของหอกถ้ามีอยู่แล้ว / ไม่มี = เติมหน้าสุด
  โซ่ความยาวท่าสกิล:   "v.mb_skill_cur == 1.0 ? 1.25 : (v.mb_skill_cur == 2.0 ? 1.9 : (... (0.0)))"
      set_skill_lens(expr, {13: 2.1, 14: 3.0})    -> แก้/เติมเลขสกิล เรียงตามเลข (ที่ไม่ได้ส่งมาคงเดิม)
"""
import re

_HOLD = re.compile(r"^(v\.mb_hold_\w+) \? ([0-9.]+) : \((.*)\)$", re.S)
_SKILL = re.compile(r"^v\.mb_skill_cur == (\d+)\.0 \? ([0-9.]+) : (.*)$", re.S)


def _strip(expr):
    expr = expr.strip()
    while expr.startswith("(") and expr.endswith(")") and _balanced(expr[1:-1]):
        expr = expr[1:-1].strip()
    return expr


def _balanced(s):
    d = 0
    for c in s:
        if c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d < 0:
                return False
    return d == 0


def fmt(x):
    return f"{float(x):g}"


def split_hold(expr):
    """'A ? 1 : (B ? 2 : (REST))' -> ([(A, '1'), (B, '2')], 'REST')  — เฉพาะเงื่อนไข v.mb_hold_* ที่อยู่หัวโซ่"""
    pairs, rest = [], expr.strip()
    while True:
        m = _HOLD.match(rest)
        if not m:
            return pairs, rest
        pairs.append((m.group(1), m.group(2)))
        rest = m.group(3)


def join_hold(pairs, rest):
    out = rest
    for var, val in reversed(pairs):
        out = f"{var} ? {val} : ({out})"
    return out


def set_hold_len(expr, var, value):
    """แก้/เติม "var ? value" ที่หัวโซ่ (คงลำดับของที่มีอยู่) — คืน (expr ใหม่, เปลี่ยนไหม)"""
    pairs, rest = split_hold(expr)
    v = fmt(value)
    for i, (k, old) in enumerate(pairs):
        if k == var:
            if abs(float(old) - float(value)) < 1e-9:
                return expr, False
            pairs[i] = (k, v)
            return join_hold(pairs, rest), True
    return join_hold([(var, v)] + pairs, rest), True


def get_hold_len(expr, var):
    pairs, _rest = split_hold(expr)
    return next((float(v) for k, v in pairs if k == var), None)


def split_skill(expr):
    """โซ่สกิล -> ({เลข: 'ค่า'}, ลำดับเลข, ปลายโซ่)"""
    vals, order, rest = {}, [], _strip(expr)
    while True:
        m = _SKILL.match(rest)
        if not m:
            return vals, order, rest
        n = int(m.group(1))
        vals[n] = m.group(2)
        order.append(n)
        rest = _strip(m.group(3))


def set_skill_lens(expr, mapping):
    """เติม/แก้ความยาวท่าสกิลตามเลข — คืน (expr ใหม่, เปลี่ยนไหม) / หน้าตาเดียวกับของเดิม (เลขแรกไม่มีวงเล็บ)"""
    vals, order, rest = split_skill(expr)
    if not order:
        raise SystemExit("✘ ac_chain: อ่านโซ่ความยาวท่าสกิลไม่ออก")
    changed = False
    for n, L in mapping.items():
        v = fmt(L)
        if vals.get(n) is None or abs(float(vals[n]) - float(L)) > 1e-9:
            vals[n] = v
            changed = True
    if not changed:
        return expr, False
    out = rest                       # ปลายโซ่ (ปกติ 0.0) — แต่ละชั้นครอบวงเล็บเอง / หัวโซ่ไม่มีวงเล็บครอบ (เหมือนของเดิม)
    for n in sorted(vals, reverse=True):
        out = f"v.mb_skill_cur == {n}.0 ? {vals[n]} : ({out})"
    return out, True


def drop_skill_lens(expr, numbers):
    """ถอดเลขท่าสกิลออกจากโซ่ (5 ต.ค. เคียวไม่มีสกิล) — คืน (expr ใหม่, เปลี่ยนไหม)"""
    vals, order, rest = split_skill(expr)
    gone = [n for n in numbers if n in vals]
    if not gone:
        return expr, False
    for n in gone:
        vals.pop(n)
    out = rest
    for n in sorted(vals, reverse=True):
        out = f"v.mb_skill_cur == {n}.0 ? {vals[n]} : ({out})"
    return out, True


def skill_len_line(text):
    """บรรทัด "v.mb_len = v.mb_skill_cur == ..." ใน state skill (ต้องมีบรรทัดเดียวในไฟล์)"""
    found = re.findall(r'"v\.mb_len = (v\.mb_skill_cur == [^"]*);"', text)
    if len(found) != 1:
        raise SystemExit(f"✘ ac_chain: หาบรรทัดความยาวท่าสกิลเจอ {len(found)} บรรทัด (ต้อง 1)")
    return found[0]


def patch_skill_lens(text, mapping):
    """ทั้งไฟล์ ac -> แก้โซ่ความยาวท่าสกิล — คืน (text, เปลี่ยนไหม)"""
    old = skill_len_line(text)
    new, ch = set_skill_lens(old, mapping)
    if not ch:
        return text, False
    return text.replace(f'"v.mb_len = {old};"', f'"v.mb_len = {new};"'), True


if __name__ == "__main__":       # ทดสอบตัวเอง
    e = "v.mb_skill_cur == 1.0 ? 1.25 : (v.mb_skill_cur == 2.0 ? 1.9 : (v.mb_skill_cur == 12.0 ? 4.3 : (0.0)))"
    a, _ = set_skill_lens(e, {12: 4.3})
    assert a == e, a
    b, _ = set_skill_lens(e, {13: 2.1, 2: 2.0})
    assert b == "v.mb_skill_cur == 1.0 ? 1.25 : (v.mb_skill_cur == 2.0 ? 2 : (v.mb_skill_cur == 12.0 ? 4.3 : (v.mb_skill_cur == 13.0 ? 2.1 : (0.0))))", b
    h = "v.mb_hold_spear ? 0.5 : (v.mb_hold_axe ? 0.8 : (v.mb_hold_sword ? (v.mb_blend >= 0.5 ? 0.5 : 0.6) : 0.3))"
    c, _ = set_hold_len(h, "v.mb_hold_scythe", 1.2)
    assert c.startswith("v.mb_hold_scythe ? 1.2 : (v.mb_hold_spear ? 0.5 : (v.mb_hold_axe ? 0.8 :"), c
    d, ch = set_hold_len(c, "v.mb_hold_spear", 0.5)
    assert d == c and not ch
    f2, ch = set_hold_len(c, "v.mb_hold_spear", 0.7)
    assert "v.mb_hold_spear ? 0.7" in f2 and f2.startswith("v.mb_hold_scythe ? 1.2"), f2
    g, ch = drop_skill_lens(b, (13, 16))
    assert ch and g == "v.mb_skill_cur == 1.0 ? 1.25 : (v.mb_skill_cur == 2.0 ? 2 : (v.mb_skill_cur == 12.0 ? 4.3 : (0.0)))", g
    assert drop_skill_lens(g, (16,)) == (g, False)
    print("ac_chain ok")

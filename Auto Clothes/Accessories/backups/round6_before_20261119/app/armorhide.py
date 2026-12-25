"""armorhide.py — 🛡 accessories อยู่ "ข้างใน" เกราะ: ใส่เกราะทับส่วนไหน ชิ้นตรงนั้นหายไป (ไม่โผล่ทับเกราะ)
================================================================
 ผู้ใช้ 19 พ.ย. 2026: "เวลาใส่เกราะ accessories มันต้องอยู่ข้างใน เกราะ เพราะฉะนั้นจะไม่เห็น accessories"
   (ในเกม: ใส่เกราะอกทอง อกเปลี่ยนเป็นลายเกราะแล้ว แต่โบว์/สร้อย/ริบบิ้นยังวาดทับเกราะ)
 วิธี: render controller ของชิ้นนั้นใส่ "part_visibility" — group ที่อยู่บนตัว/แขน หายตอนใส่เกราะอก,
       บนขา หายตอนใส่กางเกงเกราะ, บนหัว หายตอนใส่หมวกเกราะ
   เกราะ = เกราะของเกม (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง กระดองเต่า) + เกราะแอดออนอื่นที่ใส่ใน skin_follow_items
   (ใช้ตัวเช็คเดียวกับที่อกเปลี่ยนเป็นลายเกราะ: armorfollow.index_expr — ไอเทมในแอดออนนี้ที่ใส่ช่องเกราะไม่นับเป็นเกราะ)
 ตั้งทีละชิ้น "hide_under_armor": "auto" (ค่าเริ่มต้น) / "hide" (ซ่อนทุก group) / "show" (แสดงเสมอ)
   auto = ซ่อน accessories · ไม่ซ่อน ผม / ผ้าคลุม / ปีก / หาง / หู / เขา / ออร่า (ของที่โผล่นอกเกราะได้ตามปกติ)
"""
import re

import armorfollow as AF
from neckfollow import HAIR_RE

MODES = ("auto", "hide", "show")
SHOW_RE = re.compile(r"cape|cloak|(?<![a-z])wings?|(?<![a-z])tails?|halo|(?<![a-z])aura|(?<![a-z])ears?(?![a-z])|"
                     r"(?<![a-z])horns?|antenna|ผ้าคลุม|ปีก|หาง|หู|เขา|ออร่า|รัศมี", re.I)
# ของประดับบนหัวที่ชื่อมีคำว่า hair (เช่น hair_bow / กิ๊บผม) = accessories -> ซ่อนใต้หมวกเกราะ
ACC_RE = re.compile(r"bow|ribbon|clip|pin|band|flower|crown|tiara|ornament|โบว์|ริบบิ้น|กิ๊บ|ดอกไม้|มงกุฎ|ที่คาด", re.I)
STD = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}


def var(g):
    return f"v.aw_hd_{g}"


def visible(g):
    """molang: group นี้ยังมองเห็นไหม (ไม่ได้ใส่เกราะทับส่วนนี้)"""
    return f"{var(g)} == 0"


def pre_lines(groups, ext=None):
    """pre_animation: เลขเกราะที่ใส่ทับแต่ละส่วน (0 = ไม่ได้ใส่) — ตัวเดียวกับที่อกใช้เปลี่ยนเป็นลายเกราะ"""
    return [f"{var(g)} = {AF.index_expr(g, ext)};" for g in sorted(groups)]


def _region(b, by):
    """ส่วนของตัวที่ bone นี้ติดอยู่ (head/body/... ตัวแรกที่เจอเมื่อไล่ขึ้นไปหาแม่)"""
    n = 0
    while b is not None and n < 64:
        if b["name"] in AF.PART_GROUP:
            return b["name"]
        b = by.get(b.get("parent"))
        n += 1
    return None


def _label(bones, root, orig_of):
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    out, stack = [], [root]
    while stack and len(out) < 12:
        n = stack.pop()
        out.append(orig_of(n) or n)
        stack.extend(k for k in kids.get(n, []) if k not in STD)
    return " ".join(out)


def _subtree(bones, root):
    """ลูกหลานทุกชั้นของ root (ไม่รวมตัวเอง ไม่รวม bone ของตัวผู้เล่น)
    ผู้ใช้ 19 พ.ย. 2026: ใส่เกราะทองแดงแล้วริบบิ้นยังทะลุ — ซ่อนแค่ group ราก แต่ลูกบาศก์อยู่ในปล้องลูก (ribbon_l1..l5)
    part_visibility ของ Bedrock ซ่อนเฉพาะ bone ที่ระบุ ไม่ส่งต่อให้ลูก (โค้ดตู้เสื้อผ้าชนะก็ระบุทุก bone แบบนี้)"""
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    out, stack = [], list(kids.get(root, []))
    while stack:
        n = stack.pop()
        if n in STD or n in out:
            continue
        out.append(n)
        stack.extend(kids.get(n, []))
    return out


def plan(bones, mode="auto", orig_of=lambda n: n, keep_all=False):
    """-> ({ชื่อ bone ที่ซ่อน: กลุ่มเกราะ "head"/"chest"/"legs"}, [ชื่อใน Blockbench ที่ซ่อน])
    keep_all = หมวดที่ปกติอยู่นอกเกราะ (เช่นตู้เสื้อผ้า หมวดหลัง ผ้าคลุม/ปีก) — auto = ไม่ซ่อนอะไร"""
    if mode == "show" or (mode == "auto" and keep_all):
        return {}, []
    by = {b["name"]: b for b in bones}
    out, shown = {}, []
    for b in bones:
        if b["name"] in STD or b.get("parent") not in STD:
            continue                                     # เฉพาะ group ชั้นแรกใต้ส่วนของตัว
        has = b.get("cubes") or (b.get("poly_mesh") or {}).get("polys") or any(
            x.get("parent") == b["name"] for x in bones)
        if not has:
            continue
        part = _region(b, by)
        g = AF.PART_GROUP.get(part)
        if not g:
            continue
        if mode == "auto":
            lab = _label(bones, b["name"], orig_of)
            if SHOW_RE.search(lab) or (part == "head" and HAIR_RE.search(lab) and not ACC_RE.search(lab)):
                continue
        out[b["name"]] = g
        shown.append(orig_of(b["name"]) or b["name"])
        for d in _subtree(bones, b["name"]):                 # ปล้องริบบิ้น/โซ่ผมที่อยู่ข้างใน group นี้
            out.setdefault(d, g)
    # ชิ้นที่ติด bone ของตัวตรง ๆ (ไม่มี group): ซ่อน bone นั้นได้เฉพาะตอนไม่มี bone ของตัวอยู่ข้างใน (ไม่งั้นหายทั้งตัว)
    for b in bones:
        if b["name"] not in AF.PART_GROUP or not (b.get("cubes") or (b.get("poly_mesh") or {}).get("polys")):
            continue
        kids = [x for x in bones if x.get("parent") == b["name"]]
        if any(k["name"] in STD for k in kids) or any(k["name"] not in out for k in kids):
            continue
        if mode == "auto" and SHOW_RE.search(orig_of(b["name"]) or ""):
            continue
        g = AF.PART_GROUP[b["name"]]
        out[b["name"]] = g
        for d in _subtree(bones, b["name"]):
            out[d] = g
        shown.append(orig_of(b["name"]) or b["name"])
    return out, shown

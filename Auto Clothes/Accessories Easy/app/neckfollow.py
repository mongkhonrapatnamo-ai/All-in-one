"""neckfollow.py — 🧣 ชิ้นที่ห้อยจากหัวลงมาบนตัว (ผ้าพันคอ / ริบบิ้นยาว / ปกเสื้อ / สร้อย) ให้ "ตามตัว" แทน "ตามหัว"
================================================================
 ผู้ใช้ 19 พ.ย. 2026: "ตรงผ้าพันคอในเกมมันไปกับหัว" — ชิ้นที่อยู่ใน group หัว (head) หันตามหัวในเกม
   ผ้าพันคอ/ริบบิ้นที่ห้อยลงมาถึงอก เลยแกว่งไปมาทะลุตัวเวลาหันหน้า
 วิธีแก้: group ชั้นแรกใต้ head ที่ "ห้อยลงมาใต้คอ" -> ย้ายไปอยู่ใต้ body (ตำแหน่งเดิมเป๊ะ ตอนยืนตรงเหมือนเดิมทุกอย่าง)
   ตั้งได้ทีละชิ้น "neck_follow": "auto" (ค่าเริ่มต้น) / "body" (ห้อยใต้คอทุกชิ้น = ตามตัว) / "head" (แบบเดิม)
   auto = ย้ายเฉพาะชิ้นที่ชื่อเหมือนของที่คอ (scarf / ribbon / collar / necklace / tie / ผ้า / คอ / ริบบิ้น / สร้อย ...)
          ผม (hair / ผม / bang / braid ...) ยังตามหัวเหมือนเดิม — ผมยาวหันตามหัวเป็นเรื่องปกติ
 ไม่แตะไฟล์ Blockbench · ทำตอนสร้างแอดออน (ไอเทม + ชุดในตู้)
"""
import re

import armorfollow as AF

MODES = ("auto", "body", "head")
NECK_Y = 24.0              # คอ/ไหล่ (ใต้นี้ = บนตัว)
HANG_MIN = 2.0             # ต้องห้อยต่ำกว่าคออย่างน้อยเท่านี้ ถึงนับว่า "ห้อยลงมาบนตัว"
NECK_RE = re.compile(r"scarf|muffler|shawl|stole|collar|neck|choker|tie|ribbon|cravat|ascot|bandana|kerchief|lanyard|"
                     r"pendant|ผ้า|คอ|ริบบิ้น|ริบบอน|สร้อย|โบว์ห้อย", re.I)
HAIR_RE = re.compile(r"hair|ผม|bang|fringe|braid|ponytail|twintail|pigtail|lock|tress|เปีย|หางม้า|จุก", re.I)
STD = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}


def _points(names, by):
    pts = []
    for n in names:
        b = by[n]
        for c in b.get("cubes") or []:
            pts += [AF._world(p, b, by) for p in AF._cube_corners(c)]
        pm = b.get("poly_mesh") or {}
        pts += [AF._world(p, b, by) for p in pm.get("positions") or []]
    return pts


def _descendants(bones, root):
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    out, stack = [], [root]
    while stack:
        n = stack.pop()
        if n in out:
            continue
        out.append(n)
        stack.extend(k for k in kids.get(n, []) if k not in STD)
    return out


def hanging(bones, orig_of=lambda n: n):
    """group ชั้นแรกใต้ head ที่ห้อยลงมาใต้คอ -> [(ชื่อ, ชื่อใน Blockbench, ห้อยต่ำสุด y, ชนิด "neck"/"hair"/"other")]"""
    by = {b["name"]: b for b in bones}
    head = by.get("head")
    if not head:
        return []
    out = []
    for b in bones:
        if b.get("parent") != "head" or b["name"] in STD:
            continue
        names = _descendants(bones, b["name"])
        pts = _points(names, by)
        if not pts:
            continue
        low = min(p[1] for p in pts)
        below = sum(1 for p in pts if p[1] < NECK_Y) / len(pts)
        if low > NECK_Y - HANG_MIN or below < 0.5:
            continue
        label = " ".join(orig_of(n) or n for n in names[:6])
        kind = "neck" if NECK_RE.search(label) else "hair" if HAIR_RE.search(label) else "other"
        out.append((b["name"], orig_of(b["name"]) or b["name"], round(low, 2), kind))
    return out


def apply(bones, mode="auto", orig_of=lambda n: n):
    """ย้าย group ที่ห้อยจากหัวไปอยู่ใต้ body ตาม mode (แก้ bones ในที่) -> (ชื่อที่ย้าย, ชื่อใน Blockbench ที่ย้าย, ข้อความ)
    หัวที่หมุนไว้ใน Blockbench (rotation ของ bone head) -> ไม่ย้าย (ตำแหน่งจะเปลี่ยน)"""
    if mode not in ("auto", "body"):
        return [], [], None
    by = {b["name"]: b for b in bones}
    head = by.get("head")
    if not head or any(abs(a) > 1e-9 for a in (head.get("rotation") or [0, 0, 0])):
        return [], [], None
    cands = hanging(bones, orig_of)
    pick = [c for c in cands if mode == "body" or c[3] == "neck"]
    if not pick:
        return [], [], None
    if "body" not in by:
        bones.insert(0, {"name": "body", "pivot": [0.0, 24.0, 0.0]})
    for name, *_ in pick:
        by[name]["parent"] = "body"
    moved = [c[0] for c in pick]
    shown = [c[1] for c in pick]
    msg = ("🧣 ชิ้นที่ห้อยจากหัวลงมาบนตัว ให้ตามตัว (ไม่หันตามหัว): " + ", ".join(shown)
           + " — เปลี่ยนได้ที่ \"ส่วนที่ห้อยจากหัว\" (ตามหัว / ตามตัว)")
    return moved, shown, msg

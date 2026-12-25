"""
hideparts.py — ซ่อนส่วนของตัวผู้เล่นตอนใส่ของ (เช่น ใส่หัวกระต่าย -> หัวจริงหายไป / ถอด -> กลับมาเหมือนเดิม)
================================================================
  ใช้ได้ 2 ทาง:
    - หมวก/เสื้อ/กางเกง/รองเท้า (.item.json):  "hide_parts": ["head"]
        ไอเทมจะได้ tag <namespace>:hide_head -> ตัวผู้เล่นเช็คว่าช่องเกราะมีของที่มี tag นี้ไหม
    - ตู้เสื้อผ้า (.wardrobe.json):  "hide_parts": ["head"]  -> เช็คว่ากำลังใส่ชุดนั้นอยู่ไหม
  วิธีที่เกมทำ: แก้ตัวควบคุมการวาดผู้เล่น (controller.render.player.third_person) เพิ่ม part_visibility
  เงื่อนไขเช็คจากของที่ใส่อยู่ทุกเฟรม -> ถอดแล้วกลับมาเองแน่นอน (ไม่มีค่าค้าง)
"""
import copy

# ส่วนที่ซ่อนได้ -> (ชื่อไทย, bone ของตัวผู้เล่น: ชั้นใน + ชั้นนอก + ชิ้นแต่งตัวจาก Character Creator / Marketplace
#   เช่นหน้ากาก/หมวกของ persona อยู่ใน bone "helmet" — ไม่ซ่อนด้วย จะโผล่ทับหน้าโมเดล)
PARTS = {
    "head": ("หัว", ["head", "hat", "helmet"]),
    "body": ("ตัว", ["body", "jacket", "bodyArmor", "belt"]),
    "arms": ("แขน", ["rightArm", "leftArm", "rightSleeve", "leftSleeve", "rightArmArmor", "leftArmArmor"]),
    "legs": ("ขา", ["rightLeg", "leftLeg", "rightPants", "leftPants", "rightLegging", "leftLegging",
                    "rightBoot", "leftBoot", "rightSock", "leftSock"]),
}


def clean(raw, warns=None, where="hide_parts"):
    """["head", "arms"] -> รายการที่ใช้ได้ (ชื่อผิด = ข้าม + เตือน)"""
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        if warns is not None:
            warns.append(f'{where} ต้องเป็นรายการ เช่น ["head"]')
        return []
    out = []
    for p in raw:
        if p in PARTS and p not in out:
            out.append(p)
        elif warns is not None:
            warns.append(f"{where}: ไม่รู้จัก '{p}' (ใช้ได้: {', '.join(PARTS)})")
    return out


def tag(ns, part):
    return f"{ns}:hide_{part}"


def item_condition(ns, part, slots):
    """เงื่อนไข molang: ช่องเกราะช่องไหนก็ได้มีของที่ต้องซ่อน part นี้"""
    t = tag(ns, part)
    return " || ".join(f"q.equipped_item_any_tag('{s}', '{t}')" for s in sorted(slots))


def _visibility(rc, conds, first_person):
    """เพิ่ม part_visibility ท้ายรายการ (ตัวหลังชนะตัวหน้า)"""
    pv = rc.setdefault("part_visibility", [{"*": True}])
    if first_person:
        # มุมบุคคลที่ 1: ไม่ซ่อนอะไร — เกมไม่วาดแขนของโมเดลชุดในมุมนี้
        # ถ้าซ่อนแขนจริงด้วย มือจะหายไปทั้งมือ (ทดสอบในเกมแล้ว) -> มุม 1 เห็นแขนของสกินตามปกติ
        return rc
    # เงื่อนไขเดิมของเกมต่อ bone (เช่น helmet = variable.helmet_layer_visible = ซ่อนชั้นนอกตอนใส่หมวกเกราะ)
    #   ต้อง "และ" ไว้ด้วย — ถ้าใส่แค่ของเรา ตัวหลังชนะ เงื่อนไขของเกมหาย ชั้นนอกสกินโผล่ทะลุเกราะ
    old = {}
    for e in pv:
        if isinstance(e, dict):
            for k, v in e.items():
                if k != "*":
                    old[k] = v
    for part, cond in conds.items():
        for bone in PARTS[part][1]:
            prev = old.get(bone)
            if isinstance(prev, bool):
                prev = None if prev else "0"
            if prev is None or prev == "true":
                pv.append({bone: f"!({cond})"})
            else:
                pv.append({bone: f"({prev}) && !({cond})"})
    return rc


def apply(rc, conds, first_person=False):
    """ใส่การซ่อนให้ตัวควบคุมการวาดที่ก๊อปมาแล้ว (ใช้กับสกิน HD ของตู้เสื้อผ้าด้วย)"""
    return _visibility(rc, conds, first_person) if conds else rc


def override(van_rcs, conds):
    """ไฟล์ render_controllers/player.render_controllers.json ที่ทับของเกม (เฉพาะมุม 3 — มุม 1 ใช้ของเกมตามเดิม)"""
    out = {}
    src = van_rcs.get("controller.render.player.third_person")
    if src:
        out["controller.render.player.third_person"] = _visibility(copy.deepcopy(src), conds, False)
    return {"format_version": "1.8.0", "render_controllers": out}


def merge(a, b):
    """รวมเงื่อนไข {part: cond} จากไอเทม + ตู้เสื้อผ้า"""
    out = dict(a)
    for k, v in b.items():
        out[k] = f"({out[k]}) || ({v})" if k in out else v
    return out

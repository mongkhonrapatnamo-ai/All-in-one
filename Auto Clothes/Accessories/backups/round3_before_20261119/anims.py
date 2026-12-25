"""
anims.py — จัดอนิเมชั่นจาก Blockbench ให้ใช้กับโมเดลที่ซ่อมแล้ว
================================================================
  [1] load_animations()  อ่านไฟล์ *.animation.json (มีหลายอนิเมชั่นในไฟล์เดียวได้)
  [2] fix_animations()   - ตั้งชื่อใหม่ไม่ให้ชนกับแอดออนอื่น: animation.<namespace>.<ไอเทม>.<ชื่อ>
                         - เปลี่ยนชื่อ bone ให้ตรงกับโมเดลที่ซ่อมแล้ว
                         - bone ที่ไม่มีในโมเดล -> ตัดทิ้ง (ไม่งั้นเกมขึ้น error)
                         - ตรวจ keyframe ที่เขียนผิด
  [3] mirror_animation() กลับซ้าย-ขวา (ใช้กับโมเดลที่กลับด้าน)
  [4] adjust_animation() ท่าปรับตำแหน่งมุมบุคคลที่ 1/3 จาก *.item.json
"""
import copy
import re

from common import load_jsonc, safe_name
from geometry import MIRROR_NAME

KEEP_KEYS = ("loop", "animation_length", "anim_time_update", "blend_weight", "override_previous_animation",
             "start_delay", "loop_delay")
CHANNELS = ("rotation", "position", "scale")


def merge_model_anims(file_raw, model_raw, report):
    """อนิเมชั่นจากไฟล์ .animation.json + อนิเมชั่นที่ฝังใน .bbmodel -> รายการเดียว
    ชื่อซ้ำกัน = ใช้ของไฟล์ .animation.json (มักเป็นอันที่ export ใหม่กว่า) — เดิมใส่ทั้งคู่ เล่นทับกันในเกม ผมกระตุก"""
    names = {str(n) for n, _ in file_raw}
    same = [n for n, _ in model_raw if str(n) in names]
    if same:
        report.append({"level": "fix", "msg": "อนิเมชั่นชื่อซ้ำกันระหว่างไฟล์ .animation.json กับใน .bbmodel: "
                                              + ", ".join(same) + " -> ใช้ของไฟล์ .animation.json (ไม่เล่นทับกัน)"})
    return list(file_raw) + [(n, a) for n, a in model_raw if str(n) not in names]


def load_animations(paths):
    """คืน (list ของ (ชื่อเดิม, dict อนิเมชั่น), report)"""
    out, report = [], []
    for p in paths:
        try:
            data = load_jsonc(p)
        except ValueError as e:
            report.append({"level": "error", "msg": f"อ่านไฟล์อนิเมชั่นไม่ได้: {e}"})
            continue
        anims = data.get("animations") if isinstance(data, dict) else None
        if not isinstance(anims, dict) or not anims:
            report.append({"level": "warn", "msg": f"{p.name}: ไม่มีอนิเมชั่นในไฟล์"})
            continue
        for name, a in anims.items():
            if isinstance(a, dict):
                out.append((str(name), a))
            else:
                report.append({"level": "warn", "msg": f"{p.name}: อนิเมชั่น '{name}' เสีย — ข้ามไป"})
    return out, report


def short_name(full):
    """'animation.ldel' -> 'ldel' / 'animation.model.walk' -> 'walk'"""
    s = str(full)
    if s.lower().startswith("animation."):
        s = s[len("animation."):]
    s = s.split(".")[-1] if s else s
    return safe_name(s, "anim")


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _ok_value(v):
    """ค่าใน keyframe: เลข / ข้อความ molang / [x,y,z]"""
    if _is_num(v) or (isinstance(v, str) and v.strip()):
        return True
    return isinstance(v, list) and 1 <= len(v) <= 3 and all(_is_num(x) or isinstance(x, str) for x in v)


def _fix_channel(ch, where, report):
    """คืน channel ที่ใช้ได้ หรือ None"""
    if _ok_value(ch):
        return ch
    if not isinstance(ch, dict):
        report.append({"level": "fix", "msg": f"{where}: ข้อมูลเสีย — ตัดทิ้ง"})
        return None
    out = {}
    for t, kf in ch.items():
        try:
            tf = float(t)
        except (TypeError, ValueError):
            report.append({"level": "fix", "msg": f"{where}: เวลา '{t}' ไม่ใช่ตัวเลข — ตัด keyframe ทิ้ง"})
            continue
        if tf < 0:
            report.append({"level": "fix", "msg": f"{where}: เวลาติดลบ '{t}' — ตัดทิ้ง"})
            continue
        if _ok_value(kf):
            out[t] = kf
        elif isinstance(kf, dict) and any(_ok_value(kf.get(k)) for k in ("pre", "post")):
            nk = {k: kf[k] for k in ("pre", "post") if _ok_value(kf.get(k))}
            if kf.get("lerp_mode") in ("linear", "catmullrom", "step"):
                nk["lerp_mode"] = kf["lerp_mode"]
            out[t] = nk
        else:
            report.append({"level": "fix", "msg": f"{where}: keyframe เวลา {t} เสีย — ตัดทิ้ง"})
    # เรียงตามเวลา: Blockbench เก็บ keyframe ตามลำดับที่สร้าง (เช่น 0,1,2,3,6,5.4,4.25) แต่เล่นเรียงเวลาเอง
    #   ในเกมอ่านตามลำดับในไฟล์ -> ถึงวิที่ 6 ก่อนแล้วข้ามส่วนที่เหลือ อนิเมชั่นดูไม่วนลูป (เจอในโมเดลหัวผมชมพู)
    srt = dict(sorted(out.items(), key=lambda kv: float(kv[0])))
    if list(srt) != list(out):
        report.append({"level": "_sorted", "msg": where})
    return srt or None


def fix_animations(raw, name_map, valid_bones, ns, item_id):
    """raw = [(ชื่อเดิม, anim)] -> (dict {short: (full_id, anim)}, report)"""
    report = []
    result = {}
    valid_lower = {b.lower(): b for b in valid_bones}
    for orig, a in raw:
        short = short_name(orig)
        base, n = short, 2
        while short in result:
            short = f"{base}_{n}"
            n += 1
        full = f"animation.{ns}.{item_id}.{short}"
        na = {k: a[k] for k in KEEP_KEYS if k in a}
        if "loop" in na and na["loop"] not in (True, False, "hold_on_last_frame"):
            na["loop"] = bool(na["loop"])
        if "animation_length" in na and not _is_num(na["animation_length"]):
            report.append({"level": "fix", "msg": f"อนิเมชั่น '{orig}': animation_length เสีย — ตัดทิ้ง"})
            na.pop("animation_length")
        bones = {}
        dropped = []
        for bname, bd in (a.get("bones") or {}).items():
            new = name_map.get(str(bname).lower())
            if new is None and str(bname).lower() in valid_lower:
                new = valid_lower[str(bname).lower()]
            if new is None or new not in valid_bones:
                dropped.append(str(bname))
                continue
            if not isinstance(bd, dict):
                continue
            nb = {}
            for ch in CHANNELS:
                if ch in bd:
                    fixed = _fix_channel(bd[ch], f"'{orig}' bone '{bname}' {ch}", report)
                    if fixed is not None:
                        nb[ch] = fixed
            if nb:
                bones[new] = nb
        moved = [r for r in report if r["level"] == "_sorted"]
        if moved:
            report[:] = [r for r in report if r["level"] != "_sorted"]
            report.append({"level": "fix", "msg": f"อนิเมชั่น '{orig}': keyframe ไม่ได้เรียงตามเวลา {len(moved)} ช่อง -> เรียงให้แล้ว "
                                                  "(ในเกมอ่านตามลำดับในไฟล์ ถ้าไม่เรียง อนิเมชั่นจะกระตุกหรือดูไม่วนลูป แม้ใน Blockbench จะดูปกติ)"})
        if dropped:
            report.append({"level": "fix", "msg": f"อนิเมชั่น '{orig}': ตัด bone ที่ไม่มีในโมเดลออก: "
                                                  f"{', '.join(dropped[:8])}{' ...' if len(dropped) > 8 else ''}"})
        for k in ("sound_effects", "particle_effects", "timeline"):
            if k in a:
                report.append({"level": "fix", "msg": f"อนิเมชั่น '{orig}': ตัด {k} ออก (ใช้กับไอเทมไม่ได้)"})
        if not bones:
            report.append({"level": "warn", "msg": f"อนิเมชั่น '{orig}' ไม่มี bone ที่ใช้ได้เลย — ไม่ใส่ให้"})
            continue
        na["bones"] = bones
        result[short] = (full, na)
    return result, report


# ─────────────────────────────────────────────────────────────
# [3] กลับซ้าย-ขวา
# ─────────────────────────────────────────────────────────────
def _neg(v):
    if _is_num(v):
        return -v
    if isinstance(v, str):
        return f"-({v})"
    return v


def _mirror_vec(v, ch):
    """rotation: [x, -y, -z]   position: [-x, y, z]   scale: เหมือนเดิม"""
    if ch == "scale":
        return v
    if not isinstance(v, list):
        if ch == "rotation":
            return v            # ค่าเดียว = ทุกแกนเท่ากัน (หายากมาก) ปล่อยไว้
        return v
    v = list(v) + [0] * (3 - len(v))
    if ch == "rotation":
        return [v[0], _neg(v[1]), _neg(v[2])]
    return [_neg(v[0]), v[1], v[2]]


def mirror_animation(anim):
    a = copy.deepcopy(anim)
    bones = {}
    for bname, bd in a.get("bones", {}).items():
        nb = {}
        for ch, val in bd.items():
            if isinstance(val, dict):
                nv = {}
                for t, kf in val.items():
                    if isinstance(kf, dict):
                        nk = dict(kf)
                        for k in ("pre", "post"):
                            if k in nk:
                                nk[k] = _mirror_vec(nk[k], ch)
                        nv[t] = nk
                    else:
                        nv[t] = _mirror_vec(kf, ch)
                nb[ch] = nv
            else:
                nb[ch] = _mirror_vec(val, ch)
        bones[MIRROR_NAME.get(bname, bname)] = nb
    a["bones"] = bones
    return a


# ─────────────────────────────────────────────────────────────
# [4] ท่าปรับตำแหน่ง (first_person / third_person ใน *.item.json)
# ─────────────────────────────────────────────────────────────
def adjust_animation(target_bones, position, rotation):
    """หมุน/เลื่อน bone ราก (ที่ติดกับแขน) ตามค่าที่ตั้ง — คืน None ถ้าเป็น 0 หมด"""
    if not any(position) and not any(rotation):
        return None
    bones = {}
    for b in target_bones:
        d = {}
        if any(rotation):
            d["rotation"] = list(rotation)
        if any(position):
            d["position"] = list(position)
        bones[b] = d
    return {"loop": True, "bones": bones}


# เงื่อนไขเล่นอนิเมชั่น (ค่าใน "animations" ของ *.item.json)
PLAY_MODES = {
    "always": None,
    "walking": "c.owning_entity->q.modified_move_speed > 0.1",
    "idle": "c.owning_entity->q.modified_move_speed <= 0.1",
    "first_person": "c.is_first_person",
    "third_person": "!c.is_first_person",
}


TOGGLE_NAME_RE = re.compile(r"(sleep|close|shut|wink|หลับ|ปิดตา)", re.I)


def default_mode(data, name=""):
    """ค่าเริ่มต้นตอนผู้ใช้ยังไม่ตั้ง: วนซ้ำ = เล่นตลอด / เล่นครั้งเดียวหรือค้างท่าสุดท้าย = ยังไม่เล่น
    (ท่าแบบ open / close / หลับตา / ขมวดคิ้ว ถ้าเล่นพร้อมกันตลอดจะค้างท่าสุดท้าย เช่นหลับตาค้าง)
    ท่าวนซ้ำที่ชื่อแบบ sleep / close (ท่าเปิด-ปิดของ Figura เช่น Plateen) ก็ยังไม่เล่น — ไม่งั้นหลับตาค้างตลอด"""
    if (data or {}).get("loop") is not True:
        return "never"
    return "never" if TOGGLE_NAME_RE.search(short_name(name or "")) else "always"


def play_condition(mode):
    """คืน (ใช้ไหม, เงื่อนไข molang หรือ None)"""
    m = (mode or "always").strip()
    if m.lower() == "never":
        return False, None
    if m.lower() in PLAY_MODES:
        return True, PLAY_MODES[m.lower()]
    # molang ที่ผู้ใช้เขียนเอง: กันเครื่องหมายที่ทำให้ไฟล์ JSON/สคริปต์พัง
    if re.search(r"[\"\\{}]", m):
        return True, None
    return True, m

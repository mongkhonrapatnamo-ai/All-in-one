# -*- coding: utf-8 -*-
"""
patch_bow_aim.py — ธนู: ง้างแล้วเดินได้ + ย่อระหว่างง้างไม่กลายเป็นสกิล  (19 ต.ค. 2026)
  ผู้ใช้: "เวลามันง้างค้าง อยากให้ขามันเดินไม่ค้างด้วย" + "เวลาย่อแล้วง้างค้าง ... มันจะเป็นการใช้สกิล เปลี่ยนกดย่อแล้วใช้สกิลนั้นได้ไหม"

  3) (19 ต.ค. ดึก) ผู้ใช้: "จะทำอนิเมชั่นส่วนเวลาย่อแล้วง้างยิง กับเดินแล้วง้างยิง ตรงนี้ทำมาใส่ให้หน่อย"
     -> ช่องท่า Bow-Aim-Crouch (ย่อง้าง ตั้งต้น = สำเนา Walk) + ใส่ Walk / Crouch ลง rig ให้ทำท่าเอง (patch_rig) / เลเยอร์แขน: ยืน / เดิน / ย่อ
     anim_time_update ของ 3 ท่าเติมคืนทุกครั้งที่รัน (Save All ลบ) — แก้ท่าใน rig แล้ว Save All แล้วรันไฟล์นี้ซ้ำได้ (ไม่ทับท่าที่ผู้ใช้ทำ)
  1) ขาค้าง: Bow-Aim (ผู้ใช้แก้ใน Blockbench) คีย์ PRoot (หันทั้งตัว 20 -> -52.5) + ขา 4 ท่อน และเป็น override -> ทับท่าเดิน
     -> คลิปใหม่ Bow-Aim-Walk = Bow-Aim ตัด PRoot / ขาออก แล้วเอามุม PRoot ไปคูณเข้า PBody1 + PHead
        (ลูกของโครงใต้ PRoot ที่ยังเหลือ — แขน/ธนูอยู่ใต้ PBody2) -> ตัวบน แขน ธนู ลูก อยู่ที่เดิมทุกเฟรม (ตรวจด้วย FK)
     เลเยอร์แขน hold_bw: ยืนนิ่ง = Bow-Aim (ท่ายืนของผู้ใช้) / เดิน วิ่ง ย่อ ลอย ขี่ ว่าย = Bow-Aim-Walk (ขาจากท่าเดิน)
        weight 0/1 แบบเดียวกับ sleeping / swimming ของเกม (weight 0 = ไม่เล่น) — v.mb_bw_mv ใน pre_animation
     เวลาในคลิปทั้งสองผูกกับเวลาเริ่มง้าง (anim_time_update = q.life_time - v.mb_sh) สลับกลางทางไม่เริ่มง้างใหม่
     เขียนเพิ่มใน Bow-EpicFight.animation.json อย่างเดียว — ไม่ใส่ rig (rig มีงานผู้ใช้ที่ยังไม่ Save All: Bow-Aim-End / Skill-Bow-1)
        Save All ของ Blockbench ไม่ลบคลิปที่ไม่อยู่ใน rig (เคยเช็ก 1 ต.ค. ไฟล์สกิลรวม) แต่จะเขียน Bow-Aim ทับ -> anim_time_update ของ Bow-Aim หาย
        (แค่กรณีเริ่มเดินกลางจังหวะง้างแล้วหยุด ท่ายืนจะง้างต่อจากจุดเดิม) — รันไฟล์นี้ซ้ำหลัง Save All ได้
     มี Bow-Aim-Walk แล้ว = ไม่ทับ (ผู้ใช้อาจแก้) / --force = ทำใหม่จาก Bow-Aim ล่าสุดในไฟล์
  2) ย่อ: (19 ต.ค. ดึก) ผู้ใช้: "เวลาย่อแล้วง้างยิงได้ แล้วก็สกิล 2 ก็เปลี่ยนเป็น ย่อแล้วกระโดดแทน จะได้ไม่ทับกัน"
     BP mb_input: bw_2 = ย่อ + กระโดด (เดิม ย่อ + กดค้าง) / state bw_draw = กดค้าง (ย่อก็ได้) อยู่จนปล่อย ระหว่างง้างไม่เข้าสกิล
     RP: v.mb_bow_aim ไม่เช็กย่อแล้ว (รุ่นกลาง v.mb_bw_ds "ย่อก่อนกดค้าง = สกิล 2" เลิกใช้ — swap() แทนให้ทั้งรุ่นเดิม/รุ่นกลาง)
     สคริปต์ bow.js แก้ตาม (ย่ออยู่ก็ง้างยิงได้) / lore สกิล 2 = Sneak + Jump
  4) (21 ต.ค.) ผู้ใช้: "ในธนู ที่เป็น ย่อ เดิน ย่อ-เดิน อะ ผมต้องทำแบบ start end เหมือนที่เคยทำมา"
     (ผู้ใช้ทำช่องท่าใน rig แล้ว: Bow-Aim-Walk-Start/-End, Bow-Aim-Crouch(-Start/-End), Bow-Aim-Crouch-Walk(-Start/-End) — ตั้งต้น = สำเนา Walk)
     -> เลเยอร์แขน (patch_arm — บล็อก >>> bow aim ใน mb_arm_layer.ac.json สร้างใหม่ทุกครั้งที่รัน):
        hold_bw = ช่วงง้าง (ยังไม่สุด = ความยาว Bow-Aim) สลับท่าทันทีตามท่าตัว (ยืน / เดิน / ย่อ / ย่อเดิน) เวลาผูกกับตอนเริ่มง้าง
        ง้างสุดแล้ว -> bw_stand / bw_walk / bw_crouch / bw_cwalk + ท่าเปลี่ยน (Start/End) ตามลำดับเดียวกับท่าเดินของตัว (mb_player_body):
          ยืน -> เดิน = Walk-Start / เดิน -> ยืน = Walk-End / ยืน -> ย่อ = Crouch-Start / ย่อ -> ยืน = Crouch-End
          ย่อ -> ย่อเดิน = Crouch-Walk-Start / ย่อเดิน -> ย่อ = Crouch-Walk-End
        ท่าเปลี่ยนเล่นจากต้นคลิป (anim_time_update = q.life_time - v.mb_bw_tt) ยาวเท่าคลิปในไฟล์ (อ่านใหม่ทุกครั้งที่รัน)
        knob v.mb_bw_intro (player.entity.json) 1 = เล่นท่าเปลี่ยนเต็มคลิป / 0 = ข้าม — แยกจาก v.mb_move_intro ของท่าเดินตัว (ตอนนี้ 0)
     ⚠ แก้ท่า/ความยาวใน Blockbench แล้ว Save -> รันไฟล์นี้ซ้ำ (เติม anim_time_update คืน + ความยาวท่าเปลี่ยนใหม่)
  รันซ้ำได้ (เจอว่าแก้แล้ว = ข้าม / สำรองก่อนแก้ใน _backup/bow_<เวลา>)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbjson  # noqa: E402
import build_bow as bb  # noqa: E402
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402

RP, BP = bb.RP, bb.BP
CLIP = bb.CLIP
ANIM = RP / "animations/Bow-EpicFight.animation.json"
ARM = RP / "animation_controllers/mb_arm_layer.ac.json"
ENT = RP / "entity/player.entity.json"
INPUT = BP / "animation_controllers/mb_input.ac.json"
AIM, WALK, CROUCH = CLIP + "Bow-Aim", CLIP + "Bow-Aim-Walk", CLIP + "Bow-Aim-Crouch"
CWALK = CLIP + "Bow-Aim-Crouch-Walk"                    # (21 ต.ค.) ย่อเดินง้าง
# (21 ต.ค.) ท่าเปลี่ยน: alias -> คลิป (ผู้ใช้ทำช่องใน rig เอง)
INTRO = {"mb.bow_aim_walk_in": CLIP + "Bow-Aim-Walk-Start", "mb.bow_aim_walk_out": CLIP + "Bow-Aim-Walk-End",
         "mb.bow_aim_crouch_in": CLIP + "Bow-Aim-Crouch-Start", "mb.bow_aim_crouch_out": CLIP + "Bow-Aim-Crouch-End",
         "mb.bow_aim_cwalk_in": CLIP + "Bow-Aim-Crouch-Walk-Start", "mb.bow_aim_cwalk_out": CLIP + "Bow-Aim-Crouch-Walk-End"}
TR_TIME = "q.life_time - (v.mb_bw_tt ?? 0.0)"          # ท่าเปลี่ยนเล่นจากต้นคลิป (ตอนเข้า state)
RIG = bb.PACK / "bow-model.bbmodel"
DROP = ("PRoot", "PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2")
TIME = "q.life_time - (v.mb_sh ?? 0.0)"
TOL_DEG = 0.5          # มุมตัวบนผิดจากท่าเดิมได้ไม่เกินนี้ (ระหว่างคีย์) — เกินแล้วเติมคีย์


def tkey(t):
    s = f"{round(t, 4):g}"
    return s if "." in s else s + ".0"


def key_times(ch):
    if isinstance(ch, dict) and all(pp._isnum(k) for k in ch):
        return {round(float(k), 4) for k in ch}
    return set()


def mat(r):
    """ค่า rotation ของคลิป (bone ไม่มีมุมตั้งต้น) -> เมทริกซ์ (แกน Blockbench) แบบเดียวกับ Rig.fk"""
    return pp.rot_matrix([-r[0], -r[1], r[2]])


def euler(M, near=None):
    import weapons5_anims as wa
    e = wa.euler_of(M)
    if near is not None:                               # ให้ต่อเนื่องกับคีย์ก่อนหน้า (ไม่หมุนอ้อมโลก)
        e = [x + 360.0 * round((n - x) / 360.0) for x, n in zip(e, near)]
    return e


def ang(A, B):
    c = (np.trace(A.T @ B) - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def top_bones(bones):
    """bone ที่มีคีย์ (ไม่นับ DROP) ซึ่งทางขึ้นไปหา PRoot ไม่ผ่าน bone มีคีย์ตัวอื่น — โครงตัวคนจริง (EpicFight_body: PHead อยู่ใต้ PBody2)"""
    import bow_anims as ba
    B = ba.BowRig().b
    keyed = {b for b in bones if b not in DROP and b in B}
    out = []
    for b in sorted(keyed):
        p = B[b]["parent"]
        while p and p not in keyed and p != "PRoot":
            p = B[p]["parent"]
        if p == "PRoot":
            out.append(b)
    return out


def walk_clip(aim):
    """Bow-Aim -> Bow-Aim-Walk (ดู docstring)"""
    bones = aim["bones"]
    root = bones.get("PRoot", {})
    pos = root.get("position")
    for t in sorted(key_times(pos)) or [0.0]:
        if any(abs(x) > 1e-6 for x in pp.sample(pos, t)):
            raise SystemExit("✘ Bow-Aim: PRoot เลื่อนตำแหน่ง — ยังไม่รองรับ (ดูท่าก่อน)")
    rch = root.get("rotation")
    rts = key_times(rch) | {0.0}
    for t in rts:
        r = pp.sample(rch, t)
        if abs(r[0]) > 1e-6 or abs(r[2]) > 1e-6:
            raise SystemExit("✘ Bow-Aim: PRoot หมุนแกนอื่นนอกจาก y — ยังไม่รองรับ (ดูท่าก่อน)")
    length = float(aim.get("animation_length") or max(rts))
    out = {k: v for k, v in aim.items() if k != "bones"}
    out["anim_time_update"] = TIME
    nb = {}
    for b, chs in bones.items():
        if b in DROP:
            continue
        nb[b] = json.loads(json.dumps(chs))
    for b in top_bones(bones):                         # ลูกตรงของโครงใต้ PRoot ที่มีคีย์ (ตอนนี้ = PBody1 — หัว/แขน/ธนูอยู่ใต้ PBody2)
        bp = bones.get(b, {}).get("position")
        if any(abs(x) > 1e-6 for t in (sorted(key_times(bp)) or [0.0]) for x in pp.sample(bp, t)):
            raise SystemExit(f"✘ Bow-Aim: {b} เลื่อนตำแหน่ง — ยังไม่รองรับ (ดูท่าก่อน)")
        ch = bones.get(b, {}).get("rotation")
        ts = sorted(rts | key_times(ch) | {0.0, round(length, 4)})

        def want(t):
            return mat(pp.sample(rch, t)) @ mat(pp.sample(ch, t))

        for _ in range(12):                            # เติมคีย์ตรงที่ผิดเกิน TOL_DEG จนผ่าน
            keys, prev = {}, None
            for t in ts:
                prev = euler(want(t), prev)
                keys[t] = prev
            trial = {tkey(t): [round(x, 4) + 0.0 for x in v] for t, v in keys.items()}
            worst, wt = 0.0, None
            for i in range(int(length / 0.01) + 1):
                t = i * 0.01
                e = ang(mat(pp.sample(trial, t)), want(t))
                if e > worst:
                    worst, wt = e, t
            if worst <= TOL_DEG:
                break
            ts = sorted(set(ts) | {round(wt, 2)})
        nb.setdefault(b, {})["rotation"] = trial
    out["bones"] = nb
    return out


def verify(aim, walk):
    """FK: ตัวบนทั้งกิ่ง (ลูกหลานของ PBody1 = หัว แขน ธนู ลูก เสื้อผ้าตัวบน) — ท่าเดิน (PRoot 0) ต้องตรงท่ายืนของผู้ใช้"""
    import bow_anims as ba
    import weapons5_anims as wa
    rig = ba.BowRig()
    tops = set(top_bones(aim["bones"]))

    def upper(n):
        while n:
            if n in tops:
                return True
            n = rig.b[n]["parent"]
        return False
    keep = [n for n in rig.b if upper(n)]
    worst_r = worst_p = 0.0
    L = float(aim.get("animation_length") or 0.6)
    for i in range(int(L / 0.02) + 1):
        t = i * 0.02
        W0 = rig.fk(wa.sample_vals(aim, t))
        W1 = rig.fk(wa.sample_vals(walk, t))
        for n in keep:
            worst_r = max(worst_r, ang(W0[n][0], W1[n][0]))
            worst_p = max(worst_p, float(np.linalg.norm(W0[n][1] - W1[n][1])))
    if worst_r > 1.0 or worst_p > 0.1:
        raise SystemExit(f"✘ Bow-Aim-Walk ไม่ตรงท่าเดิม: มุม {worst_r:.2f}° / ตำแหน่ง {worst_p:.3f} px")
    return worst_r, worst_p


def _clip_span(text, name):
    """ตำแหน่งค่าของคลิป name ในไฟล์หน้าตา Blockbench (ปิดก้อน = "\n\t\t}" ตัวแรก — ข้างในย่อหน้าลึกกว่า)"""
    key = f'\n\t\t"{name}": '
    s = text.index(key) + len(key)
    return s, text.index("\n\t\t}", s) + len("\n\t\t}")


def _insert_clip(text, name, clip):
    anchor = f'\n\t\t"{CLIP}Bow-Aim-End": {{'
    if text.count(anchor) != 1:
        raise SystemExit(f"✘ {ANIM.name}: หา Bow-Aim-End ไม่เจอ")
    i = text.index(anchor)
    return text[:i] + f'\n\t\t"{name}": ' + bbjson.dumps(clip, 2) + "," + text[i:]


def _ensure_time(text, name, value=None):
    """เติม/แก้ anim_time_update ของคลิป name (ค่าอื่นไม่แตะ) — บรรทัดถัดจาก animation_length"""
    TIME = value or globals()["TIME"]      # (21 ต.ค.) ท่าเปลี่ยน Start/End ใช้เวลาของ state (TR_TIME)
    s, e = _clip_span(text, name)
    blk = text[s:e]
    if '"anim_time_update"' in blk:
        i = blk.index('"anim_time_update"')
        j = blk.index("\n", i)
        line = blk[i:j]
        comma = "," if line.rstrip().endswith(",") else ""
        blk = blk[:i] + f'"anim_time_update": {json.dumps(TIME)}{comma}' + blk[j:]
    else:
        k = blk.index("\n", blk.index('"animation_length"')) + 1
        blk = blk[:k] + f'\t\t\t"anim_time_update": {json.dumps(TIME)},\n' + blk[k:]
    return text[:s] + blk + text[e:]


def patch_anim():
    """Bow-Aim-Walk (ทำจาก Bow-Aim — มีแล้วไม่ทับ เว้นแต่ --force) / Bow-Aim-Crouch (19 ต.ค. ดึก ช่องท่าย่อง้าง — ตั้งต้น = สำเนา Walk)
    + anim_time_update ของ Bow-Aim / Walk / Crouch (Save All ของ Blockbench ลบทิ้ง -> เติมคืนทุกครั้งที่รัน)"""
    raw = ANIM.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    A = json.loads(text)["animations"]
    if AIM not in A:
        raise SystemExit(f"✘ {ANIM.name}: ไม่มี {AIM}")
    want = json.loads(text)
    W = want["animations"]
    done = []
    if WALK not in A or "--force" in sys.argv:
        walk = walk_clip(A[AIM])
        er, ep = verify(A[AIM], walk)
        if WALK in A:
            s, e = _clip_span(text, WALK)
            text = text[:s] + bbjson.dumps(walk, 2) + text[e:]
        else:
            text = _insert_clip(text, WALK, walk)
        W[WALK] = walk
        done.append(f"Bow-Aim-Walk ใหม่จาก Bow-Aim (ตัวบนตรงท่าเดิม {er:.2f}° / {ep:.3f} px)")
    if CROUCH not in A:
        crouch = json.loads(json.dumps(W[WALK]))
        text = _insert_clip(text, CROUCH, crouch)
        W[CROUCH] = crouch
        done.append("Bow-Aim-Crouch (ช่องท่าย่อง้าง = สำเนา Bow-Aim-Walk ให้ผู้ใช้ทำท่าต่อ)")
    # (21 ต.ค.) ช่องท่าย่อเดิน + ท่าเปลี่ยน Start/End — ผู้ใช้ทำใน rig แล้ว / ไม่มี = ตั้งต้นเป็นสำเนา Walk
    for n in [CWALK] + list(INTRO.values()):
        if n not in W:
            c = json.loads(json.dumps(W[WALK]))
            text = _insert_clip(text, n, c)
            W[n] = c
            done.append(f"{n.split('.')[-1]} (สำเนา Walk)")
    for n, v in [(AIM, TIME), (WALK, TIME), (CROUCH, TIME), (CWALK, TIME)] + [(c, TR_TIME) for c in INTRO.values()]:
        if W[n].get("anim_time_update") != v:
            text = _ensure_time(text, n, v)
            W[n]["anim_time_update"] = v
            done.append(f"anim_time_update ใน {n.split('.')[-1]}")
    if not done:
        bb.say(f"  {ANIM.name}: ครบแล้ว (Walk / Crouch / anim_time_update)")
        return
    if json.loads(text) != want:
        raise SystemExit("✘ เขียนแล้วอ่านกลับไม่ตรง — ไม่เขียน")
    bb.backup(ANIM)
    ANIM.write_bytes(text.replace("\n", nl).encode("utf-8"))
    bb.say(f"  {ANIM.name}: " + " / ".join(done))


def patch_rig():
    """(19 ต.ค. ดึก) ผู้ใช้: "จะทำอนิเมชั่นส่วนเวลาย่อแล้วง้างยิง กับเดินแล้วง้างยิง ตรงนี้ทำมาใส่ให้หน่อย"
    -> ใส่ Bow-Aim-Walk / Bow-Aim-Crouch ลง bow-model.bbmodel (path เดียวกับ Bow-Aim = Save All เขียนกลับไฟล์ท่า) ให้ผู้ใช้ทำท่าเอง
    + anim_time_update ของ 3 ท่าใน rig (Save All จะได้ไม่ลบ) — มีแล้วไม่แตะ / สำรอง rig ก่อนแก้"""
    import shutil
    import time as _time
    import uuid as _uuid
    import bb_anim
    import build_axe_rig as bar
    import spear_skill_proto as sp
    d = json.loads(RIG.read_text(encoding="utf-8"))
    A = json.loads(ANIM.read_text(encoding="utf-8"))["animations"]
    anims = d["animations"]
    have = {a["name"] for a in anims}
    tpl = next((a for a in anims if a["name"] == AIM), None)
    if tpl is None:
        raise SystemExit(f"✘ {RIG.name}: ไม่มีท่า Bow-Aim")
    by_name = {g["name"]: g["uuid"] for g in d.get("groups") or []}
    done = []
    pos = anims.index(tpl) + 1
    for n in (WALK, CROUCH):
        if n in have:
            continue
        clip = A[n]
        grp = dict(by_name)
        for b in clip.get("bones", {}):
            grp.setdefault(b, str(_uuid.uuid4()))
        c2 = dict(clip, animation_length=round(float(clip["animation_length"]), 4))
        a = sp.bb_animation(n, c2, tpl, grp)
        a.update({"loop": "hold", "length": c2["animation_length"], "path": tpl.get("path"), "override": True,
                  "anim_time_update": TIME})
        back = bb_anim.clip_from_bb(a)
        if bar.comparable(back) != bar.comparable({k: v for k, v in c2.items() if k != "anim_time_update"}):
            raise SystemExit(f"✘ {n}: แปลงลง rig แล้วอ่านกลับไม่ตรง — ไม่ใส่")
        anims.insert(pos, a)
        pos += 1
        done.append(n.split(".")[-1])
    for a in anims:
        if a["name"] in (AIM, WALK, CROUCH) and a.get("anim_time_update") != TIME:
            a["anim_time_update"] = TIME
            done.append(f"anim_time_update {a['name'].split('.')[-1]}")
    if not done:
        bb.say(f"  {RIG.name}: มีท่า Walk / Crouch ครบแล้ว")
        return
    bk = bb.WORK / "_backup" / f"bow_rig_aim_{_time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RIG, bk / RIG.name)
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    bb.say(f"  {RIG.name}: + " + " / ".join(done) + f" (สำรอง {bk})")


def swap(p, final, olds):
    """แทนข้อความรุ่นเก่า (ตัวใดตัวหนึ่งใน olds) ด้วย final — มี final แล้ว = ข้าม"""
    text, nl = bb.read(p)
    if final in text:
        return 0
    for old in olds:
        if text.count(old) == 1:
            bb.backup(p)
            bb.write(p, text.replace(old, final), nl)
            return 1
    raise SystemExit(f"✘ {p.name}: หาข้อความเดิมไม่เจอ ({final[:80]}) — ไม่แก้ ดูไฟล์ก่อน")


AIM_ORIG = ('"v.mb_bow_aim = v.mb_hold_bow && q.is_using_item && !q.is_sneaking && !v.mb_in_skill && v.mb_skill <= 0.0 '
            '&& !v.mb_in_attack;",')
AIM_MID = ('// (19 ต.ค.) ย่อระหว่างง้าง = ง้างต่อ / ย่อก่อนแล้วกดค้าง = สกิล 2 — v.mb_bw_ds = ตอนเริ่มกดค้างไม่ได้ย่อ (จำไว้จนปล่อย)\n'
           '          "v.mb_bw_ds = q.is_using_item ? ((v.mb_bw_use ?? 0.0) ? (v.mb_bw_ds ?? 0.0) : !q.is_sneaking) : 0.0;",\n'
           '          "v.mb_bw_use = q.is_using_item;",\n'
           '          "v.mb_bow_aim = v.mb_hold_bow && q.is_using_item && v.mb_bw_ds && !v.mb_in_skill && v.mb_skill <= 0.0 '
           '&& !v.mb_in_attack;",')
AIM_FINAL = ('// (19 ต.ค. ดึก) ผู้ใช้: "เวลาย่อแล้วง้างยิงได้" + สกิล 2 ย้ายไป ย่อ + กระโดด -> กดค้าง = ง้างเสมอ (ย่อก็ได้)\n'
             '          "v.mb_bow_aim = v.mb_hold_bow && q.is_using_item && !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack;",')


def patch_entity():
    n = swap(ENT, AIM_FINAL, (AIM_MID, AIM_ORIG))
    old = '"v.mb_walk = !v.mb_sneak && !q.is_sprinting && q.modified_move_speed >= 0.5 && v.mb_ground;",'
    n += bb.patch(ENT, "v.mb_bw_mv =", old, old +
                  '\n          // (19 ต.ค.) ธนู: ง้างตอนขยับ (เดิน วิ่ง ย่อ ลอย ขี่ ว่าย) = Bow-Aim-Walk (ขาเดินตามท่าเดิน) / ยืนนิ่ง = Bow-Aim'
                  '\n          "v.mb_bw_mv = v.mb_walk || v.mb_run || v.mb_sneak || v.mb_air || q.is_riding || q.is_swimming;",')
    old = f'"mb.bow_aim_end": "{CLIP}Bow-Aim-End",'
    n += bb.patch(ENT, '"mb.bow_aim_walk"', old, f'"mb.bow_aim_walk": "{WALK}",\n        ' + old)
    old = f'"mb.bow_aim_walk": "{WALK}",'
    n += bb.patch(ENT, '"mb.bow_aim_crouch"', old, old + f'\n        "mb.bow_aim_crouch": "{CROUCH}",')
    # (21 ต.ค.) ย่อเดินง้าง + ท่าเปลี่ยน Start/End / knob v.mb_bw_intro / v.mb_bw_tt (เวลาเริ่มท่าเปลี่ยน)
    old = f'"mb.bow_aim_crouch": "{CROUCH}",'
    add = f'\n        "mb.bow_aim_cwalk": "{CWALK}",' + "".join(f'\n        "{a}": "{c}",' for a, c in INTRO.items())
    n += bb.patch(ENT, '"mb.bow_aim_cwalk"', old, old + add)
    old = '"v.mb_bw_mv = v.mb_walk || v.mb_run || v.mb_sneak || v.mb_air || q.is_riding || q.is_swimming;",'
    n += bb.patch(ENT, "v.mb_bw_intro =", old, old +
                  '\n          // (21 ต.ค.) ธนูง้างสุดแล้วเปลี่ยนท่า (ยืน/เดิน/ย่อ/ย่อเดิน) = เล่นท่า Start/End ของผู้ใช้ 1 = เต็มคลิป / 0 = ข้าม (tools/patch_bow_aim.py)'
                  '\n          "v.mb_bw_intro = 1.0;",')
    old = '"v.mb_sh = 0.0;",'
    n += bb.patch(ENT, '"v.mb_bw_tt = 0.0;"', old, old + '\n          "v.mb_bw_tt = 0.0;",')
    jsonc.load(str(ENT))
    bb.say(f"  player.entity.json: แก้ {n} จุด (v.mb_bow_aim ไม่เช็กย่อ / v.mb_bw_mv / mb.bow_aim_walk)")


ARM_START = "        // >>> bow aim (สร้างโดย tools/patch_bow_aim.py — แก้ในสคริปต์แล้วรันใหม่ ห้ามแก้มือ)\n"
ARM_END = "        // <<< bow aim\n"
# ท่าของตัว (ตัวแปรใน pre_animation) — v.mb_sneak = ย่อบนพื้น / v.mb_sneak_walk = ย่อแล้วขยับ / v.mb_bw_mv = ขยับทุกแบบ (รวมย่อ ลอย ขี่ ว่าย)
P_STAND, P_WALK = "!v.mb_bw_mv", "v.mb_bw_mv && !v.mb_sneak"
P_CROUCH, P_CWALK, P_SNEAK, P_UNSNEAK = "v.mb_sneak && !v.mb_sneak_walk", "v.mb_sneak_walk", "v.mb_sneak", "!v.mb_sneak"
COMMON = [("off", "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack"),
          ("end_bw_shot", "!v.mb_bow_aim && v.mb_hold_bow && !q.is_using_item && q.life_time - v.mb_sh >= 0.3"),
          ("end_bw", "!v.mb_bow_aim")]


def _arr(pairs):
    return "[ " + ", ".join(f'{{ "{k}": "{v}" }}' for k, v in pairs) + " ]"


def _state(name, anims, trans, entry=None, blend=0.15):
    out = f'        "{name}": {{\n          "animations": {_arr(anims)},\n'
    if entry:
        out += "          \"on_entry\": [ " + ", ".join(json.dumps(e) for e in entry) + " ],\n"
    out += f'          "transitions": {_arr(COMMON + trans)},\n          "blend_transition": {blend}\n        }},\n'
    return out


def arm_block():
    """บล็อก state ธนูง้างทั้งชุด (hold_bw + ท่าค้าง 4 + ท่าเปลี่ยน 6) — ความยาวท่าเปลี่ยน/ง้างอ่านจากไฟล์ท่า"""
    A = jsonc.load(str(ANIM))["animations"]
    L = {a: float(A[c].get("animation_length") or 0) for a, c in INTRO.items()}
    full = float(A[AIM].get("animation_length") or 0.6)
    done = f"q.life_time - v.mb_bw_tt >= %s * v.mb_bw_intro"
    drawn = f"q.life_time - v.mb_sh >= {full:g}"
    tr = ["v.mb_bw_tt = q.life_time;"]
    s = (ARM_START +
         "        // (18 ต.ค.) ธนู: ง้าง (tools/build_bow.py) — คลิปทับตัวบน (override) ขาเดินตามท่าเดิน / ปล่อย = end_bw 0.25 วิ\n"
         f"        // (21 ต.ค.) hold_bw = ช่วงง้าง ({full:g} วิ — สลับท่าทันที เวลาผูกกับตอนเริ่มง้าง) -> ง้างสุด = bw_stand / bw_walk / bw_crouch / bw_cwalk\n"
         "        //   + ท่าเปลี่ยน Start/End ของผู้ใช้ (bw_*_in / _out เล่นจากต้นคลิป ยาวเท่าคลิป x v.mb_bw_intro)\n")
    s += _state("hold_bw", [("mb.bow_aim", P_STAND), ("mb.bow_aim_walk", P_WALK), ("mb.bow_aim_crouch", P_CROUCH), ("mb.bow_aim_cwalk", P_CWALK)],
                [("bw_stand", f"{drawn} && {P_STAND}"), ("bw_walk", f"{drawn} && {P_WALK}"),
                 ("bw_crouch", f"{drawn} && {P_CROUCH}"), ("bw_cwalk", f"{drawn} && {P_CWALK}")],
                entry=["v.mb_sh = q.life_time;"])
    s += _state("bw_stand", [("mb.bow_aim", "1.0")], [("bw_walk_in", P_WALK), ("bw_crouch_in", P_SNEAK)])
    s += _state("bw_walk_in", [("mb.bow_aim_walk_in", "1.0")],
                [("bw_crouch_in", P_SNEAK), ("bw_walk_out", P_STAND), ("bw_walk", done % f"{L['mb.bow_aim_walk_in']:g}")], entry=tr)
    s += _state("bw_walk", [("mb.bow_aim_walk", "1.0")], [("bw_crouch_in", P_SNEAK), ("bw_walk_out", P_STAND)])
    s += _state("bw_walk_out", [("mb.bow_aim_walk_out", "1.0")],
                [("bw_crouch_in", P_SNEAK), ("bw_walk_in", P_WALK), ("bw_stand", done % f"{L['mb.bow_aim_walk_out']:g}")], entry=tr)
    s += _state("bw_crouch_in", [("mb.bow_aim_crouch_in", "1.0")],
                [("bw_crouch_out", P_UNSNEAK), ("bw_crouch", done % f"{L['mb.bow_aim_crouch_in']:g}")], entry=tr)
    s += _state("bw_crouch", [("mb.bow_aim_crouch", "1.0")], [("bw_cwalk_in", P_CWALK), ("bw_crouch_out", P_UNSNEAK)])
    s += _state("bw_crouch_out", [("mb.bow_aim_crouch_out", "1.0")],
                [("bw_crouch_in", P_SNEAK), ("bw_stand", done % f"{L['mb.bow_aim_crouch_out']:g}")], entry=tr)
    s += _state("bw_cwalk_in", [("mb.bow_aim_cwalk_in", "1.0")],
                [("bw_crouch_out", P_UNSNEAK), ("bw_cwalk_out", P_CROUCH), ("bw_cwalk", done % f"{L['mb.bow_aim_cwalk_in']:g}")], entry=tr)
    s += _state("bw_cwalk", [("mb.bow_aim_cwalk", "1.0")], [("bw_crouch_out", P_UNSNEAK), ("bw_cwalk_out", P_CROUCH)])
    s += _state("bw_cwalk_out", [("mb.bow_aim_cwalk_out", "1.0")],
                [("bw_crouch_out", P_UNSNEAK), ("bw_cwalk_in", P_CWALK), ("bw_crouch", done % f"{L['mb.bow_aim_cwalk_out']:g}")], entry=tr)
    return s + ARM_END, L, full


def patch_arm():
    """(21 ต.ค.) state ธนูง้างทั้งชุดในบล็อก >>> bow aim (สร้างใหม่ทุกครั้งที่รัน — ความยาวท่าเปลี่ยนตามไฟล์ท่าล่าสุด)
    ครั้งแรก: แทน state hold_bw เดิม (รุ่น 19 ต.ค.: weight ยืน/เดิน/ย่อ) ทั้งก้อน"""
    block, L, full = arm_block()
    text, nl = bb.read(ARM)
    if ARM_START in text:
        a = text.index(ARM_START)
        b = text.index(ARM_END, a) + len(ARM_END)
        new = text[:a] + block + text[b:]
    else:
        head = "        // (18 ต.ค.) ธนู: ง้าง (tools/build_bow.py)"
        a = text.index(head) if text.count(head) == 1 else text.index('        "hold_bw": {')
        b = text.index('        "end_bw": {', a)
        old = text[a:b]
        if old.count('"hold_bw": {') != 1 or old.count('"blend_transition"') != 1:
            raise SystemExit(f"✘ {ARM.name}: state hold_bw ไม่ใช่แบบที่รู้จัก — ไม่แก้ ดูไฟล์ก่อน")
        new = text[:a] + block + text[b:]
    if new == text:
        bb.say(f"  {ARM.name}: บล็อกธนูง้างเท่าเดิม (ท่าเปลี่ยน " + " / ".join(f"{k[11:]} {v:g}" for k, v in L.items()) + ")")
        return
    bb.backup(ARM)
    bb.write(ARM, new, nl)
    jsonc.load(str(ARM))
    bb.say(f"  {ARM.name}: บล็อกธนูง้าง 11 state (ง้างสุด {full:g} วิ / ท่าเปลี่ยน "
           + " / ".join(f"{k[11:]} {v:g}" for k, v in L.items()) + ")")


BW = "q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:bow')"
BW2_OLD = f'{{ "bw_2": "{BW} && q.is_sneaking && q.is_using_item" }}'
BW2 = f'{{ "bw_2": "{BW} && q.is_sneaking && q.is_jumping" }}'
DRAW_MID = ('            // (19 ต.ค.) กดค้างตอนไม่ย่อ = ง้าง -> อยู่ใน bw_draw จนปล่อย (ย่อระหว่างง้างไม่เป็นสกิล 2)\n'
            f'            {{ "bw_draw": "{BW} && q.is_using_item && !q.is_sneaking" }}')
DRAW = ('            // (19 ต.ค.) กดค้าง = ง้าง (ย่ออยู่ก็ง้างได้) -> อยู่ใน bw_draw จนปล่อย ระหว่างง้างไม่เข้าสกิล\n'
        f'            {{ "bw_draw": "{BW} && q.is_using_item" }}')
ST2 = '        "bw_2": {\n          "on_entry": [ "/tag @s add mbc_bow2" ],\n          "transitions": [ { "default": "%s" } ]\n        }'
HEAD_OLD = "// ---- (18 ต.ค.) ธนู (tools/build_bow.py) — ไม่มีสกิล 3 ----"
HEAD = "// ---- (18 ต.ค.) ธนู (tools/build_bow.py) — ไม่มีสกิล 3 / (19 ต.ค. ดึก) สกิล 2 = ย่อ + กระโดด (ย่อกดค้าง = ง้างยิงปกติ) ----"


def patch_input():
    """(19 ต.ค. ดึก) ผู้ใช้: "สกิล 2 ก็เปลี่ยนเป็น ย่อแล้วกระโดดแทน จะได้ไม่ทับกัน" -> bw_2 = ย่อ + กระโดด / กดค้าง = bw_draw (ย่อก็ได้)"""
    n = swap(INPUT, BW2, (BW2_OLD,))
    text, _nl = bb.read(INPUT)
    if DRAW not in text and DRAW_MID not in text:       # ยังไม่มี bw_draw เลย -> ต่อท้าย bw_2
        n += bb.patch(INPUT, '"bw_draw"', BW2, BW2 + ",\n" + DRAW)
    else:
        n += swap(INPUT, DRAW, (DRAW_MID,))
    n += swap(INPUT, ST2 % "!q.is_jumping", (ST2 % "!q.is_using_item",))
    old = ST2 % "!q.is_jumping"
    n += bb.patch(INPUT, '"bw_draw": {', old, old + (',\n        // ง้างอยู่ (ไม่มี tag) — ปล่อยแล้วกลับ default\n'
                                                      '        "bw_draw": {\n          "transitions": [ { "default": "!q.is_using_item" } ]\n        }'))
    n += swap(INPUT, HEAD, (HEAD_OLD,))
    jsonc.load(str(INPUT))
    bb.say(f"  mb_input.ac.json: แก้ {n} จุด (bw_2 = ย่อ + กระโดด / bw_draw กดค้างย่อได้)")


def main():
    bb.say(f"แพ็ก: {bb.PACK}")
    patch_anim()
    patch_rig()
    patch_entity()
    patch_arm()
    patch_input()
    if bb.BACKUP.exists():
        bb.say(f"สำรองไฟล์ก่อนแก้: {bb.BACKUP}")
    bb.say("เสร็จ")


if __name__ == "__main__":
    main()

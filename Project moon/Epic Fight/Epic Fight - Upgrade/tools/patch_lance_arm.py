# -*- coding: utf-8 -*-
"""
patch_lance_arm.py — หอก Lance ตอนง้างปา: ขยับแค่แขน ที่เหลือเป็นท่าทั่วไปของหอก (เดินได้)  (20 ต.ค. 2026)
  ผู้ใช้: "เวลาถือทำไมถือไม่ตรงกับอนิเมชั่นที่ทำ ตอนปาหอกให้มีอนิเมชั่นการเดินด้วย ก็ตอนปาให้ขยับแค่แขน ส่วนอื่นก็ท่าอนิเมชั่นทั่วไปของหอกปา"
  เดิม: ง้างปา = state trident_hold ของตัวคุมท่าทั้งตัว (ท่าตรีศูลทั้งตัว Hold-Attack-Lance) เข้าได้แค่ตอนยืน — เดินแล้วหลุดไปท่าเดิน แขนไม่ยกหอก
  ใหม่: คลิป Hold-Attack-Lance-Arm / -End-Arm = Hold-Attack-Lance(-End) เฉพาะแขนสองข้าง + หอก (bone) override
        เล่นในเลเยอร์แขน (state hold_ln / end_ln) ทับท่ายืน/เดิน/ย่อ/วิ่งของหอก — ตัว/ขา/หัวเป็นท่าทั่วไป
        trident_hold ของตัวคุมท่าทั้งตัว = ตรีศูลของเกมอย่างเดียว (ไม่นับหอก Lance แล้ว)
  คลิปแขนทำจาก Hold-Attack-Lance(-End) ใน Lance-Throw-EpicFight.animation.json — มีแล้วไม่ทับ (ผู้ใช้อาจแก้) / --force = ทำใหม่
  รันซ้ำได้ (เจอว่าแก้แล้ว = ข้าม / สำรองก่อนแก้ใน _backup/bow_<เวลา>)
"""
import copy
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbjson  # noqa: E402
import build_bow as bb  # noqa: E402
import jsonc  # noqa: E402

RP = bb.RP
CLIP = bb.CLIP
ANIM = RP / "animations/Lance-Throw-EpicFight.animation.json"
ENT = RP / "entity/player.entity.json"
ARM = RP / "animation_controllers/mb_arm_layer.ac.json"
BODY = RP / "animation_controllers/mb_player_body.ac.json"
ARM_BONES = ("PRightArm1", "PRightArm2", "PLeftArm1", "PLeftArm2", "bone")
HOLD, END = CLIP + "Hold-Attack-Lance", CLIP + "Hold-Attack-Lance-End"
HOLD_A, END_A = HOLD + "-Arm", END + "-Arm"
MIN_HOLD = 0.5        # = lance_throw.js CFG.minCharge (10 tick) ง้างน้อยกว่านี้ไม่ปา -> ไม่เล่นท่าปล่อย


def arm_clip(src, loop):
    c = {k: copy.deepcopy(v) for k, v in src.items() if k != "bones"}
    c["override_previous_animation"] = True
    if loop:
        c["loop"] = loop
    c["bones"] = {b: copy.deepcopy(ch) for b, ch in src["bones"].items() if b in ARM_BONES}
    return c


def patch_anim():
    d = json.loads(ANIM.read_text(encoding="utf-8"))
    A = d["animations"]
    done = []
    for name, src, loop in ((HOLD_A, HOLD, "hold_on_last_frame"), (END_A, END, None)):
        if name in A and "--force" not in sys.argv:
            continue
        A[name] = arm_clip(A[src], loop)
        done.append(name.split(".")[-1])
    if not done:
        bb.say(f"  {ANIM.name}: มีคลิปแขนแล้ว ไม่ทับ (ทำใหม่: --force)")
        return
    bb.backup(ANIM)
    ANIM.write_text(bbjson.dumps(d) + "\n", encoding="utf-8")
    bb.say(f"  {ANIM.name}: + " + " / ".join(done) + f" (เฉพาะ {', '.join(ARM_BONES)})")


def patch_entity():
    n = 0
    old = '"v.mb_trident_draw = v.mb_trident && q.main_hand_item_use_duration > 0.0;",'
    n += bb.patch(ENT, "v.mb_ln_aim =", old, old +
                  "\n          // (20 ต.ค.) หอก Lance ง้างปา = เลเยอร์แขน hold_ln (ขาเดินตามท่าเดิน) — tools/patch_lance_arm.py"
                  "\n          \"v.mb_ln_aim = v.mb_hold_lance && v.mb_trident_draw && !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack;\",")
    old = f'"mb.trident_end_ln": "{END}",'
    n += bb.patch(ENT, '"mb.lance_hold_arm"', old, old + f'\n        "mb.lance_hold_arm": "{HOLD_A}",\n        "mb.lance_end_arm": "{END_A}",')
    jsonc.load(str(ENT))
    bb.say(f"  player.entity.json: แก้ {n} จุด (v.mb_ln_aim / mb.lance_hold_arm / mb.lance_end_arm)")


def patch_arm():
    text, nl = bb.read(ARM)
    if '"hold_ln"' in text:
        bb.say("  mb_arm_layer.ac.json: มี hold_ln แล้ว")
        return
    old = '            { "hold_bw": "v.mb_bow_aim" },\n'
    if text.count(old) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: หาทางเข้า hold_bw ไม่เจอ")
    text = text.replace(old, old + '            { "hold_ln": "v.mb_ln_aim" },\n')
    anchor = '        // (8 ต.ค.) โล่ Aegis: ยกกัน'
    if text.count(anchor) != 1:
        raise SystemExit("✘ mb_arm_layer.ac.json: หา state hold_ms ไม่เจอ")
    sts = ('        // (20 ต.ค.) หอก Lance ง้างปา (tools/patch_lance_arm.py) — แขนสองข้าง + หอก ทับท่ายืน/เดิน/ย่อของหอก (ขาเดินได้)\n'
           '        "hold_ln": {\n          "animations": [ { "mb.lance_hold_arm": "1.0" } ],\n          "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
           '          "transitions": [ { "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }, '
           f'{{ "end_ln": "!v.mb_ln_aim && q.life_time - v.mb_sh >= {MIN_HOLD:g}" }}, {{ "off": "!v.mb_ln_aim" }} ],\n'
           '          "blend_transition": 0.15\n        },\n'
           '        "end_ln": {\n          "animations": [ { "mb.lance_end_arm": "1.0" } ],\n          "on_entry": [ "v.mb_sh = q.life_time;" ],\n'
           '          "transitions": [ { "off": "v.mb_in_skill || v.mb_skill > 0.0 || v.mb_in_attack" }, { "hold_ln": "v.mb_ln_aim" }, '
           '{ "off": "q.life_time - v.mb_sh >= 0.2" } ],\n'
           '          "blend_transition": 0.1\n        },\n')
    text = text.replace(anchor, sts + anchor)
    bb.backup(ARM)
    bb.write(ARM, text, nl)
    jsonc.load(str(ARM))
    bb.say("  mb_arm_layer.ac.json: + hold_ln / end_ln (หอกง้างปา แขนอย่างเดียว)")


def patch_body():
    text, nl = bb.read(BODY)
    old, new = '"trident_hold": "v.mb_trident_draw"', '"trident_hold": "v.mb_trident_draw && !v.mb_hold_lance"'
    n = text.count(old)
    if n == 0:
        bb.say("  mb_player_body.ac.json: trident_hold ไม่นับหอก Lance อยู่แล้ว")
        return
    bb.backup(BODY)
    bb.write(BODY, text.replace(old, new), nl)
    jsonc.load(str(BODY))
    bb.say(f"  mb_player_body.ac.json: ทางเข้า trident_hold {n} จุด ไม่นับหอก Lance (ง้างปาไปเลเยอร์แขนแทน)")


RIG = bb.PACK / "lance-model.bbmodel"


def patch_rig():
    """(21 ต.ค.) ผู้ใช้: "เอาอันนี้ให้หน่อย แยกอนิเมชั่นปามาให้หน่อย จะต้องปรับแก้นิดหน่อย"
    -> ใส่ท่าปาที่ใช้ในเกมจริง 2 ท่า (Hold-Attack-Lance-Arm = ง้างค้าง / -End-Arm = ปล่อย) ลง lance-model.bbmodel ให้ผู้ใช้แก้เอง
       path = ไฟล์ท่าปา (Lance-Throw-EpicFight.animation.json) -> Save ใน Blockbench เขียนกลับไฟล์นี้ / มีในไฟล์ rig แล้ว = ไม่แตะ
       คลิปมีแค่แขนสองข้าง + หอก (bone) — ในเกมเล่นทับท่ายืน/เดิน/ย่อของหอก (เลเยอร์แขน) ตัว/ขาเป็นท่าทั่วไป / สำรอง rig ก่อนแก้"""
    import shutil
    import time as _time
    import uuid as _uuid
    import bb_anim
    import build_axe_rig as bar
    import spear_skill_proto as sp
    d = json.loads(RIG.read_text(encoding="utf-8"))
    A = jsonc.load(str(ANIM))["animations"]
    anims = d["animations"]
    have = {a["name"] for a in anims}
    tpl = next((a for a in anims if a["name"].endswith("Stand-Lance")), anims[0] if anims else None)
    if tpl is None:
        raise SystemExit(f"✘ {RIG.name}: ไม่มีท่าให้ใช้เป็นแม่แบบ")
    grp = {g["name"]: g["uuid"] for g in d.get("groups") or []}
    path = (ANIM.relative_to(bb.PACK)).as_posix()
    done = []
    for n in (HOLD_A, END_A):
        if n in have:
            continue
        clip = A[n]
        missing = [b for b in clip["bones"] if b not in grp]
        if missing:
            raise SystemExit(f"✘ {RIG.name}: ไม่มีกลุ่ม {missing} สำหรับ {n}")
        c2 = dict(clip, animation_length=round(float(clip["animation_length"]), 4))
        a = sp.bb_animation(n, c2, tpl, dict(grp))
        a.update({"loop": "hold", "length": c2["animation_length"], "path": path, "override": True, "anim_time_update": "",
                  "saved": True, "selected": False})
        back = bb_anim.clip_from_bb(a)
        want = {k: v for k, v in c2.items() if k not in ("override_previous_animation",)}
        if bar.comparable(back) != bar.comparable(want):
            raise SystemExit(f"✘ {n}: แปลงลง rig แล้วอ่านกลับไม่ตรง — ไม่ใส่")
        anims.append(a)
        done.append(n.split(".")[-1])
    if not done:
        bb.say(f"  {RIG.name}: มีท่าปาครบแล้ว")
        return
    bk = bb.WORK / "_backup" / f"lance_rig_throw_{_time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RIG, bk / RIG.name)
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    bb.say(f"  {RIG.name}: + " + " / ".join(done) + f" (path {path} / สำรอง {bk})")


def main():
    bb.say(f"แพ็ก: {bb.PACK}")
    patch_anim()
    patch_entity()
    patch_arm()
    patch_body()
    patch_rig()
    if bb.BACKUP.exists():
        bb.say(f"สำรองไฟล์ก่อนแก้: {bb.BACKUP}")
    bb.say("เสร็จ")


if __name__ == "__main__":
    main()

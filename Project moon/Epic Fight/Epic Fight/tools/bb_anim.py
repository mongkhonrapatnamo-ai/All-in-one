# -*- coding: utf-8 -*-
"""
bb_anim.py — อ่านอนิเมชั่นที่ฝังใน .bbmodel (Blockbench) ออกมาเป็นคลิปแบบ .animation.json ของ Bedrock  (1 ต.ค. 2026)
  ใช้เทียบ/ดึงงานล่าสุดของผู้ใช้จาก spear-model.bbmodel (กดเซฟโปรเจกต์ แต่ยังไม่ได้ Save All Animations ลงแพ็ก)
  รูปแบบตัวเลข: Blockbench เก็บค่าในคีย์เฟรมเป็นตัวเลข/ข้อความตามที่พิมพ์ — แปลงเป็นตัวเลขถ้าได้ (เหมือนตอน export)
  เช็กความถูกต้องด้วยการเทียบกับคลิปที่ผู้ใช้ Save All ลงแพ็กแล้ว (ต้องตรงกันทุกค่า)
  (2 ต.ค.) แก้กติกา step ให้ตรง Blockbench (ดู clip_from_bb) — ฝั่งเขียนกลับ (spear_skill_proto.bb_animation) ไม่ใช้ step แล้ว
  จุดกระโดด {pre, post} เขียนเป็นคีย์ 2 data points (Blockbench export กลับเป็น {pre, post} ที่คีย์เดิมเป๊ะ)
"""
import json


def _num(v):
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    try:
        f = float(s)
        return int(f) if f.is_integer() and "." not in s and "e" not in s.lower() else f
    except ValueError:
        return s


def _neg(v):
    if isinstance(v, (int, float)):
        return -v if v != 0 else v
    return f"-({v})"


def _vec(dp, channel):
    """ค่าใน bbmodel = แกนของ Blockbench: rotation กลับ x,y / position กลับ x (เทียบกับคลิปที่ผู้ใช้ export แล้ว — ตรงทุกค่า)"""
    x, y, z = _num(dp.get("x", 0)), _num(dp.get("y", 0)), _num(dp.get("z", 0))
    if channel == "rotation":
        return [_neg(x), _neg(y), z]
    if channel == "position":
        return [_neg(x), y, z]
    return [x, y, z]


def _t(t):
    s = f"{round(float(t), 4):g}"
    return s if "." in s else s + ".0"


def clip_from_bb(anim):
    """animation (dict ใน bbmodel['animations']) -> คลิป Bedrock"""
    out = {}
    loop = anim.get("loop", "once")
    if loop == "loop":
        out["loop"] = True
    elif loop == "hold":
        out["loop"] = "hold_on_last_frame"
    if anim.get("length"):
        out["animation_length"] = anim["length"]
    bones = {}
    for an in (anim.get("animators") or {}).values():
        if an.get("type", "bone") != "bone" or not an.get("keyframes"):
            continue
        ch = {}
        by_ch = {}
        for kf in an["keyframes"]:
            by_ch.setdefault(kf["channel"], []).append(kf)
        for c, kfs in by_ch.items():
            kfs.sort(key=lambda k: float(k["time"]))
            if len(kfs) == 1 and len(kfs[0].get("data_points") or []) < 2:
                ch[c] = _vec(kfs[0]["data_points"][0], c)      # คีย์เดียว = ค่าคงที่ (Blockbench export แบบนี้)
                continue
            # (2 ต.ค.) step ของ Blockbench = "ค้างค่าคีย์นี้ไว้จนถึงคีย์ถัดไป แล้วค่อยกระโดด"
            #   -> คีย์ "ถัดไป" ได้ {pre: ค่าคีย์ step, post: ค่าตัวเอง} (เทียบกับไฟล์ที่ Blockbench ผู้ใช้ export: ขวานท่าตี 6/6 + ท่าเดิน 20/20)
            #   กติกาเก่า (pre = ค่าคีย์ก่อนหน้า ที่ตัวคีย์ step เอง) ผิด — ทำให้ท่าที่มีจุดกระโดดเพี้ยน
            held = None          # ค่าที่ค้างมาจากคีย์ step ก่อนหน้า
            out_c = {}
            for kf in kfs:
                dps = kf.get("data_points") or []
                interp = kf.get("interpolation") or "linear"
                if len(dps) >= 2:
                    pre, post = _vec(dps[0], c), _vec(dps[1], c)
                else:
                    pre = post = _vec(dps[0], c)
                if held is not None:
                    pre = held
                if pre != post:
                    val = {"pre": pre, "post": post}
                    if interp not in ("linear", "step"):
                        val["lerp_mode"] = interp
                elif interp not in ("linear", "step"):
                    val = {"post": post, "lerp_mode": interp}
                else:
                    val = post
                out_c[_t(kf["time"])] = val
                held = post if interp == "step" else None
            ch[c] = out_c
        bones[an["name"]] = ch
    out["bones"] = bones
    return out


def load(path):
    d = json.load(open(path, encoding="utf-8"))
    return {a["name"]: a for a in d.get("animations", [])}

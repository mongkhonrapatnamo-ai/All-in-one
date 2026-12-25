# -*- coding: utf-8 -*-
"""
bow_anims.py — ท่าธนู (mb:bow) แบบท่าหลักไม่กี่ท่า (pose-to-pose)  (18 ต.ค. 2026)
  ผู้ใช้: "ทำอนิเมชั่นให้หน่อย จะมีธนูเป็นอันใหม่ ... อยากให้มันยิงได้จริงด้วย"
  สไตล์ของผู้ใช้ (memory animation-style-sparse-keys): คีย์ linear ทุก bone เวลาเดียวกัน 2-4 คีย์ / แขนไม่ผิดรูป / ข้อมือหมุนน้อย

  ท่าเดิน/ยืน/วิ่ง = ชุด "ถือของทั่วไป" ของระบบ (_g แบบธนูของเกม) — ไฟล์นี้ทำเฉพาะ:
    Bow-Aim       ง้างธนู (เลเยอร์แขน ทับตัวบน — เดินไปง้างไปได้ ขาตามท่าเดิน) 0 -> 0.25 ยกขึ้นพาดลูก -> 0.6 ง้างสุด (ค้าง)
    Bow-Aim-End   ปล่อยลูก: สายดีดกลับ + ลดธนูลง 0.25 วิ
    Bow-Carry     ทิศธนูในมือตอนไม่ง้าง (คีย์เฉพาะ bow_grip — เลเยอร์ตลอดเวลาที่ถือ)
    Skill-Bow-1   สกิล 1 ธนูระเบิด: ง้างเร็ว 0.35 -> ปล่อย 0.45 -> คืนท่า 0.85
    Skill-Bow-2   สกิล 2 ธนูสายฟ้า: ย่อตัวง้าง 0.35 -> ปล่อย 0.45 -> คืนท่า 0.85
  ธนูโก่ง: ปีก (bow_up_limb / bow_dn_limb) + ปลายปีก (tip) หมุนเข้าหาสาย / สายสองท่อน (string) หมุนให้ปลายมาเจอที่มือซ้าย
    — แก้ทุกเฟรมให้ความยาวสายเท่าเดิม (สายไม่ยืด) / ลูกธนู (bow_arrow) เลื่อนตามสาย
  ใช้: python tools/bow_anims.py preview   (รูปตรวจ -> _backup/_bow_anims/)
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import bow_models as bm  # noqa: E402
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402
import weapons5_anims as wa  # noqa: E402

WORK = bm.WORK
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP = PACK / "RP"
MODELS = RP / "models" / "entity"
OUT = WORK / "_backup" / "_bow_anims"
CLIP = "animation.player_Epic_Fight."
SKELETON_FROM = MODELS / "mb_player_lance.geo.json"
HAND_ROT = [90.0, 0.0, 90.0]    # bow_hand: ด้าม = แกนกำมือ (ปีกตั้งฉากกับแขน) / ทางลูก = ทางแขน (ศอก -> มือ) — ดู notes ใน player_bones
WEAPON_BONES = ("bone3", "bone", "bone2")
# ลูกธนู (พาดสาย + ที่ยิงออกไป): ยาว ARROW_LEN / หน้าตัด ARROW_W (สัดส่วนของไฟล์ผู้ใช้ — ยาว 61 หน่วย)
#   (18 ต.ค. ค่ำ) ผู้ใช้: "ทำให้มันยาวขึ้นหน่อย เวลาง้างมันจะได้ดูดี" — เดิม 0.18 ทั้งคู่ (11 px หัวลูกจมในใบมีดกลางด้าม)
ARROW_LEN = 0.30               # ~18 px: ง้างสุดหัวลูกเลยปลายใบมีดหน้าด้าม ~4 px
ARROW_W = 0.22
ARROW_ROT = [0.0, 90.0, 90.0]   # ปลายชี้หน้า (z 90) + หมุนรอบก้าน 90 ตามที่ผู้ใช้แก้ใน rig (Blockbench [0, -90, 90])
ARROW_SCALE = ARROW_LEN         # (ชื่อเดิม — ใช้ในหัวไฟล์ geometry)
ARROW_FROM_RIG = True           # (19 ต.ค. ดึก) ลูกธนู = ที่ผู้ใช้แก้ใน rig (bow_models.rig_arrow) — ไม่มี rig = ย่อจากต้นฉบับแบบเดิม
BOW_TEX = None


# ═════════════════════════════ geometry ═════════════════════════════

def player_bones():
    """bone ทั้งหมดของ geometry.mb_player_bow: โครงตัว (ไม่มีเมช) + bow_hand (มุมตั้งต้น) + bow_grip (ข้อมือ) + ธนู + ลูกที่พาด
    bow_hand rotation [90, 0, 90]: แกนธนู (Blockbench) หน้า (-x) -> ตามแขนลงมือ / ปีกบน (+y) -> แกนกำมือ (หน้า ตอนแขนห้อย)
      = แขนยื่นไปข้างหน้า -> ธนูตั้ง ลูกชี้หน้า (ข้อมือตรง) / แขนห้อย -> ธนูนอนข้างตัว ปีกชี้หน้า-หลัง"""
    skel = [b for b in jsonc.load(str(SKELETON_FROM))["minecraft:geometry"][0]["bones"] if b["name"] not in WEAPON_BONES]
    raw = bm.bones_raw()
    sx, sz = bm.string_x(raw)
    placed, G = bm.placed(raw)
    body, arrow = bm.arrow_split(placed)
    hand = [float(x) for x in bm.HAND]
    out = [dict(b) for b in skel]
    out.append({"name": "bow_hand", "parent": "PRightArm2", "pivot": hand, "rotation": list(HAND_ROT), "mesh": None})
    out.append({"name": "bow_grip", "parent": "bow_hand", "pivot": hand, "rotation": [0, 0, 0], "mesh": None})
    for b in body:
        out.append(dict(b, parent=b["parent"] or "bow_grip"))
    # ลูกที่พาดสาย: เมชตั้ง (ปลาย +y) -> หมุน z 90 รอบรอยบาก (ปลายชี้หน้า +x) / รอยบากอยู่ที่สายตอนพัก
    #   ย่อ ARROW_SCALE (เล็กกว่าคันธนู): แขนตัวคนสั้น ง้างสุดมือห่างด้าม ~9 px -> ลูก ~11 px หัวลูกเลยด้ามนิดเดียว
    nock = (np.array([sx, bm.NOCK_Y, sz]) - G) * bm.SCALE + bm.HAND
    ra = bm.rig_arrow(placed) if ARROW_FROM_RIG else None
    if ra is not None:                            # (19 ต.ค. ดึก) ลูกที่ผู้ใช้แก้ใน rig (ตำแหน่ง + ก้านยาว) — ดู bow_models.rig_arrow
        out.append({"name": "bow_arrow", "parent": "bow_riser", "pivot": ra["pivot"], "rotation": ra["rotation"], "mesh": ra["mesh"]})
        return out
    a0 = next(b for b in raw if b["name"] == "bow_arrow")["mesh"]
    P = np.array(a0.positions, float)
    bot = np.array([float(np.median(P[:, 0])), float(P[:, 1].min()), float(np.median(P[:, 2]))])
    k = (ARROW_W, ARROW_LEN, ARROW_W)            # แกนยาวของลูก = y (ไฟล์ผู้ใช้ตั้งลูกไว้แนวตั้ง)
    am = a0.transformed(lambda p: [round(float((p[i] - bot[i]) * k[i] + nock[i]), 5) + 0.0 for i in range(3)])
    out.append({"name": "bow_arrow", "parent": "bow_riser", "pivot": [round(float(x), 5) + 0.0 for x in nock],
                "rotation": list(ARROW_ROT), "mesh": am})
    return out


def arrow_length():
    raw = bm.bones_raw()
    a = next(b for b in raw if b["name"] == "bow_arrow")
    P = np.array(a["mesh"].positions, float)
    return float(P[:, 1].max() - P[:, 1].min()) * ARROW_LEN


# ═════════════════════════════ rig (FK/IK จาก weapons5_anims) ═════════════════════════════

class BowRig(wa.Rig):
    def __init__(self):
        self.key = "bow"
        self.w = dict(hand="bow_grip", axis=(-1, 0, 0), side=(0, 1, 0), grip=(0, 0, 0), tip=14, butt=-14)
        self.b = {}
        for b in jsonc.load(str(MODELS / "EpicFight_body.geo.json"))["minecraft:geometry"][0]["bones"]:
            self._add(b)
        self.geo = player_bones()
        for b in self.geo:
            if b["name"].startswith("bow"):
                self._add(b)
        self.hand = "bow_grip"
        self.hand_bones = ["bow_grip"]
        self.bow_bones = [b["name"] for b in self.geo if b["name"].startswith("bow") and b["name"] != "bow_hand"]
        self.bones = wa.BODY_BONES + self.bow_bones
        self.mesh = None

    # ---- จุดต่าง ๆ ของธนู (แกน Blockbench ของ pose_preview) ----
    def pt(self, W, bone, p_game):
        """จุดในพิกัดเกม (ไฟล์ geometry) ที่เกาะ bone -> โลก"""
        p = np.array([-p_game[0], p_game[1], p_game[2]], float)
        return self.point(W, bone, p)

    def tris(self, W):
        global BOW_TEX
        if BOW_TEX is None:
            BOW_TEX, _t = bm.texture()
            BOW_TEX = np.asarray(BOW_TEX)
        th, tw = BOW_TEX.shape[:2]
        out = []
        for b in self.geo:
            m = b.get("mesh")
            if m is None or b["name"] not in W:
                continue
            M, O = W[b["name"]]
            piv = self.b[b["name"]]["pivot"]
            P = np.array(m.positions, float)
            Pb = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
            Wp = (Pb - piv) @ M.T + O
            for f in m.faces:
                ids = [pi for pi, _ui in f]
                uv = np.array([m.uvs[ui] for _pi, ui in f]).mean(0)
                px = BOW_TEX[min(th - 1, max(0, int((1 - uv[1]) * th))), min(tw - 1, max(0, int(uv[0] * tw)))]
                col = tuple(int(c) for c in px[:3]) if px[3] > 20 else (90, 90, 100)
                col = tuple(max(c, 45) for c in col)
                for j in range(1, len(ids) - 1):
                    out.append((col, [Wp[ids[0]], Wp[ids[j]], Wp[ids[j + 1]]]))
        return out

    def weapon_points(self, W, n=9):
        pts = []
        for b in self.geo:
            m = b.get("mesh")
            if m is None or b["name"] not in W or b["name"] == "bow_arrow":
                continue
            M, O = W[b["name"]]
            piv = self.b[b["name"]]["pivot"]
            P = np.array(m.positions, float)[:: max(1, len(m.positions) // 20)]
            Pb = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
            pts.append((Pb - piv) @ M.T + O)
        return np.vstack(pts)


def render(rig, clips, path, times=None, n=6, views=("3/4", "front", "side", "top"), scale=2.7, cw=230, ch=300):
    from PIL import Image, ImageDraw
    import weapons5_preview as wp
    V = {"3/4": pp.cam_view(35, 18), "front": pp.VIEWS["หน้า"], "side": pp.VIEWS["ข้างขวา"], "top": pp.VIEWS["บน"],
         "back34": pp.cam_view(150, 18), "left34": pp.cam_view(-45, 18)}
    rows = []
    for name, clip in clips:
        L = float(clip.get("animation_length") or 0) or (pp.key_times(clip)[-1] if pp.key_times(clip) else 0)
        ts = times or ([round(L * k / (n - 1), 3) for k in range(n)] if L > 0 and n > 1 else [0.0])
        for vn in views:
            img = Image.new("RGB", (cw * len(ts), ch + 18), (246, 246, 240))
            d = ImageDraw.Draw(img)
            d.text((5, 3), f"{name} [{vn}] L={L}", fill=(0, 0, 0))
            for j, t in enumerate(ts):
                W = rig.fk(pp.clip_values(clip, t))
                box = (j * cw, 18, (j + 1) * cw, 18 + ch)
                d.rectangle(box, outline=(205, 205, 205))
                d.text((box[0] + 4, box[1] + 3), f"{t:.2f}", fill=(70, 70, 70))
                wp.draw(img, box, wa.body_polys(rig, W), rig.tris(W), V[vn], scale)
            rows.append(img)
    Wd = max(r.width for r in rows)
    out = Image.new("RGB", (Wd, sum(r.height for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)
    return path


def all_clips():
    out = {}
    for f in (RP / "animations").glob("*.json"):
        for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
            out.setdefault(k.replace(CLIP, ""), c)
    return out




# ═════════════════════════════ ท่าง้าง (IK) ═════════════════════════════

wa.WRIST["bow_grip"] = (0, 2, 1)       # ข้อมือ: x = หมุนรอบทางลูก (เอียงคันธนู) / z = งอขึ้นลง / y = ส่ายซ้ายขวา


def base_vals(b1=(0, 0, 0), b2=(0, 0, 0), root=((0, 0, 0), (0, 0, 0))):
    vals = {b: ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0]) for b in wa.BODY_BONES}
    vals["PRoot"] = (list(root[0]), list(root[1]))
    vals["PBody1"] = (list(b1), [0, 0, 0])
    vals["PBody2"] = (list(b2), [0, 0, 0])
    return vals


def solve_aim(rig, vals, A, f, up, L_range=(7.0, 15.0), prev=None, elbow_max=-4.0):
    """มือซ้าย (รอยบาก) ที่ A / ทางลูก f / ปีกบนไปทาง up -> หา L (ระยะมือซ้าย-ด้าม) ที่แขนขวาเกือบตรงแล้วแก้ IK แขนขวา
    คืน (vals, L, err)"""
    A, f = np.asarray(A, float), wa.unit(f)
    best = None
    for L in np.arange(L_range[0], L_range[1] + 1e-9, 0.5):
        G = A + f * L
        v, err, x = wa.solve_right(rig, vals, G, f, up, prev=prev, side_w=200)
        elbow = v["PRightArm2"][0][0]
        ok = err[0] < 0.25 and err[1] < 3 and elbow <= elbow_max
        if ok and (best is None or L > best[1]):
            best = (v, L, err, x)
    if best is None:
        raise SystemExit("✘ ท่าง้าง: แขนขวาเอื้อมไม่ถึง (ลองขยับจุดมือซ้าย/บิดตัว)")
    return best


def render_grid(rig, rows, path, views=("3/4", "front", "side", "top", "back34"), scale=4.0, cw=260, ch=300):
    """รูปตรวจ: แถว = (ชื่อ, vals) / คอลัมน์ = มุมกล้อง"""
    from PIL import Image, ImageDraw
    import weapons5_preview as wp
    V = {"3/4": pp.cam_view(35, 18), "front": pp.VIEWS["หน้า"], "side": pp.VIEWS["ข้างขวา"], "top": pp.VIEWS["บน"],
         "back34": pp.cam_view(150, 18), "left34": pp.cam_view(-45, 18)}
    img = Image.new("RGB", (cw * len(views), (ch + 16) * len(rows)), (246, 246, 240))
    d = ImageDraw.Draw(img)
    for i, (name, vals) in enumerate(rows):
        W = rig.fk(vals)
        for j, vn in enumerate(views):
            box = (j * cw, i * (ch + 16) + 16, (j + 1) * cw, (i + 1) * (ch + 16))
            d.rectangle(box, outline=(205, 205, 205))
            d.text((box[0] + 4, box[1] - 14), f"{name} [{vn}]", fill=(0, 0, 0))
            wp.draw(img, box, wa.body_polys(rig, W), rig.tris(W), V[vn], scale)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


# ═════════════════════════════ ธนูโก่ง + ลูกพาดสาย ═════════════════════════════

LIMB = ("bow_up_limb", "bow_dn_limb")
TIP = ("bow_up_tip", "bow_dn_tip")
STRING = ("bow_up_string", "bow_dn_string")     # วงกลมที่ปลายปีก (pivot ปลายปีก)
CORD = ("bow_up_cord", "bow_dn_cord")            # (19 ต.ค.) ตัวสาย — กลุ่มลูกของ STRING (ผู้ใช้แยกสายกับวงกลม) หมุนอันนี้ตอนง้าง
TIP_K = 0.6          # ปลายปีกงอตามปีก (สัดส่วน)
LEGS = ("PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2")
ARM_LAYER = [b for b in wa.BODY_BONES if b != "PRoot" and b not in LEGS]    # เลเยอร์แขน: ไม่คีย์ PRoot / ขา (ขาเดินตามท่าเดิน)


def nock_rest_bb(rig):
    p = next(b for b in rig.geo if b["name"] == "bow_arrow")["pivot"]
    return np.array([-p[0], p[1], p[2]], float)


def cord_end_bb(rig, s):
    """ปลายสายฝั่งกลางคัน (จุดที่ต้องไปถึงมือ) — พิกัดก่อนหมุน bone (แกน Blockbench) จากเมชของ CORD[s]"""
    b = next(x for x in rig.geo if x["name"] == CORD[s])
    P = np.array(b["mesh"].positions, float)
    piv = np.array(b["pivot"], float)
    far = P[np.argsort(-np.linalg.norm(P - piv, axis=1))[:4]]
    c = far.mean(0)
    return np.array([-c[0], c[1], c[2]], float)


def bow_rest(vals):
    v = dict(vals)
    for s in range(2):
        for b in (LIMB[s], TIP[s], STRING[s], CORD[s]):
            v[b] = ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    v["bow_arrow"] = ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    return v


def bow_draw(rig, vals, N):
    """ดึงสายให้รอยบาก (กลางสาย) ไปอยู่ที่ N (โลก): ปีกบน/ล่างงอเท่ากัน (มุมกลับข้าง) + สายสองท่อนหมุนมาบรรจบ — สายไม่ยืด
    + ลูกธนูเลื่อนตาม (รอยบากที่ N) -> (vals, คลาด px)"""
    # (19 ต.ค.) จุดปลายสาย = เมชของ CORD (พิกัดก่อนหมุน) — เดิมใช้รอยบากตอนพัก (พิกัดหลังหมุน) ผิดแกนนิดหน่อย / หมุนเฉพาะตัวสาย วงกลมอยู่กับปลายปีก
    ends = [cord_end_bb(rig, 0), cord_end_bb(rig, 1)]
    N = np.asarray(N, float)

    def put(x):
        th, ps = x
        v = dict(vals)
        for s, sg in ((0, 1.0), (1, -1.0)):
            v[LIMB[s]] = ([0.0, 0.0, sg * th], [0.0, 0.0, 0.0])
            v[TIP[s]] = ([0.0, 0.0, sg * TIP_K * th], [0.0, 0.0, 0.0])
            v[CORD[s]] = ([0.0, 0.0, sg * ps], [0.0, 0.0, 0.0])
        return v

    def cost(x):
        W = rig.fk(put(x))
        e1 = rig.point(W, CORD[0], ends[0]) - N
        e2 = rig.point(W, CORD[1], ends[1]) - N
        return float(e1 @ e1 + e2 @ e2) + 1e-4 * float(x[0] ** 2 + x[1] ** 2)

    best = None
    for st in ([0, 0], [10, -20], [-10, 20], [15, 30], [-15, -30]):
        r = minimize(cost, np.array(st, float), method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9, "maxiter": 4000})
        if best is None or r.fun < best.fun:
            best = r
    v = put(best.x)
    W = rig.fk(v)
    par = rig.b["bow_arrow"]["parent"]
    PM, PO = W[par]
    rel = rig.b["bow_arrow"]["pivot"] - rig.b[par]["pivot"]
    off = PM.T @ (N - PO) - rel
    v["bow_arrow"] = ([0.0, 0.0, 0.0], [-float(off[0]), float(off[1]), float(off[2])])
    return v, math.sqrt(max(0.0, best.fun)), best.x


def aim_pose(rig, twist=(-60, -25), A=(-1.2, 1.0, -4.2), f=(0, 0, -1), up=(0.12, 1, 0), draw=1.0, base=None, reach=7.9,
             look=(0, 0), prev=None):
    """ท่าง้าง: A = จุดมือซ้ายตอนง้างสุด เทียบคอ (pivot PHead — ข้างคาง) / f = ทางลูก / up = ปีกบน / draw 0..1 (0 = มือซ้ายจับสายตอนพัก)
    base = vals ของ PRoot/ขา (ท่าสกิลทั้งตัว) -> (vals, รายงาน, ผลดิบแขนขวา)"""
    vals = base_vals(b1=(0, twist[0], 0), b2=(0, twist[1], 0))
    if base:
        for b in ["PRoot"] + list(LEGS):
            if b in base:
                vals[b] = (list(base[b][0]), list(base[b][1]))
    f, up = wa.unit(f), wa.unit(up)
    W = rig.fk(vals)
    A = W["PHead"][1] + np.asarray(A, float)
    S = W["PRightArm1"][1]
    d = A - S
    b = 2 * float(d @ f)
    c = float(d @ d) - reach * reach
    L = (-b + math.sqrt(max(0.0, b * b - 4 * c))) / 2
    G = A + f * L
    v, err, x = wa.solve_right(rig, vals, G, f, up, prev=prev, side_w=200,
                               extra=lambda W, x: 0.05 * (x[3] + 10) ** 2 + 0.01 * x[6] ** 2)
    W = rig.fk(bow_rest(v))
    brace = float(np.linalg.norm(rig.point(W, "bow_arrow", nock_rest_bb(rig)) - rig.weapon_frame(W)[0]))   # pivot ลูก = รอยบาก (ไม่ขยับตามมุมตัวเอง)
    Gw, Fw, _Sw = rig.weapon_frame(W)
    N = Gw - Fw * (brace + draw * max(0.0, L - brace))
    v, e2, _xl = wa.solve_left(rig, v, N)
    v = wa.look(rig, v, look[0], look[1], limit=95)
    if draw > 0:
        v, e3, _bx = bow_draw(rig, v, N)
    else:
        v, e3 = bow_rest(v), 0.0
    return v, {"L": round(L, 2), "arm": tuple(round(e, 2) for e in err), "left": round(e2, 2), "string": round(e3, 3),
               "elbow": round(v["PRightArm2"][0][0], 1)}, x


# ═════════════════════════════ ชุดท่า ═════════════════════════════

AIM_FULL = dict(twist=(-60, -25), A=(-1.2, 1.0, -4.2), f=(0, 0, -1), up=(0.12, 1, 0))      # ง้างสุด: มือซ้ายข้างคาง
AIM_START = dict(twist=(-30, -10), A=(-1.2, 1.0, -4.2), f=(0, -0.38, -0.92), up=(0.12, 1, 0))  # ยกธนูขึ้น ปลายลูกชี้ต่ำ (ปีกล่างไม่ชนขา)
SKILL2_UP = (0.6, 1, 0)        # สกิล 2 เอียงคันธนู ~30° (ยิงสายฟ้า)


def _with(vals, src, bones):
    v = dict(vals)
    for b in bones:
        if b in src:
            v[b] = (list(src[b][0]), list(src[b][1]))
    return v


def released(rig, P, back=(0.0, 0.4, 1.8)):
    """ปล่อยลูก: ธนูคืนรูป (สายดีด) + มือซ้ายเปิดถอยหลัง back (แกนลำตัว: x ขวา / y บน / z หลัง)"""
    v = bow_rest(P)
    W = rig.fk(v)
    H = rig.point(W, "PLeftArm2", wa.HAND_L) + rig.torso(W, d=back)
    v, _e, _x = wa.solve_left(rig, v, H)
    return v


def stand_vals(clip_name):
    c = all_clips()[clip_name]
    return {b: (list(r), list(p)) for b, (r, p) in pp.clip_values(c, 0.0).items()}


def clip(rig, keys, length, bones, loop=None, override=False, extra=None):
    """keys = [(เวลา, vals)] -> คลิป linear (ทุก bone คีย์เวลาเดียวกัน — ตัดคีย์ที่อยู่บนเส้นตรง) / extra = ช่องที่เขียนเอง"""
    keep = rig.bones
    rig.bones = list(bones)
    try:
        c = wa.make_clip(rig, keys, length, loop="hold" if loop == "hold" else bool(loop))
    finally:
        rig.bones = keep
    out = {}
    if loop == "hold":
        out["loop"] = "hold_on_last_frame"
    if override:
        out["override_previous_animation"] = True
    out["animation_length"] = round(length, 4)
    out["bones"] = c["bones"]
    for b, ch in (extra or {}).items():
        out["bones"].setdefault(b, {}).update(ch)
    return out


def arrow_scale(show, hide=None):
    """ช่อง scale ของลูกที่พาดสาย: โผล่ที่ show / หายที่ hide (step)"""
    ch = {"0.0": [0, 0, 0], wa.tkey(show): {"pre": [0, 0, 0], "post": [1, 1, 1]}}
    if hide is not None:
        ch[wa.tkey(hide)] = {"pre": [1, 1, 1], "post": [0, 0, 0]}
    return {"bow_arrow": {"scale": ch}}


def design(rig, log=print):
    """ท่าทั้งชุด -> {ชื่อคลิป: คลิป}"""
    bow = [b for b in rig.bow_bones if b != "bow_grip"]
    arm = ARM_LAYER + ["bow_grip"] + bow
    full = wa.BODY_BONES + ["bow_grip"] + bow
    out = {}
    # ---- ยิงปกติ (เลเยอร์แขน) ----
    P2, r2, x2 = aim_pose(rig, draw=1.0, **AIM_FULL)
    P0, r0, x0 = aim_pose(rig, draw=0.0, prev=x2, **AIM_START)
    log(f"  ง้างสุด {r2} / เริ่ม {r0}")
    out["Bow-Aim"] = clip(rig, [(0.0, P0), (0.6, P2)], 0.6, arm, loop="hold", override=True)
    out["Bow-Aim-End"] = clip(rig, [(0.0, released(rig, P2)), (0.25, P0)], 0.25, arm, loop="hold", override=True)
    # ---- สกิล (ทั้งตัว) — (19 ต.ค.) แบบ "ปาว ๆ" เริ่ม/จบที่ท่ายืนถือธนู: tools/bow_moves.py ----
    import bow_moves
    out.update(bow_moves.design_skills(rig, log=log, prev=x2))
    return out


def check(rig, clips, log=print):
    bad = 0
    for n, c in clips.items():
        probs = [p for p in wa.check_clip(rig, n, c, ground_ok=True) if not p.startswith("fast-bow")]
        if probs:
            bad += 1
            log(f"  ⚠ {n}: {', '.join(probs)}")
    return bad


def preview(clips=None):
    import bow_moves
    rig = BowRig()
    clips = clips or design(rig)
    mv = bow_moves.movement_set()
    bow_moves.check_move(rig, mv)
    rows0 = []
    for n in ("Stand-Bow", "Walk-Bow", "Run-Bow", "Crouch-Walk-Bow", "Jump-Bow", "Run-Start-Bow"):
        c = mv[n]
        L = float(c.get("animation_length") or 0) or 1.0
        for t in (0.0, L * 0.25, L * 0.75):
            rows0.append((f"{n} {t:.2f}", pp.clip_values(c, t)))
    render_grid(rig, rows0, OUT / "bow_move.png", views=("3/4", "side", "front"), scale=3.0, cw=230, ch=270)
    rows = []
    for n, c in clips.items():
        L = float(c["animation_length"])
        for t in np.linspace(0, L, 5):
            rows.append((f"{n} {t:.2f}", pp.clip_values(c, t)))
    p = render_grid(rig, rows, OUT / "bow_set.png", views=("3/4", "side", "front", "back34"), scale=3.6, cw=230, ch=270)
    check(rig, clips)
    return p, clips


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["preview"]:
        p, clips = preview()
        (OUT / "bow_set.json").write_text(json.dumps(clips, ensure_ascii=False, indent=1), encoding="utf-8")
        print(p)

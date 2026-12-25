# -*- coding: utf-8 -*-
"""
scifi_bow_install.py — ธนูใหม่ (sci-fi) ที่ผู้ใช้จัดใน rig เข้าแอดออนแทนธนูเดิม  (23 ต.ค. 2026)
  ผู้ใช้: "ผมจัดโมเดลเสร็จแล้ว เอาเข้าไปแทนโมเดลธนูเก่าให้หน่อย จะได้เชื่อมกับอนิเมชั่นที่เคยทำแล้วด้วยเลย แต่ก็ต้องปรับอนิเมชั่นของธนูแค่นั้น"
        + "แล้วก็เอาลูกธนูอันเก่ามาด้วย มาแทนลูกธนูนี้"
  ต้นทาง: sci-fi-bow-body.bbmodel (rig ที่ผู้ใช้จัดแล้ว 23 ต.ค. 00:06) / ลูกธนูเดิม = bow-model.bbmodel (rig เดิม) + mb_player_bow.geo.json เดิม (UV ในลาย bow.png เดิม)
  1) rig (ไฟล์ผู้ใช้ สำรองก่อน):
     - ลูกธนูใหม่ (8 ชิ้น) ออก -> ลูกเดิม (เมช / pivot / มุมเดิมของ rig เดิม — กลุ่ม bow_arrow uuid เดิม = ท่าเลื่อนลูกเดิมใช้ได้)
     - ตัวคนกลับไปใช้ลายสกิน (หน้าตัวคนทุกหน้าโดนเปลี่ยนเป็นลายธนู)
     - ท่า: กลุ่มที่ผู้ใช้ลบ bow_up_limb / bow_dn_limb (คีย์งอกิ่งตอนง้าง ±27.5) -> ย้ายคีย์ไป bow_up_limb2 / bow_dn_limb2_03 (กลุ่มที่เป็นกิ่งตอนนี้)
       + pivot bow_dn_limb2_03 = โคนกิ่งล่าง (กระจกของ bow_up_limb2 รอบกลางคัน — เดิมเป็นกลางชิ้นที่ตัวแยกชิ้นตั้งให้)
     - path ท่ากลับไปที่ไฟล์ท่าธนูของแพ็ก (Save All Animations = ลงแพ็กแบบ rig เดิม)
  2) ไฟล์ท่าธนูของแพ็ก: เปลี่ยนชื่อ bone 2 ตัวเดียวกัน (ค่าคีย์เดิม)
  3) ลาย textures/attachables/bow.png ใหม่ 2048x2048 (เท่าเดิม): ลายธนูใหม่ (1024) ซ้ายบน / ชิ้นลายลูกธนูเดิม (ตัดจาก bow.png เดิม) เรียงด้านล่าง
  4) geometry: mb_player_bow = โครงตัวเดิม + ธนูจาก rig (สูตรเดียวกับ Blockbench export — export_rig_geo.py) /
     mb_bow_attach = สะพายหลังสูตรเดิม (เฉียง 35° รอบจุดมือ) / mb_bow_arrow = ลูกที่ยิง (UV ใหม่) / mb_bow_loc = locator ปลายลูกจากท่า
  การหมุน: คำนวณในแกน Blockbench (Rz·Ry·Rx ค่าในไฟล์) แล้วกลับ x = เหมือนที่ Blockbench แสดง/ส่งออก (ym.mat_rot กลับทิศแกน y/z — ไม่ใช้)
  (23 ต.ค. 01:10) ผู้ใช้: "ปรับโมเดลของธนูตามใน bbmodel ให้หน่อย ผมได้ทำการปรับ pivot ใหม่ในแต่ละส่วน กับปรับโมเดลธนูใหม่นิดหน่อยด้วย
        แล้วก็ปรับตำแหน่งลูกธนูด้วย" + "bow_riser_38 อันนี้เป็นต้นแบบที่ผมทำการเชื่อม rig model แล้วก็ทำอีกฝั่งให้หน่อย"
     -> mirror_side: ฝั่งบน (bow_riser_30 ลงไป) = กระจกของฝั่งล่างต้นแบบ (bow_riser_38 ลงไป) รอบ y ของ pivot ต้นแบบ:
        pivot / มุมตั้งต้น ของกลุ่มคู่กัน (จับคู่จากเมชที่ตรงกันเมื่อสะท้อน) + จุดเมชฝั่งบน snap ให้ตรงกระจกเป๊ะ (เมชเดิมของผู้ใช้ ไม่สร้างใหม่)
        กลุ่มโคนกิ่งบนเปลี่ยนชื่อตามต้นแบบ (bow_dn -> bow_up) / คีย์งอกิ่งเดิม -> bow_up / bow_dn
     ลูกธนู: ลูกเดิมในเกม (UV) จับคู่จุดกับลูกใน rig (ตำแหน่งที่ผู้ใช้ย้าย) ทีละจุด
  python tools/scifi_bow_install.py          (รันซ้ำได้: rig ที่แก้แล้ว = ข้ามส่วนนั้น / ไฟล์ท่าที่เปลี่ยนชื่อแล้ว = ข้าม)
"""
import base64
import copy
import io
import json
import math
import re
import shutil
import sys
import time
import uuid
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import bb_render as br  # noqa: E402
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402
import pose_preview as pp  # noqa: E402

WORK = TOOLS.parent
SRC = WORK / "EpicFight - YKatana - Scythe"
PACK = _pp.pack_path(SRC)
RP = PACK / "RP"
RIG = SRC / "sci-fi-bow-body.bbmodel"
OLD_RIG = WORK / "_backup" / "ธนูเก่า Pink Bow (rig เดิม - อย่าเปิด Save All)" / "bow-model.bbmodel"   # (23 ต.ค. 21:20) ย้ายออกจากแพ็ก — อ่านลูกธนูเดิมอย่างเดียว
GEO = RP / "models/entity/mb_player_bow.geo.json"
ATT = RP / "models/entity/mb_bow_attach.geo.json"
FLY = RP / "models/entity/mb_bow_arrow.geo.json"
LOC = RP / "models/entity/mb_bow_loc.geo.json"
TEX = RP / "textures/attachables/bow.png"
ANIMS = [RP / "animations/Bow-EpicFight.animation.json", RP / "animations/Bow-Move-EpicFight.animation.json"]
CLIP = "animation.player_Epic_Fight."
BACKUP = WORK / "_backup" / f"scifi_bow_{time.strftime('%Y%m%d-%H%M%S')}"
MARK = "สร้างโดย tools/scifi_bow_install.py"

RENAME = {}   # (08:40) เลิกย้ายคีย์งอกิ่งของ rig เดิม (bow_up_limb/bow_dn_limb -> bow_up/bow_dn) — ผู้ใช้ทำท่าธนูชุดใหม่เองแล้ว (Bow-Aim / End = ต้นแบบ)
PACK_RENAME = {"bow_up_limb": "bow_up", "bow_up_limb2": "bow_up", "bow_dn_limb": "bow_dn", "bow_dn_limb2_03": "bow_dn"}   # ชื่อในไฟล์ท่าแพ็ก (รอบก่อน -> ตอนนี้)
RIG_ATLAS = "sci-fi-bow-rig-atlas.png"            # ลายแผ่นเดียวของ rig: บน = bow-rig-atlas เดิม (สกิน + ลูกธนูเดิม) / ล่างซ้าย = scifi_bow
ARROW_REF = TOOLS / "scifi_bow_arrow_ref.json"      # ลูกธนูเทียบตัวธนู ณ ตอนที่คีย์ตำแหน่งลูกในไฟล์ท่าตั้งไว้
ARROW_REF_BOW = "bow_riser_60"                      # เมชตัวธนูที่ใช้เทียบ (ด้ามใหญ่)
TEMPLATE, OTHER = "bow_riser_38", "bow_riser_30"   # ฝั่งต้นแบบที่ผู้ใช้ทำ (ล่าง) -> อีกฝั่ง (บน)
SEMANTIC = {"bow_dn": "bow_up", "bow_dn_deco": "bow_up_deco", "bow_dn_tip": "bow_up_tip", "bow_dn_string": "bow_up_string"}   # ชื่อที่ตามต้นแบบ
ARROW = "bow_arrow"
HAND = "bow_hand"
ATLAS = (2048, 2048)                               # (23 ต.ค.) ลายลูกเดิมกระจายกว้าง ~1200 px -> วางใต้ลายธนูใหม่ (ขนาดเท่าลายเดิม)
BOW_W = 1024                                       # ลายธนูใหม่วางซ้าย 1024x1024
BACK_ROT, BACK_AT = -35.0, (0.0, 30.0, 2.7)        # สะพายหลัง: แบบ build_bow.py (หมุนรอบจุดมือ แล้วย้ายไปจุดผูก offhand-back)
LOC_AT = {"mb_bw_shot": ("Bow-Aim", None), "mb_bw_s2": ("Skill-Bow-2", 1.0)}   # = patch_bow_fx.LOC_AT (None = ท้ายคลิป)


PENDING = []          # (path, bytes) — เขียนตอนท้ายหลังตรวจผ่านหมด (--dry = ไม่เขียน)


def say(m):
    print(m)


def stage(p, data):
    p = Path(p)
    if p.exists() and p.read_bytes() == data:
        return False
    PENDING.append((p, data))
    return True


def commit(dry):
    if not dry and RIG_MTIME[0] is not None and RIG.stat().st_mtime_ns != RIG_MTIME[0]:
        raise SystemExit("✘ rig ถูก Save ใหม่ระหว่างรัน (ผู้ใช้ยังแก้อยู่) — ไม่เขียนอะไรเลย รันใหม่อีกครั้ง")
    for p, data in PENDING:
        if dry:
            say(f"  (dry) จะเขียน {p.resolve().relative_to(WORK)} {len(data):,} ไบต์")
            continue
        backup(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        if p.suffix == ".json":
            jsonc.load(str(p))


def backup(p):
    p = Path(p)
    if p.exists():
        dst = BACKUP / p.resolve().relative_to(WORK)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)


def r5(x):
    return round(float(x) + 0.0, 5) + 0.0


def tex_image(t):
    return Image.open(io.BytesIO(base64.b64decode(t["source"].split(",", 1)[1]))).convert("RGBA")


def outline(d):
    """{uuid: (node, parent uuid)} ของกลุ่ม + {element uuid: parent uuid}"""
    gnode, epar = {}, {}

    def walk(n, par):
        gnode[n["uuid"]] = (n, par)
        for k in n["children"]:
            if isinstance(k, str):
                epar[k] = n["uuid"]
            else:
                walk(k, n["uuid"])
    for n in d["outliner"]:
        if not isinstance(n, str):
            walk(n, None)
    return gnode, epar


def subtree(node):
    gs, es = [], []

    def walk(n):
        gs.append(n["uuid"])
        for k in n["children"]:
            if isinstance(k, str):
                es.append(k)
            else:
                walk(k)
    walk(node)
    return gs, es


# ───────────────────────────── 1) rig ─────────────────────────────

def mrot(r):
    """มุมกลุ่มเมื่อสะท้อนรอบระนาบ y คงที่ (M = diag(1,-1,1)): M·Rz(c)·Ry(b)·Rx(a)·M = Rz(-c)·Ry(b)·Rx(-a)"""
    return [r5(-r[0]), r5(r[1]), r5(-r[2])]


def rendered(d):
    """{element uuid: (keys, P, A)} — P = จุดที่เห็นตอนยืนในกรอบดิบของ bow_hand / A = 4x4 จาก (Re·v + origin) ไปกรอบนั้น"""
    Gw, Ew = br.world(d, {})
    hand = next(g for g in d["groups"] if g["name"] == HAND)
    inv = np.linalg.inv(Gw[hand["uuid"]])
    out = {}
    for e in d["elements"]:
        if e.get("type") != "mesh" or e["uuid"] not in Ew:
            continue
        A = inv @ Ew[e["uuid"]][0]
        o, Re = np.array(e.get("origin", [0, 0, 0]), float), br.R(e.get("rotation", [0, 0, 0]))
        keys = list(e["vertices"])
        P = np.array([(A @ np.append(Re @ np.array(e["vertices"][k], float) + o, 1.0))[:3] for k in keys])
        out[e["uuid"]] = (keys, P, A)
    return out


def nn(Pa, Pb):
    """ระยะไกลสุดของจุดใน Pa ถึงจุดที่ใกล้สุดใน Pb (สองทาง)"""
    dist = np.sqrt(((Pa[:, None, :] - Pb[None, :, :]) ** 2).sum(-1))
    return float(max(dist.min(1).max(), dist.min(0).max())), dist


def single_atlas(d):
    """(23 ต.ค. 01:16) rig มี 2 แผ่น (bow-rig-atlas = สกิน + ลูกธนูเดิม / scifi_bow = ธนูใหม่) แต่ Bedrock ใน Blockbench แสดงแผ่นเดียวทั้งโมเดล
    (Save 00:06 = ทุกหน้าแผ่น 1 -> ตัวคนเป็นลายธนู / 01:10 = ทุกหน้าแผ่น 0 -> ธนูเป็นลายสกิน) -> รวมเป็นแผ่นเดียว 2048x2048 (uv 256x256):
    ครึ่งบน = bow-rig-atlas เดิมทั้งแผ่น (uv ตัวคน + ลูกธนูเดิมเท่าเดิม) / ล่างซ้าย 1024 = scifi_bow (uv เมชธนู: u/2, v + 128)"""
    if len(d["textures"]) == 1 and d["textures"][0]["name"] == RIG_ATLAS:
        return []
    names = [t["name"] for t in d["textures"]]
    if sorted(names) != ["bow-rig-atlas.png", "scifi_bow.png"]:
        raise SystemExit(f"✘ ลายใน rig ไม่ใช่ 2 แผ่นเดิม ({names}) — รวมแผ่นเองไม่ได้")
    ot, st = d["textures"][names.index("bow-rig-atlas.png")], d["textures"][names.index("scifi_bow.png")]
    oimg, simg = tex_image(ot), tex_image(st)
    if simg.size != (BOW_W, BOW_W):
        simg = simg.resize((BOW_W, BOW_W), Image.LANCZOS)
    ouw, ouh = float(ot["uv_width"]), float(ot["uv_height"])
    ppu = oimg.width / ouw                                  # px ต่อ 1 uv (8)
    if abs(oimg.height / ouh - ppu) > 1e-6:
        raise SystemExit("✘ bow-rig-atlas: px ต่อ uv แกน u/v ไม่เท่ากัน")
    img = Image.new("RGBA", (oimg.width, oimg.height + BOW_W), (0, 0, 0, 0))
    img.paste(oimg, (0, 0))
    img.paste(simg, (0, oimg.height))
    suw, suh = float(st["uv_width"]), float(st["uv_height"])
    G = {g["uuid"]: g for g in d["groups"]}
    gnode, epar = outline(d)
    arrow = {k for k in subtree(gnode[next(u for u, g in G.items() if g["name"] == ARROW)][0])[1]}
    hand = set(subtree(gnode[next(u for u, g in G.items() if g["name"] == HAND)][0])[1])
    nb = 0
    for e in d["elements"]:
        bow = e["uuid"] in hand and e["uuid"] not in arrow and e.get("type") == "mesh"
        for f in e.get("faces", {}).values():
            if f.get("texture") is None:
                continue
            f["texture"] = 0
            if bow:
                nb += 1
                f["uv"] = {v: [r5(uv[0] / suw * BOW_W / ppu), r5((oimg.height + uv[1] / suh * BOW_W) / ppu)] for v, uv in f["uv"].items()}
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    nt = copy.deepcopy(ot)
    nt.update(name=RIG_ATLAS, uuid=str(uuid.uuid4()), width=img.width, height=img.height,
              uv_width=img.width / ppu, uv_height=img.height / ppu, source="data:image/png;base64," + base64.b64encode(buf.getvalue()).decode())
    for k in ("path", "relative_path"):
        nt.pop(k, None)
    d["textures"] = [nt]
    d["resolution"] = {"width": int(img.width / ppu), "height": int(img.height / ppu)}
    return [f"ลายแผ่นเดียว {RIG_ATLAS} {img.width}x{img.height} (บน = สกิน + ลูกธนูเดิม / ล่างซ้าย = scifi_bow — หน้าธนู {nb} หน้าย้าย uv)"]


def arrow_rel(d):
    """(กลางกรอบลูกธนู - กลางกรอบ ARROW_REF_BOW, แกนยาวของลูก) ตอนยืน ในกรอบดิบ bow_hand"""
    R = rendered(d)
    _g, els = arrow_elems(d)
    A = np.vstack([R[e["uuid"]][1] for e in els])
    B = R[next(e["uuid"] for e in d["elements"] if e["name"] == ARROW_REF_BOW)][1]
    c = lambda P: (P.min(0) + P.max(0)) / 2      # noqa: E731
    _u, _s, vt = np.linalg.svd(A - A.mean(0))
    ax = vt[0] * np.sign(vt[0][np.argmax(np.abs(vt[0]))])
    return c(A) - c(B), ax


def arrow_shift(d):
    """(23 ต.ค. 01:20) ผู้ใช้ย้ายลูกธนู (ตอนยืน = พาดสาย) แต่คีย์ตำแหน่งลูกในท่าเดิมตั้งไว้กับลูกตอนยืน = ง้างสุด -> ตอนง้างลูกเลยมือ
    -> เลื่อนคีย์ตำแหน่ง bow_arrow ทุกท่าเท่าที่ลูกขยับเทียบตัวธนู (ภาพในท่าเท่าเดิม) / ref = scifi_bow_arrow_ref.json"""
    ref = json.loads(ARROW_REF.read_text(encoding="utf-8"))
    rel, ax = arrow_rel(d)
    c = np.array(ref["rel"], float) - rel
    ang = math.degrees(math.acos(min(1.0, abs(float(np.dot(ax, ref["axis"]))))))
    if ang > 1.0:
        say(f"  ⚠ ลูกธนูหมุนไป {ang:.1f}° จากตอนตั้งคีย์ — เลื่อนแค่ตำแหน่ง (มุมในท่าอาจต้องแก้เอง)")
    return c, rel, ax


def shift_arrow_keys_rig(d, c):
    """คีย์ position ของ bow_arrow ใน rig (ค่าแกน Blockbench) += c"""
    gid = next(g["uuid"] for g in d["groups"] if g["name"] == ARROW)
    n = 0
    for a in d["animations"]:
        an = (a.get("animators") or {}).get(gid)
        for kf in (an or {}).get("keyframes", []):
            if kf.get("channel") != "position":
                continue
            for dp in kf.get("data_points", []):
                for i, ax in enumerate("xyz"):
                    v = dp.get(ax, 0)
                    try:
                        v = float(v)
                    except (TypeError, ValueError):
                        raise SystemExit(f"✘ คีย์ตำแหน่ง bow_arrow ใน {a['name']} เป็นสูตร ({v}) — เลื่อนเองไม่ได้")
                    dp[ax] = num(v + c[i])
            n += 1
    return n


def num(v):
    v = round(float(v), 4) + 0.0
    return int(v) if v == int(v) else v


def shift_arrow_keys_text(text, c_bed):
    """ไฟล์ท่า (Blockbench): ทุกบล็อก "bow_arrow" > "position" — ทุก [x, y, z] (+ pre/post) += c_bed (แกน Bedrock) / รูปแบบไฟล์เดิม"""
    out, pos, n = [], 0, 0
    for m in re.finditer(r'\n(\t+)"bow_arrow": \{', text):
        ind = m.group(1)
        end = text.index("\n" + ind + "}", m.end())
        block = text[m.end():end]
        pm = re.search(r'\n(\t+)"position": ', block)
        if not pm:
            continue
        start = pm.end()
        if block[start] == "[":
            stop = block.index("]", start) + 1
        else:
            stop = block.index("\n" + pm.group(1) + "}", start) + len(pm.group(1)) + 2
        seg = block[start:stop]

        def add(mm):
            vals = [float(x) for x in mm.group(1).split(",")]
            return "[" + ", ".join(json.dumps(num(v + c_bed[i])) for i, v in enumerate(vals)) + "]"
        if re.search(r'\[[^\]]*"', seg):
            raise SystemExit("✘ คีย์ตำแหน่ง bow_arrow ในไฟล์ท่าเป็นสูตร — เลื่อนเองไม่ได้")
        seg2, k = re.subn(r"\[\s*([-0-9.eE+]+\s*,\s*[-0-9.eE+]+\s*,\s*[-0-9.eE+]+)\s*\]", add, seg)
        n += k
        out.append(text[pos:m.end() + start] + seg2)
        pos = m.end() + stop
    out.append(text[pos:])
    return "".join(out), n


LAST_PAIRS = {}


def mirror_side(d):
    """(23 ต.ค. 01:10) ผู้ใช้: "bow_riser_38 อันนี้เป็นต้นแบบที่ผมทำการเชื่อม rig model แล้วก็ทำอีกฝั่งให้หน่อย"
    ฝั่ง OTHER = กระจกของ TEMPLATE รอบ y ของ pivot ต้นแบบ: จับคู่เมช (จำนวนหน้าเท่ากัน + ตรงกันเมื่อสะท้อน) -> คู่กลุ่ม (กลุ่มแม่ของเมช /
    กลุ่มที่ไม่มีเมช = แม่ของคู่ลูก) -> pivot + มุมตั้งต้น = ของต้นแบบสะท้อน / ชื่อโคนกิ่ง-ปลาย-ประดับ-สาย ตามต้นแบบ /
    จุดเมชฝั่งบน: ตำแหน่งที่เห็น = กระจกของต้นแบบเป๊ะ (เมช / UV / หน้า ของผู้ใช้เดิม แค่คำนวณจุดดิบใหม่ใต้ pivot/มุมใหม่)"""
    G = {g["uuid"]: g for g in d["groups"]}
    by = {g["name"]: g for g in d["groups"]}
    if TEMPLATE not in by or OTHER not in by:
        return []
    gnode, epar = outline(d)
    E = {e["uuid"]: e for e in d["elements"]}
    T, U = by[TEMPLATE], by[OTHER]
    y0 = float(T["origin"][1])

    def mir(P):
        P = np.array(P, float).copy()
        P[..., 1] = 2 * y0 - P[..., 1]
        return P
    d2 = copy.deepcopy(d)                                   # ตอนเทียบ: มุมตั้งต้นของราก OTHER = ของต้นแบบสะท้อน (ผู้ใช้หมุนค้างไว้)
    next(g for g in d2["groups"] if g["uuid"] == U["uuid"])["rotation"] = mrot(T.get("rotation", [0, 0, 0]))
    R2 = rendered(d2)
    tg, te = subtree(gnode[T["uuid"]][0])
    ug, ue = subtree(gnode[U["uuid"]][0])
    te = [k for k in te if E[k].get("type") == "mesh"]
    ue = [k for k in ue if E[k].get("type") == "mesh"]
    pe, used = {}, set()
    for t in te:
        Pt = mir(R2[t][1])
        cands = [(nn(Pt, R2[u][1])[0], u) for u in ue if u not in used and len(E[u]["faces"]) == len(E[t]["faces"])]
        if not cands:
            raise SystemExit(f"✘ กระจก: ไม่เจอเมชคู่ของ {E[t]['name']} ฝั่ง {OTHER}")
        dist, u = min(cands)
        if dist > 0.05:
            raise SystemExit(f"✘ กระจก: {E[t]['name']} ไม่ตรงกับเมชฝั่ง {OTHER} (ใกล้สุด {E[u]['name']} คลาด {dist:.3f}) — โมเดลสองฝั่งไม่เท่ากัน")
        pe[t] = u
        used.add(u)
    if len(pe) != len(ue):
        raise SystemExit(f"✘ กระจก: เมชฝั่ง {OTHER} มี {len(ue)} ชิ้น ต้นแบบ {len(te)} ชิ้น")
    pg = {T["uuid"]: U["uuid"]}
    for t, u in pe.items():
        if pg.setdefault(epar[t], epar[u]) != epar[u]:
            raise SystemExit(f"✘ กระจก: เมชในกลุ่ม {G[epar[t]]['name']} แยกอยู่หลายกลุ่มฝั่ง {OTHER}")
    parent = {g: gnode[g][1] for g in gnode}
    for _ in range(len(tg)):
        for g in tg:
            if g in pg:
                continue
            kids = [k["uuid"] for k in gnode[g][0]["children"] if not isinstance(k, str) and k["uuid"] in pg]
            if kids:
                pg[g] = parent[pg[kids[0]]]
    if set(pg) != set(tg) or set(pg.values()) != set(ug) or len(set(pg.values())) != len(pg):
        raise SystemExit(f"✘ กระจก: โครงกลุ่มสองฝั่งไม่ตรงกัน ({len(tg)} กับ {len(ug)} กลุ่ม)")
    for t, u in pg.items():
        if t != T["uuid"] and parent[u] != pg[parent[t]]:
            raise SystemExit(f"✘ กระจก: {G[u]['name']} อยู่ใต้กลุ่มคนละที่กับ {G[t]['name']} (ต้นแบบ)")
    LAST_PAIRS.clear()
    LAST_PAIRS.update(pg)                                   # คู่กลุ่ม (ต้นแบบ -> อีกฝั่ง) ให้ bow_anim_template.py ใช้เติมท่ากระจก
    # --- pivot / มุม / ชื่อ ---
    moved, rot, names = [], [], []
    for t, u in pg.items():
        gt, gu = G[t], G[u]
        o = [r5(x) for x in mir(gt["origin"])]
        r = mrot(gt.get("rotation", [0, 0, 0]))
        if any(abs(a - b) > 1e-4 for a, b in zip(gu["origin"], o)):
            moved.append(gu["name"])
            gu["origin"] = o
        if any(abs(a - b) > 1e-4 for a, b in zip(gu.get("rotation", [0, 0, 0]), r)):
            rot.append(f"{gu['name']} {gu.get('rotation', [0, 0, 0])} -> {r}")
            gu["rotation"] = r
        want = SEMANTIC.get(gt["name"])
        if want and gu["name"] != want and want not in by:
            names.append(f"{gu['name']} -> {want}")
            for a in d["animations"]:
                an = (a.get("animators") or {}).get(u)
                if an:
                    an["name"] = want
            gu["name"] = want
    # --- จุดเมชฝั่งบน: ตำแหน่งที่เห็น = กระจกของต้นแบบ (จุดที่ใกล้สุด) ---
    Rn = rendered(d)
    worst = 0.0
    for t, u in pe.items():
        keys, Pu, _A = R2[u]
        Pt = mir(R2[t][1])
        _dist, dm = nn(Pu, Pt)
        j = dm.argmin(1)
        tgt = np.where((dm.min(1) < 0.05)[:, None], Pt[j], Pu)
        A = Rn[u][2]
        Ai = np.linalg.inv(A)
        e = E[u]
        o, Re = np.array(e.get("origin", [0, 0, 0]), float), br.R(e.get("rotation", [0, 0, 0]))
        for k, q in zip(keys, tgt):
            v = Re.T @ ((Ai @ np.append(q, 1.0))[:3] - o)
            e["vertices"][k] = [r5(x) for x in v]
        worst = max(worst, float(np.abs(Pu - tgt).max()))
    chk = rendered(d)
    err = max(nn(mir(chk[t][1]), chk[u][1])[0] for t, u in pe.items())
    if err > 0.002:
        raise SystemExit(f"✘ กระจก: หลังแก้ยังไม่ตรง (คลาด {err:.4f})")
    out = []
    if moved or rot or names or worst > 1e-4:
        out.append(f"ฝั่ง {OTHER} = กระจกของ {TEMPLATE} (y {y0:g}): pivot {len(moved)} กลุ่ม" + (f" / มุม {'; '.join(rot)}" if rot else "")
                   + (f" / ชื่อ {', '.join(names)}" if names else "") + f" / จุดเมชขยับสูงสุด {worst:.3f} -> กระจกเป๊ะ (คลาด {err:.4f})")
    return out



RIG_MTIME = [None]
ARROW_C = []          # [c (แกน Blockbench), rel ใหม่, แกนลูก] จาก fix_rig -> ไฟล์ท่าแพ็ก + ref


def fix_rig():
    RIG_MTIME[0] = RIG.stat().st_mtime_ns
    d = json.loads(RIG.read_text(encoding="utf-8"))
    old = json.loads(OLD_RIG.read_text(encoding="utf-8"))
    G = {g["uuid"]: g for g in d["groups"]}
    byname = {g["name"]: g for g in d["groups"]}
    oG = {g["uuid"]: g for g in old["groups"]}
    oby = {g["name"]: g for g in old["groups"]}
    gnode, epar = outline(d)
    ognode, oepar = outline(old)
    changed = []
    # --- ลูกธนูเดิม ---
    an = gnode[byname[ARROW]["uuid"]][0]
    oan = ognode[oby[ARROW]["uuid"]][0]
    old_arrow_ids = [k for k in oan["children"] if isinstance(k, str)]
    if sorted(k for k in an["children"] if isinstance(k, str)) != sorted(old_arrow_ids):
        # ลูกเดิมอยู่ในกรอบเดียวกัน: bow_hand เท่าเดิม และกลุ่มระหว่าง bow_hand กับลูกไม่หมุน (ทั้งสองไฟล์)
        for gmap, gn, g in ((G, gnode, byname), (oG, ognode, oby)):
            p = gn[g[ARROW]["uuid"]][1]
            while p and gmap[p]["name"] != HAND:
                if any(abs(v) > 1e-9 for v in gmap[p].get("rotation", [0, 0, 0])):
                    raise SystemExit(f"✘ กลุ่ม {gmap[p]['name']} (ระหว่าง bow_hand กับลูกธนู) หมุนอยู่ — ย้ายลูกเดิมตรง ๆ ไม่ได้")
                p = gn[p][1]
        if byname[HAND]["origin"] != oby[HAND]["origin"] or byname[HAND].get("rotation") != oby[HAND].get("rotation"):
            raise SystemExit("✘ bow_hand ใน rig ใหม่ไม่เท่า rig เดิม — ย้ายลูกเดิมตรง ๆ ไม่ได้")
        gs, es = subtree(an)
        gs.remove(an["uuid"])
        d["groups"] = [g for g in d["groups"] if g["uuid"] not in gs]
        d["elements"] = [e for e in d["elements"] if e["uuid"] not in es]
        names = [t["name"] for t in d["textures"]]
        tmap = {i: (names.index(ot["name"]) if ot["name"] in names else 0) for i, ot in enumerate(old["textures"])}   # แผ่นรวม: uv ลูกเดิมอยู่ครึ่งบนเท่าเดิม
        for e in old["elements"]:
            if e["uuid"] in old_arrow_ids:
                ne = copy.deepcopy(e)
                for f in ne.get("faces", {}).values():
                    if f.get("texture") is not None:
                        f["texture"] = tmap[f["texture"]]
                d["elements"].append(ne)
        an["children"] = list(old_arrow_ids)
        g = byname[ARROW]
        g["origin"] = list(oby[ARROW]["origin"])
        g["rotation"] = list(oby[ARROW].get("rotation", [0, 0, 0]))
        for a in d["animations"]:                    # animator ของชิ้นลูกใหม่ที่ลบไป
            for k in [k for k in (a.get("animators") or {}) if k in gs]:
                del a["animators"][k]
        changed.append(f"ลูกธนูเดิมแทนลูกใหม่ ({len(es)} ชิ้นออก)")
    # --- (01:16) ลายแผ่นเดียว: rig แบบ Bedrock ใน Blockbench ใช้ลายแผ่นเดียวทั้งโมเดล (หน้าทุกหน้าโดนตั้งเป็นแผ่นที่เลือกตอน Save) ---
    changed += single_atlas(d)
    # --- (01:10) ฝั่งบน = กระจกของฝั่งล่างต้นแบบ ---
    changed += mirror_side(d)
    # --- (01:20) ลูกธนูที่ผู้ใช้ย้าย: คีย์ตำแหน่งลูกในท่าตามไป ---
    c, rel, ax = arrow_shift(d)
    ARROW_C[:] = [c, rel, ax]
    if np.abs(c).max() > 1e-3:
        n = shift_arrow_keys_rig(d, c)
        changed.append(f"ลูกธนูย้ายเทียบตัวธนู {np.round(-c, 3).tolist()} -> คีย์ตำแหน่ง bow_arrow {n} คีย์ เลื่อน {np.round(c, 3).tolist()}")
    byname = {g["name"]: g for g in d["groups"]}
    # --- ท่า: คีย์งอกิ่งของกลุ่มที่ลบไป -> กลุ่มกิ่งตอนนี้ / path ท่ากลับลงแพ็ก ---
    oa = {a["name"]: a for a in old["animations"]}
    moved, paths = 0, 0
    for a in d["animations"]:
        src = oa.get(a["name"])
        if src is None:
            continue
        if src.get("path") and a.get("path") != src["path"]:
            a["path"] = src["path"]
            paths += 1
        anims = a.setdefault("animators", {})
        for ouid, oanim in (src.get("animators") or {}).items():
            name = oG.get(ouid, {}).get("name")
            if name not in RENAME or not oanim.get("keyframes"):
                continue
            tgt = byname[RENAME[name]]["uuid"]
            if (anims.get(tgt) or {}).get("keyframes"):
                continue                             # ผู้ใช้คีย์กลุ่มนี้เองแล้ว = ไม่ทับ
            na = copy.deepcopy(oanim)
            na["name"] = RENAME[name]
            anims[tgt] = na
            moved += 1
    if moved:
        changed.append(f"ท่า: ย้ายคีย์งอกิ่ง {moved} ชุด ({', '.join(f'{k} -> {v}' for k, v in RENAME.items())})")
    if paths:
        changed.append(f"path ท่า {paths} ท่า -> ไฟล์ท่าธนูของแพ็ก")
    if changed:
        stage(RIG, json.dumps(d, ensure_ascii=False).encode("utf-8"))
        say("  rig: " + " / ".join(changed))
    else:
        say("  rig: แก้ครบแล้ว (ข้าม)")
    return d


# ───────────────────────────── 2) ไฟล์ท่าของแพ็ก ─────────────────────────────

def drop_bone_blocks(text, name):
    """ลบ "name": {...} ทุกท่า (ไฟล์ท่าแบบ Blockbench: bone อยู่ลึก 4 tab) — ตัวสุดท้ายของ bones ลบ comma ของตัวก่อนหน้า"""
    n = 0
    while True:
        m = re.search(rf'(,?)\n\t\t\t\t"{re.escape(name)}": \{{\n.*?\n\t\t\t\t\}}(,?)', text, flags=re.S)
        if not m:
            return text, n
        lead, trail = m.group(1), m.group(2)
        keep = "," if (lead and trail) else ""
        text = text[:m.start()] + keep + text[m.end():]
        n += 1


def rename_anim_bones(rig):
    """ชื่อ bone ตาม rig ตอนนี้ (PACK_RENAME) + ลบคีย์ของ bone ธนูที่ไม่มีใน rig แล้ว (แบบที่ Save All จาก rig จะได้)"""
    have = {g["name"] for g in rig["groups"]}
    for p in ANIMS:
        raw = p.read_bytes().decode("utf-8")
        new, notes = raw, []
        clips = json.loads(raw)["animations"]
        for a, b in PACK_RENAME.items():
            if any(a in c.get("bones", {}) and b in c.get("bones", {}) for c in clips.values()):
                raise SystemExit(f"✘ {p.name}: มีทั้ง {a} และ {b} ในท่าเดียวกัน — เปลี่ยนชื่อไม่ได้")
            new, k = re.subn(rf'"{a}"(\s*:)', rf'"{b}"\1', new)
            if k:
                notes.append(f"{a} -> {b} ({k})")
        gone = sorted({n for c in json.loads(new)["animations"].values() for n in c.get("bones", {}) if n.startswith("bow") and n not in have})
        for n in gone:
            new, k = drop_bone_blocks(new, n)
            notes.append(f"ลบ {n} ({k} ท่า — ไม่มีใน rig แล้ว)")
        if ARROW_C and np.abs(ARROW_C[0]).max() > 1e-3:
            c = ARROW_C[0]
            new, k = shift_arrow_keys_text(new, [-c[0], c[1], c[2]])
            if k:
                notes.append(f"คีย์ตำแหน่ง bow_arrow {k} คีย์ เลื่อน {np.round([-c[0], c[1], c[2]], 3).tolist()} (แกนเกม)")
        if new != raw:
            json.loads(new)
            stage(p, new.encode("utf-8"))
            say(f"  ท่า {p.name}: " + ", ".join(notes))
    if ARROW_C and np.abs(ARROW_C[0]).max() > 1e-3:
        ref = json.loads(ARROW_REF.read_text(encoding="utf-8"))
        ref.update(rel=[r5(x) for x in ARROW_C[1]], axis=[r5(x) for x in ARROW_C[2]])
        stage(ARROW_REF, (json.dumps(ref, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


# ───────────────────────────── 3) ลาย ─────────────────────────────

def arrow_islands(pm, W, H):
    """กรอบลาย (px บนลงล่าง) ของลูกธนู: รวมกรอบ poly ที่ทับ/ติดกัน -> [(x0, y0, x1, y1)] + uv index -> กรอบ"""
    U = pm["uvs"]
    rects = []
    for poly in pm["polys"]:
        us = [U[t[2]][0] * W for t in poly]
        vs = [(1 - U[t[2]][1]) * H for t in poly]
        rects.append([math.floor(min(us)) - 2, math.floor(min(vs)) - 2, math.ceil(max(us)) + 2, math.ceil(max(vs)) + 2, {t[2] for t in poly}])
    merged = True
    while merged:
        merged = False
        out = []
        for r in rects:
            for m in out:
                if r[0] <= m[2] and m[0] <= r[2] and r[1] <= m[3] and m[1] <= r[3]:
                    m[0], m[1], m[2], m[3] = min(m[0], r[0]), min(m[1], r[1]), max(m[2], r[2]), max(m[3], r[3])
                    m[4] |= r[4]
                    merged = True
                    break
            else:
                out.append(r)
        rects = out
    for r in rects:
        r[0], r[1], r[2], r[3] = max(0, r[0]), max(0, r[1]), min(W, r[2]), min(H, r[3])
    return rects


def pack(rects, areas):
    """วางกรอบเป็นชั้น ๆ (สูงก่อน) ลงพื้นที่ areas [(x0, y0, x1, y1), ...] ตามลำดับ -> ตำแหน่งซ้ายบนของแต่ละกรอบ"""
    order = sorted(range(len(rects)), key=lambda i: -(rects[i][3] - rects[i][1]))
    shelves = [[a, a[0], a[1], 0] for a in areas]          # [พื้นที่, x, y, สูงของชั้น]
    pos = {}
    for i in order:
        w, h = rects[i][2] - rects[i][0], rects[i][3] - rects[i][1]
        for sh in shelves:
            (x0, _y0, x1, y1), x, y, row = sh
            if x + w > x1:
                x, y, row = x0, y + row, 0
            if w <= x1 - x0 and y + h <= y1:
                pos[i] = (x, y)
                sh[1], sh[2], sh[3] = x + w, y, max(row, h)
                break
        else:
            raise SystemExit(f"✘ ลายลูกธนูเดิมไม่พอดีพื้นที่ว่างของลาย ({len(rects)} ชิ้น)")
    return pos


def build_atlas(rig, old_geo, old_tex_path):
    """ลายใหม่ + ฟังก์ชันแปลง UV: ลายธนูใหม่ (uv ของ rig) / ลูกธนูเดิม (uv index ใน poly_mesh เดิม)"""
    t = rig["textures"][0]
    if len(rig["textures"]) != 1 or t["name"] != RIG_ATLAS:
        raise SystemExit("✘ rig ยังไม่ใช่ลายแผ่นเดียว")
    rimg = tex_image(t)
    sy = rimg.height - BOW_W                               # แถวแรกของ scifi_bow ในแผ่นรวม
    bow = rimg.crop((0, sy, BOW_W, sy + BOW_W))
    uw, uh = float(t["uv_width"]), float(t["uv_height"])
    tex_i = 0
    old_tex = Image.open(old_tex_path).convert("RGBA")
    OW, OH = old_tex.size
    arrow_pm = next(b for b in old_geo["bones"] if b["name"] == ARROW)["poly_mesh"]
    rects = arrow_islands(arrow_pm, OW, OH)
    pos = pack(rects, [(4, BOW_W + 4, ATLAS[0] - 4, ATLAS[1] - 4), (BOW_W + 4, 4, ATLAS[0] - 4, BOW_W - 4)])   # ใต้ลายธนู / ขวาลายธนู
    img = Image.new("RGBA", ATLAS, (0, 0, 0, 0))
    img.paste(bow, (0, 0))
    uvmap = {}
    for i, r in enumerate(rects):
        px, py = pos[i]
        img.paste(old_tex.crop(tuple(r[:4])), (px, py))
        for ui in r[4]:
            uvmap[ui] = (px - r[0], py - r[1])

    def bow_uv(uv):                                    # uv ของ rig (แผ่นรวม: ล่างซ้าย = scifi_bow) -> normalized ในลายเกม (scifi ซ้ายบน)
        px, py = uv[0] / uw * rimg.width, uv[1] / uh * rimg.height - sy
        if not (-0.5 <= px <= BOW_W + 0.5 and -0.5 <= py <= BOW_W + 0.5):
            raise SystemExit(f"✘ uv หน้าธนู {uv} อยู่นอกส่วน scifi_bow ของแผ่นรวม")
        return [r5(px / ATLAS[0]), r5(1 - py / ATLAS[1])]

    def arrow_uv(ui, uv):                              # uv เดิม (normalized ในลายเดิม) -> normalized ในลายใหม่
        dx, dy = uvmap[ui]
        return [r5((uv[0] * OW + dx) / ATLAS[0]), r5(1 - ((1 - uv[1]) * OH + dy) / ATLAS[1])]
    say(f"  ลาย: ลายธนูใหม่ {BOW_W}x{BOW_W} + ลายลูกธนูเดิม {len(rects)} ชิ้น (จาก {OW}x{OH}) -> {ATLAS[0]}x{ATLAS[1]}")
    return img, tex_i, bow_uv, arrow_uv


# ───────────────────────────── 4) geometry ─────────────────────────────

def rig_bones(rig, tex_i, bow_uv):
    """กลุ่มตั้งแต่ bow_hand ลงไป -> bone Bedrock (สูตร Blockbench export: pivot (-x, y, z) / มุม (-x, -y, z) / จุด (-x, y, z) ลำดับจุดเดิม)"""
    G = {g["uuid"]: g for g in rig["groups"]}
    E = {e["uuid"]: e for e in rig["elements"]}
    gnode, _ = outline(rig)
    hand = next(u for u, g in G.items() if g["name"] == HAND)
    out = []

    def walk(n, parent):
        g = G[n["uuid"]]
        b = {"name": g["name"], "parent": parent, "pivot": [r5(-g["origin"][0]), r5(g["origin"][1]), r5(g["origin"][2])]}
        rot = g.get("rotation", [0, 0, 0])
        if any(abs(x) > 1e-9 for x in rot):
            b["rotation"] = [r5(-rot[0]), r5(-rot[1]), r5(rot[2])]
        meshes = [E[k] for k in n["children"]
                  if isinstance(k, str) and E[k].get("type") == "mesh" and E[k].get("export", True)]   # ซ่อนใน Blockbench ยัง export (แบบ Blockbench)
        if meshes and g["name"] != ARROW:
            P, N, U, polys = [], [], [], []
            pidx, nidx, uidx = {}, {}, {}
            for el in meshes:
                O = np.array(el.get("origin", [0, 0, 0]), float)
                M = br.R(el.get("rotation", [0, 0, 0]))
                w = {v: M @ np.array(p, float) + O for v, p in el["vertices"].items()}
                for f in el["faces"].values():
                    vs = list(f["vertices"])
                    if len(vs) < 3:
                        continue
                    if f.get("texture") is None:
                        continue
                    n_ = np.cross(w[vs[1]] - w[vs[0]], w[vs[2]] - w[vs[0]])
                    n_ = n_ / (np.linalg.norm(n_) or 1.0)
                    nk = (r5(-n_[0]), r5(n_[1]), r5(n_[2]))
                    if nk not in nidx:
                        nidx[nk] = len(N)
                        N.append(list(nk))
                    poly = []
                    for v in vs:
                        pk = (r5(-w[v][0]), r5(w[v][1]), r5(w[v][2]))
                        if pk not in pidx:
                            pidx[pk] = len(P)
                            P.append(list(pk))
                        uk = tuple(bow_uv(f["uv"][v]))
                        if uk not in uidx:
                            uidx[uk] = len(U)
                            U.append(list(uk))
                        poly.append([pidx[pk], nidx[nk], uidx[uk]])
                    if len(poly) == 3:
                        poly.append(poly[2])
                    polys.append(poly)
            b["poly_mesh"] = {"normalized_uvs": True, "positions": P, "normals": N, "uvs": U, "polys": polys}
        out.append(b)
        for k in n["children"]:
            if not isinstance(k, str):
                walk(k, g["name"])
    hn, hp = gnode[hand]
    walk(hn, G[hp]["name"])
    return out


def arrow_elems(d):
    G = {g["name"]: g for g in d["groups"]}
    gnode, _ = outline(d)
    ids = [k for k in gnode[G[ARROW]["uuid"]][0]["children"] if isinstance(k, str)]
    return G[ARROW], [e for e in d["elements"] if e["uuid"] in ids]


def raw_game(e):
    """{key: จุดดิบ (พิกัดไฟล์ geometry = กลับ x)} ของเมช"""
    o, Re = np.array(e.get("origin", [0, 0, 0]), float), br.R(e.get("rotation", [0, 0, 0]))
    out = {}
    for k, v in e["vertices"].items():
        p = Re @ np.array(v, float) + o
        out[k] = np.array([-p[0], p[1], p[2]])
    return out


def old_arrow(old_geo, rig, arrow_uv):
    """ลูกธนูเดิมของเกม (UV ลาย bow.png เดิม) -> ตำแหน่งตามลูกใน rig ตอนนี้ (ผู้ใช้ย้ายได้)
    จับคู่จุด: จุดในเกมเดิม = จุดของลูกใน rig เดิม (bow-model.bbmodel) กลับ x เลื่อนเท่า pivot -> key จุด -> จุดของ key เดียวกันใน rig ตอนนี้"""
    ob = next(b for b in old_geo["bones"] if b["name"] == ARROW)
    old = json.loads(OLD_RIG.read_text(encoding="utf-8"))
    og, oels = arrow_elems(old)
    g, els = arrow_elems(rig)
    cur = {e["uuid"]: e for e in els}
    if len(oels) != 1 or oels[0]["uuid"] not in cur or set(cur[oels[0]["uuid"]]["vertices"]) != set(oels[0]["vertices"]):
        raise SystemExit("✘ ลูกธนูใน rig ไม่ใช่ลูกเดิม (ชิ้น/จุดเปลี่ยน) — จับคู่ UV กับลูกเดิมไม่ได้")
    po, pc = raw_game(oels[0]), raw_game(cur[oels[0]["uuid"]])
    keys = list(po)
    P_old = np.array([po[k] for k in keys])
    shift = np.array([-og["origin"][0], og["origin"][1], og["origin"][2]], float) - np.array(ob["pivot"], float)
    pm = copy.deepcopy(ob["poly_mesh"])
    newpos = []
    for p in pm["positions"]:
        dd = np.linalg.norm(P_old - (np.array(p, float) + shift), axis=1)
        if dd.min() > 0.01:
            raise SystemExit(f"✘ ลูกธนูเดิมในเกมไม่ตรงกับลูกใน rig เดิม (คลาด {dd.min():.3f})")
        newpos.append([r5(x) for x in pc[keys[int(dd.argmin())]]])
    pm["positions"] = newpos
    pm["uvs"] = [arrow_uv(i, uv) for i, uv in enumerate(pm["uvs"])]
    rot = g.get("rotation", [0, 0, 0])
    piv = [r5(-g["origin"][0]), r5(g["origin"][1]), r5(g["origin"][2])]
    b = {"name": ARROW, "pivot": piv, "rotation": [r5(-rot[0]), r5(-rot[1]), r5(rot[2])], "poly_mesh": pm}
    return b, np.array(piv) - np.array(ob["pivot"], float)


def mirror_rot(r):
    """มุม bone Bedrock -> เมทริกซ์ในพิกัดไฟล์ geometry (= แกน Blockbench กลับ x): M·Rbb(-rx, -ry, rz)·M"""
    Mx = np.diag([-1.0, 1.0, 1.0])
    return Mx @ br.R([-r[0], -r[1], r[2]]) @ Mx


def rest_points(bones, name, top):
    """ฟังก์ชัน จุด/normal ของ bone name -> ท่ายืน (ใส่มุมทุกชั้นจากตัวมันขึ้นไป ไม่รวม top) พิกัดไฟล์ geometry"""
    by = {b["name"]: b for b in bones}
    seq, b = [], by[name]
    while b["name"] != top:
        seq.append(b)
        b = by[b["parent"]]
    mats = [(mirror_rot(x["rotation"]), np.array(x["pivot"], float)) for x in seq if x.get("rotation")]

    def fp(p):
        p = np.array(p, float)
        for R, pv in mats:
            p = R @ (p - pv) + pv
        return p

    def fn(n):
        n = np.array(n, float)
        for R, _ in mats:
            n = R @ n
        return n
    return fp, fn


def back_mesh(bones):
    """ธนูทั้งคัน (ไม่รวมลูก) ท่ายืน -> หมุน -35° รอบจุดมือ แล้วย้ายไปจุดผูก offhand-back (แบบ build_bow.build_geometry)"""
    by = {b["name"]: b for b in bones}
    hand = np.array(by[HAND]["pivot"], float)
    a = math.radians(BACK_ROT)
    Rb = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P, N, U, polys = [], [], [], []
    pidx, nidx, uidx = {}, {}, {}
    for b in bones:
        if "poly_mesh" not in b or b["name"] == ARROW:
            continue
        up = b
        while up["name"] != HAND:
            up = by[up["parent"]]
            if up["name"] == ARROW:
                break
        if up["name"] == ARROW:
            continue
        fp, fn = rest_points(bones, b["name"], HAND)
        pm = b["poly_mesh"]
        for poly in pm["polys"]:
            q = []
            for pi, ni, ui in poly:
                p = Rb @ (fp(pm["positions"][pi]) - hand) + np.array(BACK_AT)
                n = Rb @ fn(pm["normals"][ni])
                pk, nk, uk = tuple(r5(x) for x in p), tuple(r5(x) for x in n), tuple(pm["uvs"][ui])
                for k, idx, lst in ((pk, pidx, P), (nk, nidx, N), (uk, uidx, U)):
                    if k not in idx:
                        idx[k] = len(lst)
                        lst.append(list(k))
                q.append([pidx[pk], nidx[nk], uidx[uk]])
            polys.append(q)
    return {"normalized_uvs": True, "positions": P, "normals": N, "uvs": U, "polys": polys}


def check_against_rig(bones, rig):
    """ท่ายืน: ทุกจุดของ geometry (สูตรมุมแบบเกม) = ที่ Blockbench แสดงใน rig (bb_render) — เทียบในกรอบ bow_hand (ก่อนมุมของ bow_hand) กลับ x"""
    Gw, Ew = br.world(rig, {})
    G = {g["name"]: g for g in rig["groups"]}
    inv = np.linalg.inv(Gw[G[HAND]["uuid"]])
    E = {e["uuid"]: e for e in rig["elements"]}
    gnode, _ = outline(rig)
    worst = 0.0
    for b in bones:
        if "poly_mesh" not in b:
            continue
        fp, _ = rest_points(bones, b["name"], HAND)
        got = np.array([fp(p) for p in b["poly_mesh"]["positions"]])
        want = []
        for k in gnode[G[b["name"]]["uuid"]][0]["children"]:
            if isinstance(k, str) and E[k].get("type") == "mesh":
                M, _n = Ew[k]
                Re, o = br.R(E[k].get("rotation", [0, 0, 0])), np.array(E[k].get("origin", [0, 0, 0]), float)
                for v in E[k]["vertices"].values():
                    q = inv @ M @ np.append(Re @ np.array(v, float) + o, 1.0)
                    want.append([-q[0], q[1], q[2]])
        want = np.array(want)
        dist = np.sqrt(((got[:, None, :] - want[None, :, :]) ** 2).sum(-1))
        worst = max(worst, float(dist.min(1).max()), float(dist.min(0).max()))
    return worst


def header(lines):
    return "".join(f"// {h}\n" for h in [f"{MARK} — {lines[0]}"] + list(lines[1:]))


def geo_text(geo):
    """1 bone ต่อบรรทัด (แบบ EpicFight_sword.geo.json) — indent ทั้งไฟล์ = เมชหลายพันหน้ากลายเป็นแสนบรรทัด"""
    g = geo["minecraft:geometry"][0]
    bones = g["bones"]
    out = ["{", f'"format_version": {json.dumps(geo["format_version"])},', '"minecraft:geometry": [{',
           f'"description": {json.dumps(g["description"], ensure_ascii=False)},', '"bones": [']
    out += [json.dumps(x, ensure_ascii=False, separators=(",", ":")) + ("," if i < len(bones) - 1 else "") for i, x in enumerate(bones)]
    out += ["]}]}"]
    return "\n".join(out) + "\n"


def write_geo(p, geo, lines):
    stage(p, (header(lines) + geo_text(geo)).encode("utf-8"))


# ───────────────────────────── locator ─────────────────────────────

def staged_clips():
    """ท่าใน ANIMS[0] (ฉบับที่จะเขียน ถ้ามี)"""
    for q, data in PENDING:
        if q == ANIMS[0]:
            return json.loads(data.decode("utf-8"))["animations"]
    return jsonc.load(str(ANIMS[0]))["animations"]


def locator_points(rig=None):
    """จุดปล่อย particle (พิกัดไฟล์ geometry) = ปลายลูกธนูตอนปล่อย ตามท่าของแพ็ก — FK บน rig (แกน Blockbench) แล้วกลับ x
       (patch_bow_fx.locator_points เรียกตัวนี้ — ธนูเดิม bow_models ไม่ใช้แล้ว)"""
    rig = rig or json.loads(RIG.read_text(encoding="utf-8"))
    clips = staged_clips()
    G = {g["name"]: g for g in rig["groups"]}
    # หัวลูก = 4 จุดที่ไกล pivot สุดของลูกใน rig เดิม (pivot อยู่ท้ายลูก) -> key เดียวกันใน rig ตอนนี้ (ผู้ใช้ย้าย pivot/ลูกได้)
    old = json.loads(OLD_RIG.read_text(encoding="utf-8"))
    og, oels = arrow_elems(old)
    _g, els = arrow_elems(rig)
    cur = {e["uuid"]: e for e in els}
    oe = oels[0]
    P = {k: np.array(v, float) + oe.get("origin", [0, 0, 0]) for k, v in oe["vertices"].items()}
    head = sorted(P, key=lambda k: -np.linalg.norm(P[k] - np.array(og["origin"], float)))[:4]
    ce = cur[oe["uuid"]]
    Re, o = br.R(ce.get("rotation", [0, 0, 0])), np.array(ce.get("origin", [0, 0, 0]), float)
    tip = np.mean([Re @ np.array(ce["vertices"][k], float) + o for k in head], axis=0)
    out = {}
    for loc, (name, t) in LOC_AT.items():
        c = clips[CLIP + name]
        if t is None:
            t = float(c.get("animation_length") or 0)
        vals = {}
        for bone, ch in c.get("bones", {}).items():
            r = pp.sample(ch.get("rotation"), t)
            p = pp.sample(ch.get("position"), t)
            vals[bone] = ([-r[0], -r[1], r[2]], [-p[0], p[1], p[2]], [1.0, 1.0, 1.0])
        Gw, _ = br.world(rig, vals)
        q = Gw[G[ARROW]["uuid"]] @ np.append(tip, 1.0)
        out[loc] = [r5(-q[0]), r5(q[1]), r5(q[2])]
    return out


def write_loc(rig):
    pts = locator_points(rig)
    text = LOC.read_bytes().decode("utf-8")
    d = jsonc.load(str(LOC))
    locs = d["minecraft:geometry"][0]["bones"][0]["locators"]
    if all(locs[k]["offset"] == [round(x, 3) for x in v] for k, v in pts.items()):
        say("  locator: เท่าเดิม")
        return
    new = text
    for k, v in pts.items():
        v = [round(x, 3) + 0.0 for x in v]
        new, n = re.subn(rf'("{k}"\s*:\s*\{{\s*"offset"\s*:\s*)\[[^\]]*\]', lambda m, v=v: m.group(1) + json.dumps(v), new)
        if n != 1:
            raise SystemExit(f"✘ {LOC.name}: หา locator {k} ไม่เจอ")
    stage(LOC, new.encode("utf-8"))
    say("  locator: " + " / ".join(f"{k} {locs[k]['offset']} -> {[round(x, 3) for x in v]}" for k, v in pts.items()))


def main():
    say(f"แพ็ก: {PACK}")
    rig = fix_rig()
    rename_anim_bones(rig)
    # ต้นทางลูกธนูเดิม = geometry / ลายเดิมก่อนรันครั้งแรก (รันซ้ำ: ไฟล์ในแพ็กเป็นของใหม่แล้ว -> ใช้สำเนาแรกใน _backup)
    firsts = sorted((WORK / "_backup").glob("scifi_bow_*"))
    src_geo, src_tex = GEO, TEX
    for f in firsts:
        cand = f / GEO.resolve().relative_to(WORK)
        if cand.exists():
            src_geo, src_tex = cand, f / TEX.resolve().relative_to(WORK)
            break
    if MARK in src_geo.read_text(encoding="utf-8")[:300]:
        raise SystemExit("✘ ไม่เจอ mb_player_bow.geo.json ของธนูเดิม (ใน _backup/scifi_bow_*)")
    old_geo = jsonc.load(str(src_geo))["minecraft:geometry"][0]
    img, tex_i, bow_uv, arrow_uv = build_atlas(rig, old_geo, src_tex)
    bones = rig_bones(rig, tex_i, bow_uv)
    arrow, shift = old_arrow(old_geo, rig, arrow_uv)
    for i, b in enumerate(bones):
        if b["name"] == ARROW:
            arrow["parent"] = b["parent"]
            bones[i] = arrow
    worst = check_against_rig(bones, rig)
    if worst > 0.01:
        raise SystemExit(f"✘ geometry ไม่ตรงกับ rig (คลาด {worst:.3f})")
    skel = [b for b in old_geo["bones"] if not b["name"].startswith("bow")]
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_player_bow", "texture_width": ATLAS[0], "texture_height": ATLAS[1],
                        "visible_bounds_width": 14, "visible_bounds_height": 14, "visible_bounds_offset": [0, 3.5, 0]},
        "bones": skel + [{k: v for k, v in b.items() if v is not None} for b in bones]}]}
    names = [b["name"] for b in geo["minecraft:geometry"][0]["bones"]]
    if len(names) != len(set(names)):
        raise SystemExit("✘ ชื่อ bone ซ้ำ")
    for b in geo["minecraft:geometry"][0]["bones"]:
        if b.get("parent") and b["parent"] not in names:
            raise SystemExit(f"✘ {b['name']}: ไม่มี bone แม่ {b['parent']}")
    # ทุก bone ที่ท่าธนูคีย์ต้องมีใน geometry
    need = set()
    staged = {q: data for q, data in PENDING}
    for p in ANIMS:
        txt = staged[p].decode("utf-8") if p in staged else p.read_text(encoding="utf-8")
        for c in json.loads(re.sub(r"^\s*//[^\n]*", "", txt, flags=re.M))["animations"].values():
            need |= {n for n in c.get("bones", {}) if n.startswith("bow")}
    miss = need - set(names)
    if miss:
        raise SystemExit(f"✘ ท่าคีย์ bone ที่ไม่มีใน geometry ใหม่: {sorted(miss)}")
    # --- เขียน ---
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    stage(TEX, buf.getvalue())
    nmesh = sum(1 for b in bones if "poly_mesh" in b)
    npoly = sum(len(b["poly_mesh"]["polys"]) for b in bones if "poly_mesh" in b)
    write_geo(GEO, geo, ["geometry.mb_player_bow = โครงตัว (ไม่มีเมช) + ธนู sci-fi ในมือขวา (ผู้ใช้ 23 ต.ค.)",
                         f"ธนูจาก {RIG.name} (สูตร Blockbench export) {len(bones)} bone มีเมช {nmesh} ({npoly} หน้า) / ลูกพาดสาย = ลูกเดิม",
                         f"ลาย textures/attachables/bow.png {ATLAS[0]}x{ATLAS[1]}: ซ้ายบน 1024 = scifi_bow.png / ล่าง (+ขวา) = ลายลูกธนูเดิม",
                         "แก้โมเดล/ท่าใน rig แล้วรัน python tools/scifi_bow_install.py ใหม่ (ห้ามรัน build_bow.py — จะเอาธนูเดิมกลับมา)"])
    bones_all = geo["minecraft:geometry"][0]["bones"]
    att = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mb_bow_attach", "texture_width": ATLAS[0], "texture_height": ATLAS[1],
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "bow-offhand", "pivot": list(BACK_AT), "binding": "'offhand-back'", "poly_mesh": back_mesh(bones_all)}]}]}
    # (23 ต.ค. 18:28) ผู้ใช้แก้ mb_bow_attach เองใน Blockbench (ไม่มีหัว MARK) -> ไม่ทับ / --back = สร้างใหม่จาก rig (ทับของผู้ใช้)
    if ATT.exists() and MARK not in ATT.read_text(encoding="utf-8", errors="replace")[:400] and "--back" not in sys.argv:
        say("  mb_bow_attach: ผู้ใช้แก้เองแล้ว — ไม่ทับ (สร้างใหม่จาก rig: --back)")
    else:
        write_geo(ATT, att, ["ธนู sci-fi ตอนใส่มือซ้าย = สะพายหลังเฉียง 35° (แบบโล่ binding offhand-back) — ท่ายืนของ rig ไม่รวมลูก"])
    fly = jsonc.load(str(src_geo.parent / FLY.name if (src_geo.parent / FLY.name).exists() else FLY))
    fpm = fly["minecraft:geometry"][0]["bones"][0]["poly_mesh"]
    opm = next(b for b in old_geo["bones"] if b["name"] == ARROW)["poly_mesh"]
    if fpm["uvs"] != opm["uvs"] and not MARK in FLY.read_text(encoding="utf-8")[:300]:
        raise SystemExit("✘ mb_bow_arrow: UV ไม่เท่าลูกพาดสายเดิม — แปลง UV ตามกันไม่ได้")
    fpm["uvs"] = [arrow_uv(i, uv) for i, uv in enumerate(opm["uvs"])]
    fly["minecraft:geometry"][0]["description"].update(texture_width=ATLAS[0], texture_height=ATLAS[1])
    write_geo(FLY, fly, ["ลูกธนูที่ยิงออกไป = ลูกเดิม (เมชเดิม) / UV ย้ายตามลายใหม่ (ลายลูกธนูเดิมอยู่ด้านล่างของลาย)"])
    write_loc(rig)
    say(f"  geometry: mb_player_bow {len(bones_all)} bone (ธนู {len(bones)} / มีเมช {nmesh} / {npoly} หน้า) — ตรงกับ rig คลาด {worst:.4f} /"
        f" ลูกเดิมเลื่อน {np.round(shift, 3).tolist()} ตาม rig / mb_bow_attach {len(att['minecraft:geometry'][0]['bones'][0]['poly_mesh']['polys'])} หน้า /"
        f" mb_bow_arrow UV ใหม่")
    dry = "--dry" in sys.argv
    commit(dry)
    if BACKUP.exists() and not dry:
        say(f"สำรองก่อนแก้: {BACKUP}")
    say("เสร็จ" + (" (dry — ไม่ได้เขียน)" if dry else f" เขียน {len(PENDING)} ไฟล์"))


if __name__ == "__main__":
    main()

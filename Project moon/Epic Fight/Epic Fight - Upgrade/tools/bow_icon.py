# -*- coding: utf-8 -*-
r"""
bow_icon.py — ไอคอนธนูในช่องของ (RP/textures/items/bow.png 64x64) วาดจากโมเดลธนู sci-fi  (23 ต.ค. 2026 21:10)
  ผู้ใช้: "1 ทำให้หน่อย ส่วนธนูเก่าก็เอาออกเลย" (ไอคอนเดิม = รูป Pink Bow เก่า)
  ชิ้นธนูเอาจาก rig ตัวหลัก sci-fi-bow-body.bbmodel (กลุ่ม bow_hand ลงไป = โมเดลล่าสุดที่ผู้ใช้แก้) ท่ายืน ไม่วาดลูกธนู
  วาดลายจริงทีละสามเหลี่ยม ขนาด 16 เท่า แล้วย่อเหลือ 64 + ขอบโปร่งใสแบบไอคอน Minecraft (alpha 0/255) + เส้นขอบเข้ม 1 px
  วางเฉียงแบบไอคอนธนูของเกม: ปลายบนขวา-ปลายล่างซ้าย สายอยู่ด้านบนซ้าย
  python tools/bow_icon.py [--out รูป.png] [--preview รูปขยาย.png]
"""
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import bb_render as br  # noqa: E402

WORK = TOOLS.parent
PK = WORK / "EpicFight - YKatana - Scythe"
RIG = PK / "sci-fi-bow-body.bbmodel"
OUT = PK / "RP/textures/items/bow.png"
SIZE, SS, PAD = 64, 16, 2          # ไอคอน 64 / วาดใหญ่ 16 เท่า / เว้นขอบ 2 px
ARROW = ("bow_arrow",)            # กลุ่มลูกธนู (ไม่วาด)
STRING = ("bow_up_string", "bow_dn_string")   # สาย (เส้นบางหายตอนย่อ -> วาดเป็นเส้น 1 px แทน)
STRING_RGB = (226, 196, 222)
TILT = -45.0                      # หมุนภาพทวนเข็ม: สาย (ซ้ายในมุมหน้า) -> บนซ้าย
LIGHT = np.array([-0.4, 0.6, -0.7])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def group_mat(d, name):
    G, _ = br.world(d, {})
    g = next(g for g in d["groups"] if g["name"] == name)
    return G[g["uuid"]]


def tris(d, T, focus, hide):
    """[(จุด 3 จุด (แกนโมเดล), uv 3 จุด, ช่องลาย)] ของชิ้นในกลุ่ม focus (ไม่รวม hide)"""
    _, E = br.world(d, {})
    out = []
    for e in d["elements"]:
        if e["uuid"] not in E or e.get("type") != "mesh":
            continue
        M, names = E[e["uuid"]]
        if focus not in names or any(h in names for h in hide):
            continue
        o = np.array(e.get("origin", [0, 0, 0]), float)
        Re = br.R(e.get("rotation", [0, 0, 0]))
        W = T @ M
        for f in e["faces"].values():
            vs = [v for v in f["vertices"] if v in f.get("uv", {})]
            if len(vs) < 3 or f.get("texture") is None:
                continue
            P = [(W @ np.append(Re @ np.array(e["vertices"][v], float) + o, 1.0))[:3] for v in vs]
            U = [f["uv"][v] for v in vs]
            if len(P) == 4:                                   # เรียงจุดวนรอบ (ลำดับใน Blockbench ไม่วนเสมอ) — แบบ bb_render
                c = sum(P) / 4
                n = np.cross(P[1] - P[0], P[2] - P[0])
                if np.linalg.norm(n) < 1e-9:
                    n = np.cross(P[2] - P[0], P[3] - P[0])
                n = n / (np.linalg.norm(n) or 1)
                ax = (P[0] - c) / (np.linalg.norm(P[0] - c) or 1)
                ay = np.cross(n, ax)
                order = sorted(range(4), key=lambda i: math.atan2((P[i] - c) @ ay, (P[i] - c) @ ax))
                P, U = [P[i] for i in order], [U[i] for i in order]
            for k in range(1, len(P) - 1):
                out.append(([P[0], P[k], P[k + 1]], [U[0], U[k], U[k + 1]], f["texture"]))
    return out


def raster(tl, tex, size, extra=()):
    """วาดสามเหลี่ยมพร้อมลาย (z-buffer) -> (RGBA float, จุด extra บนภาพ)"""
    a = math.radians(TILT)
    rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    # มุมหน้า (กล้องฝั่ง -Z มอง +Z): ภาพขวา = -x / ภาพบน = y / ลึก = z
    scr = [np.array([rot @ np.array([-p[0], p[1]]) for p in P]) for P, _, _ in tl]
    allp = np.concatenate(scr)
    lo, hi = allp.min(0), allp.max(0)
    sc = (size - 2 * PAD * SS) / max(hi - lo)
    mid = (lo + hi) / 2
    ex = [(size / 2 + (q[0] - mid[0]) * sc, size / 2 - (q[1] - mid[1]) * sc) for q in (rot @ np.array([-p[0], p[1]]) for p in extra)]
    img = np.zeros((size, size, 4))
    zb = np.full((size, size), np.inf)
    arrs = {}
    for (P, U, ti), S in zip(tl, scr):
        timg, uw, uh = tex[ti]
        if timg is None:
            continue
        if ti not in arrs:
            arrs[ti] = np.asarray(timg, dtype=np.float32) / 255.0
        arr = arrs[ti]
        xy = np.array([[size / 2 + (s[0] - mid[0]) * sc, size / 2 - (s[1] - mid[1]) * sc] for s in S])
        z = np.array([p[2] for p in P])
        n = np.cross(P[1] - P[0], P[2] - P[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        shade = 0.6 + 0.4 * abs(n @ LIGHT / nn)
        x0, y0 = np.floor(xy.min(0)).astype(int)
        x1, y1 = np.ceil(xy.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax_, ay_), (bx, by), (cx, cy) = xy
        den = (by - cy) * (ax_ - cx) + (cx - bx) * (ay_ - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay_) * (gx - cx) + (ax_ - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        U = np.array(U, float)
        u = (w0 * U[0, 0] + w1 * U[1, 0] + w2 * U[2, 0]) / uw * timg.width
        v = (w0 * U[0, 1] + w1 * U[1, 1] + w2 * U[2, 1]) / uh * timg.height
        px = np.clip(u.astype(int), 0, timg.width - 1)
        py = np.clip(v.astype(int), 0, timg.height - 1)
        col = arr[py, px]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        ok = m & (zz < sub) & (col[..., 3] > 0.1)
        sub[ok] = zz[ok]
        rgba = col.copy()
        rgba[..., :3] *= shade
        img[y0:y1 + 1, x0:x1 + 1][ok] = rgba[ok]
    return img, ex


def icon(img_hi, string):
    """ย่อ 16 เท่า (เฉลี่ยแบบ premultiplied) + สว่างขึ้น/คมขึ้นนิด + alpha 0/255 + เส้นขอบเข้ม 1 px รอบชิ้น + สาย 1 px (ใต้ตัวธนู)"""
    n = SIZE
    pm = img_hi.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, SS, n, SS, 4).mean((1, 3))
    a = pm[..., 3]
    rgb = np.where(a[..., None] > 1e-6, pm[..., :3] / np.maximum(a[..., None], 1e-6), 0)
    solid = a >= 0.35
    rgb = np.clip(rgb, 0, 1) ** 0.8                     # ลายเข้มมาก (ดำ-ม่วง) -> ยกขึ้นนิดให้เห็นบนช่องของ
    sharp = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.0, 40, 0)), float) / 255
    rgb = np.where(solid[..., None], sharp, rgb)
    out = np.zeros((n, n, 4))
    out[solid, :3] = rgb[solid]
    out[solid, 3] = 1.0
    # เส้นขอบ: พิกเซลว่างที่ติดชิ้น (4 ทิศ) = สีเข้มของชิ้นข้าง ๆ
    edge = np.zeros_like(solid)
    nb = np.zeros((n, n, 3))
    cnt = np.zeros((n, n))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(solid, dy, 0), dx, 1)
        sc = np.roll(np.roll(out[..., :3], dy, 0), dx, 1)
        edge |= sh & ~solid
        nb += sc * sh[..., None]
        cnt += sh
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = False
    out[edge, :3] = nb[edge] / np.maximum(cnt[edge][:, None], 1) * 0.25
    out[edge, 3] = 1.0
    im = Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8), "RGBA")
    if string:
        line = Image.new("L", (n, n), 0)
        ImageDraw.Draw(line).line([(x / SS, y / SS) for x, y in string], fill=255, width=1)
        m = (np.asarray(line) > 0) & ~solid
        arr = np.asarray(im).copy()
        arr[m] = STRING_RGB + (255,)
        im = Image.fromarray(arr, "RGBA")
    return im


def main(argv):
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    prev = Path(argv[argv.index("--preview") + 1]) if "--preview" in argv else None
    rig = json.loads(RIG.read_text(encoding="utf-8"))
    T = np.linalg.inv(group_mat(rig, "bow_hand"))        # ถอดมุมถือ (bow_hand [-90, 0, 90]) = ธนูตามค่าในไฟล์ (วางในระนาบ XY แบบ sci-fi-bow-model)
    tl = tris(rig, T, "bow_hand", ARROW + STRING)
    sp = [p for st in STRING for P, _, _ in tris(rig, T, st, ARROW) for p in P]
    if sp:                                               # ปลายสาย 2 จุด = ไกลสุดตามแนวยาวของสาย
        A = np.array(sp)
        ax = np.linalg.svd(A - A.mean(0))[2][0]
        sp = [A[np.argmin(A @ ax)], A[np.argmax(A @ ax)]]
    hi, sxy = raster(tl, br.textures(rig), SIZE * SS, sp)
    ic = icon(hi, sxy)
    if out == OUT and OUT.exists():
        bk = WORK / "_backup" / f"bow_icon_{time.strftime('%Y%m%d-%H%M%S')}" / OUT.relative_to(WORK)
        bk.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(OUT, bk)
        print("สำรอง", bk)
    ic.save(out)
    print(f"-> {out} ({len(tl)} สามเหลี่ยม)")
    if prev:
        bg = Image.new("RGBA", (SIZE * 6, SIZE * 6), (139, 139, 139, 255))
        bg.alpha_composite(ic.resize((SIZE * 6, SIZE * 6), Image.NEAREST))
        big = Image.fromarray((np.clip(hi, 0, 1) * 255).astype(np.uint8), "RGBA").resize((SIZE * 6, SIZE * 6), Image.LANCZOS)
        sheet = Image.new("RGBA", (SIZE * 12 + 10, SIZE * 6), (139, 139, 139, 255))
        sheet.alpha_composite(bg, (0, 0))
        sheet.alpha_composite(big, (SIZE * 6 + 10, 0))
        sheet.save(prev)
        print("ภาพดู:", prev)


if __name__ == "__main__":
    main(sys.argv[1:])

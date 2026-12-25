# -*- coding: utf-8 -*-
"""
bow_rig_arrow_uv.py — แก้ uv ลูกธนู (bow_arrow) ใน bow-model.bbmodel ให้ตรงลาย atlas ของ rig  (19 ต.ค. 2026 ดึก)
  ผู้ใช้: "ปรับ uv ลูกธนูให้หน่อย ผมไปเปลี่ยนอันให้ ก็ทำโมเดลตรงก้านให้ยาวขึ้น"
  ผู้ใช้วางเมชลูกจากไฟล์ต้นฉบับ (uv ของลาย 2048x2048) แล้วยืดก้าน -> ใน rig (atlas 256x128: ซ้ายตัวคน / ขวาลายธนู) ลายเพี้ยน
  -> uv ใหม่ = ครึ่งขวาของ atlas: u = 128 + u_src * 128/2048 / v = v_src * 128/2048 (แบบเดียวกับที่ build_bow --rig วางเมชธนู)
  แตะแค่ uv ของเมช bow_arrow (ตำแหน่งจุด / กลุ่ม / ท่า ไม่แตะ) — uv เป็นของ atlas อยู่แล้ว = ข้าม / สำรอง rig ก่อนแก้
  ลูกในเกม (mb_player_bow / mb_bow_arrow) อ่านจาก rig เอง (bow_models.rig_arrow — อ่าน uv ได้ทั้งสองแบบ) -> python tools/build_bow.py
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_models as bm  # noqa: E402

WORK = bm.WORK
RIG = bm.RIG


def main():
    d = json.loads(RIG.read_text(encoding="utf-8"))
    G, hit = bm._rig_find(d, "bow_arrow")
    if not hit:
        raise SystemExit("✘ rig ไม่มีกลุ่ม bow_arrow")
    E = {e["uuid"]: e for e in d["elements"]}
    meshes = [E[c] for c in hit[0].get("children", []) if isinstance(c, str) and E.get(c, {}).get("type") == "mesh"]
    if len(meshes) != 1:
        raise SystemExit(f"✘ bow_arrow: มีเมช {len(meshes)} ชิ้น (ต้อง 1) — ดูก่อน")
    e = meshes[0]
    if bm.rig_uv_space(e, d) == "atlas":
        print("uv ลูกธนูเป็นของ atlas อยู่แล้ว ข้าม")
        return
    rw, rh = d["resolution"]["width"], d["resolution"]["height"]
    half = rw / 2
    ku, kv = half / bm.SRC_TEX, rh / bm.SRC_TEX
    n = 0
    for f in e["faces"].values():
        for vid, (u, v) in list(f.get("uv", {}).items()):
            f["uv"][vid] = [round(half + u * ku, 4) + 0.0, round(v * kv, 4) + 0.0]
            n += 1
    bk = WORK / "_backup" / f"bow_rig_arrow_uv_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RIG, bk / RIG.name)
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    us = [uv[0] for f in e["faces"].values() for uv in f["uv"].values()]
    vs = [uv[1] for f in e["faces"].values() for uv in f["uv"].values()]
    print(f"แก้ uv ลูกธนู {n} จุด -> u {min(us):.1f}..{max(us):.1f} / v {min(vs):.1f}..{max(vs):.1f} (atlas {rw}x{rh}) — สำรอง {bk}")


if __name__ == "__main__":
    main()

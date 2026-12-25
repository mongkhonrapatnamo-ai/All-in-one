# -*- coding: utf-8 -*-
"""
bow_rig_strings.py — เปลี่ยนเฉพาะเมช "สาย" (bow_up_string / bow_dn_string) ใน bow-model.bbmodel ให้ตรงกับโมเดลในเกม  (19 ต.ค. 2026)
  ผู้ใช้: "ลองไปดูธนูแล้วแก้ตรง bow_dn_string ให้หน่อย แค่ตรงนี้นะ เพราะต้องทำอนิเมชั่นส่วนนี้แยกออกมาอีกที ก็คือสาย"
        + @Downloads/subncx_layers (1).bbmodel "อันนี้นะ" (ผู้ใช้ตัดปลายสายฝั่งปลายปีกให้สั้นลง ~2.5 หน่วยทั้งสองเส้น)
  (19 ต.ค. เช้า) ผู้ใช้: "มันจะมี สาย กับวงกลมมันต้องแยกโฟรเดอร์กัน ทั้งสองข้างเลย" (ในไฟล์ผู้ใช้: "สายตรงนี้" = cylinder / ลูก "bone" = cuboid)
    -> bow_X_string = วงกลมอย่างเดียว (มุม 0) / กลุ่มลูกใหม่ bow_X_cord = ตัวสาย (มุมเดิมของกลุ่มสาย ±11.65) pivot เดียวกัน
       ท่าเดิมที่คีย์ bow_X_string (หมุนแกน z) ได้ผลเท่าเดิม (สายเป็นลูกของวงกลม) / ท่าใหม่หมุน bow_X_cord ได้แยก
  ลำดับ: สำเนาไฟล์ผู้ใช้ -> bow + prompt/subncx_layers (1) - ต้นฉบับ.bbmodel -> python tools/bow_mirror_fix.py -> python tools/build_bow.py
         (สร้าง mb_player_bow.geo.json ใหม่ — เปลี่ยนแค่ bone สาย) -> ไฟล์นี้ (แก้ rig ไม่สร้างใหม่ ท่า/ท่าใหม่/การเลื่อนธนูของผู้ใช้อยู่ครบ)
  ผู้ใช้เลื่อนธนูใน rig เอง -> เมชใหม่เลื่อนตาม (ระยะ origin กลุ่มใน rig - pivot ในเกม — ตรวจกับจุดที่ไม่เปลี่ยนก่อน (พิกัดหลังหมุนกลุ่ม))
  รันซ้ำได้ (สำรอง rig ก่อนแก้ทุกครั้ง / แยกแล้วก็แค่ใส่เมชใหม่)
"""
import copy
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import bb_weapon as bw  # noqa: E402
import build_axe_rig as bar  # noqa: E402
import build_spear_rig as bsr  # noqa: E402
import jsonc  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RIG = PACK / "bow-model.bbmodel"
GEO = PACK / "RP/models/entity/mb_player_bow.geo.json"
SIDES = (("bow_up_string", "bow_up_cord"), ("bow_dn_string", "bow_dn_cord"))


def world(P, origin, rot):
    """จุด (แกน Blockbench) ในกรอบกลุ่ม -> กรอบแม่ของกลุ่ม (หมุนรอบ origin ด้วยมุมของกลุ่ม)"""
    M = np.array(bw.rot_matrix(*rot), float)
    o = np.array(origin, float)
    return (np.asarray(P, float) - o) @ M.T + o


def main():
    d = json.loads(RIG.read_text(encoding="utf-8"))
    res_w, res_h = d["resolution"]["width"], d["resolution"]["height"]
    half = res_w // 2
    groups = {g["uuid"]: g for g in d["groups"]}
    elems = {e["uuid"]: e for e in d["elements"]}
    geo = {b["name"]: b for b in jsonc.load(str(GEO))["minecraft:geometry"][0]["bones"]}

    def new_mesh(name):
        m = bsr.poly_to_mesh(geo[name]["poly_mesh"], half, 0, name, u_off=half)
        if res_h != half:
            for f in m["faces"].values():
                for vid, uv in f["uv"].items():
                    f["uv"][vid] = [uv[0], uv[1] * res_h / half]
        return m

    def mesh_kids(node):
        return [c for c in node.get("children", []) if isinstance(c, str) and elems.get(c, {}).get("type") == "mesh"]

    plan = []
    for sname, cname in SIDES:
        node = bar.find(d["outliner"], groups, sname)
        if node is None:
            raise SystemExit(f"✘ rig ไม่มีกลุ่ม {sname}")
        g = groups[node["uuid"]]
        sub = [c for c in node.get("children", []) if isinstance(c, dict)]
        cnode = bar.find(sub, groups, cname)
        if len(sub) != (1 if cnode else 0) or len(mesh_kids(node)) != 1 or (cnode and len(mesh_kids(cnode)) != 1):
            raise SystemExit(f"✘ {sname}: โครงในกลุ่มไม่ใช่แบบที่รู้จัก (ต้อง เมช 1 ชิ้น [+ กลุ่ม {cname} เมช 1 ชิ้น]) — ผู้ใช้แก้แล้ว ดูก่อน")
        if cname not in geo or geo[cname].get("parent") != sname:
            raise SystemExit(f"✘ geometry ไม่มี {cname} ใต้ {sname} — รัน bow_mirror_fix.py + build_bow.py ก่อน")
        pv = geo[sname]["pivot"]
        delta = np.array(g["origin"], float) - np.array([-pv[0], pv[1], pv[2]], float)
        # มุมของตัวสาย (Bedrock -> Blockbench) / pivot ต้องเท่ากับวงกลม
        cr = geo[cname].get("rotation", [0, 0, 0])
        c_rot = [-cr[0] + 0.0, -cr[1] + 0.0, cr[2] + 0.0]
        if np.abs(np.array(geo[cname]["pivot"]) - np.array(pv)).max() > 1e-4 or geo[sname].get("rotation"):
            raise SystemExit(f"✘ geometry {sname}/{cname}: pivot ไม่ตรงกัน หรือวงกลมมีมุม — ดู bow_models.py")
        knot, cord = new_mesh(sname), new_mesh(cname)
        for m in (knot, cord):
            m["vertices"] = {k: [round(v[i] + float(delta[i]), 5) + 0.0 for i in range(3)] for k, v in m["vertices"].items()}
        # ตรวจ: จุดเดิมใน rig (หลังหมุนกลุ่ม) ต้องตรงกับจุดใหม่ (หลังหมุน) เกือบทั้งหมด — rig แค่เลื่อน ไม่ได้แก้ทรง
        old_pts = []
        for nd in (node, cnode) if cnode else (node,):
            gg = groups[nd["uuid"]]
            e = elems[mesh_kids(nd)[0]]
            P = np.array(list(e["vertices"].values()), float) + np.array(e.get("origin", [0, 0, 0]), float)
            if any(e.get("rotation") or [0, 0, 0]):
                P = world(P, e["origin"], e["rotation"])
            P = world(P, gg["origin"], gg.get("rotation") or [0, 0, 0])
            if nd is cnode:
                P = world(P, g["origin"], g.get("rotation") or [0, 0, 0])
            old_pts.append(P)
        old = np.vstack(old_pts)
        def hits(A, B):
            return int((np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1)).min(1) < 1e-3).sum())
        K = np.array(list(knot["vertices"].values()), float)
        C = world(np.array(list(cord["vertices"].values()), float), g["origin"], c_rot)
        # วงกลมในไฟล์ใหม่ของผู้ใช้อยู่ในกลุ่มมุม 0 (ไม่เอียงตามสายแล้ว) -> เท่ากับของเดิม "ก่อนหมุนกลุ่ม" ก็นับว่าไม่เปลี่ยน
        loc = np.array(list(elems[mesh_kids(node)[0]]["vertices"].values()), float)
        same, n = hits(C, old) + max(hits(K, old), hits(K, loc)), len(K) + len(C)
        if same < n - 8:
            raise SystemExit(f"✘ {sname}: จุดใหม่ตรงกับจุดเดิม {same}/{n} — rig ถูกแก้มากกว่าการเลื่อน ดูก่อน")
        plan.append((sname, cname, node, cnode, g, knot, cord, c_rot, delta, same, n))

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = WORK / "_backup" / f"bow_rig_strings_{stamp}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RIG, bk / RIG.name)
    for sname, cname, node, cnode, g, knot, cord, c_rot, delta, same, n in plan:
        ke = elems[mesh_kids(node)[0]]
        ke.update(origin=[0, 0, 0], rotation=[0, 0, 0], vertices=knot["vertices"], faces=knot["faces"])
        g["rotation"] = [0, 0, 0]
        if cnode is None:
            cg = copy.deepcopy(g)
            cg.update(name=cname, uuid=bsr.uuid(), rotation=c_rot, isOpen=False, selected=False)
            d["groups"].append(cg)
            ce = copy.deepcopy(ke)
            ce.update(name=cname, uuid=bsr.uuid(), vertices=cord["vertices"], faces=cord["faces"], selected=False)
            d["elements"].insert(d["elements"].index(ke) + 1, ce)
            node["children"].append({"uuid": cg["uuid"], "isOpen": False, "children": [ce["uuid"]]})
            how = "แยกกลุ่มใหม่"
        else:
            cg = groups[cnode["uuid"]]
            cg.update(origin=list(g["origin"]), rotation=c_rot)
            ce = elems[mesh_kids(cnode)[0]]
            ce.update(origin=[0, 0, 0], rotation=[0, 0, 0], vertices=cord["vertices"], faces=cord["faces"])
            how = "แยกไว้แล้ว ใส่เมชใหม่"
        print(f"  {sname}: วงกลม {len(knot['vertices'])} จุด มุม 0 / {cname}: ตัวสาย {len(cord['vertices'])} จุด มุม {c_rot} ({how})"
              f" — เลื่อนตาม rig {np.round(delta, 3).tolist()} / จุดที่ไม่เปลี่ยน {same}/{n}")
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {RIG.name} (สำรองของเดิม {bk})")


if __name__ == "__main__":
    main()

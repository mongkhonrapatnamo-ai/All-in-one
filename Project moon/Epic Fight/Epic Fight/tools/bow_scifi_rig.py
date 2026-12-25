# -*- coding: utf-8 -*-
"""
bow_scifi_rig.py — ธนูใหม่ (sci-fi แยกชิ้น) ใส่ใน rig ตัวคนแทนธนูเดิม ไว้ทำท่า  (22 ต.ค. 2026)
  ผู้ใช้: "เจอแล้ว แยกแล้วจริง เดี๋ยวทำอนิเมชั่นให้แปป เอาไปทำในโมเดล body ให้หน่อย จะได้ทำอนิเมชั่นเลย" (ยังไม่เข้าแอดออน)
  ต้นทาง (อ่านอย่างเดียว): bow-model.bbmodel (rig ตัวคน + ธนูเดิม + ท่าธนู 28 ท่า) / sci-fi-bow-model.bbmodel (ธนูใหม่แยกชิ้น)
  ปลายทาง: sci-fi-bow-body.bbmodel (ไฟล์ใหม่ — rig เดิมไม่แตะ)
  - ธนูเดิมใต้ bow_main (ทั้งกลุ่ม + เมช) ออก -> ธนูใหม่ทั้งกิ่ง (ชื่อกลุ่มชุดเดียวกัน: bow_main / bow_riser / bow_up(_limb...) / bow_dn... / bow_arrow)
  - วางตรงที่ธนูเดิม: หมุน 180° รอบแกนตั้ง (ธนูใหม่ลูกชี้ +x / ธนูเดิมชี้ -x) / ย่อขยายให้สูงปลายถึงปลายเท่าธนูเดิม /
    กลางด้ามตรงกลางด้ามเดิม — ตำแหน่ง/ขนาดวัดจากเมชเดิมทุกรอบที่รัน
  - กลุ่มชื่อเดียวกับของเดิม = ใช้ uuid + มุมตั้งต้นเดิม (เมชข้างในหมุนกลับให้ตอนยืนอยู่ตามแบบผู้ใช้) -> ท่าธนูเดิมทั้ง 28 ท่าผูกกับกลุ่มเดิม เล่นได้ทันที
    ชิ้นย่อย (<กลุ่ม>_NN) = กลุ่มใหม่ pivot กลางชิ้น
  - ลาย: ลายธนูใหม่ (scifi_bow.png 1024) เป็นลายที่ 2 ของ rig / UV ย่อเข้าช่อง UV ของ rig (256x128) แบบสัดส่วน = แสดงตรงลาย
  - ท่า: คัดลอกจาก bow-model.bbmodel ทั้งหมด / Save ท่า -> sci-fi-bow-anim/ ข้างไฟล์ (ไม่ทับท่าธนูในแพ็ก จนกว่าผู้ใช้สั่งเอาธนูใหม่เข้า)
  python tools/bow_scifi_rig.py
  (23 ต.ค.) เลิกใช้แล้ว: ผู้ใช้จัด rig เอง + ธนูเข้าแอดออนแล้ว — แก้ต่อใน sci-fi-bow-body.bbmodel แล้วรัน tools/scifi_bow_install.py
    (โฟลเดอร์ sci-fi-bow-anim ลบลงถังขยะแล้ว — path ท่าใน rig ชี้ไฟล์ท่าของแพ็ก)
"""
import copy
import json
import sys
import uuid
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import bb_render  # noqa: E402

PACK = TOOLS.parent / "EpicFight - YKatana - Scythe"
RIG = PACK / "bow-model.bbmodel"
NEW = PACK / "sci-fi-bow-model.bbmodel"
OUT = PACK / "sci-fi-bow-body.bbmodel"
TIPS = ("bow_up_tip", "bow_dn_tip")          # ปลายบน-ล่าง = วัดความสูงธนู
GRIP = "bow_riser"                           # ด้าม = จุดกลาง
ARROW = "bow_arrow"
ANIM_DIR = "sci-fi-bow-anim"                 # ข้าง ๆ ไฟล์ rig (นอก BP/RP = ไม่ถูกแพ็กเข้าแอดออน)


def R(rot):
    """ค่าในไฟล์ .bbmodel = แบบที่ Blockbench แสดง: Rz·Ry·Rx ตรง ๆ (ym.mat_rot ใช้กับค่า Bedrock ที่ export แล้ว — กลับเครื่องหมาย x/y)"""
    return bb_render.R(rot)


def tree(d):
    groups = {g["uuid"]: g for g in d["groups"]}
    parent, chain = {}, {}

    def walk(node, anc):
        g = groups[node["uuid"]]
        parent[g["uuid"]] = anc[-1] if anc else None
        for k in node["children"]:
            if isinstance(k, str):
                chain[k] = anc + [g]
            else:
                walk(k, anc + [g])
    for n in d["outliner"]:
        if not isinstance(n, str):
            walk(n, [])
    return groups, parent, chain


def find_node(nodes, uid):
    for n in nodes:
        if isinstance(n, str):
            continue
        if n["uuid"] == uid:
            return n
        hit = find_node(n["children"], uid)
        if hit:
            return hit
    return None


def shown(points, groups_chain, stop):
    """จุดดิบ -> ตำแหน่งที่เห็นตอนยืน ในกรอบของกลุ่ม stop (หมุนทุกกลุ่มจากตัวมันขึ้นไป ไม่รวม stop)"""
    P = np.array(points, float)
    for g in reversed(groups_chain):
        if g["name"] == stop:
            break
        o = np.array(g["origin"], float)
        P = (P - o) @ R(g.get("rotation", [0, 0, 0])).T + o
    return P


def unshown(P, groups_chain):
    """ตำแหน่งที่อยากให้เห็น -> จุดดิบ (กลับด้านของ shown — groups_chain = จากนอกสุดใต้ bow_main ถึงในสุด)"""
    P = np.array(P, float)
    for g in groups_chain:
        o = np.array(g["origin"], float)
        P = (P - o) @ R(g.get("rotation", [0, 0, 0])) + o
    return P


def mesh_points(e, chain, stop):
    o = np.array(e.get("origin", [0, 0, 0]), float)
    raw = np.array([np.array(v, float) + o for v in e["vertices"].values()])
    return shown(raw, chain, stop)


def base(name):
    """ชื่อกลุ่มหลักของชิ้น: bow_riser_07 -> bow_riser"""
    head, _, tail = name.rpartition("_")
    return head if tail.isdigit() and len(tail) == 2 else name


def bbox_of(d, chain, names, stop):
    """กรอบเมชที่อยู่ในกลุ่ม names ตรง ๆ (หรือชิ้นย่อยของมัน) — ไม่นับกลุ่มลูกอื่น (ด้ามไม่รวมแขนธนู / ปลายไม่รวมสาย)"""
    pts = [mesh_points(e, chain[e["uuid"]], stop) for e in d["elements"]
           if e.get("type") == "mesh" and e["uuid"] in chain and base(chain[e["uuid"]][-1]["name"]) in names]
    P = np.vstack(pts)
    return P.min(0), P.max(0)


def prev_stamp(d):
    """ลายเซ็นของไฟล์ที่สคริปต์เขียน (ท่า + ตำแหน่งชิ้น) — ไม่ตรง = ผู้ใช้ Save ทับแล้ว"""
    import hashlib
    body = json.dumps([d.get("animations"), [e.get("vertices") for e in d["elements"]], [g.get("origin") for g in d["groups"]]],
                      sort_keys=True, ensure_ascii=False)
    return hashlib.md5(body.encode("utf-8")).hexdigest()


def main():
    rig = json.loads(RIG.read_text(encoding="utf-8"))
    new = json.loads(NEW.read_text(encoding="utf-8"))
    rg, rparent, rchain = tree(rig)
    ng, nparent, nchain = tree(new)
    nparents = {}
    for gid in ng:
        up, p = [], nparent[gid]
        while p:
            up.insert(0, p)
            p = nparent[p["uuid"]]
        nparents[gid] = up
    by_name_old = {g["name"]: g for g in rg.values()}
    main_old = by_name_old["bow_main"]
    # ---- กรอบธนูเดิม / ธนูใหม่ (ตอนยืน ในกรอบของ bow_main) ----
    lo_o, hi_o = bbox_of(rig, rchain, TIPS, "bow_main")
    glo_o, ghi_o = bbox_of(rig, rchain, (GRIP,), "bow_main")
    lo_n, hi_n = bbox_of(new, nchain, TIPS, "bow_main")
    glo_n, ghi_n = bbox_of(new, nchain, (GRIP,), "bow_main")
    s = (hi_o[1] - lo_o[1]) / (hi_n[1] - lo_n[1])
    c_old = np.array([(glo_o[0] + ghi_o[0]) / 2, (lo_o[1] + hi_o[1]) / 2, (glo_o[2] + ghi_o[2]) / 2])
    c_new = np.array([(glo_n[0] + ghi_n[0]) / 2, (lo_n[1] + hi_n[1]) / 2, (glo_n[2] + ghi_n[2]) / 2])
    FLIP = np.diag([-1.0, 1.0, -1.0])                 # หมุน 180° รอบแกนตั้ง (ไม่ใช่ส่องกระจก)

    def T(P, dx=0.0):
        return c_old + s * (np.array(P, float) - c_new) @ FLIP.T + np.array([dx, 0.0, 0.0])
    # ลูกธนู: ตอนยืนของ rig เดิม = ลูกอยู่ท่าง้างสุด (ท่าเลื่อนลูกไปข้างหน้าเอง -10.25 ตอนเริ่มง้าง) / ไฟล์ใหม่วางลูกพาดสาย (ยังไม่ง้าง)
    #   -> เลื่อนลูกใหม่ตามแนวลูก ให้กลางลูกตรงกับลูกเดิม = ท่าเดิมเลื่อนลูกได้ตรงเหมือนเดิม
    alo_o, ahi_o = bbox_of(rig, rchain, (ARROW,), "bow_main")
    A = T(np.array(bbox_of(new, nchain, (ARROW,), "bow_main")))
    arrow_dx = float((alo_o[0] + ahi_o[0]) / 2 - (A[:, 0].min() + A[:, 0].max()) / 2)
    print(f"ธนูเดิม สูง {hi_o[1] - lo_o[1]:.2f} กลาง {np.round(c_old, 3)} / ธนูใหม่ สูง {hi_n[1] - lo_n[1]:.2f} กลาง {np.round(c_new, 3)} -> ย่อ x{s:.3f}"
          f" / ลูกธนูเลื่อน {arrow_dx:+.2f} (ไปท่าง้างสุดแบบลูกเดิม)")
    # ---- ตัดธนูเดิมใต้ bow_main ----
    out = copy.deepcopy(rig)
    old_sub_groups, old_sub_elems = set(), set()

    def collect(node):
        old_sub_groups.add(node["uuid"])
        for k in node["children"]:
            if isinstance(k, str):
                old_sub_elems.add(k)
            else:
                collect(k)
    main_node = find_node(out["outliner"], main_old["uuid"])
    collect(main_node)
    out["groups"] = [g for g in out["groups"] if g["uuid"] not in old_sub_groups]
    out["elements"] = [e for e in out["elements"] if e["uuid"] not in old_sub_elems]
    # ---- ลายที่ 2 ----
    tex = copy.deepcopy(new["textures"][0])
    tex["uuid"] = str(uuid.uuid4())
    tex["id"] = str(max(int(t.get("id") or 0) for t in rig["textures"]) + 1)
    tex.pop("path", None)
    tex.pop("relative_path", None)
    ru, rv = rig["resolution"]["width"], rig["resolution"]["height"]
    nu = new["textures"][0].get("uv_width") or new["resolution"]["width"]
    nv = new["textures"][0].get("uv_height") or new["resolution"]["height"]
    if "uv_width" in tex:
        tex["uv_width"], tex["uv_height"] = ru, rv
    out["textures"].append(tex)
    tex_i = len(out["textures"]) - 1
    # ---- ธนูใหม่ทั้งกิ่ง ----
    new_main = next(g for g in ng.values() if g["name"] == "bow_main")
    new_main_node = find_node(new["outliner"], new_main["uuid"])
    groups_out, elems_out = [], []

    def build(node, chain_out, dx=0.0):
        """node = กลุ่มของไฟล์ใหม่ / chain_out = กลุ่มปลายทางจากใต้ bow_main ลงมา (ใช้กลับการหมุน)"""
        g = ng[node["uuid"]]
        old = by_name_old.get(g["name"]) if base(g["name"]) == g["name"] else None
        gid = old["uuid"] if old else str(uuid.uuid4())
        rot = list(old.get("rotation", [0, 0, 0])) if old else [0, 0, 0]
        dx = arrow_dx if g["name"] == ARROW else dx
        want_pivot = T(shown([g["origin"]], nparents[g["uuid"]], "bow_main"), dx)[0]
        origin = unshown([want_pivot], chain_out)[0] if chain_out else want_pivot     # pivot = ตำแหน่งดิบใต้การหมุนของพ่อ
        ng_out = copy.deepcopy(old) if old else copy.deepcopy(g)
        ng_out.update(uuid=gid, name=g["name"], origin=[round(float(x), 5) for x in origin], rotation=rot)
        groups_out.append(ng_out)
        me = {"uuid": gid, "isOpen": True, "children": []}
        here = chain_out + [ng_out] if g["name"] != "bow_main" else chain_out
        for k in node["children"]:
            if isinstance(k, str):
                e = copy.deepcopy(next(x for x in new["elements"] if x["uuid"] == k))
                o = np.array(e.get("origin", [0, 0, 0]), float)
                keys = list(e["vertices"])
                raw = np.array([np.array(e["vertices"][v], float) + o for v in keys])
                want = T(shown(raw, nchain[k], "bow_main"), dx)  # ตำแหน่งที่เห็นในไฟล์ใหม่ -> ที่เดิมของธนูเก่า
                P = unshown(want, here)
                e["origin"] = [0, 0, 0]
                e["rotation"] = [0, 0, 0]
                e["vertices"] = {v: [round(float(c), 5) for c in P[i]] for i, v in enumerate(keys)}
                for f in e["faces"].values():
                    f["texture"] = tex_i
                    f["uv"] = {v: [round(uv[0] * ru / nu, 5), round(uv[1] * rv / nv, 5)] for v, uv in f["uv"].items()}
                elems_out.append(e)
                me["children"].append(e["uuid"])
            else:
                me["children"].append(build(k, here, dx))
        return me
    new_tree = build(new_main_node, [])
    main_node.clear()
    main_node.update(new_tree)
    out["groups"] += groups_out
    out["elements"] += elems_out
    out["name"] = "sci-fi-bow-body"
    # Save ท่า (Save All Animations) = ลงโฟลเดอร์แยก ไม่ทับไฟล์ท่าธนูในแพ็ก (ผู้ใช้: ยังไม่เข้าแอดออน) — ตอนเอาเข้าค่อยดึงจากที่นี่/จาก bbmodel
    for a in out["animations"]:
        if a.get("path"):
            a["path"] = ANIM_DIR + "/" + Path(a["path"]).name
    # ---- ตรวจ ----
    ids = [g["uuid"] for g in out["groups"]] + [e["uuid"] for e in out["elements"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("✘ uuid ซ้ำ")
    names = [g["name"] for g in out["groups"]]
    if len(names) != len(set(names)):
        raise SystemExit("✘ ชื่อกลุ่มซ้ำ")
    og, op, oc = tree(out)
    linked = {gid for a in out["animations"] for gid in (a.get("animators") or {})}
    bow_old = {g["uuid"] for g in rg.values() if g["uuid"] in old_sub_groups}
    lost = [rg[g]["name"] for g in bow_old & linked if g not in og]
    # ตอนยืนธนูใหม่อยู่ตรงที่คำนวณไว้ไหม (ทุกจุดของทุกชิ้น)
    worst = 0.0
    for e in elems_out:
        k = e["uuid"]
        got = mesh_points(e, oc[k], "bow_main")
        src = next(x for x in new["elements"] if x["uuid"] == k)
        o = np.array(src.get("origin", [0, 0, 0]), float)
        want = T(shown(np.array([np.array(src["vertices"][v], float) + o for v in src["vertices"]]), nchain[k], "bow_main"),
                 arrow_dx if any(g["name"] == ARROW for g in oc[k]) else 0.0)
        worst = max(worst, float(np.abs(got - want).max()))
    if worst > 1e-3:
        raise SystemExit(f"✘ ตำแหน่งชิ้นผิด {worst:.4f}")
    if OUT.exists() and "--force" not in sys.argv:
        prev = json.loads(OUT.read_text(encoding="utf-8"))
        if prev.get("meta", {}).get("mb_built") != prev_stamp(prev):
            raise SystemExit(f"✘ {OUT.name} ถูกแก้ใน Blockbench แล้ว (งานผู้ใช้) — ไม่เขียนทับ (ใส่ --force ถ้าตั้งใจ)")
    out["meta"]["mb_built"] = prev_stamp(out)
    OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"เขียน {OUT.name}: กลุ่ม {len(out['groups'])} / เมช {len(out['elements'])} (ธนู {len(elems_out)} ชิ้น) / ท่า {len(out['animations'])} / "
          f"กลุ่มธนูที่ท่าผูกไว้แต่หาย: {lost or 'ไม่มี'} / ตำแหน่งคลาด {worst:.5f}")


if __name__ == "__main__":
    main()

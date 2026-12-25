# -*- coding: utf-8 -*-
"""
rig_hand_mesh.py — เอาเมชอาวุธที่ผู้ใช้แก้ใน rig (<key>-model.bbmodel) ลงโมเดลในเกม  (21 ต.ค. 2026)
  ผู้ใช้: "ทำไมระหว่างแขนกับโล่มันห่างกันจัง ทำให้ชิดแขนหน่อย"
    -> ใน shield-model.bbmodel ผู้ใช้ทำโล่ใหม่ (บางลง 4.3 -> 2.3 px ชิดแขนขึ้น) แต่ mb_player_shield.geo.json ยังเป็นเมชเดิมจาก weapons5 + prompt
  ทำ: 1) ตรวจสูตรแปลง (build_weapons5._rig_mesh_poly) กับ rig ที่ไม่ได้แก้เมช (CHECK_WITH) — ต้องได้จุดชุดเดียวกับเกม >= 98%
      2) เมชในกลุ่มมือของ rig (bone / mb_hand_r) -> poly_mesh ของ bone นั้นใน mb_player_<key>.geo.json
      3) โมเดลตอนเก็บ (mb_<key>_attach.geo.json): หาการเลื่อน/หมุนจากเมชมือเดิม -> เมชเก็บเดิม (Kabsch) แล้วใช้กับเมชใหม่ = ที่เก็บเดิม ทรงใหม่
      4) กลุ่มที่ผู้ใช้เพิ่มเองใน rig (build_weapons5.rig_extra_bones) เช่น โล่: bone4 ใต้ PRoot (ซ่อนด้วย scale 0 ทุกท่า)
      หัวไฟล์ "สร้างโดย tools/build_weapons5.py" -> เปลี่ยนเป็นของไฟล์นี้ = build_weapons5 ไม่เขียนทับเมชเดิมกลับ
  สำรองก่อนแก้ _backup/rig_hand_mesh_<เวลา>/
  python tools/rig_hand_mesh.py shield [--apply]
"""
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_weapons5 as b5  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
PACK = b5.PACK
MODELS = PACK / "RP/models/entity"
CHECK_WITH = "gothic"          # rig ที่เมชมือไม่ได้แก้ — ใช้ตรวจสูตรแปลง
MARK = "สร้างโดย tools/build_weapons5.py"


def hand_group(key):
    return "mb_hand_r" if b5.W5.get(key, {}).get("fam") == "axe" else "bone"


def rig_hand_meshes(key):
    rig = PACK / f"{key}-model.bbmodel"
    d = json.loads(rig.read_text(encoding="utf-8"))
    res_w, res_h = d["resolution"]["width"], d["resolution"]["height"]
    groups = {g["uuid"]: g for g in d.get("groups", [])}
    elems = {e["uuid"]: e for e in d["elements"]}
    want = hand_group(key)
    found = []

    def walk(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            if groups.get(n["uuid"], {}).get("name") == want:
                found.append([elems[c] for c in n.get("children", []) if isinstance(c, str) and elems.get(c, {}).get("type") == "mesh"])
            walk(n.get("children", []))
    walk(d["outliner"])
    if len(found) != 1 or not found[0]:
        raise SystemExit(f"✘ {rig.name}: หากลุ่ม {want} ที่มีเมชไม่เจอ / เจอหลายกลุ่ม")
    return found[0], res_w, res_h


def to_pm(meshes, res_w, res_h):
    m = b5._rig_mesh_poly(meshes[0], res_w, res_h)
    for e in meshes[1:]:
        mm = b5._rig_mesh_poly(e, res_w, res_h)
        for f in mm.faces:
            m.add_face([(mm.positions[pi], mm.uvs[ui]) for pi, ui in f])
    return m.to_poly_mesh()


def geo(key):
    p = MODELS / f"mb_player_{key}.geo.json"
    return p, jsonc.load(str(p))


def check_formula():
    meshes, rw, rh = rig_hand_meshes(CHECK_WITH)
    got = {tuple(round(x, 2) for x in p) for p in to_pm(meshes, rw, rh)["positions"]}
    _p, g = geo(CHECK_WITH)
    bone = next(b for b in g["minecraft:geometry"][0]["bones"] if b["name"] == hand_group(CHECK_WITH))
    want = {tuple(round(x, 2) for x in p) for p in bone["poly_mesh"]["positions"]}
    ok = len(got & want)
    if ok < 0.98 * len(want):
        raise SystemExit(f"✘ สูตรแปลงไม่ตรง ({CHECK_WITH}: {ok}/{len(want)} จุด) — ไม่แก้")
    return ok, len(want)


def kabsch(A, B):
    """R, t ที่ทำให้ R @ a + t ~ b"""
    ca, cb = A.mean(0), B.mean(0)
    H = (A - ca).T @ (B - cb)
    U, _S, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def header(text, new_first):
    lines = text.split("\n")
    if not lines[0].startswith("//"):
        raise SystemExit("✘ ไฟล์ไม่มีหัวคอมเมนต์แบบที่รู้จัก")
    return new_first


def dump(p, data, head):
    out = "".join(f"// {h}\n" for h in head) + json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    p.write_bytes(out.encode("utf-8"))


def main(argv):
    key = argv[0] if argv and not argv[0].startswith("--") else "shield"
    apply = "--apply" in argv
    ok, n = check_formula()
    print(f"  ตรวจสูตรแปลงกับ {CHECK_WITH}: ตรง {ok}/{n} จุด")
    meshes, rw, rh = rig_hand_meshes(key)
    pm = to_pm(meshes, rw, rh)
    gp, g = geo(key)
    bones = g["minecraft:geometry"][0]["bones"]
    hb = next(b for b in bones if b["name"] == hand_group(key))
    old = np.array(hb["poly_mesh"]["positions"], float)
    new = np.array(pm["positions"], float)
    print(f"  เมชมือ ({hand_group(key)}): เดิม {len(old)} จุด {old.min(0).round(2).tolist()}..{old.max(0).round(2).tolist()}"
          f" -> rig {len(new)} จุด {new.min(0).round(2).tolist()}..{new.max(0).round(2).tolist()}")
    hb["poly_mesh"] = pm
    names = {b["name"] for b in bones}
    extra = [b for b in b5.rig_extra_bones(key, bones) if b["name"] not in names]
    bones += extra
    if extra:
        print("  + กลุ่มที่ผู้ใช้เพิ่มใน rig: " + ", ".join(f"{b['name']} (ใต้ {b['parent']}, {len(b['poly_mesh']['positions'])} จุด)" for b in extra))
    # โมเดลตอนเก็บ: ที่เดิม ทรงใหม่
    ap = MODELS / f"mb_{key}_attach.geo.json"
    att = jsonc.load(str(ap)) if ap.exists() else None
    if att:
        ab = next(b for b in att["minecraft:geometry"][0]["bones"] if b.get("poly_mesh"))
        A_old = np.array(ab["poly_mesh"]["positions"], float)
        if len(A_old) != len(old):
            raise SystemExit(f"✘ {ap.name}: จำนวนจุดไม่เท่าเมชมือเดิม ({len(A_old)} / {len(old)}) — หาที่เก็บเดิมไม่ได้")
        R, t = kabsch(old, A_old)
        err = np.abs(old @ R.T + t - A_old).max()
        if err > 1e-3:
            raise SystemExit(f"✘ {ap.name}: เมชเก็บไม่ใช่เมชมือเลื่อน/หมุน (คลาด {err:.4f}) — ไม่แก้")
        apm = json.loads(json.dumps(pm))
        apm["positions"] = [[round(float(x), 5) for x in (np.array(p) @ R.T + t)] for p in pm["positions"]]
        apm["normals"] = [[round(float(x), 5) for x in (R @ np.array(nv))] for nv in pm["normals"]]
        ab["poly_mesh"] = apm
        print(f"  {ap.name}: ใช้การเลื่อน/หมุนเดิม (คลาด {err:.6f}) กับเมชใหม่")
    if not apply:
        print("(ดูอย่างเดียว — เติม --apply เพื่อเขียน)")
        return
    bk = WORK / "_backup" / f"rig_hand_mesh_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    for p in (gp, ap):
        if p.exists():
            shutil.copy2(p, bk / p.name)
    who = f"{key}-model.bbmodel"
    dump(gp, g, [f"(21 ต.ค.) เมชอาวุธจาก {who} ของผู้ใช้ (tools/rig_hand_mesh.py) — build_weapons5 ไม่เขียนทับแล้ว",
                 f"geometry.mb_player_{key}: โครงเดิมของ build_weapons5 + เมชในกลุ่ม {hand_group(key)} ตาม rig"
                 + (" + " + ", ".join(b["name"] for b in extra) if extra else ""),
                 "แก้เมชใน rig แล้วรัน python tools/rig_hand_mesh.py " + key + " --apply ซ้ำ"])
    if att:
        dump(ap, att, [f"(21 ต.ค.) เมชจาก {who} ของผู้ใช้ วางที่เดิมตอนเก็บ (tools/rig_hand_mesh.py) — build_weapons5 ไม่เขียนทับแล้ว",
                       "ปรับตำแหน่งเองได้ (ไฟล์นี้ไม่ถูกเขียนทับจนกว่าจะรัน rig_hand_mesh.py ซ้ำ)"])
    print(f"เขียน {gp.name}" + (f" + {ap.name}" if att else "") + f" / สำรองของเดิม {bk}")


if __name__ == "__main__":
    main(sys.argv[1:])

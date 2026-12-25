# -*- coding: utf-8 -*-
"""
bow_mirror_fix.py — ธนู: ทำให้ปีกบน (sec1) เป็นภาพสะท้อนของปีกล่าง (sec2) ทั้งตำแหน่ง/มุม  (18 ต.ค. 2026)
  ผู้ใช้: "ทำให้ตำแหน่ง sec 1 ตรงกันกับ sec2 ด้วย จะแบบมุมของโมเดล หรือตำแหน่งอะ"
  ต้นทาง (อ่านอย่างเดียว): bow + prompt/subncx_layers (1) - ต้นฉบับ.bbmodel  (สำเนาจาก Downloads)
  ผลลัพธ์:               bow + prompt/bow-fixed.bbmodel

  ระนาบสะท้อน = y 61 (กึ่งกลางด้ามจับ main2 — origin ของชิ้นคู่กันรวมกันได้ 122 พอดี)
  สะท้อนแกน y: จุด (x, y, z) -> (x, 122 - y, z) / มุม [rx, ry, rz] -> [-rx, ry, -rz]
  sec1 ได้ origin + มุมของกลุ่ม/ชิ้นจาก sec2 (สะท้อน) / จุดเมช = จุดของ sec2 สะท้อน (จับคู่จุดตามตำแหน่งที่ใกล้สุด)
  ลาย (UV) + หน้า (faces) + uuid + ชื่อของ sec1 คงเดิม — ลายปีกบนยังเป็นลายเดิมของปีกบน
  ชิ้นที่ตำแหน่งในโลกตรงกันอยู่แล้ว (ห่าง < 0.05) ไม่แตะ
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
WORK = Path(__file__).resolve().parent.parent
SRC = WORK / "bow + prompt" / "subncx_layers (1) - ต้นฉบับ.bbmodel"
OUT = WORK / "bow + prompt" / "bow-fixed.bbmodel"
C = 61.0


def R(r):
    """bbmodel: Rx·Ry·Rz (ดู CLAUDE.md — ยืนยันจากสายกีตาร์ [90,42,90])"""
    a, b, c = [math.radians(x) for x in r]
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


def mpos(p):
    return [p[0], round(2 * C - p[1], 5), p[2]]


def mrot(r):
    r = r or [0, 0, 0]
    return [(-r[0]) + 0.0, r[1] + 0.0, (-r[2]) + 0.0]


def load(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    G = {g["uuid"]: g for g in d["groups"]}
    E = {e["uuid"]: e for e in d["elements"]}
    return d, G, E


def find(nodes, G, name):
    for n in nodes:
        if isinstance(n, dict):
            if G[n["uuid"]]["name"] == name:
                return n
            r = find(n.get("children", []), G, name)
            if r:
                return r
    return None


def chains(d, G):
    out = {}

    def walk(n, ch):
        if isinstance(n, str):
            out[n] = ch
            return
        for c in n.get("children", []):
            walk(c, ch + [G[n["uuid"]]])
    for n in d["outliner"]:
        walk(n, [])
    return out


def world(e, chain):
    o = np.array(e.get("origin", [0, 0, 0]), float)
    Re = R(e.get("rotation") or [0, 0, 0])
    pts = {k: Re @ np.array(v, float) + o for k, v in e["vertices"].items()}
    for g in reversed(chain):
        go = np.array(g.get("origin", [0, 0, 0]), float)
        Rg = R(g.get("rotation") or [0, 0, 0])
        pts = {k: Rg @ (p - go) + go for k, p in pts.items()}
    return pts


def has_elements(n):
    """กลุ่มนี้ (รวมลูกหลาน) มีชิ้นงานไหม — กลุ่มว่างไม่นับ (19 ต.ค. ผู้ใช้เพิ่มกลุ่มว่าง 'group' ใต้สายปีกบน)"""
    return any(isinstance(c, str) or has_elements(c) for c in n.get("children", []))


def pair(n1, n2, G, E, out):
    """เดินต้นไม้ sec1 / sec2 คู่กัน -> [(ชนิด, ของ sec1, ของ sec2)] (ข้ามกลุ่มว่าง)"""
    c1 = [c for c in n1.get("children", []) if isinstance(c, str) or has_elements(c)]
    c2 = [c for c in n2.get("children", []) if isinstance(c, str) or has_elements(c)]
    if len(c1) != len(c2):
        raise SystemExit(f"✘ โครง {G[n1['uuid']]['name']} / {G[n2['uuid']]['name']} ลูกไม่เท่ากัน")
    for a, b in zip(c1, c2):
        if isinstance(a, str) != isinstance(b, str):
            raise SystemExit("✘ โครง sec1 / sec2 ไม่ตรงกัน")
        if isinstance(a, str):
            ea, eb = E[a], E[b]
            if ea.get("type") != eb.get("type") or len(ea["vertices"]) != len(eb["vertices"]):
                raise SystemExit(f"✘ ชิ้น {ea['name']} / {eb['name']} คนละแบบ")
            out.append(("el", ea, eb))
        else:
            out.append(("grp", G[a["uuid"]], G[b["uuid"]]))
            pair(a, b, G, E, out)
    return out


def _elements_dfs(n):
    out = []
    for c in n.get("children", []):
        if isinstance(c, str):
            out.append(c)
        elif has_elements(c):
            out += _elements_dfs(c)
    return out


def _shape(n, G, E):
    """โครงกลุ่ม/ชิ้น (ไม่สนชื่อ/มุม) ไว้เทียบว่า sec1 กับ sec2 จัดกลุ่มเหมือนกันไหม"""
    out = []
    for c in n.get("children", []):
        if isinstance(c, str):
            out.append((E[c].get("type"), len(E[c].get("vertices", {}))))
        elif has_elements(c):
            out.append(tuple(_shape(c, G, E)))
    return out


def restructure(d, G, E, s1, s2, log):
    """(19 ต.ค.) ผู้ใช้จัดกลุ่มปีกล่าง (sec2) ใหม่ — เช่นแยก "สาย" (cuboid) ออกจาก "วงกลม" (cylinder) เป็นกลุ่มลูก
    -> สร้างโครงกลุ่มของ sec1 ใหม่ตาม sec2 (กลุ่มใหม่ uuid ใหม่ ชื่อตาม sec2) / ชิ้นงานของ sec1 เดิม (ลาย/หน้า) จับคู่ตามลำดับ
    มุม/ตำแหน่งตั้งทีหลังใน main (ภาพสะท้อน sec2) — โครงเหมือนกันอยู่แล้ว = ไม่แตะ"""
    import uuid as _uuid
    if _shape(s1, G, E) == _shape(s2, G, E):
        return
    e1, e2 = _elements_dfs(s1), _elements_dfs(s2)
    if len(e1) != len(e2) or any((E[a].get("type"), len(E[a]["vertices"])) != (E[b].get("type"), len(E[b]["vertices"]))
                                 for a, b in zip(e1, e2)):
        raise SystemExit("✘ ชิ้นงาน sec1 / sec2 ไม่ตรงกัน (จำนวน/ชนิด) — จัดกลุ่มใหม่ไม่ได้")
    m = dict(zip(e2, e1))
    old_groups = set()

    def collect(n):
        for c in n.get("children", []):
            if isinstance(c, dict):
                old_groups.add(c["uuid"])
                collect(c)
    collect(s1)
    new_groups = []

    def build(n):
        kids = []
        for c in n.get("children", []):
            if isinstance(c, str):
                kids.append(m[c])
            elif has_elements(c):
                g = copy.deepcopy(G[c["uuid"]])
                g["uuid"] = str(_uuid.uuid4())
                new_groups.append(g)
                kids.append({"uuid": g["uuid"], "isOpen": c.get("isOpen", False), "children": build(c)})
        return kids
    s1["children"] = build(s2)
    d["groups"] = [g for g in d["groups"] if g["uuid"] not in old_groups] + new_groups
    G.clear()
    G.update({g["uuid"]: g for g in d["groups"]})
    log.append(f"จัดกลุ่ม sec1 ใหม่ตาม sec2: ลบกลุ่มเดิม {len(old_groups)} / กลุ่มใหม่ {len(new_groups)} (ชิ้นงานเดิม {len(e1)} ชิ้น)")


def main():
    d, G, E = load(SRC)
    s1, s2 = find(d["outliner"], G, "sec1"), find(d["outliner"], G, "sec2")
    log = []
    restructure(d, G, E, s1, s2, log)
    pairs = pair(s1, s2, G, E, [])
    ch0 = chains(d, G)
    before = {}
    for kind, a, b in pairs:
        if kind == "el":
            wa = np.array(list(world(a, ch0[a["uuid"]]).values()))
            wb = np.array([mpos(p) for p in world(b, ch0[b["uuid"]]).values()])
            before[a["uuid"]] = float(np.sqrt(((wa[:, None] - wb[None]) ** 2).sum(-1)).min(1).max())
    sec1_g = G[s1["uuid"]]
    sec1_g["origin"], sec1_g["rotation"] = mpos(G[s2["uuid"]].get("origin", [0, 0, 0])), mrot(G[s2["uuid"]].get("rotation"))
    for kind, a, b in pairs:
        if kind == "grp":
            o, r = mpos(b.get("origin", [0, 0, 0])), mrot(b.get("rotation"))
            if [round(x, 4) for x in a.get("origin", [0, 0, 0])] != [round(x, 4) for x in o] or \
               [round(x, 4) for x in (a.get("rotation") or [0, 0, 0])] != [round(x, 4) for x in r]:
                log.append(f"กลุ่ม {a['name']}: origin {a.get('origin')} rot {a.get('rotation')} -> {o} {r}")
            a["origin"], a["rotation"] = o, r
            continue
        if before[a["uuid"]] < 0.05:
            # ตรงอยู่แล้วเกือบหมด (ทรงในพิกัดชิ้นต่างกัน หมุนคนละแบบ) -> คง origin/มุมของชิ้น เกลี่ยจุดให้ตรงภาพสะท้อนเป๊ะ
            #   (กลุ่มแม่ทุกชั้นของชิ้นนี้ไม่หมุน -> โลก = Re·v + o)
            if any(any(g.get("rotation") or [0, 0, 0]) for g in ch0[a["uuid"]]):
                log.append(f"ชิ้น {a['name']}: ตรงอยู่แล้ว (ห่าง {before[a['uuid']]:.3f}) ไม่แตะ")
                continue
            o = np.array(a.get("origin", [0, 0, 0]), float)
            Re = R(a.get("rotation") or [0, 0, 0])
            wb = np.array([mpos(p) for p in world(b, ch0[b["uuid"]]).values()])
            wa = world(a, ch0[a["uuid"]])
            used, newv = set(), {}
            for ka, pa in wa.items():
                dist = np.sqrt(((wb - pa) ** 2).sum(1))
                j = next(int(j) for j in np.argsort(dist) if int(j) not in used)
                used.add(j)
                newv[ka] = [round(float(x), 5) + 0.0 for x in Re.T @ (wb[j] - o)]
            a["vertices"] = newv
            log.append(f"ชิ้น {a['name']} ({len(newv)} จุด): เกือบตรงอยู่แล้ว (ห่าง {before[a['uuid']]:.3f}) เกลี่ยจุดให้เป๊ะ")
            continue
        # จุดเมช: ของ sec2 สะท้อน (ในพิกัดชิ้น) จับคู่กับจุดของ sec1 ที่ใกล้สุด (หนึ่งต่อหนึ่ง)
        mb = {k: np.array([v[0], -v[1], v[2]], float) for k, v in b["vertices"].items()}
        keys_b = list(mb)
        Pb = np.array([mb[k] for k in keys_b])
        used, newv, dev = set(), {}, 0.0
        for ka, va in a["vertices"].items():
            dist = np.sqrt(((Pb - np.array(va, float)) ** 2).sum(1))
            for j in np.argsort(dist):
                if j not in used:
                    used.add(j)
                    newv[ka] = [round(float(x), 5) + 0.0 for x in Pb[j]]
                    dev = max(dev, float(dist[j]))
                    break
        if dev > 1.0:
            raise SystemExit(f"✘ ชิ้น {a['name']}: จับคู่จุดห่างเกิน ({dev:.2f}) — รูปไม่ใช่ภาพสะท้อนกัน")
        a["vertices"] = newv
        o, r = mpos(b.get("origin", [0, 0, 0])), mrot(b.get("rotation"))
        log.append(f"ชิ้น {a['name']} ({len(newv)} จุด): origin {a.get('origin')} rot {a.get('rotation')} -> {o} {r} / จุดเลื่อนสุด {dev:.2f}")
        a["origin"], a["rotation"] = o, r
    # ตรวจ: ทุกชิ้นของ sec1 ในโลก = ภาพสะท้อนของ sec2 / ทิศหน้า (normal) ตรงกัน
    ch = chains(d, G)
    worst = 0.0
    flips = 0
    for kind, a, b in pairs:
        if kind != "el":
            continue
        wa, wb = world(a, ch[a["uuid"]]), {k: np.array(mpos(p)) for k, p in world(b, ch[b["uuid"]]).items()}
        A = np.array(list(wa.values()))
        B = np.array(list(wb.values()))
        worst = max(worst, float(np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1)).min(1).max()))
        # normal ของหน้า sec1 เทียบหน้าที่ตรงกันของ sec2 (สะท้อนแล้วกลับลำดับ)
        cen_b = {fk: np.mean([wb[v] for v in f["vertices"]], 0) for fk, f in b["faces"].items()}
        for f in a["faces"].values():
            vs = [wa[v] for v in f["vertices"]]
            if len(vs) < 3:
                continue
            na = np.cross(vs[1] - vs[0], vs[2] - vs[0])
            ca = np.mean(vs, 0)
            fb = min(b["faces"].values(), key=lambda g: np.linalg.norm(cen_b[[k for k, x in b["faces"].items() if x is g][0]] - ca))
            ws = [wb[v] for v in fb["vertices"]]
            nb = -np.cross(ws[1] - ws[0], ws[2] - ws[0])        # สะท้อน = กลับด้าน
            if np.linalg.norm(na) > 1e-6 and np.linalg.norm(nb) > 1e-6 and na @ nb < 0:
                flips += 1
    log.append(f"ตรวจ: sec1 เทียบภาพสะท้อน sec2 ห่างสุด {worst:.4f} / หน้ากลับด้าน {flips}")
    if worst > 0.01:
        raise SystemExit("✘ ยังไม่สมมาตร: " + "\n".join(log))
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("\n".join(log))
    print(f"เขียน {OUT}")


if __name__ == "__main__":
    main()

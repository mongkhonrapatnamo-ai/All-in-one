# -*- coding: utf-8 -*-
"""
bb_split_pieces.py — แยกเมชใน .bbmodel เป็นชิ้น ๆ ตามก้อนที่ไม่ติดกัน (1 ก้อน = 1 เมช + 1 กลุ่มของตัวเอง)  (22 ต.ค. 2026)
  ผู้ใช้ (ธนูใหม่ sci-fi_bow_split.bbmodel): "อยากให้แก้โมเดลนิดหน่อย แยกชิ้นส่วนโมเดลแต่ละบล็อค ๆ ให้หน่อย
          เวลาจะทำอนิเมชั่นจะได้ละเอียดและทำได้หลายส่วน" + "อย่าเพิ่งเอาเข้าแอดออนนะ"
  - เมชที่มีหลายก้อน (หน้าไม่ใช้จุดร่วมกัน) -> แยกทุกก้อนเป็นเมชใหม่ อยู่ในกลุ่มใหม่ <กลุ่มเดิม>_NN ใต้กลุ่มเดิม
    pivot ของกลุ่มใหม่ = กลางก้อน (หมุนชิ้นได้รอบตัวมันเอง) / เรียงเลขจากบนลงล่าง แล้วซ้ายไปขวา / สีสลับกันให้เห็นชิ้นใน Blockbench
  - ตำแหน่งจุด / UV / ลาย / กลุ่มเดิม (ชื่อ + pivot) ไม่เปลี่ยน = ท่าที่ทำกับกลุ่มเดิมยังใช้ได้ / เมชก้อนเดียว = ไม่แตะ
  - ตรวจหลังแยก: จำนวนหน้า + จุดรวมเท่าเดิม / ทุกหน้าครบจุด / ไฟล์ต้นทางไม่ถูกแตะ
  python tools/bb_split_pieces.py <ต้นทาง.bbmodel> <ปลายทาง.bbmodel>
"""
import copy
import json
import sys
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def components(e):
    """ก้อนในเมช: [รายการ key หน้า] — หน้าติดกันเมื่อใช้ขอบร่วมกัน (จุด 2 จุดขึ้นไป)
       (22 ต.ค.) เดิมนับแค่จุดร่วม 1 จุด = ชิ้นที่แตะกันแค่มุมกลายเป็นชิ้นเดียว -> แยกละเอียดขึ้น (ผู้ใช้: "แยกแต่ละชิ้น ๆ")"""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    seen = {}
    for fk, f in e["faces"].items():
        find(fk)
        vs = f["vertices"]
        for i in range(len(vs)):                        # ลำดับจุดของหน้าใน Blockbench ไม่การันตีว่าวนรอบ -> ทุกคู่จุดในหน้า
            for j in range(i + 1, len(vs)):
                ed = (vs[i], vs[j]) if vs[i] < vs[j] else (vs[j], vs[i])
                if ed in seen:
                    parent[find(fk)] = find(seen[ed])
                else:
                    seen[ed] = fk
    out = {}
    for fk in e["faces"]:
        out.setdefault(find(fk), []).append(fk)
    return list(out.values())


def center(e, faces):
    pts = [e["vertices"][v] for fk in faces for v in e["faces"][fk]["vertices"]]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [round((lo[i] + hi[i]) / 2, 4) for i in range(3)]


def split(src, dst):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    groups = {g["uuid"]: g for g in d.get("groups", [])}
    elems = {e["uuid"]: e for e in d["elements"]}
    tpl = next(iter(groups.values()))
    new_elems, new_groups, report, handled = [], [], [], set()
    total = (sum(len(e["faces"]) for e in d["elements"]), sum(len(e["vertices"]) for e in d["elements"]))

    def walk(node):
        g = groups.get(node["uuid"])
        kids = []
        for k in node.get("children", []):
            if not isinstance(k, str):
                walk(k)
                kids.append(k)
                continue
            e = elems[k]
            handled.add(k)
            parts = components(e) if e.get("type") == "mesh" else [None]
            if len(parts) <= 1:
                new_elems.append(e)
                kids.append(k)
                continue
            base = g["name"] if g else e["name"]
            cs = [(center(e, p), p) for p in parts]
            cs.sort(key=lambda c: (-round(c[0][1], 2), round(c[0][0], 2), round(c[0][2], 2)))
            for i, (c, faces) in enumerate(cs, 1):
                name = f"{base}_{i:02d}"
                ne = copy.deepcopy({k2: v for k2, v in e.items() if k2 not in ("faces", "vertices")})
                ne.update(name=name, uuid=str(uuid.uuid4()), color=i % 8)
                ne["faces"] = {fk: copy.deepcopy(e["faces"][fk]) for fk in faces}
                used = {v for fk in faces for v in e["faces"][fk]["vertices"]}
                ne["vertices"] = {v: list(e["vertices"][v]) for v in e["vertices"] if v in used}
                ng = copy.deepcopy(tpl)
                ng.update(name=name, uuid=str(uuid.uuid4()), origin=c, rotation=[0, 0, 0], color=i % 8,
                          children=[], isOpen=True, selected=False, primary_selected=False)
                new_elems.append(ne)
                new_groups.append(ng)
                kids.append({"uuid": ng["uuid"], "isOpen": True, "children": [ne["uuid"]]})   # เปิดไว้ = เห็นชิ้นใน Outliner ทันที
            report.append((base, len(cs)))
        node["children"] = kids

    outliner = copy.deepcopy(d["outliner"])
    for n in outliner:
        if not isinstance(n, str):
            walk(n)
    d["outliner"] = outliner
    # (22 ต.ค.) ชื่อโปรเจกต์ใน Blockbench (แท็บ) ต่างจากต้นฉบับ — ผู้ใช้เปิดไฟล์ต้นฉบับแล้วนึกว่าเป็นไฟล์ที่แยกแล้ว (ชื่อเดียวกัน)
    if not str(d.get("name", "")).endswith("_pieces"):
        d["name"] = f"{d.get('name') or Path(dst).stem}_pieces"
    # เมชเดิมที่แยกแล้ว = แทนด้วยชิ้นใหม่ / เมชที่อยู่นอกกลุ่ม (ชั้นบนสุด) หรือไม่อยู่ใน outliner = คงไว้ตามเดิม
    d["elements"] = new_elems + [e for e in d["elements"] if e["uuid"] not in handled]
    d["groups"] = list(groups.values()) + new_groups
    after = (sum(len(e["faces"]) for e in d["elements"]), sum(len(e["vertices"]) for e in d["elements"]))
    # หน้าต้องเท่าเดิม / จุดเพิ่มได้เฉพาะจุดมุมที่ชิ้นแตะกัน (คัดลอกไปทั้งสองชิ้น ตำแหน่งเดิม)
    if after[0] != total[0] or after[1] < total[1]:
        raise SystemExit(f"✘ หน้า/จุดไม่ครบ: {total} -> {after}")
    for e in d["elements"]:
        for f in e.get("faces", {}).values():
            if any(v not in e["vertices"] for v in f["vertices"]):
                raise SystemExit(f"✘ {e['name']}: หน้าอ้างจุดที่ไม่มี")
    ids = [g["name"] for g in d["groups"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("✘ ชื่อกลุ่มซ้ำ")
    Path(dst).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return report, total, len(d["groups"]), len(d["elements"])


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    if Path(argv[0]).resolve() == Path(argv[1]).resolve():
        raise SystemExit("✘ ปลายทางต้องไม่ใช่ไฟล์ต้นทาง")
    report, total, ng, ne = split(argv[0], argv[1])
    print(f"แยกแล้ว: {', '.join(f'{b} {n} ชิ้น' for b, n in report)}")
    print(f"  หน้า {total[0]} เท่าเดิม (จุดเดิม {total[1]} — มุมที่ชิ้นแตะกันคัดลอกไปทั้งสองชิ้น) / กลุ่ม {ng} / เมช {ne} -> {argv[1]}")


if __name__ == "__main__":
    main(sys.argv[1:])

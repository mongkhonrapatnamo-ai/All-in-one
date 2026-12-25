# -*- coding: utf-8 -*-
"""แปลง poly_mesh (beveled cuboid) -> cube + per-face UV สำหรับ Bedrock geometry 1.12.0

วิธี: แต่ละ poly_mesh คิด AABB ของ vertex เป็นกล่อง 1 ใบ
      แล้วเลือก quad ที่พื้นที่มากที่สุดของแต่ละทิศเป็นตัวกำหนด UV ของหน้านั้น
      UV ต้นทาง normalized origin ล่างซ้าย -> แปลงเป็นพิกเซล origin บนซ้าย (กลับแกน V)
"""
import json, sys, math

SRC = sys.argv[1]
DST = sys.argv[2]
NEW_ID = sys.argv[3]
TEX = 512  # ขนาดจริงของ png

FACES = {
    "north": (2, -1), "south": (2, 1),
    "east": (0, 1), "west": (0, -1),
    "up": (1, 1), "down": (1, -1),
}


def sub(a, b): return [a[i] - b[i] for i in range(3)]
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def norm(a):
    l = math.sqrt(sum(c*c for c in a)) or 1.0
    return [c/l for c in a]


def quad_area(p):
    return 0.5 * math.sqrt(sum(c*c for c in cross(sub(p[2], p[0]), sub(p[3], p[1]))))


def convert(pm, name, report):
    P, U, N, polys = pm["positions"], pm["uvs"], pm["normals"], pm["polys"]

    xs = [p[0] for p in P]; ys = [p[1] for p in P]; zs = [p[2] for p in P]
    origin = [min(xs), min(ys), min(zs)]
    size = [max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)]

    best = {}   # face -> (area, uv rect)
    for poly in polys:
        pos = [P[v[0]] for v in poly]
        nrm = norm([sum(N[v[1]][i] for v in poly)/len(poly) for i in range(3)])
        area = quad_area(pos)

        for face, (axis, sign) in FACES.items():
            if nrm[axis] * sign < 0.85:
                continue
            if face in best and best[face][0] >= area:
                continue
            uvs = [U[v[2]] for v in poly]
            us = [u[0] for u in uvs]; vs = [u[1] for u in uvs]
            # normalized (ล่างซ้าย) -> พิกเซล (บนซ้าย)
            x0, x1 = min(us)*TEX, max(us)*TEX
            y0, y1 = (1-max(vs))*TEX, (1-min(vs))*TEX
            best[face] = (area, [round(x0, 3), round(y0, 3),
                                 round(x1-x0, 3), round(y1-y0, 3)])

    uv = {}
    for face in FACES:
        if face not in best:
            report.append("  ! %s: ไม่เจอหน้า %s (ปล่อยว่าง)" % (name, face))
            continue
        _, r = best[face]
        uv[face] = {"uv": [r[0], r[1]], "uv_size": [r[2], r[3]]}

    report.append("  %s: origin=%s size=%s  faces=%d" % (
        name, [round(c, 3) for c in origin], [round(c, 3) for c in size], len(uv)))
    return {"origin": [round(c, 4) for c in origin],
            "size": [round(c, 4) for c in size],
            "uv": uv}


src = json.load(open(SRC, encoding="utf-8"))
geo = src["minecraft:geometry"][0]
out_bones = []
report = []

for b in geo["bones"]:
    nb = {"name": b["name"]}
    if "parent" in b: nb["parent"] = b["parent"]
    if "pivot" in b: nb["pivot"] = b["pivot"]
    if "rotation" in b: nb["rotation"] = b["rotation"]
    if "poly_mesh" in b:
        nb["cubes"] = [convert(b["poly_mesh"], b["name"], report)]
    out_bones.append(nb)

desc = dict(geo["description"])
desc["identifier"] = NEW_ID
desc["texture_width"] = TEX
desc["texture_height"] = TEX

json.dump({"format_version": "1.12.0",
           "minecraft:geometry": [{"description": desc, "bones": out_bones}]},
          open(DST, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

print("\n".join(report))
print("-> %s" % DST)

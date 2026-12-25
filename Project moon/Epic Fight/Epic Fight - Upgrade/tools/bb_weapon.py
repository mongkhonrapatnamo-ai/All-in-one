# -*- coding: utf-8 -*-
"""
bb_weapon.py — อ่านโมเดลอาวุธจาก .bbmodel (หรือ geometry ของแอดออน) เป็น "เมชเดียว" พิกัดเกม (8 ต.ค. 2026)
  ใช้กับอาวุธชุด 8 ต.ค. (tools/build_weapons5.py) — ต้นทางเป็นไฟล์ของผู้ใช้ อ่านอย่างเดียว

  รองรับ: mesh + cube / ชิ้นที่อยู่นอกกลุ่ม (export_rig_geo เดิมเห็นแค่ mesh ในกลุ่ม — กีตาร์ส่วนใหญ่อยู่นอกกลุ่ม) /
          กลุ่มหมุนซ้อนกัน (ใส่การหมุนของทุกชั้นลงพิกัดเลย = เมชแข็งชิ้นเดียว) / หน้า mesh เกิน 4 จุด (แตกเป็นพัด)
  สูตรแกน: Blockbench (x, y, z) -> เกม (-x, y, z) / หมุน M = Rx·Ry·Rz (ดู rot_matrix) / uv = (u / res_w, 1 - v / res_h)
"""
import base64
import io
import json
import math
from pathlib import Path


def rot_matrix(rx, ry, rz):
    """การหมุนของ element/กลุ่มใน .bbmodel: M = Rx · Ry · Rz (องศา, แกน Blockbench)
    (8 ต.ค.) ยืนยันจากกีตาร์ Guitasyckle: สายกีตาร์ rotation [90, 42, 90] วางตามคอกีตาร์พอดีเฉพาะลำดับนี้
    — Rz · Ry · Rx (แบบ export_rig_geo.py) สายเฉียงตัดคอ / หมุนแกนเดียวได้ผลเท่ากันทั้งสองแบบ"""
    ax, ay, az = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]

    def mul(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(Rx, mul(Ry, Rz))


def _ap(M, v):
    return [sum(M[i][k] * v[k] for k in range(3)) for i in range(3)]


def _r5(x):
    return round(float(x) + 0.0, 5) + 0.0


class Mesh:
    """เมชพิกัดเกม: positions [[x,y,z]], uvs [[u,v]] (0..1), faces [[(pi, ui), ...]] (3-4 จุด), texture (PIL) """

    def __init__(self):
        self.positions, self.uvs, self.faces = [], [], []
        self._pi, self._ui = {}, {}
        self.texture = None

    def vert(self, p, uv):
        pk = tuple(_r5(x) for x in p)
        if pk not in self._pi:
            self._pi[pk] = len(self.positions)
            self.positions.append(list(pk))
        uk = (_r5(uv[0]), _r5(uv[1]))
        if uk not in self._ui:
            self._ui[uk] = len(self.uvs)
            self.uvs.append(list(uk))
        return self._pi[pk], self._ui[uk]

    def add_face(self, verts):
        """verts = [(p, uv), ...] เรียงรอบหน้า — เกิน 4 จุด แตกเป็นพัดสามเหลี่ยม"""
        ids = [self.vert(p, uv) for p, uv in verts]
        if len(ids) < 3:
            return
        if len(ids) <= 4:
            self.faces.append(ids)
            return
        for j in range(1, len(ids) - 1):
            self.faces.append([ids[0], ids[j], ids[j + 1]])

    def transformed(self, fn):
        """mesh ใหม่ที่ทุกจุดผ่าน fn(p) -> p' (uv/หน้าเดิม)"""
        out = Mesh()
        out.texture = self.texture
        out.positions = [list(fn(p)) for p in self.positions]
        out.uvs = [list(u) for u in self.uvs]
        out.faces = [list(f) for f in self.faces]
        return out

    def to_poly_mesh(self):
        """poly_mesh ของ Bedrock (4 จุดต่อ poly — สามเหลี่ยมซ้ำจุดสุดท้าย) + normal ต่อหน้า"""
        normals, nidx, polys = [], {}, []
        P = self.positions
        for f in self.faces:
            a, b, c = P[f[0][0]], P[f[1][0]], P[f[2][0]]
            e1 = [b[i] - a[i] for i in range(3)]
            e2 = [c[i] - a[i] for i in range(3)]
            n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
            ln = math.sqrt(sum(x * x for x in n)) or 1.0
            nk = tuple(_r5(x / ln) for x in n)
            if nk not in nidx:
                nidx[nk] = len(normals)
                normals.append(list(nk))
            poly = [[pi, nidx[nk], ui] for pi, ui in f]
            if len(poly) == 3:
                poly.append(poly[2])
            polys.append(poly)
        return {"normalized_uvs": True, "positions": [[_r5(x) for x in p] for p in P], "normals": normals,
                "uvs": [[_r5(x) for x in u] for u in self.uvs], "polys": polys}

    def bbox(self):
        P = self.positions
        return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]


def _tex_image(t):
    from PIL import Image
    src = t.get("source") or ""
    if not src.startswith("data:"):
        return None
    return Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1]))).convert("RGBA")


def load_bbmodel(path, only=None, skip_cubes=False):
    """.bbmodel -> Mesh (พิกัดเกม)  only = ชื่อ element ที่เอา (None = ทุกชิ้น) / skip_cubes = ไม่เอา cube (เช่นตัวคนในไฟล์)
    คืน (mesh, info) — info = {"texture_index": ..., "res": (w, h)}"""
    d = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    res = d.get("resolution", {"width": 16, "height": 16})
    rw0, rh0 = float(res["width"]), float(res["height"])
    # (8 ต.ค.) Blockbench 4.8+ ตั้งขนาด UV ต่อแผ่นลายได้ (uv_width/uv_height) — ดาบ Gothic: ลาย 24730.jpg uv 16x16 ในโปรเจกต์ 64
    #   หารด้วยขนาดโปรเจกต์ = ใช้แค่มุม 1/16 ของลาย -> ใช้ขนาดของแผ่นที่หน้านั้นใช้
    tex_list = d.get("textures", [])

    def uv_size(ti):
        t = tex_list[ti] if isinstance(ti, int) and 0 <= ti < len(tex_list) else next((x for x in tex_list if x.get("uuid") == ti), None)
        if t and t.get("uv_width") and t.get("uv_height"):
            return float(t["uv_width"]), float(t["uv_height"])
        return rw0, rh0
    groups = {g["uuid"]: g for g in d.get("groups", [])}
    elems = {e["uuid"]: e for e in d.get("elements", [])}
    chain = {}          # element uuid -> [group dict ...] (นอกสุด -> ในสุด)

    def walk(nodes, stack):
        for nd in nodes:
            if isinstance(nd, str):
                chain[nd] = list(stack)
            elif isinstance(nd, dict):
                g = dict(groups.get(nd.get("uuid"), {}), **{k: v for k, v in nd.items() if k != "children"})
                walk(nd.get("children", []), stack + [g])
    walk(d.get("outliner", []), [])
    for u in elems:
        chain.setdefault(u, [])

    def to_world(p, gstack):
        """ใส่การหมุนของกลุ่ม (ในสุดก่อน) รอบ origin ของกลุ่ม"""
        for g in reversed(gstack):
            r = g.get("rotation") or [0, 0, 0]
            if any(abs(x) > 1e-9 for x in r):
                o = g.get("origin", [0, 0, 0])
                M = rot_matrix(*r)
                q = _ap(M, [p[i] - o[i] for i in range(3)])
                p = [q[i] + o[i] for i in range(3)]
        return p

    mesh = Mesh()
    used_tex = {}
    for u, e in elems.items():
        if only is not None and e.get("name") not in only:
            continue
        if e.get("visibility") is False:
            continue
        gst = chain[u]
        typ = e.get("type", "cube")
        if typ == "mesh":
            O = e.get("origin", [0, 0, 0])
            M = rot_matrix(*e.get("rotation", [0, 0, 0]))
            W = {}
            for vid, v in e["vertices"].items():
                w = _ap(M, v)
                W[vid] = to_world([O[i] + w[i] for i in range(3)], gst)
            for f in e["faces"].values():
                vs = list(f.get("vertices", []))
                if len(vs) < 3 or f.get("texture") is None:
                    continue
                used_tex[f["texture"]] = used_tex.get(f["texture"], 0) + 1
                if len(vs) == 4:
                    vs = _quad_order(vs, W)
                rw, rh = uv_size(f["texture"])
                mesh.add_face([([-W[v][0], W[v][1], W[v][2]], (f["uv"][v][0] / rw, 1 - f["uv"][v][1] / rh)) for v in vs])
        elif typ == "cube" and not skip_cubes:
            _add_cube(mesh, e, gst, to_world, uv_size, used_tex)
    info = {"res": (rw0, rh0), "used_textures": used_tex}
    if used_tex:
        ti = max(used_tex, key=used_tex.get)
        info["texture_index"] = ti
        texs = d.get("textures", [])
        if isinstance(ti, int) and ti < len(texs):
            mesh.texture = _tex_image(texs[ti])
        else:
            for t in texs:
                if t.get("uuid") == ti:
                    mesh.texture = _tex_image(t)
    if len(used_tex) > 1:
        info["warn"] = f"ใช้ลายหลายแผ่น {used_tex} — เอาแผ่นที่ใช้มากสุด"
    return mesh, info


def _quad_order(vs, W):
    """Blockbench เก็บจุดหน้า 4 จุดไม่เรียงรอบ (ต้องเรียงใหม่ให้เป็นรูปสี่เหลี่ยม) — เรียงตามมุมรอบจุดกลางบนระนาบหน้า"""
    P = [W[v] for v in vs]
    c = [sum(p[i] for p in P) / 4 for i in range(3)]
    e1 = [P[1][i] - P[0][i] for i in range(3)]
    e2 = [P[2][i] - P[0][i] for i in range(3)]
    n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
    ln = math.sqrt(sum(x * x for x in n)) or 1.0
    n = [x / ln for x in n]
    a = [P[0][i] - c[i] for i in range(3)]
    la = math.sqrt(sum(x * x for x in a)) or 1.0
    a = [x / la for x in a]
    b = [n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0]]

    def ang(v):
        q = [W[v][i] - c[i] for i in range(3)]
        return math.atan2(sum(q[i] * b[i] for i in range(3)), sum(q[i] * a[i] for i in range(3)))
    out = sorted(vs, key=ang)
    # ทิศหน้าเดิม (สามจุดแรกของ Blockbench) ต้องคงไว้ — ถ้าเรียงแล้วกลับด้าน ให้กลับลำดับ
    Q = [W[v] for v in out]
    f1 = [Q[1][i] - Q[0][i] for i in range(3)]
    f2 = [Q[2][i] - Q[0][i] for i in range(3)]
    m = [f1[1] * f2[2] - f1[2] * f2[1], f1[2] * f2[0] - f1[0] * f2[2], f1[0] * f2[1] - f1[1] * f2[0]]
    if sum(m[i] * n[i] for i in range(3)) < 0:
        out = out[::-1]
    return out


def _add_cube(mesh, e, gst, to_world, uv_size, used_tex):
    fr, to = e["from"], e["to"]
    inf = float(e.get("inflate", 0) or 0)
    x0, y0, z0 = fr[0] - inf, fr[1] - inf, fr[2] - inf
    x1, y1, z1 = to[0] + inf, to[1] + inf, to[2] + inf
    O = e.get("origin", [0, 0, 0])
    M = rot_matrix(*e.get("rotation", [0, 0, 0]))

    def W(p):
        q = _ap(M, [p[i] - O[i] for i in range(3)])
        return to_world([q[i] + O[i] for i in range(3)], gst)
    # มุมของแต่ละหน้า (Blockbench): เรียงซ้ายบน ขวาบน ขวาล่าง ซ้ายล่าง ตอนมองหน้านั้นจากนอกกล่อง
    F = {
        "north": [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
        "south": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
        "east": [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
        "west": [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
        "up": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        "down": [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)],
    }
    for name, corners in F.items():
        f = (e.get("faces") or {}).get(name)
        if not f or f.get("texture") is None:
            continue
        used_tex[f["texture"]] = used_tex.get(f["texture"], 0) + 1
        rw, rh = uv_size(f["texture"])
        u1, v1, u2, v2 = f.get("uv", [0, 0, 0, 0])
        uvc = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]
        rot = int(f.get("rotation", 0) or 0) // 90 % 4
        uvc = uvc[-rot:] + uvc[:-rot] if rot else uvc
        verts = []
        for (p, (u, v)) in zip(corners, uvc):
            w = W(list(p))
            verts.append(([-w[0], w[1], w[2]], (u / rw, 1 - v / rh)))
        mesh.add_face(verts)


def load_geometry_bone(geo_path, bone_name=None):
    """geometry ของแอดออน (poly_mesh) -> Mesh พิกัด "ก่อนหมุน bone" ตามไฟล์ (ไม่ใส่ rotation ของ bone)"""
    import jsonc
    g = jsonc.load(str(geo_path))["minecraft:geometry"][0]
    mesh = Mesh()
    for b in g["bones"]:
        if bone_name and b["name"] != bone_name:
            continue
        pm = b.get("poly_mesh")
        if not pm:
            continue
        P, U = pm["positions"], pm["uvs"]
        tw, th = g["description"].get("texture_width", 16), g["description"].get("texture_height", 16)
        norm = pm.get("normalized_uvs", False)
        for poly in pm["polys"]:
            ids = []
            for v in poly:
                if not ids or ids[-1] != (v[0], v[2]):
                    ids.append((v[0], v[2]))
            if len(ids) > 3 and ids[-1] == ids[0]:
                ids.pop()
            uvf = (lambda u: u) if norm else (lambda u: (u[0] / tw, u[1] / th))
            mesh.add_face([(P[pi], uvf(U[ui])) for pi, ui in ids])
    return mesh, g

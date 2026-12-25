# -*- coding: utf-8 -*-
"""
geo_render.py - ตัวเรนเดอร์โมเดล .geo.json + texture เป็นรูป (ใช้ PIL ล้วน)
==========================================================================
ใช้โชว์ตัวอย่างชุดในโปรแกรม Wardrobe Studio และใช้สร้างไอคอนอัตโนมัติ

รองรับ
  - geometry format 1.12 / 1.16 (และ 1.8 แบบเก่าคร่าว ๆ)
  - box uv และ per-face uv
  - inflate / mirror / การหมุนของ cube และ bone (ตามลำดับพ่อ-ลูก)
  - cube แบน (size = 0 ด้านใดด้านหนึ่ง) เช่นผมแบบแผ่น
  - โมเดลผู้เล่นมาตรฐานในตัว (builtin_humanoid) สำหรับพรีวิวชุดที่เป็นสกินล้วน

การวางแกนแบบ Bedrock
  +X = ซ้ายของภาพเมื่อมองจากด้านหน้า, +Y = ขึ้น, -Z = ด้านหน้าของโมเดล
  กล้องมุมศูนย์ = มองตรงหน้าโมเดล
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

# ── ค่าที่ปรับเทียบกับของจริงในเกมแล้ว ───────────────────────────────────────

# ทิศทางที่ค่า u เพิ่มขึ้นบนหน้าแต่ละด้าน (คลี่กล่องแบบ Minecraft)
ROT_SIGN = (-1.0, -1.0, 1.0)   # เครื่องหมายการหมุนของ Bedrock เทียบกับสูตรคณิตปกติ

LIGHT = (-0.45, 0.75, -0.5)    # ทิศแสง (มุมบนซ้ายหน้า)
AMBIENT = 0.42
DIFFUSE = 0.58
ALPHA_CUT = 64                 # material เกมเป็น alphatest - โปร่งคือหายไปเลย


def _norm(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / m, v[1] / m, v[2] / m)


_L = _norm(LIGHT)


# ── โครงหน้าแต่ละด้านของกล่อง ────────────────────────────────────────────────
# แต่ละด้าน: (ชื่อ, normal, มุมเริ่ม(ตำแหน่ง u=0 v=0), เวกเตอร์ทิศ u, เวกเตอร์ทิศ v)
# มุมเริ่มเขียนเป็น (ix, iy, iz) โดย 0 = ค่าน้อย, 1 = ค่ามาก
_FACES = [
    ("north", (0, 0, -1), (0, 1, 0), (1, 0, 0), (0, -1, 0)),
    ("south", (0, 0, 1), (1, 1, 1), (-1, 0, 0), (0, -1, 0)),
    ("west", (-1, 0, 0), (0, 1, 1), (0, 0, -1), (0, -1, 0)),
    ("east", (1, 0, 0), (1, 1, 0), (0, 0, 1), (0, -1, 0)),
    ("up", (0, 1, 0), (0, 1, 1), (1, 0, 0), (0, 0, -1)),
    ("down", (0, -1, 0), (0, 0, 0), (1, 0, 0), (0, 0, 1)),
]
_FACE_BY_NAME = {f[0]: f for f in _FACES}


def _box_uv(face, u, v, w, h, d):
    """ตำแหน่ง uv ของแต่ละด้านตามการคลี่กล่องมาตรฐาน"""
    return {
        "up": (u + d, v, w, d),
        "down": (u + d + w, v, w, d),
        "west": (u, v + d, d, h),
        "north": (u + d, v + d, w, h),
        "east": (u + d + w, v + d, d, h),
        "south": (u + d + w + d, v + d, w, h),
    }[face]


# ── เมทริกซ์ ────────────────────────────────────────────────────────────────

def _mat_rot(rx, ry, rz):
    """หมุนตามลำดับ X -> Y -> Z (องศา) พร้อมเครื่องหมายแบบ Bedrock"""
    rx = math.radians(rx * ROT_SIGN[0])
    ry = math.radians(ry * ROT_SIGN[1])
    rz = math.radians(rz * ROT_SIGN[2])
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # Rz * Ry * Rx
    return (
        (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
        (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
        (-sy, cy * sx, cy * cx),
    )


def _apply(m, p):
    x, y, z = p
    return (m[0][0] * x + m[0][1] * y + m[0][2] * z,
            m[1][0] * x + m[1][1] * y + m[1][2] * z,
            m[2][0] * x + m[2][1] * y + m[2][2] * z)


def _mul(a, b):
    return tuple(
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
        for i in range(3))


_IDENT = ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0))


# ── โมเดล ───────────────────────────────────────────────────────────────────

class Quad:
    """หนึ่งหน้าสี่เหลี่ยม: จุด 4 มุมในสเปซโมเดล + พิกัด uv (หน่วยเดียวกับ texture ของโมเดล)

    หน้าของกล่องใช้ uv เป็นกรอบสี่เหลี่ยมตรง (เร็วกว่า เฉลี่ยสีได้)
    หน้าของ poly_mesh ใช้ uv ราย ๆ มุม เพราะอาจเอียง/บิดยังไงก็ได้
    """
    __slots__ = ("pts", "uv", "uvs", "normal")

    def __init__(self, pts, uv, normal, uvs=None):
        self.pts = pts          # [(x,y,z) x4] เรียง: uv(0,0) -> u -> u,v -> v
        self.uv = uv            # (u0, v0, u1, v1) หรือ None
        self.uvs = uvs          # [(u,v) x4] หรือ None
        self.normal = normal


class Model:
    def __init__(self, identifier="", tex_w=64, tex_h=64):
        self.identifier = identifier
        self.tex_w = tex_w or 64
        self.tex_h = tex_h or 64
        self.quads: list[Quad] = []

    @property
    def empty(self):
        return not self.quads

    def bounds(self):
        xs = [p[0] for q in self.quads for p in q.pts]
        ys = [p[1] for q in self.quads for p in q.pts]
        zs = [p[2] for q in self.quads for p in q.pts]
        if not xs:
            return (0, 0, 0, 1, 1, 1)
        return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def _bone_transform(name, bones, cache, depth=0):
    """ฟังก์ชันย้ายจุดจากสเปซของ bone ไปสเปซโมเดล (หมุนรอบ pivot แล้วส่งต่อให้พ่อ)"""
    if name in cache:
        return cache[name]
    bone = bones.get(name)
    if bone is None or depth > 32:
        return lambda p: p

    rot = bone.get("rotation") or [0, 0, 0]
    pivot = bone.get("pivot") or [0, 0, 0]
    mat = _mat_rot(*rot[:3]) if any(rot[:3]) else None

    cache[name] = lambda p: p          # กันโมเดลที่ผูก parent วนกลับมาหาตัวเอง
    parent = bone.get("parent")
    parent_fn = (_bone_transform(parent, bones, cache, depth + 1)
                 if parent and parent in bones and parent != name else None)

    def transform(p):
        if mat is not None:
            q = (p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2])
            q = _apply(mat, q)
            p = (q[0] + pivot[0], q[1] + pivot[1], q[2] + pivot[2])
        return parent_fn(p) if parent_fn is not None else p

    cache[name] = transform
    return transform


def load_model(path) -> Model:
    """อ่าน .geo.json แล้วแปลงเป็นหน้าสี่เหลี่ยมพร้อมพิกัด uv"""
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    blocks = data.get("minecraft:geometry")
    if blocks:
        block = blocks[0]
        desc = block.get("description", {})
        model = Model(desc.get("identifier", ""),
                      desc.get("texture_width", 64), desc.get("texture_height", 64))
        bone_list = block.get("bones", [])
    else:  # รูปแบบเก่า 1.8.0
        key = next((k for k in data if str(k).startswith("geometry.")), None)
        if key is None:
            raise ValueError("ไม่พบ geometry ในไฟล์นี้")
        block = data[key]
        model = Model(key, block.get("texturewidth", 64), block.get("textureheight", 64))
        bone_list = block.get("bones", [])

    return build_model(model, bone_list)


def build_model(model: Model, bone_list) -> Model:
    bones = {}
    for i, b in enumerate(bone_list):
        bones.setdefault(b.get("name", f"_{i}"), b)
    cache = {}
    for name in bones:
        _bone_transform(name, bones, cache)

    for i, bone in enumerate(bone_list):
        name = bone.get("name", f"_{i}")
        to_world = cache.get(name) or (lambda p: p)
        for cube in bone.get("cubes", []) or []:
            _add_cube(model, cube, to_world)
        mesh = bone.get("poly_mesh")
        if mesh:
            _add_poly_mesh(model, mesh, to_world)
    return model


def _add_poly_mesh(model, mesh, to_world):
    """โมเดลแบบ mesh อิสระ (Blockbench: Mesh) - ไม่ใช่กล่อง แต่เป็นรูปหลายเหลี่ยมล้วน"""
    positions = mesh.get("positions") or []
    uvs = mesh.get("uvs") or []
    polys = mesh.get("polys")
    if not positions or polys is None:
        return

    normalized = bool(mesh.get("normalized_uvs"))
    tw, th = float(model.tex_w), float(model.tex_h)

    def uv_at(index):
        if index is None or index >= len(uvs):
            return (0.0, 0.0)
        u, v = uvs[index][0], uvs[index][1]
        if normalized:
            # poly_mesh นับ v จากด้านล่างขึ้นบน ต้องกลับด้านให้เป็นพิกัดรูปภาพ
            return (u * tw, (1.0 - v) * th)
        return (float(u), float(v))

    # polys เป็น "tri_list" / "quad_list" ได้ด้วย = เรียงจุดตามลำดับเลย
    if isinstance(polys, str):
        step = 3 if polys.startswith("tri") else 4
        polys = [[[i, i, i] for i in range(start, start + step)]
                 for start in range(0, len(positions) - step + 1, step)]

    for poly in polys:
        if not poly or len(poly) < 3:
            continue
        corners = list(poly[:4])
        pts, uv_list = [], []
        for vertex in corners:
            if isinstance(vertex, (list, tuple)):
                pos_i = vertex[0]
                uv_i = vertex[2] if len(vertex) > 2 else vertex[0]
            else:
                pos_i = uv_i = vertex
            if pos_i >= len(positions):
                break
            pts.append(to_world(tuple(positions[pos_i])))
            uv_list.append(uv_at(uv_i))
        if len(pts) < 3:
            continue
        if len(pts) == 3:            # สามเหลี่ยม - ทำเป็นสี่เหลี่ยมที่มุมสุดท้ายซ้อนกัน
            pts.append(pts[2])
            uv_list.append(uv_list[2])

        n = _cross(_sub(pts[1], pts[0]), _sub(pts[3], pts[0]))
        m = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        if m < 1e-9:
            n = _cross(_sub(pts[2], pts[0]), _sub(pts[3], pts[0]))
            m = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        model.quads.append(Quad(pts, None, (n[0] / m, n[1] / m, n[2] / m), uv_list))


def _add_cube(model, cube, to_world):
    origin = cube.get("origin", [0, 0, 0])
    size = cube.get("size", [0, 0, 0])
    inflate = float(cube.get("inflate", 0) or 0)
    mirror = bool(cube.get("mirror", False))
    uv = cube.get("uv", [0, 0])

    x0 = origin[0] - inflate
    y0 = origin[1] - inflate
    z0 = origin[2] - inflate
    x1 = origin[0] + size[0] + inflate
    y1 = origin[1] + size[1] + inflate
    z1 = origin[2] + size[2] + inflate
    corners = {
        (0, 0, 0): (x0, y0, z0), (1, 0, 0): (x1, y0, z0),
        (0, 1, 0): (x0, y1, z0), (1, 1, 0): (x1, y1, z0),
        (0, 0, 1): (x0, y0, z1), (1, 0, 1): (x1, y0, z1),
        (0, 1, 1): (x0, y1, z1), (1, 1, 1): (x1, y1, z1),
    }

    # การหมุนเฉพาะของ cube เอง
    crot = cube.get("rotation")
    cpivot = cube.get("pivot") or [0, 0, 0]
    if crot and any(crot):
        m = _mat_rot(*crot[:3])

        def place(p):
            q = (p[0] - cpivot[0], p[1] - cpivot[1], p[2] - cpivot[2])
            q = _apply(m, q)
            return to_world((q[0] + cpivot[0], q[1] + cpivot[1], q[2] + cpivot[2]))
    else:
        place = to_world

    w, h, d = abs(size[0]), abs(size[1]), abs(size[2])
    per_face = isinstance(uv, dict)

    for fname, normal, start, udir, vdir in _FACES:
        if per_face:
            info = uv.get(fname)
            if not info:
                continue
            fu, fv = info.get("uv", [0, 0])
            su, sv = info.get("uv_size", [0, 0])
            u0, v0 = float(fu), float(fv)
            u1, v1 = u0 + float(su), v0 + float(sv)
        else:
            ru, rv, rw, rh = _box_uv(fname, float(uv[0]), float(uv[1]), w, h, d)
            if rw == 0 or rh == 0:
                continue        # ด้านที่แบนสนิท - ไม่มีเนื้อที่ให้วาด
            u0, v0, u1, v1 = ru, rv, ru + rw, rv + rh

        if mirror:
            u0, u1 = u1, u0

        # จุด 4 มุมเรียงตาม uv: (0,0) (1,0) (1,1) (0,1)
        def corner(du, dv):
            ix = start[0] + udir[0] * du + vdir[0] * dv
            iy = start[1] + udir[1] * du + vdir[1] * dv
            iz = start[2] + udir[2] * du + vdir[2] * dv
            return corners[(ix, iy, iz)]

        local = [corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)]
        pts = [place(p) for p in local]
        model.quads.append(Quad(pts, (u0, v0, u1, v1),
                                _face_normal(local, pts, normal)))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _face_normal(local, pts, axis):
    """normal จริงหลังหมุนแล้ว - เทียบเครื่องหมายกับด้านเดิมก่อนหมุน"""
    ref = _cross(_sub(local[1], local[0]), _sub(local[3], local[0]))
    sign = 1.0 if (ref[0] * axis[0] + ref[1] * axis[1] + ref[2] * axis[2]) >= 0 else -1.0
    n = _cross(_sub(pts[1], pts[0]), _sub(pts[3], pts[0]))
    n = (n[0] * sign, n[1] * sign, n[2] * sign)
    m = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
    if m < 1e-9:
        return axis
    return (n[0] / m, n[1] / m, n[2] / m)


# ── โมเดลผู้เล่นมาตรฐาน (ไว้พรีวิวชุดที่เป็นสกินล้วน) ────────────────────────

_HUMANOID_BONES = [
    {"name": "body", "pivot": [0, 24, 0], "cubes": [
        {"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]},
        {"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 32], "inflate": 0.25}]},
    {"name": "head", "pivot": [0, 24, 0], "cubes": [
        {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]},
        {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [32, 0], "inflate": 0.5}]},
    {"name": "rightArm", "pivot": [-5, 22, 0], "cubes": [
        {"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 16]},
        {"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 32], "inflate": 0.25}]},
    {"name": "leftArm", "pivot": [5, 22, 0], "cubes": [
        {"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [32, 48]},
        {"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [48, 48], "inflate": 0.25}]},
    {"name": "rightLeg", "pivot": [-1.9, 12, 0], "cubes": [
        {"origin": [-4, 0, -2], "size": [4, 12, 4], "uv": [0, 16]},
        {"origin": [-4, 0, -2], "size": [4, 12, 4], "uv": [0, 32], "inflate": 0.25}]},
    {"name": "leftLeg", "pivot": [1.9, 12, 0], "cubes": [
        {"origin": [0, 0, -2], "size": [4, 12, 4], "uv": [16, 48]},
        {"origin": [0, 0, -2], "size": [4, 12, 4], "uv": [0, 48], "inflate": 0.25}]},
]


def builtin_humanoid() -> Model:
    """โมเดลผู้เล่นมาตรฐาน 64x64 (มีชั้นนอกครบ) - ใช้ลองสกินชุด"""
    return build_model(Model("geometry.humanoid.custom", 64, 64), _HUMANOID_BONES)


# ── เรนเดอร์ ────────────────────────────────────────────────────────────────

class TextureSampler:
    """ดึงสีเฉลี่ยของกรอบ uv เป็นตาราง N x M (ใช้ resize BOX = ค่าเฉลี่ยจริง)"""

    def __init__(self, image, tex_w, tex_h):
        self.img = image.convert("RGBA")
        self.px = self.img.load()
        self.sx = self.img.width / float(tex_w or 64)
        self.sy = self.img.height / float(tex_h or 64)
        self._cache = {}

    def point(self, u, v):
        """สุ่มสีจากจุดเดียว - ใช้กับ mesh ที่ uv เอียงจนใช้กรอบสี่เหลี่ยมไม่ได้"""
        x = int(u * self.sx)
        y = int(v * self.sy)
        if x < 0:
            x = 0
        elif x >= self.img.width:
            x = self.img.width - 1
        if y < 0:
            y = 0
        elif y >= self.img.height:
            y = self.img.height - 1
        return self.px[x, y]

    def grid(self, uv, nu, nv):
        key = (uv, nu, nv)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        u0, v0, u1, v1 = uv
        flip_u = u0 > u1
        flip_v = v0 > v1
        px0 = int(math.floor(min(u0, u1) * self.sx))
        px1 = int(math.ceil(max(u0, u1) * self.sx))
        py0 = int(math.floor(min(v0, v1) * self.sy))
        py1 = int(math.ceil(max(v0, v1) * self.sy))
        px0 = max(0, min(self.img.width, px0))
        px1 = max(px0 + 1, min(self.img.width, px1))
        py0 = max(0, min(self.img.height, py0))
        py1 = max(py0 + 1, min(self.img.height, py1))
        crop = self.img.crop((px0, py0, px1, py1))
        if flip_u:
            crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
        if flip_v:
            crop = crop.transpose(Image.FLIP_TOP_BOTTOM)
        small = crop.resize((nu, nv), Image.BOX)
        data = small.load()
        cells = [[data[i, j] for i in range(nu)] for j in range(nv)]
        if len(self._cache) > 400:
            self._cache.clear()
        self._cache[key] = cells
        return cells


def _shade(color, brightness):
    r, g, b, a = color
    return (min(255, int(r * brightness)), min(255, int(g * brightness)),
            min(255, int(b * brightness)), a)


def render(model: Model, texture, size=(320, 320), yaw=28.0, pitch=-14.0,
           zoom=1.0, bg=(0, 0, 0, 0), quality=1.0, supersample=2,
           extra=None, flat_color=(190, 190, 200, 255)):
    """เรนเดอร์โมเดลเป็นรูป PIL (RGBA)

    model    - Model จาก load_model / builtin_humanoid
    texture  - PIL.Image หรือ path (None ได้ = วาดเป็นสีเรียบ)
    extra    - [(Model, texture), ...] โมเดลชิ้นอื่นที่วาดซ้อนในฉากเดียวกัน
    """
    w, h = size
    ss = max(1, int(supersample))
    W, H = w * ss, h * ss

    layers = [(model, texture)]
    if extra:
        layers.extend(extra)

    samplers = []
    for mdl, tex in layers:
        if tex is None:
            samplers.append(None)
        else:
            if not isinstance(tex, Image.Image):
                tex = Image.open(tex)
            samplers.append(TextureSampler(tex, mdl.tex_w, mdl.tex_h))

    # หมุนตามมุมกล้อง
    ry = math.radians(yaw)
    rx = math.radians(pitch)
    cy, sy_ = math.cos(ry), math.sin(ry)
    cx, sx_ = math.cos(rx), math.sin(rx)

    all_pts = []
    prepared = []
    for (mdl, _tex), sampler in zip(layers, samplers):
        for q in mdl.quads:
            vp = []
            for (x, y, z) in q.pts:
                x1 = x * cy + z * sy_
                z1 = -x * sy_ + z * cy
                y2 = y * cx - z1 * sx_
                z2 = y * sx_ + z1 * cx
                vp.append((x1, y2, z2))
            n = q.normal
            nx = n[0] * cy + n[2] * sy_
            nz1 = -n[0] * sy_ + n[2] * cy
            ny = n[1] * cx - nz1 * sx_
            nz = n[1] * sx_ + nz1 * cx
            prepared.append((vp, q.uv, (nx, ny, nz), sampler, q.uvs))
            all_pts.extend(vp)

    if not all_pts:
        return Image.new("RGBA", (w, h), bg)

    xs = [p[0] for p in all_pts]
    ys = [p[1] for p in all_pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-3)
    cx0 = (max(xs) + min(xs)) / 2.0
    cy0 = (max(ys) + min(ys)) / 2.0
    scale = (min(W, H) * 0.86 / span) * zoom

    def project(p):
        return (W / 2.0 + (p[0] - cx0) * scale,
                H / 2.0 - (p[1] - cy0) * scale)

    # เก็บทุกช่องย่อยไว้ก่อน แล้วค่อยเรียงตามความลึก (ไกลวาดก่อน)
    cells = []
    for vp, uv, normal, sampler, uvs in prepared:
        s = [project(p) for p in vp]
        area = abs((s[1][0] - s[0][0]) * (s[2][1] - s[0][1]) -
                   (s[2][0] - s[0][0]) * (s[1][1] - s[0][1]))
        if area < 0.7:
            continue

        du = math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1])
        dv = math.hypot(s[3][0] - s[0][0], s[3][1] - s[0][1])
        # จำนวนช่องย่อยไม่เกินจำนวนพิกเซลจริงใน texture (สกิน HD ต้องนับเป็นพิกเซลจริง)
        px = sampler.sx if sampler is not None else 1.0
        py = sampler.sy if sampler is not None else 1.0
        if uv is not None:
            span_u, span_v = abs(uv[2] - uv[0]), abs(uv[3] - uv[1])
        else:
            us = [c[0] for c in uvs]
            vs = [c[1] for c in uvs]
            span_u, span_v = max(us) - min(us), max(vs) - min(vs)
        tu = max(1, int(round(span_u * px)))
        tv = max(1, int(round(span_v * py)))
        nu = max(1, min(tu, int(du / (3.0 / max(quality, 0.05)))))
        nv = max(1, min(tv, int(dv / (3.0 / max(quality, 0.05)))))

        bright = AMBIENT + DIFFUSE * max(0.0, normal[0] * _L[0] +
                                         normal[1] * _L[1] + normal[2] * _L[2])
        grid = None
        if sampler is not None and uv is not None:
            grid = sampler.grid(uv, nu, nv)

        p0, p1, p2, p3 = vp
        for j in range(nv):
            for i in range(nu):
                if grid is not None:
                    col = grid[j][i]
                    if col[3] < ALPHA_CUT:
                        continue
                elif sampler is not None and uvs is not None:
                    # uv เอียงได้ทุกแบบ - เกลี่ยหาพิกัดกลางช่องแล้วสุ่มสีจุดเดียว
                    a = (i + 0.5) / nu
                    b = (j + 0.5) / nv
                    cu = (uvs[0][0] * (1 - a) * (1 - b) + uvs[1][0] * a * (1 - b) +
                          uvs[2][0] * a * b + uvs[3][0] * (1 - a) * b)
                    cv = (uvs[0][1] * (1 - a) * (1 - b) + uvs[1][1] * a * (1 - b) +
                          uvs[2][1] * a * b + uvs[3][1] * (1 - a) * b)
                    col = sampler.point(cu, cv)
                    if col[3] < ALPHA_CUT:
                        continue
                else:
                    col = flat_color
                a0, a1 = i / nu, (i + 1) / nu
                b0, b1 = j / nv, (j + 1) / nv
                pts = []
                depth = 0.0
                for (a, b) in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    x = (p0[0] * (1 - a) * (1 - b) + p1[0] * a * (1 - b) +
                         p2[0] * a * b + p3[0] * (1 - a) * b)
                    y = (p0[1] * (1 - a) * (1 - b) + p1[1] * a * (1 - b) +
                         p2[1] * a * b + p3[1] * (1 - a) * b)
                    z = (p0[2] * (1 - a) * (1 - b) + p1[2] * a * (1 - b) +
                         p2[2] * a * b + p3[2] * (1 - a) * b)
                    pts.append((x, y, z))
                    depth += z
                # บวกค่าชดเชยเล็กน้อยตามทิศหน้า เพื่อให้ด้านที่หันเข้ากล้อง
                # ชนะด้านที่ซ้อนทับพอดี (โมเดลผมแบบแผ่นบาง)
                cells.append((depth / 4.0 + normal[2] * 0.01,
                              [project(p) for p in pts], _shade(col, bright)))

    cells.sort(key=lambda c: c[0], reverse=True)

    img = Image.new("RGBA", (W, H), bg)
    draw = ImageDraw.Draw(img)
    for _d, poly, col in cells:
        draw.polygon(poly, fill=col)

    if ss > 1:
        img = img.resize((w, h), Image.LANCZOS)
    return img


def render_icon(model, texture, size=128, **kw):
    """เรนเดอร์เป็นไอคอนพื้นโปร่ง"""
    kw.setdefault("bg", (0, 0, 0, 0))
    kw.setdefault("yaw", 26.0)
    kw.setdefault("pitch", -10.0)
    kw.setdefault("supersample", 3)
    kw.setdefault("quality", 1.4)
    img = render(model, texture, size=(size, size), **kw)
    return img.crop(img.getbbox() or (0, 0, size, size))

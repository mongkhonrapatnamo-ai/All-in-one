# -*- coding: utf-8 -*-
"""อ่านไฟล์ .bbmodel ของ Blockbench แล้วแปลงเป็นของ Bedrock ให้ครบ

ดึงได้ 3 อย่าง
  1. เท็กซ์เจอร์  ฝังมาเป็น base64 ในไฟล์ แกะออกมาเป็น .png ได้เลย
  2. อนิเมชั่น    แปลงเป็น .animation.json
  3. โมเดล        แปลงเป็น .geo.json  ได้ทั้งกล่อง (cubes) และผิวโค้ง (poly_mesh)

เรื่องที่ต้องระวัง - แกน X กลับด้าน
-------------------------------------------------------------------
Blockbench ทำงานในพิกัดที่แกน X กลับด้านกับ Bedrock ตอน export มันเลย
พลิกแกน X ให้ ค่าทุกอย่างที่อ่านจากไฟล์ .bbmodel ต้องพลิกตาม
  origin ของ group  -> pivot ของ bone   : x -> -x
  cube from/to      -> origin/size      : origin.x = -to.x
  จุดของ mesh        -> positions        : x -> -x
  rotation ของ group                    : rx -> -rx (ry, rz เท่าเดิม)

ทั้งหมดนี้เทียบมาจากของจริง - เอา 1/EpicFight.geo.bbmodel มาแปลง
แล้ววัดกับ EpicFight.geo.json ที่ Blockbench export ไว้จริง ๆ ทีละค่า
(ดู tools/ตรวจการแปลง.py ถ้าอยากรันซ้ำ)

รูปแบบไฟล์มีสองแบบ
  Blockbench 4.x  ข้อมูล group ฝังอยู่ใน outliner เลย
  Blockbench 5.x  outliner เก็บแค่โครง ข้อมูล group ไปอยู่ในคีย์ "groups"
รองรับทั้งสองแบบ
"""
import base64
import io
import json
import math
import os


def load(path):
    with io.open(path, encoding='utf-8-sig', errors='replace') as f:
        return json.load(f)


# ---------------------------------------------------------------- textures

def textures(doc):
    """คืน [(ชื่อไฟล์, bytes ของ png)] - เท็กซ์เจอร์ที่ฝังอยู่ในไฟล์"""
    out = []
    for i, t in enumerate(doc.get('textures') or []):
        src = t.get('source') or ''
        if ',' not in src:
            continue
        head, b64 = src.split(',', 1)
        if 'base64' not in head:
            continue
        try:
            data = base64.b64decode(b64)
        except Exception:
            continue
        name = t.get('name') or ('texture_%d' % i)
        if not name.lower().endswith('.png'):
            name += '.png'
        out.append((name, data))
    return out


# ---------------------------------------------------------------- helpers

def _num3(v, default=(0, 0, 0)):
    try:
        return [float(v[0]), float(v[1]), float(v[2])]
    except Exception:
        return list(default)


def _r(x, n=5):
    """ปัดเศษให้สั้น แต่ยังคืนเป็น int ถ้ามันลงตัว (ไฟล์จะได้อ่านง่าย)"""
    v = round(float(x), n)
    return int(v) if v == int(v) else v


def _mirror_point(p):
    return [_r(-p[0]), _r(p[1]), _r(p[2])]


def _groups(doc):
    """คืน (ตารางข้อมูล group ตาม uuid, โหนดของ outliner)

    4.x: ข้อมูลอยู่ในโหนด outliner เอง -> ตารางว่าง ใช้โหนดตรง ๆ
    5.x: ข้อมูลอยู่ในคีย์ groups -> จับคู่ด้วย uuid
    """
    table = {}
    for g in doc.get('groups') or []:
        if g.get('uuid'):
            table[g['uuid']] = g
    return table


def _ginfo(node, table):
    """ข้อมูลของ group หนึ่งโหนด รองรับทั้งสองรูปแบบไฟล์"""
    g = table.get(node.get('uuid')) or {}
    return {
        'name': node.get('name') or g.get('name') or 'bone',
        'origin': _num3(node.get('origin') or g.get('origin') or [0, 0, 0]),
        'rotation': _num3(node.get('rotation') or g.get('rotation') or [0, 0, 0]),
        'binding': node.get('bedrock_binding') or g.get('bedrock_binding') or '',
    }


# ---------------------------------------------------------------- cubes

def _cube(el, box_uv):
    """cube ของ Blockbench -> cube ของ Bedrock (พลิกแกน X ให้แล้ว)"""
    frm = _num3(el.get('from'))
    to = _num3(el.get('to'))
    sx, sy, sz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    cube = {
        # กล่องช่วง [from.x, to.x] พอพลิกกระจกกลายเป็น [-to.x, -from.x]
        'origin': [_r(-to[0]), _r(frm[1]), _r(frm[2])],
        'size': [_r(sx), _r(sy), _r(sz)],
    }
    infl = el.get('inflate')
    if infl:
        cube['inflate'] = infl
    rot = el.get('rotation')
    if rot and any(rot):
        piv = _num3(el.get('origin'))
        cube['pivot'] = _mirror_point(piv)
        cube['rotation'] = [_r(-rot[0]), _r(rot[1]), _r(rot[2])]

    if box_uv:
        uv = list(el.get('uv_offset') or [0, 0])
        cube['uv'] = [_r(uv[0]), _r(uv[1])]
        if el.get('mirror_uv'):
            cube['mirror'] = True
    else:
        faces = {}
        for face, fd in (el.get('faces') or {}).items():
            uv = fd.get('uv')
            if not uv or len(uv) < 4:
                continue
            # ขนาดติดลบได้ - Bedrock ใช้แบบนั้นเองในหน้า down ของ vanilla
            faces[face] = {'uv': [_r(uv[0]), _r(uv[1])],
                           'uv_size': [_r(uv[2] - uv[0]), _r(uv[3] - uv[1])]}
        cube['uv'] = faces if faces else [0, 0]
    return cube


# ---------------------------------------------------------------- meshes

def _face_normal(pts, unit=True):
    """normal ของหน้าหนึ่ง - สูตร Newell ใช้ได้กับหน้าที่มีกี่มุมก็ได้

    unit=False จะคืนแบบยังไม่ย่อความยาว ซึ่งความยาวแปรตามพื้นที่ของหน้า
    เอาไว้บวกกันเป็น normal ของจุด หน้าใหญ่จะได้มีน้ำหนักมากกว่า
    (ลองเทียบกับของ Blockbench แล้ว วิธีถ่วงด้วยพื้นที่ใกล้เคียงที่สุด)
    """
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    if not unit:
        return [nx, ny, nz]
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-9:
        return [0.0, 1.0, 0.0]
    return [nx / ln, ny / ln, nz / ln]


def _poly_mesh(mesh_els, res_w, res_h):
    """รวม mesh หลายชิ้นในกระดูกเดียวกันเป็น poly_mesh ก้อนเดียว"""
    positions, normals, uvs, polys = [], [], [], []
    pos_index, nrm_index, uv_index = {}, {}, {}

    def push(lst, table, val):
        key = tuple(val)
        i = table.get(key)
        if i is None:
            i = len(lst)
            table[key] = i
            lst.append(list(val))
        return i

    for el in mesh_els:
        origin = _num3(el.get('origin'))
        verts = el.get('vertices') or {}
        faces = el.get('faces') or {}

        # จุดในไฟล์เก็บเทียบกับ origin ของชิ้นนั้น
        world = {}
        for vid, v in verts.items():
            p = _num3(v)
            world[vid] = [origin[0] + p[0], origin[1] + p[1], origin[2] + p[2]]

        # normal คิดจากพิกัดเดิม (ยังไม่พลิก X) แล้วเขียนลงไปตรง ๆ ไม่พลิกตาม
        # ฟังดูขัดใจ แต่เทียบกับไฟล์ที่ Blockbench export เองแล้วมันทำแบบนี้จริง
        # และเฉลี่ยต่อจุดเสมอ (นุ่ม) ไม่สนว่า element ตั้ง shading เป็น flat ไว้
        face_n, vert_n = {}, {}
        for fid, fd in faces.items():
            order = [v for v in (fd.get('vertices') or []) if v in world]
            if len(order) < 3:
                continue
            pts = [world[v] for v in order]
            face_n[fid] = _face_normal(pts)
            raw = _face_normal(pts, unit=False)       # ถ่วงด้วยพื้นที่
            for v in order:
                acc = vert_n.setdefault(v, [0.0, 0.0, 0.0])
                acc[0] += raw[0]
                acc[1] += raw[1]
                acc[2] += raw[2]

        for vid, acc in vert_n.items():
            ln = math.sqrt(sum(c * c for c in acc))
            if ln > 1e-9:
                vert_n[vid] = [c / ln for c in acc]

        for fid, fd in faces.items():
            order = [v for v in (fd.get('vertices') or []) if v in world]
            if len(order) < 3:
                continue
            uvmap = fd.get('uv') or {}
            poly = []
            for vid in order:
                p = push(positions, pos_index, _mirror_point(world[vid]))
                n = vert_n.get(vid) or face_n[fid]
                n = [_r(n[0], 5), _r(n[1], 5), _r(n[2], 5)]
                ni = push(normals, nrm_index, n)
                u, v = (uvmap.get(vid) or [0, 0])[:2]
                ui = push(uvs, uv_index,
                          [_r(u / res_w, 6), _r(1.0 - v / res_h, 6)])
                poly.append([p, ni, ui])
            # หน้าสามเหลี่ยมเขียนเป็นสี่เหลี่ยมที่มุมสุดท้ายซ้ำมุมแรก
            # (Blockbench ก็ทำแบบนี้ - Bedrock อ่านหน้า 4 มุมเป็นหลัก)
            if len(poly) == 3:
                polys.append(poly + [poly[0]])
            elif len(poly) == 4:
                polys.append(poly)
            else:
                for i in range(1, len(poly) - 1):
                    tri = [poly[0], poly[i], poly[i + 1]]
                    polys.append(tri + [tri[0]])

    if not polys:
        return None
    return {'normalized_uvs': True, 'positions': positions,
            'normals': normals, 'uvs': uvs, 'polys': polys}


# ---------------------------------------------------------------- geometry

def geometry(doc, identifier):
    """แปลงทั้งไฟล์เป็น dict ของ .geo.json"""
    els = {e.get('uuid'): e for e in (doc.get('elements') or [])}
    if not els:
        raise ValueError('ในไฟล์ไม่มีชิ้นส่วนโมเดลเลย')

    res = doc.get('resolution') or {}
    res_w = float(res.get('width') or 64)
    res_h = float(res.get('height') or 64)
    box_uv = bool((doc.get('meta') or {}).get('box_uv'))
    table = _groups(doc)

    bones = []
    by_name = {}
    used = set()

    def ensure_root():
        b = by_name.get('root')
        if b is None:
            b = {'name': 'root', 'pivot': [0, 0, 0]}
            bones.insert(0, b)
            by_name['root'] = b
        return b

    def attach(bone, uuids):
        cubes, meshes = [], []
        for u in uuids:
            el = els.get(u)
            if el is None or el.get('export') is False:
                continue
            used.add(u)
            if el.get('type') == 'mesh':
                meshes.append(el)
            else:
                cubes.append(el)
        if cubes:
            bone.setdefault('cubes', []).extend(_cube(c, box_uv) for c in cubes)
        if meshes:
            pm = _poly_mesh(meshes, res_w, res_h)
            if pm:
                if 'poly_mesh' in bone:      # กระดูกเดียวมี poly_mesh ได้ก้อนเดียว
                    _merge_mesh(bone['poly_mesh'], pm)
                else:
                    bone['poly_mesh'] = pm

    def walk(nodes, parent):
        loose = []
        for n in nodes:
            if isinstance(n, str):
                loose.append(n)
                continue
            gi = _ginfo(n, table)
            name = gi['name']
            if name in by_name:                      # ชื่อซ้ำ - ต่อเลขให้
                k = 2
                while '%s_%d' % (name, k) in by_name:
                    k += 1
                name = '%s_%d' % (name, k)
            bone = {'name': name, 'pivot': _mirror_point(gi['origin'])}
            if parent:
                bone['parent'] = parent['name']
            rot = gi['rotation']
            if any(rot):
                bone['rotation'] = [_r(-rot[0]), _r(rot[1]), _r(rot[2])]
            if gi['binding']:
                bone['binding'] = gi['binding']
            bones.append(bone)
            by_name[name] = bone
            walk(n.get('children') or [], bone)
        if loose:
            attach(parent or ensure_root(), loose)

    walk(doc.get('outliner') or [], None)

    leftover = [u for u in els if u not in used]
    if leftover:
        attach(ensure_root(), leftover)

    bones = [b for b in bones
             if b.get('cubes') or b.get('poly_mesh') or _has_child(bones, b)]
    if not bones:
        raise ValueError('แปลงแล้วไม่เหลือ bone เลย')

    return {
        'format_version': '1.16.0',
        'minecraft:geometry': [{
            'description': {
                'identifier': identifier,
                'texture_width': int(res_w),
                'texture_height': int(res_h),
                'visible_bounds_width': 4,
                'visible_bounds_height': 4,
                'visible_bounds_offset': [0, 2, 0],
            },
            'bones': bones,
        }],
    }


def _has_child(bones, bone):
    return any(b.get('parent') == bone['name'] for b in bones)


def _merge_mesh(dst, src):
    po = len(dst['positions'])
    no = len(dst['normals'])
    uo = len(dst['uvs'])
    dst['positions'].extend(src['positions'])
    dst['normals'].extend(src['normals'])
    dst['uvs'].extend(src['uvs'])
    for poly in src['polys']:
        dst['polys'].append([[p + po, n + no, u + uo] for p, n, u in poly])


# ---------------------------------------------------------------- animations

_CHANNEL = {'rotation': 'rotation', 'position': 'position', 'scale': 'scale'}


def _point(dp):
    def one(k):
        v = dp.get(k, 0)
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return 0
            try:
                return float(v)
            except ValueError:
                return v            # เป็นสูตร molang - ปล่อยเป็นสตริง
        return v
    return [one('x'), one('y'), one('z')]


def animations(doc, prefix):
    """คืน dict ของ .animation.json (None ถ้าไม่มีอนิเมชั่น)"""
    anims = doc.get('animations') or []
    if not anims:
        return None

    table = _groups(doc)
    names = {}
    for uid, g in table.items():
        names[uid] = g.get('name')

    def walk(nodes):
        for n in nodes:
            if isinstance(n, dict):
                names.setdefault(n.get('uuid'), n.get('name'))
                walk(n.get('children') or [])
    walk(doc.get('outliner') or [])
    for e in doc.get('elements') or []:
        names.setdefault(e.get('uuid'), e.get('name'))

    out = {}
    for a in anims:
        bones = {}
        for uid, animator in (a.get('animators') or {}).items():
            bone = names.get(uid) or animator.get('name')
            if not bone:
                continue
            chans = {}
            for kf in animator.get('keyframes') or []:
                ch = _CHANNEL.get(kf.get('channel'))
                if not ch:
                    continue
                dps = kf.get('data_points') or [{}]
                t = round(float(kf.get('time') or 0), 4)
                val = _point(dps[0])
                # แกน X กลับด้านเหมือนโมเดล: หมุนรอบ X และเลื่อนตาม X ต้องพลิก
                if all(isinstance(c, (int, float)) for c in val):
                    if ch == 'rotation':
                        val = [-val[0], val[1], val[2]]
                    elif ch == 'position':
                        val = [-val[0], val[1], val[2]]
                if kf.get('interpolation') == 'catmullrom':
                    chans.setdefault(ch, {})[str(t)] = {
                        'post': val, 'lerp_mode': 'catmullrom'}
                else:
                    chans.setdefault(ch, {})[str(t)] = val
            if chans:
                bones[bone] = chans
        if not bones:
            continue
        name = 'animation.%s.%s' % (prefix, (a.get('name') or 'anim')
                                    .replace(' ', '_'))
        entry = {'bones': bones}
        if a.get('loop') in ('loop', True):
            entry['loop'] = True
        elif a.get('loop') == 'hold':
            entry['loop'] = 'hold_on_last_frame'
        if a.get('length'):
            entry['animation_length'] = a['length']
        out[name] = entry

    if not out:
        return None
    return {'format_version': '1.8.0', 'animations': out}


# ---------------------------------------------------------------- summary

def inspect(path):
    """อ่านคร่าว ๆ ว่าไฟล์นี้มีอะไรบ้าง - ใช้โชว์ใน UI"""
    doc = load(path)
    els = doc.get('elements') or []
    meta = doc.get('meta') or {}
    return {
        'name': doc.get('name') or os.path.splitext(os.path.basename(path))[0],
        'cubes': sum(1 for e in els if e.get('type', 'cube') == 'cube'),
        'meshes': sum(1 for e in els if e.get('type') == 'mesh'),
        'textures': len(textures(doc)),
        'animations': len(doc.get('animations') or []),
        'format': meta.get('format_version', '?'),
        'model_format': meta.get('model_format', '?'),
        'doc': doc,
    }

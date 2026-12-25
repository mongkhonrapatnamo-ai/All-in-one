"""Reads the exported Bedrock geometry back (as Blockbench would show it) and renders it on a plain player model."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bb

RP = r'E:\Project moon\Addon general\H.R.T\RP'
OUT = os.path.join(os.path.dirname(__file__), 'preview')
os.makedirs(OUT, exist_ok=True)


def player_polys(arm_r=(0, 0, 0), arm_l=(0, 0, 0)):
    """Player boxes in Blockbench space (front = -z). Texture 0 = grey, 1 = face colour (front of head)."""
    boxes = [((-4, 12, -2), (4, 24, 2), None), ((-4, 24, -4), (4, 32, 4), None),
             ((4, 12, -2), (8, 24, 2), ('R', (6, 22, 0))), ((-8, 12, -2), (-4, 24, 2), ('L', (-6, 22, 0))),
             ((-0.1, 0, -2), (3.9, 12, 2), None), ((-3.9, 0, -2), (0.1, 12, 2), None)]
    out = []
    for i, (f, t, arm) in enumerate(boxes):
        for name, corners in bb.CUBE_FACES.items():
            pts = np.array(corners(f, t), float)
            if arm:
                rot = arm_r if arm[0] == 'R' else arm_l
                piv = np.array([5 if arm[0] == 'R' else -5, 22, 0], float)
                M = bb.rot_matrix(*rot)
                pts = (pts - piv) @ M.T + piv
            tex = 1 if (i == 1 and name == 'north') else 2 if arm else 0
            out.append((pts, np.array([[1, 1]] * 4, float), tex))
    return out


def solid(color):
    return {'image': Image.new('RGBA', (4, 4), color), 'uvw': 4, 'uvh': 4}


def load_geo(path, texture_png, poses):
    g = json.load(open(path, encoding='utf-8'))['minecraft:geometry'][0]
    W, H = g['description']['texture_width'], g['description']['texture_height']
    img = Image.open(texture_png).convert('RGBA')
    tex = {'image': img, 'uvw': W, 'uvh': H}
    bones = {b['name']: b for b in g['bones']}

    def local(b):
        p = np.array(b['pivot'], float) * [-1, 1, 1]
        r = b.get('rotation', [0, 0, 0])
        rr = poses.get(b['name'], (0, 0, 0))
        M = bb.rot_matrix(-r[0] + rr[0], -r[1] + rr[1], r[2] + rr[2])
        return lambda v: (v - p) @ M.T + p

    def world(name):
        chain = []
        while name:
            chain.append(local(bones[name]))
            name = bones[name].get('parent')
        def f(v):
            for t in chain:
                v = t(v)
            return v
        return f

    polys = []
    for b in g['bones']:
        T = world(b['name'])
        pm = b.get('poly_mesh')
        if pm:
            P = np.array(pm['positions'], float) * [-1, 1, 1]
            UV = np.array(pm['uvs'], float)
            for poly in pm['polys']:
                idx = []
                for pt in poly:
                    if not idx or pt != idx[-1]:
                        idx.append(tuple(pt))
                uniq = []
                for pt in idx:
                    if pt not in uniq:
                        uniq.append(pt)
                pts = T(np.array([P[p[0]] for p in uniq]))
                uv = np.array([[UV[p[2]][0] * W, (1 - UV[p[2]][1]) * H] for p in uniq])
                polys.append((pts, uv, 3))
        for c in b.get('cubes', []):
            o, s = np.array(c['origin'], float), np.array(c['size'], float)
            f = np.array([-(o[0] + s[0]), o[1], o[2]])
            el = {'from': list(f), 'to': list(f + s), 'faces': {}}
            if 'pivot' in c:
                el['origin'] = [-c['pivot'][0], c['pivot'][1], c['pivot'][2]]
                r = c['rotation']
                el['rotation'] = [-r[0], -r[1], r[2]]
            for name, u in c['uv'].items():
                x, y = u['uv']
                w, h = u['uv_size']
                if name in ('up', 'down'):
                    x, y, w, h = x + w, y + h, -w, -h
                el['faces'][name] = {'uv': [x, y, x + w, y + h], 'texture': 0, 'rotation': u.get('uv_rotation', 0)}
            for pts, uv, _ in bb.polygons(el):
                polys.append((T(pts), uv, 3))
    return polys, tex


def scene(geo, png, name, arm_r=(0, 0, 0), arm_l=(0, 0, 0)):
    poses = {'rightArm': arm_r, 'leftArm': arm_l}
    item, tex = load_geo(os.path.join(RP, 'models/entity', geo), os.path.join(RP, 'textures/attachables', png), poses)
    texs = [solid((150, 150, 160, 255)), solid((240, 200, 160, 255)), solid((110, 160, 220, 255)), tex]
    allp = player_polys(arm_r, arm_l) + item
    pts = np.concatenate([p for p, _, _ in allp])
    shots = []
    for yaw, pitch, label in [(0, 0, 'front'), (90, 0, 'side yaw90'), (180, 0, 'back'), (40, -20, '3/4')]:
        img = bb.render(allp, texs, bb.view_matrix(yaw, pitch), size=380, bg=(30, 33, 40, 255))
        ImageDraw.Draw(img).text((6, 6), f'{name} - {label}', fill=(255, 255, 255, 255))
        shots.append(img)
    sheet = Image.new('RGBA', (380 * 4, 380))
    for i, s in enumerate(shots):
        sheet.paste(s, (380 * i, 0))
    return sheet


sheets = [
    scene('hrt_10.geo.json', 'hrt_10.png', 'swords rest'),
    scene('hrt_10.geo.json', 'hrt_10.png', 'swords arms forward', arm_r=(80, 0, 0), arm_l=(80, 0, 0)),
    scene('hrt_violin.geo.json', 'hrt_violin.png', 'violin rest'),
    scene('hrt_book.geo.json', 'hrt_book.png', 'book rest'),
]
full = Image.new('RGBA', (380 * 4, 380 * len(sheets)))
for i, s in enumerate(sheets):
    full.paste(s, (0, 380 * i))
full.save(os.path.join(OUT, 'verify.png'))
print('ok')

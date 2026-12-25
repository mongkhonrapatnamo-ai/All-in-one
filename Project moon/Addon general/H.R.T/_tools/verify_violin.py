"""Checks the exported violin playing (both styles) against the rigs: renders what the RP files would show on a
player (geometry + animations, arms posed) next to the .bbmodel rig, at several moments of start / loop / end.
Bend style: the vanilla arms are hidden in game; blue bands show where things worn on them (armour sleeve top,
wrist band, held-item point) end up, to check they follow the bent arm.
Output: preview/violin_ingame_<style>.png (dark = from the RP files, brown = the rig as Blockbench shows it)."""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb
import violin_rig as V
import pose_preview as PP

RP = os.path.join(V.HRT, 'RP')
BASE = {'root': (None, (0, 0, 0)), 'waist': ('root', (0, 12, 0)), 'body': ('waist', (0, 24, 0)), 'head': ('body', (0, 24, 0)),
        'rightArm': ('body', (5, 22, 0)), 'leftArm': ('body', (-5, 22, 0)), 'rightItem': ('rightArm', (6, 15, 1)),
        'leftItem': ('leftArm', (-6, 15, 1))}


def value(v):
    """'variable.is_first_person ? 0.0 : (-this + -95.59)' -> -95.59 (third person); numbers stay numbers."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r'-this \+ (-?[\d.]+)', v)
    return float(m.group(1)) if m else 0.0


def sample(frames, t):
    if isinstance(frames, (int, float, str)):
        return [value(frames)] * 3
    if isinstance(frames, list):
        return [value(x) for x in frames]
    def pp(v, which):
        if isinstance(v, dict):
            v = v.get(which, v.get('post'))
        if isinstance(v, (int, float)):
            v = [v] * 3
        return [value(x) for x in v]
    keys = sorted((float(k), pp(v, 'pre'), pp(v, 'post')) for k, v in frames.items())
    if t < keys[0][0]:
        return keys[0][1]
    for (t0, _, a), (t1, b, _) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return [x + (y - x) * f for x, y in zip(a, b)]
    return keys[-1][2]


def transforms(anims, t):
    rot, pos = {}, {}
    for a in anims:
        for bone, chans in a['bones'].items():
            if 'rotation' in chans:
                rot[bone] = sample(chans['rotation'], t)
            if 'position' in chans:
                pos[bone] = sample(chans['position'], t)
    return rot, pos


def world_of(name, parents, pivots, rot, pos):
    chain = []
    while name:
        o = np.array(pivots[name], float)
        R = V.bedrock_matrix(rot[name]) if name in rot else np.eye(3)
        q = pos.get(name)
        off = np.array([-q[0], q[1], q[2]], float) if q is not None else np.zeros(3)
        chain.append(lambda p, o=o, R=R, off=off: (p - o) @ R.T + o + off)
        name = parents.get(name)

    def f(p):
        for c in chain:
            p = c(p)
        return p
    return f


def geo(name):
    return json.load(open(os.path.join(RP, 'models/entity', name), encoding='utf-8'))['minecraft:geometry'][0]


def mesh_polys(g, parents, pivots, rot, pos, skip=()):
    W, H = g['description']['texture_width'], g['description']['texture_height']
    out = []
    for b in g['bones']:
        pm = b.get('poly_mesh')
        if not pm or b['name'] in skip:
            continue
        T = world_of(b['name'], parents, pivots, rot, pos)
        P = np.array(pm['positions'], float) * [-1, 1, 1]
        UV = np.array(pm['uvs'], float)
        for poly in pm['polys']:
            uniq = []
            for pt in poly:
                if tuple(pt) not in uniq:
                    uniq.append(tuple(pt))
            out.append((T(P[[p[0] for p in uniq]]), np.array([[UV[p[2]][0] * W, (1 - UV[p[2]][1]) * H] for p in uniq]), 2))
    return out


def cube_polys(g, parents, pivots, rot, pos, tex_index=3):
    out = []
    for b in g['bones']:
        T = world_of(b['name'], parents, pivots, rot, pos)
        for c in b.get('cubes', []):
            if c.get('inflate', 0) > 0:
                continue  # sleeve layer: skin overlay
            o, s = c['origin'], c['size']
            f = (-(o[0] + s[0]), o[1], o[2])
            to = (f[0] + s[0], o[1] + s[1], o[2] + s[2])
            for name, corners in bb.CUBE_FACES.items():
                out.append((T(np.array(corners(f, to), float)), np.array([[1, 1]] * 4, float), tex_index))
    return out


def rp_scene(style, phase, t):
    an = json.load(open(os.path.join(RP, 'animations/hrt_violin_play.animation.json'), encoding='utf-8'))['animations']
    name = V.anim_name(style, phase)
    parents = {k: v[0] for k, v in BASE.items()}
    pivots = {k: v[1] for k, v in BASE.items()}
    rot, pos = transforms([an[name]], t)
    gp = geo(f'hrt_violin_props_{style}.geo.json')
    gs = [gp] + ([geo('hrt_violin_bend_arms.geo.json')] if style == 'bend' else [])
    for g in gs:
        for b in g['bones']:
            parents[b['name']] = b.get('parent')
            pivots[b['name']] = [-b['pivot'][0], b['pivot'][1], b['pivot'][2]]
    polys = mesh_polys(gp, parents, pivots, rot, pos)
    if style == 'bend':
        polys += cube_polys(gs[1], parents, pivots, rot, pos, tex_index=4)  # Epic Fight arms (player skin in game)
        arms = []
        # what hangs on the hidden vanilla arms: sleeve top, wrist band, a cube at the held-item point
        marks = [('rightArm', (3.8, 21, -2.2), (8.2, 24.2, 2.2)), ('rightArm', (3.8, 12, -2.2), (8.2, 13.5, 2.2)),
                 ('rightItem', (5.4, 14.4, 0.4), (6.6, 15.6, 1.6)),
                 ('leftArm', (-8.2, 21, -2.2), (-3.8, 24.2, 2.2)), ('leftArm', (-8.2, 12, -2.2), (-3.8, 13.5, 2.2)),
                 ('leftItem', (-6.6, 14.4, 0.4), (-5.4, 15.6, 1.6))]
        for bone, f, to in marks:
            T = world_of(bone, parents, pivots, rot, pos)
            for fname, corners in bb.CUBE_FACES.items():
                polys.append((T(np.array(corners(f, to), float)), np.array([[1, 1]] * 4, float), 3))
    else:
        arms = [('rightArm', (4, 12, -2), (8, 24, 2)), ('leftArm', (-8, 12, -2), (-4, 24, 2))]
    boxes = [('body', (-4, 12, -2), (4, 24, 2)), ('head', (-4, 24, -4), (4, 32, 4)), *arms,
             (None, (-0.1, 0, -2), (3.9, 12, 2)), (None, (-3.9, 0, -2), (0.1, 12, 2))]
    for bone, f, to in boxes:
        T = world_of(bone, parents, pivots, rot, pos) if bone else (lambda p: p)
        for fname, corners in bb.CUBE_FACES.items():
            polys.append((T(np.array(corners(f, to), float)), np.array([[1, 1]] * 4, float), 1 if (bone == 'head' and fname == 'north') else 0))
    tex = {'image': Image.open(os.path.join(RP, 'textures/attachables/hrt_violin.png')).convert('RGBA'),
           'uvw': gp['description']['texture_width'], 'uvh': gp['description']['texture_height']}
    texs = [{'image': Image.new('RGBA', (4, 4), (150, 150, 165, 255)), 'uvw': 4, 'uvh': 4},
            {'image': Image.new('RGBA', (4, 4), (230, 190, 150, 255)), 'uvw': 4, 'uvh': 4}, tex,
            {'image': Image.new('RGBA', (4, 4), (90, 140, 230, 255)), 'uvw': 4, 'uvh': 4},
            {'image': Image.new('RGBA', (4, 4), (205, 165, 130, 255)), 'uvw': 4, 'uvh': 4}]
    return polys, texs


def main(style):
    path = V.STYLES[style]['path']
    m = json.load(open(path, encoding='utf-8'))
    anims = {a['name']: a for a in m['animations']}
    L = {ph: anims[V.anim_name(style, ph)]['length'] for ph in V.PHASES}
    moments = [('start', 0.0), ('start', L['start'] / 2), ('loop', 0.0), ('loop', L['loop'] / 2), ('end', L['end'] / 2), ('end', L['end'])]
    rows = []
    for phase, t in moments:
        a = anims[V.anim_name(style, phase)]
        polys, texs = rp_scene(style, phase, t)
        rig_polys, rig_texs = PP.posed_polys(path, PP.keyed(a, t), PP.keyed(a, t, 'position'), tex_by_type=True)
        row = Image.new('RGBA', (4 * 250, 250))
        for i, (yaw, pitch, label) in enumerate(((0, 0, 'front'), (-50, -20, '3/4'))):
            img = bb.render(polys, texs, bb.view_matrix(yaw, pitch), size=250, bg=(40, 44, 52, 255))
            ImageDraw.Draw(img).text((5, 5), f'RP {phase} {t:.1f} {label}', fill=(255, 255, 255, 255))
            rig = bb.render(rig_polys, rig_texs, bb.view_matrix(yaw, pitch), size=250, bg=(60, 50, 40, 255))
            ImageDraw.Draw(rig).text((5, 5), f'rig {phase} {t:.1f} {label}', fill=(255, 255, 255, 255))
            row.paste(img, (500 * i, 0))
            row.paste(rig, (500 * i + 250, 0))
        rows.append(row)
    full = Image.new('RGBA', (4 * 250, 250 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 250 * i))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview', f'violin_ingame_{style}.png')
    full.save(out)
    print('ok', out)


if __name__ == '__main__':
    for s in [s for s in V.STYLES if s in sys.argv] or list(V.STYLES):
        main(s)

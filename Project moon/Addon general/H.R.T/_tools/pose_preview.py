"""Renders the violin-playing pose (person + violin + bow) at the two ends of a bow stroke. Reads the .bbmodel if it
exists (so the user's edits show), otherwise the pose computed in violin_rig.py."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb, violin_rig as V
from PIL import Image, ImageDraw

def posed_polys(rig_path, rotations, positions=None, tex_by_type=False, hidden=()):
    """tex_by_type: cubes use the first texture (person), meshes the last one (violin), whatever the faces say"""
    positions = positions or {}
    m = json.load(open(rig_path, encoding='utf-8'))
    groups = {g['uuid']: g for g in m['groups']}
    elements = {e['uuid']: e for e in m['elements']}
    from io import BytesIO
    import base64
    texs = []
    for t in m['textures']:
        img = Image.open(BytesIO(base64.b64decode(t['source'].split(',', 1)[1]))).convert('RGBA')
        texs.append({'image': img, 'uvw': t['uv_width'], 'uvh': t['uv_height']})
    polys = []
    def walk(children, chain):
        for c in children:
            if isinstance(c, str):
                e = elements[c]
                for pts, uv, ti in bb.polygons(e):
                    for f in reversed(chain):
                        pts = f(pts)
                    if tex_by_type:
                        ti = len(texs) - 1 if e.get('type') == 'mesh' else 0
                    polys.append((pts, uv, ti if isinstance(ti, int) else 0))
            else:
                g = groups[c['uuid']]
                if g['name'] in hidden:
                    continue  # scale 0: the group and everything in it
                o = np.array(g['origin'], float)
                R = bb.rot_matrix(*g.get('rotation', [0, 0, 0]))
                r = rotations.get(g['name'])  # Blockbench keyframe values (not Bedrock): applied as Blockbench shows them
                if r is not None:
                    R = bb.rot_matrix(*r) @ R
                q = positions.get(g['name'])
                off = np.array(q, float) if q is not None else np.zeros(3)
                walk(c['children'], chain + [lambda p, o=o, R=R, off=off: (p - o) @ R.T + o + off])
    walk(m['outliner'], [])
    return polys, texs

def keyed(anim, t, channel='rotation'):
    """Bone rotations (or positions) of a bbmodel animation at time t (linear; a key's 2nd data point = its post value),
    in Blockbench values."""
    out = {}
    for an in anim['animators'].values():
        ks = sorted([k for k in an.get('keyframes', []) if k['channel'] == channel], key=lambda k: k['time'])
        if not ks: continue
        vals = [(k['time'], [float(k['data_points'][0][a] or 0) for a in 'xyz'], [float(k['data_points'][-1][a] or 0) for a in 'xyz']) for k in ks]
        if t < vals[0][0]: out[an['name']] = vals[0][1]; continue
        for (t0, _, v0), (t1, v1, _) in zip(vals, vals[1:]):
            if t0 <= t < t1:
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0
                out[an['name']] = [a + (b - a) * f for a, b in zip(v0, v1)]; break
        else:
            out[an['name']] = vals[-1][2]
    return out

if __name__ == '__main__':
    path = sys.argv[1]
    out = sys.argv[2]
    m = json.load(open(path, encoding='utf-8'))
    anims = {a['name'].rsplit('_', 1)[-1]: a for a in m['animations']}
    shots = [('start', 0.0), ('start', anims['start']['length'] / 2), ('loop', 0.0), ('loop', anims['loop']['length'] / 2),
             ('end', anims['end']['length'] / 2), (None, 0)]
    rows = []
    for phase, t in shots:
        a = anims.get(phase)
        rot = keyed(a, t) if a else {}
        pos = keyed(a, t, 'position') if a else {}
        polys, texs = posed_polys(path, rot, pos)
        row = Image.new('RGBA', (4 * 300, 300))
        for i, (yaw, pitch, label) in enumerate(((0, 0, 'front'), (-90, 0, 'right side'), (-35, -15, '3/4'), (0, -80, 'top'))):
            img = bb.render(polys, texs, bb.view_matrix(yaw, pitch), size=300, bg=(40, 44, 52, 255))
            ImageDraw.Draw(img).text((6, 6), f"{phase or 'rest'} t={t:.2f} {label}", fill=(255, 255, 255, 255))
            row.paste(img, (300 * i, 0))
        rows.append(row)
    full = Image.new('RGBA', (4 * 300, 300 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 300 * i))
    full.save(out)
    print('ok', out)

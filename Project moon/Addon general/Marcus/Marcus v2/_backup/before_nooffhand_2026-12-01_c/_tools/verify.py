"""Reads the exported RP back (geometry + atlas) and renders the dolls on a plain player model.
preview/verify.png  : every spot with doll 1 and doll 2, several views; last rows = right arm raised (shoulder doll follows)
preview/closeup.png : Blockbench source vs exported, both dolls"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bb
import build_marcus as B

RP = os.path.join(B.OUT, 'RP')
OUT = B.PREVIEW
os.makedirs(OUT, exist_ok=True)
ARM_PIVOT = {'rightArm': np.array([5.0, 22.0, 0.0]), 'leftArm': np.array([-5.0, 22.0, 0.0])}  # Blockbench space


def exported():
    g = json.load(open(os.path.join(RP, f'models/entity/{B.TAG}_dolls.geo.json'), encoding='utf-8'))['minecraft:geometry'][0]
    W, H = g['description']['texture_width'], g['description']['texture_height']
    tex = {'image': Image.open(os.path.join(RP, B.TEX_PATH + '.png')).convert('RGBA'), 'uvw': W, 'uvh': H}
    out = {}
    for b in g['bones']:
        pm = b.get('poly_mesh')
        if not pm:
            continue
        P = np.array(pm['positions'], float) * [-1, 1, 1]
        UV = np.array(pm['uvs'], float)
        polys = []
        for poly in pm['polys']:
            uniq = []
            for pt in poly:
                if tuple(pt) not in uniq:
                    uniq.append(tuple(pt))
            polys.append((P[[p[0] for p in uniq]], np.array([[UV[p[2]][0] * W, (1 - UV[p[2]][1]) * H] for p in uniq]), 3))
        out[b['name']] = (b['parent'], polys)
    return out, tex


def player(arm_rot):
    """Player boxes; both arms turned by arm_rot (Blockbench degrees) about their shoulders."""
    M = bb.rot_matrix(*arm_rot)
    out = []
    for i, (pts, uv, ti) in enumerate(B.player_boxes()):
        box = i // 6  # boxes: body, head, right arm, left arm, legs
        if box in (2, 3):
            piv = ARM_PIVOT['rightArm'] if box == 2 else ARM_PIVOT['leftArm']
            pts = (pts - piv) @ M.T + piv
        out.append((pts, uv, ti))
    return out


def posed(parent, polys, arm_rot):
    if parent not in ARM_PIVOT:
        return polys
    M = bb.rot_matrix(*arm_rot)
    piv = ARM_PIVOT[parent]
    return [((p - piv) @ M.T + piv, uv, ti) for p, uv, ti in polys]


def main():
    dolls, tex = exported()
    texs = [B.solid((150, 150, 160, 255)), B.solid((240, 200, 160, 255)), B.solid((110, 150, 210, 255)), tex]
    views = [(0, 0, 'front'), (90, 0, 'side'), (180, 0, 'back'), (-40, -15, '3/4'), (40, -15, '3/4 other')]
    rows = []
    cases = [(f'{spot} doll {doll}', [B.bone_name(spot, doll)], (0, 0, 0)) for spot, *_ in B.SPOTS for doll, _ in B.DOLLS]
    cases += [('all doll 1', [B.bone_name(s[0], '1') for s in B.SPOTS], (0, 0, 0)),
              ('all doll 2', [B.bone_name(s[0], '2') for s in B.SPOTS], (0, 0, 0)),
              ('all doll 1, arms raised', [B.bone_name(s[0], '1') for s in B.SPOTS], (-50, 0, 0)),
              ('all doll 2, arms raised', [B.bone_name(s[0], '2') for s in B.SPOTS], (-50, 0, 0))]
    for label, names, arm in cases:
        polys = []
        for n in names:
            polys += posed(*dolls[n], arm)
        shots = []
        for yaw, pitch, vlabel in views:
            img = bb.render(player(arm) + polys, texs, bb.view_matrix(yaw, pitch), size=260, bg=(30, 33, 40, 255))
            ImageDraw.Draw(img).text((6, 6), f'{label} - {vlabel}', fill=(255, 255, 255, 255))
            shots.append(img)
        row = Image.new('RGBA', (260 * len(views), 260))
        for i, s in enumerate(shots):
            row.paste(s, (260 * i, 0))
        rows.append(row)
    full = Image.new('RGBA', (260 * len(views), 260 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 260 * i))
    full.save(os.path.join(OUT, 'verify.png'))

    # close-up: Blockbench source vs exported, both dolls (right hip), same camera
    src, textures = B.all_dolls()
    pair = Image.new('RGBA', (1200, 300), (200, 200, 205, 255))
    view = bb.view_matrix(-20, -10)
    for i, doll in enumerate(('1', '2')):
        s = B.to_render(src[('hip_r', doll)])
        pts = np.concatenate([p for p, _, _ in s]) @ view.T
        fit = (pts.min(0), pts.max(0))
        a = bb.render(s, B.render_textures(textures), view, size=300, bg=(200, 200, 205, 255), fit=fit)
        b = bb.render(dolls[B.bone_name('hip_r', doll)][1], texs, view, size=300, bg=(200, 200, 205, 255), fit=fit)
        pair.paste(a, (600 * i, 0))
        pair.paste(b, (600 * i + 300, 0))
        ImageDraw.Draw(pair).text((600 * i + 6, 6), f'doll {doll}: Blockbench file', fill=(0, 0, 0, 255))
        ImageDraw.Draw(pair).text((600 * i + 306, 6), f'doll {doll}: exported RP', fill=(0, 0, 0, 255))
    pair.save(os.path.join(OUT, 'closeup.png'))
    print('ok')


if __name__ == '__main__':
    main()

"""Vanilla player rig (Blockbench space, vanilla bone names) + the bow under rightItem, poses and previews."""
import io
import numpy as np
from PIL import Image, ImageDraw
import sbmodel as M

# name, parent, Blockbench pivot, cubes [(from, to, colour)]
SKIN_C = {'skin': (226, 182, 146, 255), 'shirt': (88, 120, 186, 255), 'pants': (54, 56, 82, 255),
          'hair': (82, 56, 38, 255), 'shoe': (40, 34, 30, 255)}
BONES = [
    ('root', None, (0, 0, 0), []),
    ('waist', 'root', (0, 12, 0), []),
    ('body', 'waist', (0, 24, 0), [((-4, 12, -2), (4, 24, 2), 'shirt')]),
    ('head', 'body', (0, 24, 0), [((-4, 24, -4), (4, 32, 4), 'skin')]),
    ('rightArm', 'body', (5, 22, 0), [((4, 12, -2), (8, 24, 2), 'skin')]),
    ('rightItem', 'rightArm', (6, 15, 1), []),
    ('leftArm', 'body', (-5, 22, 0), [((-8, 12, -2), (-4, 24, 2), 'skin')]),
    ('leftItem', 'leftArm', (-6, 15, 1), []),
    ('rightLeg', 'root', (1.9, 12, 0), [((-0.1, 0, -2), (3.9, 12, 2), 'pants')]),
    ('leftLeg', 'root', (-1.9, 12, 0), [((-3.9, 0, -2), (0.1, 12, 2), 'pants')]),
]
ITEM_PIVOT = np.array([6.0, 15.0, 1.0])


def skin_png():
    """64x64 plain skin (own drawing, Steve layout) so the rig is not a blank box."""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = SKIN_C

    def box(u, v, w, h, dd, side, top=None):
        d.rectangle((u + dd, v, u + dd + 2 * w - 1, v + dd - 1), fill=top or side)
        d.rectangle((u, v + dd, u + 2 * dd + 2 * w - 1, v + dd + h - 1), fill=side)
    box(0, 0, 8, 8, 8, c['skin'], c['hair'])
    d.rectangle((0, 8, 31, 9), fill=c['hair']); d.rectangle((24, 8, 31, 15), fill=c['hair'])
    d.rectangle((9, 12, 10, 12), fill=(255, 255, 255)); d.rectangle((13, 12, 14, 12), fill=(255, 255, 255))
    d.point((10, 12), fill=(40, 60, 120)); d.point((13, 12), fill=(40, 60, 120))
    box(16, 16, 8, 12, 4, c['shirt'])
    box(40, 16, 4, 12, 4, c['shirt']); d.rectangle((40, 29, 55, 31), fill=c['skin'])
    box(32, 48, 4, 12, 4, c['shirt']); d.rectangle((32, 61, 47, 63), fill=c['skin'])
    box(0, 16, 4, 12, 4, c['pants']); d.rectangle((0, 30, 15, 31), fill=c['shoe'])
    box(16, 48, 4, 12, 4, c['pants']); d.rectangle((16, 62, 31, 63), fill=c['shoe'])
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


SKIN_UV = {'head': (0, 0), 'body': (16, 16), 'rightArm': (40, 16), 'leftArm': (32, 48), 'rightLeg': (0, 16), 'leftLeg': (16, 48)}


def person_spec():
    S = M.Spec()
    for name, parent, piv, cubes in BONES:
        S.g(name, parent, piv)
        for f, t, col in cubes:
            S.c(name, name.lower() + '_cube', f, t, col)
    return S


def skin_uv(c, fn):
    """Box-uv layout of the vanilla skin for the person cubes (per face, Blockbench order)."""
    u, v = SKIN_UV[c['group']]
    f, t = np.array(c['from']), np.array(c['to'])
    w, h, dd = t - f
    faces = {'north': [u + dd, v + dd, u + dd + w, v + dd + h], 'east': [u, v + dd, u + dd, v + dd + h],
             'south': [u + 2 * dd + w, v + dd, u + 2 * dd + 2 * w, v + dd + h], 'west': [u + dd + w, v + dd, u + 2 * dd + w, v + dd + h],
             'up': [u + dd + w, v + dd, u + dd, v], 'down': [u + dd + 2 * w, v, u + dd + w, v + dd]}
    return faces[fn]


def person_polys(S, W):
    out = []
    for c in S.cubes:
        f, t = np.array(c['from']), np.array(c['to'])
        for fn, corners in M.FACES.items():
            pts = np.array([W[c['group']](np.array(p)) for p in corners(f, t)])
            out.append((pts, SKIN_C[c['color']]))
    return out


def combined(bow_spec):
    """One Spec: the person + the bow (root group re-parented under rightItem)."""
    P = person_spec()
    for g in bow_spec.groups:
        g = dict(g)
        if g['parent'] is None:
            g['parent'] = 'rightItem'
        P.groups.append(g)
    P.cubes += bow_spec.cubes
    P.meshes += bow_spec.meshes
    return P


def pose_image(bow_spec, rot, pos=None, scale=None, views=((25, 10), (90, 5), (160, 10)), size=(360, 420), title=''):
    S = combined(bow_spec)
    W = M.world_transforms(S, rot, pos, scale)
    person_names = {b[0] for b in BONES}
    hidden = [k for k, v in (scale or {}).items() if max(abs(x) for x in v) < 1e-6]
    bow_cubes = [c for c in S.cubes if c['group'] not in person_names and c['group'] not in hidden]
    pp = person_polys(person_spec(), W)
    tmp = M.Spec(); tmp.cubes = bow_cubes
    tmp.meshes = [m for m in S.meshes if m['group'] not in person_names and m['group'] not in hidden]
    bp = M.polys(tmp, W)
    imgs = []
    for yaw, pitch in views:
        imgs.append(M.render(pp + bp, M.view_yaw(yaw, pitch), size=size, scale=9.0, center=np.array([0, 18, 0]) @ M.view_yaw(yaw, pitch).T))
    out = Image.new('RGB', (size[0] * len(imgs), size[1] + 20), (255, 255, 255))
    for i, im in enumerate(imgs):
        out.paste(im, (i * size[0], 20))
    ImageDraw.Draw(out).text((6, 4), title, fill=(0, 0, 0))
    return out

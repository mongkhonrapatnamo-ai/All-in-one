"""The bend style's Epic Fight arms as Blockbench models, for editing their UV (and cubes):
  _source/hrt_bend_arms_wide.bbmodel   wide (classic, 4 px arm) skins
  _source/hrt_bend_arms_slim.bbmodel   slim (Alex, 3 px arm) skins
The game picks one by the player's skin (variable.hrt_slim in player.entity.json).

Made once from the arm cubes of _source/hrt_violin_play_bend.bbmodel (slim: UVs moved to the slim skin layout), then they
are the user's files: build_hrt.py takes the arm CUBES (size, position, UV) of the groups PRightArm1/2, PLeftArm1/2 from
them. Bones, pivots and the animations stay in hrt_violin_play_bend.bbmodel. Body, head and legs are only there to look at.

The texture is a colour template of that skin layout (one colour per body part, shaded per face, a pixel checker, the
top row of every side face lighter = the shoulder / top end). The pack itself always draws the player's own skin, so
you can drop any skin of that type on the texture in Blockbench to check it."""
import io, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import violin_rig as VR

HRT = VR.HRT
FILES = {k: os.path.join(HRT, '_source', f'hrt_bend_arms_{k}.bbmodel') for k in ('wide', 'slim')}
REFERENCE = ('body', 'head', 'rightLeg', 'leftLeg')  # shown, not used

# ---- skin layout
# arm blocks of a 64x64 skin (top-left of the 16x16 block): wide skins have 4 px front / back / top / bottom, slim 3 px,
# so the columns after the front shift. Rows base..base+4 = top / bottom, below = the sides.
ARM_BLOCKS = [(40, 16), (40, 32), (32, 48), (48, 48)]  # right arm, right sleeve, left arm, left sleeve
SIDE_WIDE, SIDE_SLIM = [0, 4, 8, 12, 16], [0, 4, 7, 11, 14]  # right side | front | left side | back
TOP_WIDE, TOP_SLIM = [0, 4, 8, 12, 16], [0, 4, 7, 10, 13]    # (unused) | top | bottom | (unused)


def slim_arm_uv(cubes, resolution=(64, 64)):
    """Arm cubes made for the wide skin layout -> the same cubes reading the slim skin layout."""
    sx, sy = 64.0 / resolution[0], 64.0 / resolution[1]
    out = json.loads(json.dumps(cubes))
    for c in out:
        for face in c.get('faces', {}).values():
            if face.get('texture') is None or 'uv' not in face:
                continue
            u0, v0, u1, v1 = face['uv']
            pu0, pu1, pv = u0 * sx, u1 * sx, min(v0, v1) * sy
            for bu, bv in ARM_BLOCKS:
                if bu <= min(pu0, pu1) and max(pu0, pu1) <= bu + 16 and bv <= pv < bv + 16:
                    wide, slim = (TOP_WIDE, TOP_SLIM) if pv < bv + 4 else (SIDE_WIDE, SIDE_SLIM)
                    m = lambda u: (float(np.interp(u - bu, wide, slim)) + bu) / sx
                    face['uv'] = [round(m(pu0), 4), v0, round(m(pu1), 4), v1]
                    break
    return out


def template_png(slim):
    """64x64 colour template of the skin layout (wide or slim arms)."""
    img = np.zeros((64, 64, 4), np.uint8)
    aw = 3 if slim else 4
    # (u, v, w, h, d, colour, overlay)
    parts = [(0, 0, 8, 8, 8, (232, 190, 150), False), (32, 0, 8, 8, 8, (232, 190, 150), True),        # head, hat
             (16, 16, 8, 12, 4, (86, 128, 204), False), (16, 32, 8, 12, 4, (86, 128, 204), True),    # body, jacket
             (40, 16, aw, 12, 4, (222, 84, 74), False), (40, 32, aw, 12, 4, (222, 84, 74), True),    # right arm, sleeve
             (32, 48, aw, 12, 4, (72, 192, 104), False), (48, 48, aw, 12, 4, (72, 192, 104), True),  # left arm, sleeve
             (0, 16, 4, 12, 4, (150, 108, 206), False), (0, 32, 4, 12, 4, (150, 108, 206), True),    # right leg, pants
             (16, 48, 4, 12, 4, (226, 178, 64), False), (0, 48, 4, 12, 4, (226, 178, 64), True)]     # left leg, pants
    for u, v, w, h, d, col, overlay in parts:
        if overlay and not (u, v) in ARM_BLOCKS:
            continue  # only the arm sleeves are cubes in the bend arms
        faces = [((u + d, v, w, d), 1.25, False), ((u + d + w, v, w, d), 0.45, False),               # top, bottom
                 ((u, v + d, d, h), 0.8, True), ((u + d, v + d, w, h), 1.0, True),                     # right side, front
                 ((u + d + w, v + d, d, h), 0.68, True), ((u + 2 * d + w, v + d, w, h), 0.55, True)]   # left side, back
        for (x, y, fw, fh), shade, side in faces:
            c = np.clip(np.array(col, float) * shade, 0, 255)
            for yy in range(y, y + fh):
                for xx in range(x, x + fw):
                    px = c * (0.88 if (xx + yy) % 2 else 1.0)
                    if side and yy == y:  # top end of the side faces
                        px = px * 0.5 + 127
                    img[yy, xx, :3] = np.clip(px, 0, 255)
                    img[yy, xx, 3] = 150 if overlay else 255
    buf = io.BytesIO()
    Image.fromarray(img, 'RGBA').save(buf, 'PNG')
    return buf.getvalue()


def make(force=False):
    """Writes the two files from the bend rig (never over the user's files unless force)."""
    rig = VR.read_rig('bend')
    groups = rig['groups']
    arms = [n for n, g in groups.items() if n not in VR.VANILLA and g['cubes']]
    res = rig['resolution']
    made = []
    for kind, path in FILES.items():
        if os.path.exists(path) and not force:
            continue
        out_groups, nodes, elements = {}, {}, []
        keep = [n for n in groups if n in arms or n in REFERENCE]
        for n in keep:
            g = VR.group(n, groups[n]['origin'], groups[n].get('rotation') or (0, 0, 0))
            out_groups[n] = g
            nodes[n] = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
        for n in keep:
            cubes = groups[n]['cubes']
            if n in arms and kind == 'slim':
                cubes = slim_arm_uv(cubes, res)
            for c in json.loads(json.dumps(cubes)):
                c['uuid'] = VR.uid()
                for f in c.get('faces', {}).values():
                    if f.get('texture') is not None:
                        f['texture'] = 0
                elements.append(c)
                nodes[n]['children'].append(c['uuid'])
        roots = []
        for n in keep:
            p = groups[n]['parent']
            while p and p not in nodes:
                p = groups[p]['parent']
            (nodes[p]['children'] if p else roots).append(nodes[n])
        model = {
            'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
            'name': f'hrt_bend_arms_{kind}', 'model_identifier': f'hrt_bend_arms_{kind}', 'visible_box': [3, 3.5, 1.5],
            'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'entity',
            'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': {'width': res[0], 'height': res[1]},
            'elements': elements, 'groups': list(out_groups.values()), 'outliner': roots,
            'textures': [VR.tex_entry(f'skin_template_{kind}.png', template_png(kind == 'slim'), 64, 64, res[0], res[1], 0)],
            'animations': [], 'animation_variable_placeholders': ''}
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(model, f, ensure_ascii=False)
        made.append(path)
    return made


def read(kind):
    """-> ({group name: [cube elements]}, {group name: origin}, uv size) from the user's file."""
    m = json.load(open(FILES[kind], encoding='utf-8'))
    groups = {g['uuid']: g for g in m.get('groups', [])}
    elements = {e['uuid']: e for e in m['elements']}
    t0 = m['textures'][0] if m.get('textures') else {}
    uv = (t0.get('uv_width') or m['resolution']['width'], t0.get('uv_height') or m['resolution']['height'])
    cubes, origins = {}, {}

    def walk(children):
        for c in children:
            if isinstance(c, str):
                continue
            g = groups.get(c['uuid'], c)
            cubes[g['name']] = [elements[x] for x in c.get('children', []) if isinstance(x, str)
                                and elements[x].get('type', 'cube') == 'cube' and elements[x].get('export', True) is not False]
            origins[g['name']] = list(g.get('origin', [0, 0, 0]))
            walk(c.get('children', []))
    walk(m['outliner'])
    return cubes, origins, uv


if __name__ == '__main__':
    for p in make(force='--force' in sys.argv):
        print('wrote', p)

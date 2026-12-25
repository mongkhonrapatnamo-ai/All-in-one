"""loki - item mb:loki "ค้อนดำทำเป็นเท่" (black bunny hammer): builds BP + RP + loki.mcaddon and, once, the animation rig.

Sources:
  model.bbmodel (project folder)   the user's model: a person + the hammer (group 'loki' > 'bone', 12 meshes, texture 1).
                                    Copy of the 8 Dec version in _source\\model (original 2026-12-08).bbmodel.
  _source\\skin.png                 the user's skin (slim arms), used on the person in the rig.

Made once (then it is the user's file; `rig --force` remakes it, with a backup):
  "ค้อนดำ ท่า idle + walk + attack.bbmodel" (project folder): a plain person with the vanilla player bone names and the
  user's skin, the hammer in the LEFT hand (leftItem - the off hand / shield slot). Animations animation.loki.idle,
  .walk, .attack: pose-to-pose, linear, every bone keyed at the same few times. Not played in game yet: the user
  makes the animations first.

12 Dec 2026: the user finished the rig: the hammer moved to the RIGHT hand (rightItem > loki > bone, their grip and a
fixed 'bone' key), the clips are idle, walk, walk-start, walk-end (attack removed).

12 Dec 21:00, 1.0.31 (user): the main hand acts like the off hand again; the right arm keeps its pose while
sneaking / swimming / gliding / riding; the hammer's texture is taken from the texture its uvs fit (the rig points
its faces at skin.png).
12 Dec, 1.0.30 (user): walk retimed in the rig (1.6 s); effects + animations ONLY with it in the off hand (shield
slot); effects removed the moment it leaves; no damage (decoration); no flash of the plain pose after F5 (see
loki_anim.py).

In game (this build):
  - item: allow_off_hand (the shield slot), no damage (decoration); works in either hand
  - held model: from the RIG (the user's grip), bound to 'rightitem' - in the right hand from either slot, like the
    rig; hidden in first person (as the user set)
  - body animations (_tools\\loki_anim.py -> RP\\animations\\loki_body.animation.json), played by main.js while
    mb:loki is in the OFF hand: idle, walk-start -> walk, walk-end -> idle (see loki_anim.py)
  - BP\\scripts\\main.js: + Speed II + Jump Boost II while mb:loki is in the off hand, removed when it leaves
"""
import base64, copy, io, json, os, shutil, sys, time, uuid, zipfile
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bb  # pyright: ignore[reportMissingImports]  (_tools is put on sys.path above)
import loki_anim  # pyright: ignore[reportMissingImports]

MODEL = os.path.join(ROOT, 'model.bbmodel')
SKIN = os.path.join(ROOT, '_source', 'skin.png')
RIG = os.path.join(ROOT, 'ค้อนดำ ท่า idle + walk + attack.bbmodel')
BP, RP = os.path.join(ROOT, 'BP'), os.path.join(ROOT, 'RP')
BACKUP = os.path.join(ROOT, '_backup')
MCADDON = os.path.join(ROOT, 'loki.mcaddon')
ITEM = 'mb:loki'
NAME = 'ค้อนดำทำเป็นเท่'
VERSION = [1, 0, 31]  # 1.0.26 first build (8 Dec), 1.0.27 body anims + right hand, 1.0.30 off hand only / no damage / F5 fix (12 Dec; 1.0.29 = the user's repack)
# new pack UUIDs (8 Dec: the user's copy still carried Moon Rapier's - two packs with one UUID cannot both load)
UUIDS = {'bp': '070cf10d-bd30-47f6-aabd-217308591e83', 'bp_data': 'e289b007-4a2e-4719-8de7-ceb345a1c9f7',
         'bp_script': '6f0959f5-01fe-47d2-866b-4c31f2b02177', 'rp': 'ae23fed2-51d8-4ff3-bc25-e6f2b61ac524',
         'rp_res': '315395ed-2342-4c27-9cfc-9046400f13a9'}
SPEED_AMP, JUMP_AMP = 1, 1  # 0 = level I, 1 = level II

GRIP = np.array([5.0, 20.0, -8.0])   # model coords: the handle just above the wings (handle axis x 5, z -8)
HAND = np.array([0.0, 24.0, 0.0])    # hand point inside a bound attachable group
REST = [-90.0, 0.0, 0.0]             # Blockbench: the hammer's +y (head) points forward, like a held tool
# vanilla player bones for a SLIM skin (Alex): arms 3 px, arm pivots 21.5, item pivots 14.5
GROUPS = [('root', None, (0, 0, 0)), ('waist', 'root', (0, 12, 0)), ('body', 'waist', (0, 24, 0)),
          ('head', 'body', (0, 24, 0)), ('rightArm', 'body', (5, 21.5, 0)), ('rightItem', 'rightArm', (6, 14.5, 1)),
          ('leftArm', 'body', (-5, 21.5, 0)), ('leftItem', 'leftArm', (-6, 14.5, 1)),
          ('rightLeg', 'root', (1.9, 12, 0)), ('leftLeg', 'root', (-1.9, 12, 0))]
# (group, from, to, box-uv offset, inflate) - base layer + the skin's second layer
CUBES = [('head', (-4, 24, -4), (4, 32, 4), (0, 0), 0), ('head', (-4, 24, -4), (4, 32, 4), (32, 0), 0.5),
         ('body', (-4, 12, -2), (4, 24, 2), (16, 16), 0), ('body', (-4, 12, -2), (4, 24, 2), (16, 32), 0.25),
         ('rightArm', (4, 12, -2), (7, 24, 2), (40, 16), 0), ('rightArm', (4, 12, -2), (7, 24, 2), (40, 32), 0.25),
         ('leftArm', (-7, 12, -2), (-4, 24, 2), (32, 48), 0), ('leftArm', (-7, 12, -2), (-4, 24, 2), (48, 48), 0.25),
         ('rightLeg', (-0.1, 0, -2), (3.9, 12, 2), (0, 16), 0), ('rightLeg', (-0.1, 0, -2), (3.9, 12, 2), (0, 32), 0.25),
         ('leftLeg', (-3.9, 0, -2), (0.1, 12, 2), (16, 48), 0), ('leftLeg', (-3.9, 0, -2), (0.1, 12, 2), (0, 48), 0.25)]


def uid():
    return str(uuid.uuid4())


def r4(v):
    return [0.0 if abs(round(float(x), 4)) == 0 else round(float(x), 4) for x in v]


def stamp():
    return time.strftime('%Y-%m-%d_%H%M%S')


def load(p):
    return json.load(open(p, encoding='utf-8'))


def save(p, data, indent: 'str | int | None' = '\t'):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        if indent:
            f.write('\n')


def png_of(t):
    return base64.b64decode(t['source'].split(',', 1)[1])


# ---------------------------------------------------------------- the hammer from the user's model

def hammer():
    """-> (hammer texture entry, [elements] in model coords, group names) from model.bbmodel's 'loki' group."""
    m = load(MODEL)
    G = {g['uuid']: g for g in m['groups']}
    E = {e['uuid']: e for e in m['elements']}

    def find(ch):
        for c in ch:
            if isinstance(c, dict):
                if G[c['uuid']]['name'] == 'loki':
                    return c
                r = find(c['children'])
                if r:
                    return r
    node = find(m['outliner'])
    if node is None:
        raise SystemExit("model.bbmodel has no group 'loki' (the hammer)")
    els = []

    def collect(n):
        for c in n['children']:
            if isinstance(c, str):
                els.append(copy.deepcopy(E[c]))
            else:
                collect(c)
    collect(node)
    tex_ids = {f.get('texture') for e in els for f in e['faces'].values() if f.get('texture') is not None}
    if len(tex_ids) != 1:
        raise SystemExit(f'the hammer uses textures {tex_ids}; expected one')
    tex = m['textures'][tex_ids.pop()]
    return tex, els


def moved(els, d, tex_index):
    out = []
    for e in els:
        e = copy.deepcopy(e)
        e['uuid'] = uid()
        for key in ('from', 'to', 'origin'):
            if key in e:
                e[key] = r4(np.array(e[key], float) + d)
        for f in e['faces'].values():
            if f.get('texture') is not None:
                f['texture'] = tex_index
        out.append(e)
    return out


# ---------------------------------------------------------------- the animation rig

def box_faces(u, v, size, tex):
    w, h, d = size
    rect = {'north': (u + d, v + d, u + d + w, v + d + h), 'east': (u, v + d, u + d, v + d + h),
            'south': (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h), 'west': (u + d + w, v + d, u + 2 * d + w, v + d + h),
            'up': (u + d, v, u + d + w, v + d), 'down': (u + d + w, v, u + d + 2 * w, v + d)}
    return {f: {'uv': list(r), 'texture': tex} for f, r in rect.items()}


def group_entry(name, origin, rotation=(0, 0, 0)):
    return {'name': name, 'uuid': uid(), 'export': True, 'locked': False, 'scope': 0, 'selected': False,
            'visibility': True, 'origin': r4(origin), 'rotation': r4(rotation), 'bedrock_binding': '', 'color': 0,
            'children': [], 'reset': False, 'shade': True, 'mirror_uv': False, 'autouv': 0, 'isOpen': True,
            'primary_selected': False}


def texture_entry(name, png, uvw, uvh, tid):
    img = Image.open(io.BytesIO(png))
    return {'name': name, 'relative_path': '', 'path': '', 'folder': '', 'namespace': '', 'id': str(tid), 'group': '',
            'scope': 0, 'width': img.width, 'height': img.height, 'uv_width': uvw, 'uv_height': uvh, 'particle': False,
            'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '', 'file_format': 'png',
            'render_mode': 'default', 'render_sides': 'auto', 'wrap_mode': 'limited', 'pbr_channel': 'color', 'fps': 7,
            'force_translucent': False, 'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '',
            'frame_interpolate': False, 'is_texture_slot': False, 'slot_textures': [], 'visible': True, 'internal': True,
            'saved': True, 'uuid': uid(), 'source': 'data:image/png;base64,' + base64.b64encode(png).decode()}


def default_animations():
    """Starting poses (Blockbench values; the user refines them). Arm x + = forward/up, leg x + = forward,
    leftArm z - = away from the body, leftItem x - = hammer head down."""
    A = {}
    # idle 2 s: hammer in the left hand, head resting forward-down; a small breath at 1 s
    i0 = {'leftArm': [12, 0, -5], 'leftItem': [-45, 0, 0], 'rightArm': [0, 0, 4]}
    i1 = {'leftArm': [14, 0, -5], 'leftItem': [-43, 0, 0], 'rightArm': [2, 0, 5]}
    A['animation.loki.idle'] = {'loop': 'loop', 'length': 2.0, 'keys': {b: {'rotation': {0.0: i0[b], 1.0: i1[b], 2.0: i0[b]}} for b in i0}}
    # walk 1 s loop: legs +-25, right arm swings against the right leg, the hammer arm only a little
    w0 = {'rightLeg': [25, 0, 0], 'leftLeg': [-25, 0, 0], 'rightArm': [-25, 0, 4], 'leftArm': [18, 0, -5], 'leftItem': [-45, 0, 0]}
    w1 = {'rightLeg': [-25, 0, 0], 'leftLeg': [25, 0, 0], 'rightArm': [25, 0, 4], 'leftArm': [6, 0, -5], 'leftItem': [-45, 0, 0]}
    A['animation.loki.walk'] = {'loop': 'loop', 'length': 1.0, 'keys': {b: {'rotation': {0.0: w0[b], 0.5: w1[b], 1.0: w0[b]}} for b in w0}}
    # attack 0.6 s: raise the hammer over the head, smash forward-down, back to idle
    # hammer direction ~ leftArm x + leftItem x: 0 = forward, 90 = straight up (150 - 60 = up over the head)
    a1 = {'leftArm': [150, 0, -12], 'leftItem': [-60, 0, 0], 'rightArm': [-20, 0, 10], 'body': [0, 15, 0]}
    a2 = {'leftArm': [55, 0, -5], 'leftItem': [-70, 0, 0], 'rightArm': [25, 0, 5], 'body': [0, -10, 0]}
    i0b = dict(i0, body=[0, 0, 0])
    A['animation.loki.attack'] = {'loop': 'hold', 'length': 0.6, 'keys': {b: {'rotation': {0.0: i0b[b], 0.2: a1[b], 0.35: a2[b], 0.6: i0b[b]}} for b in a1}}
    return A


def bb_animation(name, a, uuid_of):
    animators = {}
    for bone, chans in a['keys'].items():
        kfs = []
        for ch, frames in chans.items():
            for t, v in sorted(frames.items()):
                kfs.append({'channel': ch, 'data_points': [{'x': str(v[0]), 'y': str(v[1]), 'z': str(v[2])}],
                            'uuid': uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        animators[uuid_of[bone]] = {'name': bone, 'type': 'bone', 'rotation_global': False,
                                    'quaternion_interpolation': False, 'keyframes': kfs}
    return {'uuid': uid(), 'name': name, 'loop': a['loop'], 'override': True, 'length': a['length'], 'snapping': 20,
            'selected': False, 'saved': True, 'path': '', 'anim_time_update': '', 'blend_weight': '', 'start_delay': '',
            'loop_delay': '', 'animators': animators}


def make_rig(force=False):
    if os.path.exists(RIG) and not force:
        return False
    if os.path.exists(RIG):
        dst = os.path.join(BACKUP, f'rig_before_remake_{stamp()}')
        os.makedirs(dst, exist_ok=True)
        shutil.copy2(RIG, dst)
    htex, hels = hammer()
    groups, nodes, elements = {}, {}, []
    for name, parent, pivot in GROUPS:
        g = group_entry(name, pivot)
        groups[name] = g
        nodes[name] = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
        if parent:
            nodes[parent]['children'].append(nodes[name])
    for name, f, t, (u, v), inf in CUBES:
        size = tuple(int(round(t[i] - f[i])) for i in range(3))
        e = {'name': name + ('_layer' if inf else ''), 'box_uv': False, 'rescale': False, 'locked': True,
             'render_order': 'default', 'allow_mirror_modeling': True, 'from': list(f), 'to': list(t), 'autouv': 0,
             'color': 0, 'inflate': inf, 'origin': list(dict((g[0], g[2]) for g in GROUPS)[name]),
             'faces': box_faces(u, v, size, 0), 'type': 'cube', 'uuid': uid()}
        elements.append(e)
        nodes[name]['children'].insert(0, e['uuid'])
    pivot = np.array(dict((g[0], g[2]) for g in GROUPS)['leftItem'], float)
    root = group_entry('loki', pivot, REST)
    bone = group_entry('bone', pivot)
    hel = moved(hels, pivot - GRIP, 1)
    elements += hel
    nodes['leftItem']['children'].append({'uuid': root['uuid'], 'isOpen': True, 'children': [
        {'uuid': bone['uuid'], 'isOpen': True, 'children': [e['uuid'] for e in hel]}]})
    uuid_of = {n: g['uuid'] for n, g in groups.items()}
    rig = {'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
           'name': 'loki_person', 'model_identifier': 'loki_person', 'visible_box': [3, 4, 1.5],
           'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'entity',
           'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': {'width': 64, 'height': 64},
           'elements': elements, 'groups': list(groups.values()) + [root, bone], 'outliner': [nodes['root']],
           'textures': [texture_entry('skin.png', open(SKIN, 'rb').read(), 64, 64, 0),
                        texture_entry(htex.get('name', 'texture'), png_of(htex), htex.get('uv_width') or 128,
                                      htex.get('uv_height') or 128, 1)],
           'animations': [bb_animation(n, a, uuid_of) for n, a in default_animations().items()],
           'animation_variable_placeholders': ''}
    save(RIG, rig, indent=None)
    print('wrote', RIG)
    return True


# ---------------------------------------------------------------- held model (attachable geometry)

def poly_mesh(els, uvw, uvh):
    """Meshes -> Bedrock poly_mesh like the Meshy plugin (x mirrored, normalized uvs with v flipped, tris padded)."""
    pm = {'normalized_uvs': True, 'positions': [], 'normals': [], 'uvs': [], 'polys': []}
    uv_index, normal_index = {}, {}
    for e in els:
        origin = np.array(e['origin'], float)
        R = bb.mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
        local = {k: np.array(v, float) for k, v in e['vertices'].items()}
        world = {k: R @ v + origin for k, v in local.items()}
        sums = {k: np.zeros(3) for k in local}
        faces = []
        for face in e['faces'].values():
            if face.get('texture') is None:
                continue
            keys = bb.sorted_quad(face['vertices'], local)
            if len(keys) >= 3:
                a, b_, c = (world[x] for x in keys[:3])
                n = np.cross(b_ - a, c - a)
                for x in keys:
                    sums[x] += n
            faces.append((keys, face))
        pos_index, nrm = {}, {}
        for x, p in world.items():
            pos_index[x] = len(pm['positions'])
            pm['positions'].append(r4([-p[0], p[1], p[2]]))
            n = sums[x]
            ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-12 else np.array([0, 1, 0])
            key = tuple(r4([-n[0], n[1], n[2]]))
            if key not in normal_index:
                normal_index[key] = len(pm['normals'])
                pm['normals'].append(list(key))
            nrm[x] = normal_index[key]
        for keys, face in faces:
            poly = []
            for x in keys:
                u, v = face['uv'][x]
                uv = (round(u / uvw, 6), round((uvh - v) / uvh, 6))
                if uv not in uv_index:
                    uv_index[uv] = len(pm['uvs'])
                    pm['uvs'].append(list(uv))
                poly.append([pos_index[x], nrm[x], uv_index[uv]])
            while len(poly) < 4:
                poly.append(poly[0])
            pm['polys'].append(poly)
    return pm


def rig_hammer(rig):
    """The user's hammer as it sits in the rig: rightItem > loki > bone > meshes."""
    G = {g['uuid']: g for g in rig['groups']}
    E = {e['uuid']: e for e in rig['elements']}

    def find(ch, name):
        for c in ch:
            if isinstance(c, dict):
                if G[c['uuid']]['name'] == name:
                    return c
                r = find(c['children'], name)
                if r:
                    return r
    node = {}
    for n in ('rightItem', 'loki', 'bone'):
        node[n] = find(rig['outliner'], n)
        if node[n] is None:
            raise SystemExit(f'the rig has no group {n!r}')
    els = []

    def collect(n):
        for c in n['children']:
            if isinstance(c, str):
                els.append(copy.deepcopy(E[c]))
            else:
                collect(c)
    collect(node['loki'])
    tex_ids = {f.get('texture') for e in els for f in e['faces'].values() if f.get('texture') is not None}
    if len(tex_ids) != 1:
        raise SystemExit(f'the hammer in the rig uses textures {tex_ids}; expected one')
    ti = tex_ids.pop()
    tex = rig['textures'][ti]
    # 12 Dec: the rig saved at 20:00 has the hammer's faces on texture 0 (skin.png, uv 64) although its uvs reach 117
    # (the hammer texture, uv 128) - in game the hammer wore the skin. Use the texture the uvs actually fit.
    us = [uv for e in els for fc in e['faces'].values() for uv in fc.get('uv', {}).values()]
    mu, mv = max(u for u, _ in us), max(v for _, v in us)
    if (tex.get('uv_width') or 16) < mu - 0.5 or (tex.get('uv_height') or 16) < mv - 0.5:
        fit = [t for i, t in enumerate(rig['textures']) if i != ti and (t.get('uv_width') or 16) >= mu - 0.5
               and (t.get('uv_height') or 16) >= mv - 0.5]
        if len(fit) != 1:
            raise SystemExit(f"the hammer's faces use {tex['name']} but their uvs need a {mu:.0f} x {mv:.0f} texture")
        print(f"  note: the hammer's faces point to {tex['name']!r} in the rig; using {fit[0]['name']!r} (its uvs fit)")
        tex = fit[0]
    g = {n: G[node[n]['uuid']] for n in node}
    if any(abs(x) > 1e-6 for x in g['rightItem']['rotation'] + g['bone']['rotation']):
        raise SystemExit('rightItem / bone have a group rotation in the rig - not handled (key it instead)')
    return tex, els, g


def held_geometry(rig, bone_rot):
    """Attachable geometry = the rig's hammer relative to rightItem: rightItem's pivot -> the hand point."""
    htex, hels, g = rig_hammer(rig)
    if any(e.get('type') != 'mesh' for e in hels):
        raise SystemExit('the hammer has cubes; only meshes are exported here (ask Claude to add cube export)')
    d = HAND - np.array(g['rightItem']['origin'], float)
    els = moved(hels, d, 0)
    uvw, uvh = htex.get('uv_width') or 128, htex.get('uv_height') or 128
    lp = (np.array(g['loki']['origin'], float) + d) * [-1, 1, 1]
    bp = (np.array(g['bone']['origin'], float) + d) * [-1, 1, 1]
    lr = g['loki']['rotation']
    return htex, {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': 'geometry.loki', 'texture_width': uvw, 'texture_height': uvh,
                        'visible_bounds_width': 4, 'visible_bounds_height': 4.5, 'visible_bounds_offset': [0, 1.5, 0]},
        'bones': [{'name': 'loki', 'pivot': r4(lp), 'rotation': r4([-lr[0], -lr[1], lr[2]]), 'binding': "'rightitem'"},
                  {'name': 'bone', 'parent': 'loki', 'pivot': r4(bp), 'rotation': r4(bone_rot),
                   'poly_mesh': poly_mesh(els, uvw, uvh)}]}]}


def icon(htex, hels, size=64):
    tex = [{'name': 't', 'image': Image.open(io.BytesIO(png_of(htex))).convert('RGBA'), 'png': b'',
            'uvw': htex.get('uv_width') or 128, 'uvh': htex.get('uv_height') or 128}]
    polys = []
    for e in moved(hels, -GRIP, 0):
        polys += bb.polygons(e)
    R = bb.rot_matrix(0, 0, 40) @ bb.rot_matrix(0, 25, 0)  # diagonal, head top-right
    polys = [(p @ R.T, uv, ti) for p, uv, ti in polys]
    img = bb.render(polys, tex, bb.view_matrix(), size=size * 4, pad=0.05, light=(0.4, 0.6, -0.7)).resize((size, size), Image.Resampling.LANCZOS)
    a = img.getchannel('A').point([255 if v > 60 else 0 for v in range(256)]).filter(ImageFilter.MaxFilter(3))
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    out.paste(Image.new('RGBA', img.size, (214, 218, 230, 255)), (0, 0), a)
    out.alpha_composite(img)
    b = io.BytesIO()
    out.save(b, 'PNG')
    return b.getvalue()


MAIN_JS = '''// loki - mb:loki "ค้อนดำทำเป็นเท่" (decoration, no damage). Made by _tools/build_loki.py + _tools/loki_anim.py from
// "ค้อนดำ ท่า idle + walk + attack.bbmodel" (edit those, not this file). No player.entity.json: no clash with other packs.
// Everything below works while mb:loki is in the off hand (shield slot) OR the main hand (12 Dec 21:00: user wants the
// main hand to act like the off hand). The hammer is drawn in the right hand either way (the user's rig).
//  1. Speed + Jump Boost; removed the moment it leaves both hands.
//  2. Third-person body animations:
//       standing: idle      moving: walk-start -> walk      stopping: walk-end -> idle
//     idle / walk run on the player's own clock, so they are replayed every PLAN.replay ticks without a jump: after
//     first person (where the client ends our clip so the first-person arms stay normal) the pose is back at once.
//     walk-start / walk-end slide from the loop they leave into the loop they reach and then stay on it.
//     Sneaking, swimming, gliding, riding: the game's own pose, but the RIGHT ARM keeps the idle pose (clip "arm",
//     user 12 Dec); afterwards the rest fades back in from there.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "mb:loki";
const SPEED = __SPEED__;  // amplifier: 0 = level I, 1 = level II
const JUMP = __JUMP__;
const BUFF_TICKS = 60;    // renewed every 20 ticks while held; removed at once when it leaves both hands
const PLAN = __PLAN__;
const PA = "animation.loki.body.";
const CONTROLLER = "loki_body";
const HOLDING = "(q.is_item_name_any('slot.weapon.offhand', 'mb:loki') || q.is_item_name_any('slot.weapon.mainhand', 'mb:loki'))";
// first person: the client ends the clip (the first-person arms stay normal); the server switches to "arm" itself
// for sneaking / swimming / gliding / riding (no client stop there, so the right arm never drops for a tick)
const STOP = "variable.is_first_person || !" + HOLDING;
const CLIPS = new Set(PLAN.clips);
const DEBUG_TAG = "loki_debug"; // /tag @s add loki_debug -> the actionbar shows the state and the clip
const MOVE_ON = 0.035;  // blocks per tick: faster counts as moving ...
const MOVE_OFF = 0.02;  // ... slower as standing (in between: no change)
const MOVE_ENTER = 2;   // ticks moving before walk-start
const MOVE_EXIT = 4;    // ticks standing before walk-end

const state = new Map();
const buffed = new Set(); // players who got our effects (only those are removed)

function holding(player) {
  try {
    const eq = player.getComponent("minecraft:equippable");
    return eq?.getEquipment(EquipmentSlot.Offhand)?.typeId === ITEM || eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM;
  } catch {
    return undefined;
  }
}

function buff(player) {
  try {
    player.addEffect("speed", BUFF_TICKS, { amplifier: SPEED, showParticles: false });
    player.addEffect("jump_boost", BUFF_TICKS, { amplifier: JUMP, showParticles: false });
    buffed.add(player.id);
  } catch {}
}

function unbuff(player) {
  if (!buffed.delete(player.id)) return;
  for (const [id, amp] of [["speed", SPEED], ["jump_boost", JUMP]]) {
    try {
      const e = player.getEffect(id);
      if (e && e.amplifier === amp && e.duration <= BUFF_TICKS) player.removeEffect(id); // ours, not a potion
    } catch {}
  }
}

function play(player, s, clip) {
  if (!CLIPS.has(PA + clip)) return;
  try {
    player.playAnimation(PA + clip, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: 0 });
  } catch {}
  s.clip = clip;
  s.t0 = system.currentTick;
  s.last = s.t0;
}

function replay(player, s, clip) { // same pose (the player's own clock); s.t0 is kept
  try {
    player.playAnimation(PA + clip, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: 0 });
  } catch {}
  s.last = system.currentTick;
}

function updateMoving(player, s) {
  let sp = 0;
  try {
    const v = player.getVelocity();
    sp = Math.hypot(v.x, v.z);
  } catch {}
  const loc = player.location;
  if (s.prev) sp = Math.max(sp, Math.hypot(loc.x - s.prev.x, loc.z - s.prev.z));
  s.prev = { x: loc.x, z: loc.z };
  if (player.isSprinting || sp > MOVE_ON) { s.mvOn++; s.mvOff = 0; }
  else if (sp < MOVE_OFF) { s.mvOff++; s.mvOn = 0; }
  if (!s.moving && s.mvOn >= MOVE_ENTER) return true;
  if (s.moving && s.mvOff >= MOVE_EXIT) return false;
  return s.moving;
}

function riding(player) {
  try { return !!player.getComponent("minecraft:riding"); } catch { return false; }
}

// modes: off / arm -> fadein / start; idle <-> start -> walk <-> end -> idle
function animate(player, s, now) {
  const t = now - s.t0;
  switch (s.mode) {
    case "arm": // back from sneaking / swimming ...: the right arm is already in place
      if (s.moving) { play(player, s, "walk-start.from.arm"); s.mode = "start"; }
      else { play(player, s, "idle.from.arm"); s.mode = "fadein"; }
      break;
    case "off":
      if (s.moving) { play(player, s, "walk-start.from.rest"); s.mode = "start"; }
      else { play(player, s, "idle.from.rest"); s.mode = "fadein"; }
      break;
    case "fadein":
      if (s.moving) { play(player, s, "walk-start"); s.mode = "start"; } // idle.from.rest is near idle by now
      else if (t >= PLAN.rest) { s.mode = "idle"; replay(player, s, "idle"); }
      break;
    case "idle":
      if (s.moving) { play(player, s, "walk-start"); s.mode = "start"; }
      else if (now - s.last >= PLAN.replay) replay(player, s, "idle");
      break;
    case "start": // walk-start ends on the live walk and stays there
      if (!s.moving) { play(player, s, t >= 1 && t < PLAN.start ? "walk-end.from.start." + t : "walk-end"); s.mode = "end"; }
      else if (t >= PLAN.start) { s.mode = "walk"; replay(player, s, "walk"); }
      break;
    case "walk":
      if (!s.moving) { play(player, s, "walk-end"); s.mode = "end"; } // starts on the live walk pose
      else if (now - s.last >= PLAN.replay) replay(player, s, "walk");
      break;
    case "end": // walk-end ends on the live idle and stays there
      if (s.moving) { play(player, s, t >= 1 && t < PLAN.end ? "walk-start.from.end." + t : "walk-start"); s.mode = "start"; }
      else if (t >= PLAN.end) { s.mode = "idle"; replay(player, s, "idle"); }
      break;
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    const held = holding(player);
    if (held === undefined) continue;
    if (!held) {
      unbuff(player);
      state.delete(player.id); // the clip ends on the client by itself (STOP)
      continue;
    }
    if (now % 20 === 0 || !buffed.has(player.id)) buff(player);
    let s = state.get(player.id);
    if (!s) {
      s = { mode: "off", clip: "-", t0: now, last: now, moving: false, mvOn: 0, mvOff: 0, prev: undefined };
      state.set(player.id, s);
    }
    s.moving = updateMoving(player, s);
    if (player.isSwimming || player.isGliding || player.isSneaking || riding(player)) {
      if (s.mode !== "arm") { play(player, s, "arm"); s.mode = "arm"; } // right arm only; the game does the rest
      else if (now - s.last >= PLAN.replay) replay(player, s, "arm");
    } else {
      animate(player, s, now);
    }
    try {
      if (player.hasTag(DEBUG_TAG)) player.onScreenDisplay.setActionBar(`${s.mode} | ${s.clip} | ${now - s.t0}t`);
    } catch {}
  }
}, 1);

world.afterEvents.playerLeave.subscribe((event) => { state.delete(event.playerId); buffed.delete(event.playerId); });
'''


def build():
    htex, hels = hammer()
    # keep the user's own attachable / first-person animation files; replace what still belonged to Moon Rapier
    leftovers = [p for p in (os.path.join(RP, 'animations', 'loki_player.animation.json'),
                             os.path.join(RP, 'animation_controllers', 'loki.animation_controllers.json')) if os.path.exists(p)]
    dst = os.path.join(BACKUP, f'packs_before_build_{stamp()}')
    for d in (BP, RP):
        if os.path.isdir(d):
            shutil.copytree(d, os.path.join(dst, os.path.basename(d)))
    for p in leftovers:  # Moon Rapier's player clips / its controller name - would clash with Moon Rapier
        os.remove(p)     # (copies are in the backup just made)
    ctrl_dir = os.path.join(RP, 'animation_controllers')
    if os.path.isdir(ctrl_dir) and not os.listdir(ctrl_dir):
        os.rmdir(ctrl_dir)

    item = load(os.path.join(BP, 'items', 'loki.json'))
    c = item['minecraft:item']['components']
    c['minecraft:allow_off_hand'] = True
    c.pop('minecraft:damage', None)  # 12 Dec: decoration only, no damage (user)
    c['minecraft:display_name'] = {'value': NAME}
    save(os.path.join(BP, 'items', 'loki.json'), item)

    att = load(os.path.join(RP, 'attachables', 'loki.entity.json'))
    d = att['minecraft:attachable']['description']
    d['identifier'] = ITEM
    d['geometry'] = {'default': 'geometry.loki'}
    d['textures']['default'] = 'textures/attachables/loki'
    save(os.path.join(RP, 'attachables', 'loki.entity.json'), att)

    rig = load(RIG)
    clips = loki_anim.rig_clips(rig)
    print('  rig clips:', ', '.join(f"{n} {c['length']}s" for n, c in clips.items()), '|',
          loki_anim.check_export(clips, os.path.join(ROOT, 'loki_person.animation.json')))
    rig_tex, geo = held_geometry(rig, loki_anim.item_bone_rotation(clips))
    save(os.path.join(RP, 'models', 'entity', 'loki.geo.json'), geo)
    body, plan, twins = loki_anim.build(clips)
    worst, joins = loki_anim.selfcheck(clips, twins)
    errs = loki_anim.molang_ok(body)
    if worst > 0.01 or errs:
        raise SystemExit(f'body animation check failed: {worst} {errs[:5]}')
    print(f'  body clips: {len(body)}, all checks within {worst:.5f} (loops = keys, every clip starts / ends on its neighbour)')
    save(os.path.join(RP, 'animations', 'loki_body.animation.json'), {'format_version': '1.8.0', 'animations': body})
    # the user's loki.animation.json came from Moon Rapier and keys bone 'rapier'; the hammer's root is 'loki'
    ap = os.path.join(RP, 'animations', 'loki.animation.json')
    if os.path.exists(ap):
        an = load(ap)
        for e in an.get('animations', {}).values():
            if 'rapier' in e.get('bones', {}):
                e['bones']['loki'] = e['bones'].pop('rapier')
        save(ap, an)
    with open(os.path.join(RP, 'textures', 'attachables', 'loki.png'), 'wb') as f:
        f.write(png_of(rig_tex))
    with open(os.path.join(RP, 'textures', 'items', 'loki.png'), 'wb') as f:
        f.write(icon(htex, hels))
    with open(os.path.join(BP, 'scripts', 'main.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(MAIN_JS.replace('__SPEED__', str(SPEED_AMP)).replace('__JUMP__', str(JUMP_AMP))
                .replace('__PLAN__', json.dumps(plan, ensure_ascii=False)))

    old = load(os.path.join(BP, 'manifest.json'))['header']['version']
    ver = max(list(old[:2]) + [old[2] + 1], VERSION)  # always above the pack's current version (the user's import tool bumps it too)
    desc = 'ค้อนดำทำเป็นเท่ (ของตกแต่ง) - ใส่ช่องโล่: วิ่งเร็ว + กระโดดสูง + ท่ายืน/เดิน'
    save(os.path.join(RP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'loki RP', 'description': desc, 'uuid': UUIDS['rp'], 'version': ver, 'min_engine_version': [1, 21, 130]},
        'modules': [{'description': 'loki RP', 'type': 'resources', 'uuid': UUIDS['rp_res'], 'version': ver}]}, indent=2)
    save(os.path.join(BP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'loki BP', 'description': desc, 'uuid': UUIDS['bp'], 'version': ver, 'min_engine_version': [1, 21, 130]},
        'modules': [{'description': 'loki BP', 'type': 'data', 'uuid': UUIDS['bp_data'], 'version': ver},
                    {'description': 'Speed + Jump Boost while held', 'language': 'javascript', 'type': 'script',
                     'uuid': UUIDS['bp_script'], 'version': ver, 'entry': 'scripts/main.js'}],
        'dependencies': [{'uuid': UUIDS['rp'], 'version': ver}, {'module_name': '@minecraft/server', 'version': '2.7.0'}]}, indent=2)
    for d_ in (BP, RP):
        if not os.path.exists(os.path.join(d_, 'pack_icon.png')) and os.path.exists(os.path.join(ROOT, 'pack_icon.png')):
            shutil.copy2(os.path.join(ROOT, 'pack_icon.png'), os.path.join(d_, 'pack_icon.png'))

    if os.path.exists(MCADDON):
        shutil.copy2(MCADDON, dst)
    with zipfile.ZipFile(MCADDON, 'w', zipfile.ZIP_DEFLATED) as z:
        for d_ in (BP, RP):
            for dp, _, fns in os.walk(d_):
                for fn in fns:
                    p = os.path.join(dp, fn)
                    z.write(p, os.path.relpath(p, ROOT).replace('\\', '/'))
    print('wrote BP, RP and', MCADDON, '- version', ver, '| old packs in', dst)
    return ver


def check():
    errs = []
    files = {}
    for d_ in (BP, RP):
        for dp, _, fns in os.walk(d_):
            for fn in fns:
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, ROOT).replace('\\', '/')
                if fn.endswith('.json'):
                    try:
                        files[rel] = load(p)
                    except Exception as ex:
                        errs.append(f'{rel}: {ex}')
    bpm, rpm = files['BP/manifest.json'], files['RP/manifest.json']
    if bpm['dependencies'][0]['uuid'] != rpm['header']['uuid']:
        errs.append('BP does not depend on the RP')
    ids = [bpm['header']['uuid'], rpm['header']['uuid']] + [m['uuid'] for m in bpm['modules'] + rpm['modules']]
    if len(set(ids)) != len(ids):
        errs.append('UUIDs repeat')
    rapier = load(os.path.join(ROOT, '..', 'Moon Rapier', 'BP', 'manifest.json'))
    rr = load(os.path.join(ROOT, '..', 'Moon Rapier', 'RP', 'manifest.json'))
    other = {rapier['header']['uuid'], rr['header']['uuid']} | {m['uuid'] for m in rapier['modules'] + rr['modules']}
    if set(ids) & other:
        errs.append('still shares UUIDs with Moon Rapier')
    item = files['BP/items/loki.json']['minecraft:item']
    att = files['RP/attachables/loki.entity.json']['minecraft:attachable']['description']
    if item['description']['identifier'] != att['identifier']:
        errs.append('item id != attachable id')
    if not item['components'].get('minecraft:allow_off_hand'):
        errs.append('not allowed in the off hand')
    if 'minecraft:damage' in item['components']:
        errs.append('item still has damage')
    geo = files.get('RP/models/entity/loki.geo.json')
    if not geo:
        raise SystemExit('CHECK FAILED: RP/models/entity/loki.geo.json missing')
    if geo['minecraft:geometry'][0]['description']['identifier'] != att['geometry']['default']:
        errs.append('attachable geometry id differs')
    anims = files.get('RP/animations/loki.animation.json', {}).get('animations', {})
    bones = {b['name'] for b in geo['minecraft:geometry'][0]['bones']}
    for full in att.get('animations', {}).values():
        if full not in anims:
            errs.append(f'attachable animation {full} missing')
        else:
            for b in anims[full].get('bones', {}):
                if b not in bones:
                    print(f'  note: {full} keys bone {b} - not in the hammer geometry (no effect)')
    icon_key = item['components']['minecraft:icon']['textures']['default']
    if icon_key not in files['RP/textures/item_texture.json']['texture_data']:
        errs.append('icon not in item_texture.json')
    for rel in ('RP/textures/items/loki.png', 'RP/textures/attachables/loki.png', 'BP/scripts/main.js'):
        if not os.path.exists(os.path.join(ROOT, rel)):
            errs.append(f'{rel} missing')
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if pm:
            n = (len(pm['positions']), len(pm['normals']), len(pm['uvs']))
            if any(not (p < n[0] and q < n[1] and u < n[2]) for poly in pm['polys'] for p, q, u in poly):
                errs.append('poly_mesh index out of range')
    body = files.get('RP/animations/loki_body.animation.json', {}).get('animations', {})
    js = open(os.path.join(ROOT, 'BP', 'scripts', 'main.js'), encoding='utf-8').read()
    if '__' in js.split('const PLAN')[1].split('\n')[0]:
        errs.append('main.js plan not filled in')
    plan = json.loads(js.split('const PLAN = ')[1].split(';\n')[0])
    missing = [c for c in plan['clips'] if c not in body]
    if missing or not body:
        errs.append(f'body clips missing: {missing[:3]}')
    for n, e in body.items():
        if e.get('animation_length') == loki_anim.PAD_LENGTH and e.get('loop') is not True:
            errs.append(f'{n}: one-shot that is not looping (the game would stop it)')
        for b in e['bones']:
            if b not in loki_anim.PLAYER_BONES:
                errs.append(f'{n}: keys {b}, not a player bone')
    if geo['minecraft:geometry'][0]['bones'][0].get('binding') != "'rightitem'":
        errs.append('hammer not bound to the right hand')
    with zipfile.ZipFile(MCADDON) as z:
        if 'RP/animations/loki_body.animation.json' not in z.namelist():
            errs.append('mcaddon lacks the body animations')
        if z.testzip() is not None:
            errs.append('mcaddon broken')
    if errs:
        raise SystemExit('CHECK FAILED: ' + '; '.join(errs))
    print(f'check ok: JSON parses, new UUIDs (none shared with Moon Rapier), item <-> attachable <-> geometry, '
          f'off hand allowed, icon, script, {len(body)} body clips (all looping, player bones only), right-hand binding, no damage')


if __name__ == '__main__':
    if sys.argv[1:2] == ['rig']:
        print('rig made' if make_rig(force='--force' in sys.argv) else 'rig exists (rig --force remakes it, with a backup)')
    else:
        make_rig()
        build()
        check()

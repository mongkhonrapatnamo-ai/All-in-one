"""First person for the H.R.T items: Blockbench rigs to edit, and a preview of what the game shows.

How the game holds an item in first person (vanilla animation.player.first_person.empty_hand, also the bedrock.dev
attachable guide): rightArm rotation (95, -45, 115) + position (13.5, -10, 12), rightItem / leftItem position
(0, 0, -1). The player's arms are not drawn while an item is held; the attachable's bones named rightArm / rightItem /
leftArm / leftItem follow those posed bones, and the attachable's own first-person animation moves the item from there.

Camera model used for the previews (Blockbench space, x = player's right): eye at (0, 25.92, 0) (1.62 blocks),
looking toward +z, screen right = -x, vertical field of view 60 (Bedrock default). It is an estimate; the bbmodels
carry a green frame at the camera so the user can line things up in Blockbench and check in game.

Rigs (written once, then they are the user's files; the build reads their first-person animations):
  _source/hrt_10_first_person.bbmodel      animation.hrt_10.first_person
  _source/hrt_book_first_person.bbmodel    animation.hrt_book.first_person, animation.hrt_book.first_person_off_hand
  _source/hrt_violin_first_person.bbmodel  animation.hrt_violin.first_person (holding),
                                           animation.hrt_violin.first_person_start / _loop / _end (playing)
Every first-person animation in a rig also keys the player bones (the game's first-person pose) so it previews right
in Blockbench; the build drops those keys (GUIDE_BONES) and keeps the item keys."""
import base64, io, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb
import violin_rig as VR

HRT = VR.HRT
RIGS = {
    'hrt_10': os.path.join(HRT, '_source', 'hrt_10_first_person.bbmodel'),
    'hrt_book': os.path.join(HRT, '_source', 'hrt_book_first_person.bbmodel'),
    'hrt_violin': os.path.join(HRT, '_source', 'hrt_violin_first_person.bbmodel'),
}
CAMERA = np.array([0.0, 25.92, 0.0])
VFOV = 60.0
ASPECT = 16 / 9
# the game's first-person pose of the player bones (Bedrock values)
GUIDE = {'rightArm': {'rotation': [95, -45, 115], 'position': [13.5, -10, 12]},
         'rightItem': {'position': [0, 0, -1]}, 'leftItem': {'position': [0, 0, -1]}}
GUIDE_BONES = ('root', 'waist', 'body', 'head', 'rightArm', 'rightItem', 'leftArm', 'leftItem', 'camera_guide')
PLAYER_PIVOTS = {'rightArm': (None, (5, 22, 0)), 'rightItem': ('rightArm', (6, 15, 1)),
                 'leftArm': (None, (-5, 22, 0)), 'leftItem': ('leftArm', (-6, 15, 1))}


# ---------------------------------------------------------------- posing (Bedrock values, Blockbench space)

def world_fn(name, parents, pivots, rest, rot, pos):
    """Blockbench-space transform of bone `name`: rest rotation + animation rotation (Bedrock Euler added, as the game
    does) about the pivot, then the animation position."""
    chain = []
    while name:
        o = np.array(pivots[name], float)
        r = np.array(rest.get(name, [0, 0, 0]), float) + np.array(rot.get(name, [0, 0, 0]), float)
        R = VR.bedrock_matrix(r)
        q = pos.get(name)
        off = np.array([-q[0], q[1], q[2]], float) if q is not None else np.zeros(3)
        chain.append((o, R, off))
        name = parents.get(name)

    def f(p):
        for o, R, off in chain:
            p = (p - o) @ R.T + o + off
        return p
    return f


BIND_TARGETS = {'rightitem': 'rightItem', 'leftitem': 'leftItem', 'body': 'body', 'rightarm': 'rightArm', 'leftarm': 'leftArm'}


def binding_target(expr, slot='main_hand'):
    """The bone a Bedrock binding expression picks (the few forms used here)."""
    e = expr.replace(' ', '').lower()
    if 'item_slot_to_bone_name' in e:
        return 'rightItem' if slot == 'main_hand' else 'leftItem'
    if '?' in e:  # context.item_slot=='off_hand'?'body':'rightitem'
        cond, rest = e.split('?', 1)
        a, b = rest.split(':', 1)
        hit = ("'off_hand'" in cond) == (slot == 'off_hand')
        e = a if hit else b
    return BIND_TARGETS.get(e.strip("'\""), 'rightItem')


def geo_polys(geo, rot, pos, hidden=(), tex_index=0, slot='main_hand'):
    """Polygons of a Bedrock geometry (poly_mesh + cubes) posed with Bedrock rotations / positions, on a player in the
    PLAYER_PIVOTS / body skeleton. A bound group goes on its target bone with its (0, 24, 0) at that bone's pivot."""
    parents, pivots, rest = {}, {}, {}
    for n, (par, piv) in list(PLAYER_PIVOTS.items()) + [('body', (None, (0, 24, 0)))]:
        parents[n] = par if n != 'body' else None
        pivots[n] = list(piv)
    if 'rightArm' in parents:
        parents['rightArm'] = parents['leftArm'] = 'body'
    shift = {}
    names = {b['name'] for b in geo['bones']}
    for b in geo['bones']:
        parents[b['name']] = b.get('parent')
        pivots[b['name']] = [-b['pivot'][0], b['pivot'][1], b['pivot'][2]]
        if b.get('rotation'):
            rest[b['name']] = b['rotation']
        if b.get('binding'):
            tgt = binding_target(b['binding'], slot)
            parents[b['name']] = tgt
            shift[b['name']] = np.array(pivots[tgt], float) - np.array([0.0, 24.0, 0.0])
    for b in geo['bones']:  # children of a bound group are moved with it
        n = b['name']
        while n and n not in shift:
            n = parents.get(n) if parents.get(n) in names else None
        if n and b['name'] not in shift:
            shift[b['name']] = shift[n]
    for n, sft in shift.items():
        pivots[n] = list(np.array(pivots[n], float) + sft)
    W, H = geo['description']['texture_width'], geo['description']['texture_height']
    hidden_all = set()
    for b in geo['bones']:  # a hidden bone hides its children too (scale 0)
        n = b['name']
        while n:
            if n in hidden or (n in pos and False):
                hidden_all.add(b['name'])
            n = parents.get(n)
    out = []
    for b in geo['bones']:
        if b['name'] in hidden_all:
            continue
        T0 = world_fn(b['name'], parents, pivots, rest, rot, pos)
        sft = shift.get(b['name'], np.zeros(3))
        T = (lambda p, T0=T0, sft=sft: T0(p + sft))
        pm = b.get('poly_mesh')
        if pm:
            P = np.array(pm['positions'], float) * [-1, 1, 1]
            UV = np.array(pm['uvs'], float)
            for poly in pm['polys']:
                uniq = []
                for pt in poly:
                    if tuple(pt) not in uniq:
                        uniq.append(tuple(pt))
                out.append((T(P[[p[0] for p in uniq]]), np.array([[UV[p[2]][0] * W, (1 - UV[p[2]][1]) * H] for p in uniq]), tex_index))
        for c in b.get('cubes', []):
            o, s = np.array(c['origin'], float), np.array(c['size'], float)
            inf = c.get('inflate', 0)
            f = np.array([-(o[0] + s[0]), o[1], o[2]]) - inf
            to = f + s + 2 * inf
            cR = np.eye(3)
            cp = np.zeros(3)
            if c.get('rotation'):
                cR = VR.bedrock_matrix(c['rotation'])
                cp = np.array([-c['pivot'][0], c['pivot'][1], c['pivot'][2]], float)
            for name, corners in bb.CUBE_FACES.items():
                uv = c['uv'].get(name) if isinstance(c.get('uv'), dict) else None
                if uv is None:
                    continue
                (u, v), (w, h) = uv['uv'], uv['uv_size']
                pts = np.array(corners(f, to), float)
                pts = (pts - cp) @ cR.T + cp
                out.append((T(pts), np.array([[u, v], [u + w, v], [u + w, v + h], [u, v + h]], float), tex_index))
    return out


def first_person_image(polys, textures, size=(640, 360), bg=(110, 150, 200, 255), frame=True):
    """Perspective render from the first-person camera (see CAMERA)."""
    t = math.tan(math.radians(VFOV / 2))
    out = []
    for pts, uv, ti in polys:
        c = pts - CAMERA
        z = c[:, 2]
        if (z < 0.6).any():
            continue  # behind / too close to the camera
        x = -c[:, 0] / z
        y = c[:, 1] / z
        out.append((np.stack([x, y, z], 1), uv, ti))
    W, H = size
    S = max(W, H)
    half = t * ASPECT
    if not out:
        img = Image.new('RGBA', (S, S), bg)
    else:
        img = bb.render(out, textures, np.eye(3), size=S, pad=0.0, bg=bg, fit=(np.array([-half, -half, 0]), np.array([half, half, 0])))
    top = (S - H) // 2
    img = img.crop((0, top, W, top + H))
    if frame:
        ImageDraw.Draw(img).rectangle((0, 0, W - 1, H - 1), outline=(40, 40, 40, 255))
    return img


def guide_pose():
    rot = {k: v['rotation'] for k, v in GUIDE.items() if 'rotation' in v}
    pos = {k: v['position'] for k, v in GUIDE.items() if 'position' in v}
    return rot, pos


# ---------------------------------------------------------------- writing the rigs (.bbmodel, Bedrock entity format)

def content_elements(content, tex_index, name):
    """build_hrt.Content -> bbmodel elements in Blockbench space (meshes baked, cubes moved)."""
    out = []
    for e in content.elements:
        if e.get('type') == 'mesh':
            R = bb.mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
            o = np.array(e.get('origin', [0, 0, 0]), float)
            verts = {k: [round(float(x), 5) for x in content.M @ (R @ np.array(v, float) + o) + content.t]
                     for k, v in e['vertices'].items()}
            faces = {}
            for fk, f in e['faces'].items():
                nf = {'uv': {k: list(v) for k, v in f['uv'].items()}, 'vertices': list(f['vertices'])}
                if f.get('texture') is not None:
                    nf['texture'] = tex_index
                faces[fk] = nf
            out.append({'name': name, 'color': 0, 'origin': [0, 0, 0], 'rotation': [0, 0, 0], 'export': True, 'shading': 'smooth',
                        'scope': 0, 'visibility': True, 'locked': False, 'render_order': 'default', 'allow_mirror_modeling': True,
                        'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': VR.uid()})
        else:
            assert np.allclose(content.M, np.eye(3)), 'cubes can only be moved'
            t = content.t
            c = {k: v for k, v in e.items() if k not in ('uuid', 'faces')}
            c['from'] = [round(float(a + b), 5) for a, b in zip(e['from'], t)]
            c['to'] = [round(float(a + b), 5) for a, b in zip(e['to'], t)]
            c['origin'] = [round(float(a + b), 5) for a, b in zip(e.get('origin', [0, 0, 0]), t)]
            c['faces'] = {fk: dict(f, texture=tex_index if f.get('texture') is not None else None) for fk, f in e['faces'].items()}
            c.update({'name': name, 'type': 'cube', 'uuid': VR.uid(), 'box_uv': False})
            out.append(c)
    return out


def guide_png(rgb):
    img = Image.new('RGBA', (4, 4), rgb + (255,))
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


def _bb_values(channel, v):
    """Bedrock -> Blockbench keyframe values (the reverse of violin_rig.to_bedrock)."""
    if channel == 'rotation':
        return [-v[0], -v[1], v[2]]
    if channel == 'position':
        return [-v[0], v[1], v[2]]
    return list(v)


def write_rig(key, bones, item_tex, animations, force=False):
    """bones: [{'name', 'parent', 'pivot' (Blockbench), 'rotation' (Bedrock rest), 'content' (Content) or None}]
    item_tex: {'name', 'png', 'w', 'h', 'uvw', 'uvh'}
    animations: {name: {'loop': 'loop'|'hold', 'length', 'keys': {bone: {channel: {time: Bedrock xyz}}}}}"""
    path = RIGS[key]
    if os.path.exists(path) and not force:
        return False
    _, skin = VR.skin_png()
    textures = [VR.tex_entry(item_tex['name'], item_tex['png'], item_tex['w'], item_tex['h'], item_tex['uvw'], item_tex['uvh'], 0),
                VR.tex_entry('player_arm.png', skin, 64, 64, 64, 64, 1),
                VR.tex_entry('camera_guide.png', guide_png((60, 230, 90)), 4, 4, 4, 4, 2)]
    groups, nodes, elements = {}, {}, []
    allb = [{'name': n, 'parent': p, 'pivot': piv, 'rotation': None, 'content': None} for n, (p, piv) in PLAYER_PIVOTS.items()]
    allb += [b for b in bones if b['name'] not in PLAYER_PIVOTS]
    allb.append({'name': 'camera_guide', 'parent': None, 'pivot': tuple(CAMERA), 'rotation': None, 'content': None})
    for b in allb:
        r = b.get('rotation') or [0, 0, 0]
        g = VR.group(b['name'], b['pivot'], (-r[0], -r[1], r[2]))
        groups[b['name']] = g
        nodes[b['name']] = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
    roots = []
    for b in allb:
        node = nodes[b['name']]
        if b.get('content') is not None:
            for e in content_elements(b['content'], 0, b['name'] + '_model'):
                elements.append(e)
                node['children'].append(e['uuid'])
        (nodes[b['parent']]['children'] if b['parent'] else roots).append(node)
    # player arms (only to see the hand in Blockbench; the game does not draw them while an item is held)
    # (the right arm only: the game does not pose the left arm in first person, it stays beside the camera)
    for arm, f, t, uv in (('rightArm', (4, 12, -2), (8, 24, 2), (40, 16)),):
        c = VR.cube_element('guide_' + arm, (f, t, uv), PLAYER_PIVOTS[arm][1])
        for fc in c['faces'].values():
            fc['texture'] = 1
        elements.append(c)
        nodes[arm]['children'].insert(0, c['uuid'])
    # camera: a small cube at the eye and a frame 24 px ahead = the edges of the screen (16:9, field of view 60)
    D = 24.0
    hh = D * math.tan(math.radians(VFOV / 2))
    hw = hh * ASPECT
    cy, w = CAMERA[1], 0.25
    bars = [((-0.4, cy - 0.4, -0.4), (0.4, cy + 0.4, 0.4)),
            ((-hw, cy + hh, D), (hw, cy + hh + w, D + w)), ((-hw, cy - hh - w, D), (hw, cy - hh, D + w)),
            ((-hw - w, cy - hh, D), (-hw, cy + hh, D + w)), ((hw, cy - hh, D), (hw + w, cy + hh, D + w))]
    for i, (f, t) in enumerate(bars):
        c = VR.cube_element('camera' if i == 0 else 'screen_edge', (f, t, (0, 0)), tuple(CAMERA))
        for fc in c['faces'].values():
            fc['uv'], fc['texture'] = [0, 0, 4, 4], 2
        elements.append(c)
        nodes['camera_guide']['children'].append(c['uuid'])

    anims = []
    for name, a in animations.items():
        animators = {}
        keys = {b: dict(ch) for b, ch in GUIDE.items()}  # the game's first-person pose of the player bones
        keys = {b: {c: {0.0: v} for c, v in ch.items()} for b, ch in keys.items()}
        for b, chans in a['keys'].items():
            keys.setdefault(b, {}).update(chans)
        for b, chans in keys.items():
            an = animators.setdefault(groups[b]['uuid'], {'name': b, 'type': 'bone', 'rotation_global': False,
                                                         'quaternion_interpolation': False, 'keyframes': []})
            for ch, frames in chans.items():
                for t, v in sorted(frames.items()):
                    v = _bb_values(ch, v)
                    an['keyframes'].append({'channel': ch, 'data_points': [{'x': str(v[0]), 'y': str(v[1]), 'z': str(v[2])}],
                                            'uuid': VR.uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        anims.append({'uuid': VR.uid(), 'name': name, 'loop': a['loop'], 'override': False, 'length': a['length'],
                      'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'anim_time_update': '',
                      'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})
    model = {
        'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
        'name': key + '_first_person', 'model_identifier': key + '_first_person', 'visible_box': [4, 4, 1.5],
        'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'entity',
        'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': {'width': item_tex['uvw'], 'height': item_tex['uvh']},
        'elements': elements, 'groups': list(groups.values()), 'outliner': roots, 'textures': textures,
        'animations': anims, 'animation_variable_placeholders': ''}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(model, f, ensure_ascii=False)
    print('wrote', path, os.path.getsize(path), 'bytes')
    return True


# ---------------------------------------------------------------- reading the rigs back

def read_animations(key):
    """{name: Bedrock animation entry} of a first-person rig, without the player-bone (guide) keys."""
    m = json.load(open(RIGS[key], encoding='utf-8'))
    out = {}
    for a in m.get('animations', []):
        bones = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone' or an.get('name') in GUIDE_BONES:
                continue
            chans = {}
            for k in an.get('keyframes', []):
                dps = [VR.to_bedrock(k['channel'], dp) for dp in k['data_points'][:2]]
                chans.setdefault(k['channel'], []).append((float(k['time']), dps[0], dps[-1], k.get('interpolation', 'linear')))
            if chans:
                bones[an['name']] = chans
        anim = {'loop': a.get('loop', 'once'), 'length': float(a.get('length', 0) or 0), 'bones': bones}
        out[a['name']] = VR.animation_json(anim, override=False)
    return out


def _sample(ch, t):
    """A Bedrock animation channel (constant, list or {time: frame}) at time t, linear."""
    if isinstance(ch, (int, float)):
        return [float(ch)] * 3
    if isinstance(ch, list):
        return [float(x) for x in ch]

    def pp(v, w):
        if isinstance(v, dict):
            v = v.get(w, v.get('post'))
        return [float(x) for x in (v if isinstance(v, list) else [v] * 3)]
    ks = sorted((float(k), pp(v, 'pre'), pp(v, 'post')) for k, v in ch.items())
    if t < ks[0][0]:
        return ks[0][1]
    for (t0, _, a), (t1, b, _) in zip(ks, ks[1:]):
        if t0 <= t < t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return [x + (y - x) * f for x, y in zip(a, b)]
    return ks[-1][2]


def game_view(key, anim_names, t=0.0, slot='main_hand'):
    """What the game shows in first person (estimate): RP geometry + the player's first-person pose + item animations."""
    RP = os.path.join(HRT, 'RP')
    geo = json.load(open(os.path.join(RP, 'models/entity', f'{key}.geo.json'), encoding='utf-8'))['minecraft:geometry'][0]
    tex = {'image': Image.open(os.path.join(RP, 'textures/attachables', f'{key}.png')).convert('RGBA'),
           'uvw': geo['description']['texture_width'], 'uvh': geo['description']['texture_height']}
    anims = {}
    for f in os.listdir(os.path.join(RP, 'animations')):
        anims.update(json.load(open(os.path.join(RP, 'animations', f), encoding='utf-8'))['animations'])
    rot, pos = guide_pose()
    hidden = []
    for n in anim_names:
        for bone, chans in anims[n]['bones'].items():
            for ch, v in chans.items():
                val = _sample(v, t)
                if ch == 'scale' and max(abs(x) for x in val) < 1e-6:
                    hidden.append(bone)
                elif ch == 'rotation':
                    rot[bone] = val
                elif ch == 'position':
                    pos[bone] = val
    return first_person_image(geo_polys(geo, rot, pos, hidden, slot=slot), [tex])


def blockbench_first_person(path, anim_name, t=0.0, size=(640, 360)):
    """Blockbench's own "Attachable First Person" preview of an item rig (js/formats/bedrock/attachable_preview.js):
    the model is placed at (-20, 21, 0) turned (-95, 45, 115) ZYX (bound root), camera at (0, 19, -40) looking at
    (0, 16, 0), focal length 18 (35 mm film, 16:9)."""
    import pose_preview as PP
    m = json.load(open(path, encoding='utf-8'))
    a = next(x for x in m['animations'] if x['name'] == anim_name)
    rot, pos = PP.keyed(a, t), PP.keyed(a, t, 'position')
    hidden = [b for b, v in PP.keyed(a, t, 'scale').items() if max(abs(x) for x in v) < 1e-6]
    polys, texs = PP.posed_polys(path, rot, pos, hidden=hidden)
    R = bb.rot_matrix(-95, 45, 115)
    off = np.array([-20.0, 21, 0])
    cam, tgt = np.array([0.0, 19, -40]), np.array([0.0, 16, 0])
    f = (tgt - cam) / np.linalg.norm(tgt - cam)
    right = np.cross(f, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, f)
    vfov = 2 * math.atan((35 / ASPECT) / 2 / 18)
    th = math.tan(vfov / 2)
    out = []
    for pts, uv, ti in polys:
        w = pts @ R.T + off - cam
        z = w @ f
        if (z < 0.6).any():
            continue
        out.append((np.stack([(w @ right) / z, (w @ up) / z, z], 1), uv, ti))
    W, H = size
    S = max(W, H)
    half = th * ASPECT
    img = bb.render(out, texs, np.eye(3), size=S, pad=0.0, bg=(70, 74, 82, 255),
                    fit=(np.array([-half, -half, 0]), np.array([half, half, 0]))) if out else Image.new('RGBA', (S, S), (70, 74, 82, 255))
    top = (S - H) // 2
    return img.crop((0, top, W, top + H))


if __name__ == '__main__':
    import build_hrt as B
    import item_rigs as IR
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview')
    shots = [('hrt_10', [B.FP_SWORD], 0, 'main_hand', 'H.R.T 10'),
             ('hrt_book', [B.FP_BOOK], 0, 'main_hand', 'Book (main hand)'),
             ('hrt_book', [B.FP_BOOK_OFF], 0, 'off_hand', 'Book (off hand)'),
             ('hrt_violin', [B.VIOLIN_FIRST_PERSON], 0, 'main_hand', 'Violin (holding)'),
             ('hrt_violin', [B.FP_VIOLIN_PLAY['loop']], 0.25, 'main_hand', 'Violin playing (loop 0.25)')]
    rows = []
    for key, names, t, slot, label in shots:
        g = game_view(key, names, t, slot)
        ImageDraw.Draw(g).text((6, 6), f'game, first person (estimate): {label}', fill=(255, 255, 255, 255))
        b = blockbench_first_person(IR.RIGS[key], names[0], t)
        ImageDraw.Draw(b).text((6, 6), f'Blockbench Attachable First Person: {os.path.basename(IR.RIGS[key])}', fill=(255, 255, 255, 255))
        row = Image.new('RGBA', (1290, 360), (0, 0, 0, 255))
        row.paste(g, (0, 0))
        row.paste(b, (650, 0))
        rows.append(row)
    full = Image.new('RGBA', (1290, 360 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 360 * i))
    full.save(os.path.join(out_dir, 'first_person.png'))
    print('ok', os.path.join(out_dir, 'first_person.png'))

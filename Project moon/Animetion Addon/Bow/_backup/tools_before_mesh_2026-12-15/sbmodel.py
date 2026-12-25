"""Sci-Fi Bow: model spec, texture atlas, Blockbench (.bbmodel) writer/reader, Bedrock geometry export and a small
flat-shaded preview renderer.

Spaces
- Everything here is in BLOCKBENCH space (x is mirrored compared with Bedrock files):
  Bedrock pivot/origin x = -Blockbench x, Bedrock rotation = (-x, -y, z) of the Blockbench rotation.
- Blockbench groups/cubes in Bedrock-format projects rotate in Euler ZYX order (matrix Rz.Ry.Rx).
- Inside a bound attachable group the hand point is (0, 24, 0) (same convention as H.R.T / loki, tested in game).

The bow is built in its HOLD rest pose: long axis = y, string at +z (behind the hand), belly/fins toward -z.
"""
import base64, io, json, math, os, random
import numpy as np
from PIL import Image, ImageDraw

HAND = np.array([0.0, 24.0, 0.0])

# ------------------------------------------------------------------ colours / atlas
# (r, g, b, a). a < 255 = glow under entity_emissive_alpha (less alpha = more glow; never 0).
COLORS = {
    'white':   (238, 242, 247, 255),
    'white2':  (204, 212, 222, 255),   # side/edge shade of the plates
    'grey':    (150, 160, 172, 255),
    'dark':    (34, 37, 44, 255),
    'dark2':   (58, 62, 72, 255),
    'blue':    (30, 110, 220, 255),
    'navy':    (28, 52, 140, 255),
    'cyan':    (120, 230, 255, 60),    # lights (glow)
    'crystal': (176, 222, 250, 110),   # tip crystals (soft glow)
    'crystal2': (140, 200, 245, 110),
    'string':  (40, 44, 52, 255),
    'bolt':    (150, 245, 255, 25),    # nocked bolt core (strong glow)
    'bolt2':   (70, 200, 255, 50),
}
SHADE = {'white': 'white2', 'crystal': 'crystal2', 'dark': 'dark2', 'bolt': 'bolt2'}
SW = 4          # swatch size (px)
ATLAS = 32      # atlas size (px)


def swatch_uv(key):
    keys = list(COLORS)
    i = keys.index(key)
    u, v = (i % (ATLAS // SW)) * SW, (i // (ATLAS // SW)) * SW
    return u + 1, v + 1, u + SW - 1, v + SW - 1   # inner 2x2 (no bleeding)


def atlas_png():
    img = Image.new('RGBA', (ATLAS, ATLAS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (k, c) in enumerate(COLORS.items()):
        u, v = (i % (ATLAS // SW)) * SW, (i // (ATLAS // SW)) * SW
        d.rectangle((u, v, u + SW - 1, v + SW - 1), fill=c)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


# ------------------------------------------------------------------ the model (spec)

class Spec:
    def __init__(self):
        self.meta = {}
        self.groups = []   # dict(name, parent, origin, rot, binding)
        self.cubes = []    # dict(group, name, from, to, color, inflate)

    def g(self, name, parent, origin, rot=(0, 0, 0), binding=''):
        self.groups.append({'name': name, 'parent': parent, 'origin': [float(x) for x in origin],
                            'rot': [float(x) for x in rot], 'binding': binding})
        return name

    def c(self, group, name, f, t, color, inflate=0.0):
        f, t = np.array(f, float), np.array(t, float)
        self.cubes.append({'group': group, 'name': name, 'from': list(np.minimum(f, t)), 'to': list(np.maximum(f, t)),
                           'color': color, 'inflate': inflate})


def rot_matrix(rx, ry, rz):
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


SEG_LEN = 3.3
SEG_ANG = [17, 11, 8, 6]          # incremental bend of each limb segment (deg)
TIP_ANG = -6
GRIP_HALF = 2.5
FIN = [(3.4, 2.2), (4.2, 2.8), (4.0, 2.5), (3.2, 2.0)]   # (long fin, short fin) per segment
BOW_SCALE = 0.72                    # whole bow size (1.0 = the first draft, ~42 px tall)
PULL = 4.5                          # string pull at full draw (px)


def bow_spec(root_name='scifi_bow', root_origin=HAND, binding=''):
    """All bow parts, each its own group. Coordinates relative to the grip at root_origin."""
    S = Spec()
    O = np.array(root_origin, float)
    P = lambda x, y, z: list(O + np.array([x, y, z], float))
    root = S.g(root_name, None, O, binding=binding)
    body = S.g('bow_body', root, O)

    grip = S.g('grip', body, P(0, 0, 0))
    S.c(grip, 'grip_core', P(-0.6, -GRIP_HALF, -0.7), P(0.6, GRIP_HALF, 0.7), 'dark')
    S.c(grip, 'grip_wrap', P(-0.75, -1.3, 0.4), P(0.75, 1.3, 1.2), 'grey')
    gp = S.g('grip_plate', grip, P(0, 0, -1))
    S.c(gp, 'grip_plate', P(-0.85, -1.9, -1.8), P(0.85, 1.9, -0.6), 'white')
    S.c(gp, 'grip_block', P(-0.95, -0.9, -2.3), P(0.95, 0.9, -1.4), 'blue')
    gl = S.g('grip_light', gp, P(0, 0, -1.9))
    S.c(gl, 'grip_light', P(-1.0, -0.35, -2.1), P(1.0, 0.35, -1.6), 'cyan')

    tips = {}
    for side, sgn in (('up', 1), ('dn', -1)):
        limb = S.g(f'limb_{side}', body, P(0, sgn * GRIP_HALF, 0))
        parent = limb
        y = GRIP_HALF
        for i in range(4):
            L = SEG_LEN
            y0, y1 = sgn * y, sgn * (y + L)
            seg = S.g(f'seg_{side}_{i + 1}', parent, P(0, y0, 0), (sgn * SEG_ANG[i], 0, 0))
            S.c(seg, 'core', P(-0.5, y0, -0.55), P(0.5, y1 + sgn * 0.25, 0.55), 'dark')
            S.c(seg, 'stripe', P(-0.55, y0 + sgn * 0.5, -0.15), P(0.55, y1 - sgn * 0.5, 0.15), 'blue' if i % 2 == 0 else 'navy')
            pl = S.g(f'plate_{side}_{i + 1}', seg, P(0, (y0 + y1) / 2, -0.6))
            S.c(pl, 'plate', P(-0.8, y0 + sgn * 0.3, -1.7), P(0.8, y1 - sgn * 0.2, -0.35), 'white')
            if i in (1, 2):
                S.c(pl, 'accent', P(-0.9, y0 + sgn * 0.4, -1.3), P(0.9, y0 + sgn * 1.2, -0.45), 'blue')
            # two swept fins (pointing to the tip and away from the string)
            lf, sf = FIN[i]
            fa = S.g(f'fin_{side}_{i + 1}a', pl, P(0, y1 - sgn * 0.5, -1.3), (-sgn * 34, 0, 0))
            S.c(fa, 'fin', P(-0.3, y1 - sgn * 0.5, -1.9), P(0.3, y1 - sgn * 0.5 + sgn * lf, -0.9), 'white')
            S.c(fa, 'fin_edge', P(-0.32, y1 - sgn * 0.5 + sgn * lf * 0.55, -2.0), P(0.32, y1 - sgn * 0.5 + sgn * lf * 0.62, -1.7), 'navy')
            fb = S.g(f'fin_{side}_{i + 1}b', pl, P(0, y0 + sgn * 1.4, -1.3), (-sgn * 58, 0, 0))
            S.c(fb, 'fin', P(-0.25, y0 + sgn * 1.4, -1.7), P(0.25, y0 + sgn * 1.4 + sgn * sf, -0.95), 'white2')
            li = S.g(f'light_{side}_{i + 1}', pl, P(0, y0 + sgn * 1.0, -1.0))
            S.c(li, 'light', P(-0.9, y0 + sgn * 0.75, -1.25), P(0.9, y0 + sgn * 1.35, -0.75), 'cyan')
            parent = seg
            y += L
        yT = sgn * y
        tip = S.g(f'tip_{side}', parent, P(0, yT, 0), (sgn * TIP_ANG, 0, 0))
        S.c(tip, 'nock', P(-0.6, yT, -0.5), P(0.6, yT + sgn * 1.3, 0.9), 'blue')
        tb = S.g(f'tip_blade_{side}', tip, P(0, yT, -0.9), (-sgn * 30, 0, 0))
        S.c(tb, 'blade', P(-0.4, yT, -1.5), P(0.4, yT + sgn * 3.4, -0.5), 'white')
        cr = S.g(f'crystal_{side}', tip, P(0, yT + sgn * 1.0, -0.9), (-sgn * 22, 0, 0))
        S.c(cr, 'crystal', P(-0.35, yT + sgn * 1.0, -1.35), P(0.35, yT + sgn * 6.2, -0.45), 'crystal')
        S.c(cr, 'crystal_tip', P(-0.22, yT + sgn * 6.2, -1.15), P(0.22, yT + sgn * 7.8, -0.65), 'crystal')
        tips[side] = (tip, P(0, yT + sgn * 0.65, 0.2))   # nock point in tip-local rest space

    # shrink everything about the grip
    for g in S.groups:
        g['origin'] = list(O + (np.array(g['origin']) - O) * BOW_SCALE)
    for c in S.cubes:
        c['from'] = list(O + (np.array(c['from']) - O) * BOW_SCALE)
        c['to'] = list(O + (np.array(c['to']) - O) * BOW_SCALE)
    for k in tips:
        tips[k] = (tips[k][0], list(O + (np.array(tips[k][1]) - O) * BOW_SCALE))

    # where the nock points really are (after the limb bends) -> straight string halves
    W = world_transforms(S)
    nu = W[tips['up'][0]](np.array(tips['up'][1]))
    nd = W[tips['dn'][0]](np.array(tips['dn'][1]))
    Z = (nu[2] + nd[2]) / 2
    mid = np.array([O[0], (nu[1] + nd[1]) / 2, Z])
    st = S.g('string', root, mid)
    su = S.g('string_up', st, [O[0], nu[1], Z])
    S.c(su, 'string', [O[0] - 0.1, mid[1], Z - 0.1], [O[0] + 0.1, nu[1], Z + 0.1], 'string')
    sd = S.g('string_dn', st, [O[0], nd[1], Z])
    S.c(sd, 'string', [O[0] - 0.1, nd[1], Z - 0.1], [O[0] + 0.1, mid[1], Z + 0.1], 'string')
    nb = S.g('nock_bolt', root, mid)
    S.c(nb, 'bolt_core', [O[0] - 0.25, mid[1] - 0.25, Z - 11.0], [O[0] + 0.25, mid[1] + 0.25, Z + 0.3], 'bolt')
    S.c(nb, 'bolt_glow', [O[0] - 0.45, mid[1] - 0.45, Z - 10.0], [O[0] + 0.45, mid[1] + 0.45, Z - 1.0], 'bolt2')
    S.meta = {'string_z': Z - O[2], 'string_half': nu[1] - mid[1], 'mid': list(mid)}
    return S


# ------------------------------------------------------------------ transforms / preview

def world_transforms(S, rot=None, pos=None, scale=None):
    """{group: f(p)} in Blockbench space. rot/pos/scale = animation values per group (BEDROCK values, as in the
    game files: rotation added to the rest rotation as Bedrock Euler, position (-x, y, z) in Blockbench)."""
    rot, pos, scale = rot or {}, pos or {}, scale or {}
    by = {g['name']: g for g in S.groups}
    cache = {}

    def f_of(name):
        if name in cache:
            return cache[name]
        g = by[name]
        o = np.array(g['origin'])
        r_bb = np.array(g['rot'])
        if name in rot:
            a = rot[name]
            r_bb = r_bb + np.array([-a[0], -a[1], a[2]])
        R = rot_matrix(*r_bb)
        q = pos.get(name)
        off = np.array([-q[0], q[1], q[2]]) if q is not None else np.zeros(3)
        s = np.array(scale.get(name, [1, 1, 1]), float)
        parent = f_of(g['parent']) if g['parent'] else (lambda p: p)

        def f(p, o=o, R=R, off=off, s=s, parent=parent):
            return parent(((p - o) * s) @ R.T + o + off)
        cache[name] = f
        return f
    for g in S.groups:
        f_of(g['name'])
    return cache


FACES = {  # name: (axis, side, corner order)
    'north': lambda f, t: [(f[0], f[1], f[2]), (t[0], f[1], f[2]), (t[0], t[1], f[2]), (f[0], t[1], f[2])],
    'south': lambda f, t: [(f[0], f[1], t[2]), (t[0], f[1], t[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    'east': lambda f, t: [(t[0], f[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (t[0], f[1], t[2])],
    'west': lambda f, t: [(f[0], f[1], f[2]), (f[0], t[1], f[2]), (f[0], t[1], t[2]), (f[0], f[1], t[2])],
    'up': lambda f, t: [(f[0], t[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    'down': lambda f, t: [(f[0], f[1], f[2]), (t[0], f[1], f[2]), (t[0], f[1], t[2]), (f[0], f[1], t[2])],
}


def face_color(cube_color, face):
    k = cube_color
    if face not in ('east', 'west') and k in SHADE:
        k = SHADE[k]
    return k


def polys(S, W, extra=None, hidden=()):
    out = []
    for c in S.cubes:
        if c['group'] in hidden:
            continue
        f = np.array(c['from']) - c['inflate']
        t = np.array(c['to']) + c['inflate']
        for fn, corners in FACES.items():
            pts = np.array([W[c['group']](np.array(p)) for p in corners(f, t)])
            out.append((pts, COLORS[face_color(c['color'], fn)]))
    return out + (extra or [])


def render(polys_, view, size=(600, 600), bg=(245, 247, 250), scale=None, center=None, light=True):
    """Orthographic render. view: 3x3 (rows = screen x, screen y(up), depth toward viewer)."""
    V = np.array(view, float)
    P = [(pts @ V.T, col) for pts, col in polys_]
    if not P:
        return Image.new('RGB', size, bg)
    allp = np.concatenate([p for p, _ in P])
    lo, hi = allp.min(0), allp.max(0)
    W, H = size
    if scale is None:
        scale = 0.9 * min(W / max(hi[0] - lo[0], 1e-6), H / max(hi[1] - lo[1], 1e-6))
    if center is None:
        center = (lo + hi) / 2
    img = Image.new('RGB', size, bg)
    d = ImageDraw.Draw(img)
    P.sort(key=lambda x: x[0][:, 2].mean())
    for pts, col in P:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        k = 1.0
        if light and np.linalg.norm(n) > 1e-9:
            k = 0.65 + 0.35 * abs(n[2]) / np.linalg.norm(n)
        rgb = col[:3]
        if col[3] < 255:   # glow: keep it bright
            k = 1.0
        c = tuple(int(min(255, v * k)) for v in rgb)
        xy = [((p[0] - center[0]) * scale + W / 2, H / 2 - (p[1] - center[1]) * scale) for p in pts]
        d.polygon(xy, fill=c, outline=tuple(int(v * 0.8) for v in c))
    return img


VIEW_SIDE = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]        # looking from -x toward +x (string on the right)
VIEW_SIDE_R = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
VIEW_FRONT = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]      # looking at the player's face (player faces -z)
VIEW_34 = None


def view_yaw(yaw_deg, pitch_deg=10):
    """A camera orbiting the model: yaw 0 = in front of a player (looking toward +z)."""
    a, b = math.radians(yaw_deg), math.radians(pitch_deg)
    R = rot_matrix(0, yaw_deg, 0)
    base = np.array(VIEW_FRONT, float)
    V = base @ R.T
    Rp = rot_matrix(pitch_deg, 0, 0)
    return Rp @ V


# ------------------------------------------------------------------ Blockbench file

def uid():
    h = ''.join(random.choice('0123456789abcdef') for _ in range(32))
    return f'{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}'


def bb_group(g):
    return {'name': g['name'], 'uuid': uid(), 'export': True, 'locked': False, 'scope': 0, 'selected': False,
            'visibility': True, 'origin': [round(x, 4) for x in g['origin']], 'rotation': [round(x, 4) for x in g['rot']],
            'bedrock_binding': g.get('binding', ''), 'color': 0, 'children': [], 'reset': False, 'shade': True,
            'mirror_uv': False, 'autouv': 0, 'isOpen': True, 'primary_selected': False}


def bb_cube(c, tex_index, uv_for):
    faces = {}
    for fn in FACES:
        faces[fn] = {'uv': list(uv_for(c, fn)), 'texture': tex_index}
    return {'name': c['name'], 'box_uv': False, 'render_order': 'default', 'locked': False, 'export': True, 'scope': 0,
            'allow_mirror_modeling': True, 'autouv': 0, 'color': 0, 'origin': [round(x, 4) for x in c.get('pivot', c['from'])],
            'rotation': [0, 0, 0], 'type': 'cube', 'uuid': uid(), 'inflate': c['inflate'],
            'from': [round(x, 4) for x in c['from']], 'to': [round(x, 4) for x in c['to']], 'faces': faces}


def atlas_uv(c, fn):
    u1, v1, u2, v2 = swatch_uv(face_color(c['color'], fn))
    if fn in ('up', 'down'):
        return [u2, v2, u1, v1]
    return [u1, v1, u2, v2]


def tex_entry(name, png, w, h, tid):
    return {'name': name, 'path': '', 'folder': '', 'namespace': '', 'id': str(tid), 'group': '', 'scope': 0,
            'width': w, 'height': h, 'uv_width': w, 'uv_height': h, 'particle': False, 'use_as_default': False,
            'layers_enabled': False, 'sync_to_project': '', 'file_format': 'png', 'render_mode': 'default',
            'render_sides': 'auto', 'wrap_mode': 'limited', 'pbr_channel': 'color', 'fps': 7, 'force_translucent': False,
            'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False,
            'is_texture_slot': False, 'slot_textures': [], 'visible': True, 'internal': True, 'saved': False, 'uuid': uid(),
            'source': 'data:image/png;base64,' + base64.b64encode(png).decode()}


def bb_value(channel, v):
    """Bedrock animation value -> Blockbench keyframe value (rotation -x,-y,z; position -x,y,z)."""
    if channel == 'rotation':
        return [-v[0], -v[1], v[2]]
    if channel == 'position':
        return [-v[0], v[1], v[2]]
    return list(v)


def write_bbmodel(path, name, specs, textures, animations, mode='entity', extra_cubes=None):
    """specs: list of (Spec, tex_index, uv_for). textures: list of (name, png, w, h).
    animations: {name: {'loop': 'loop'|'once'|'hold', 'length': s, 'keys': {group: {channel: {time: Bedrock xyz}}}}}"""
    groups, elements, by_name, outliner = {}, [], {}, []
    for S, tex_index, uv_for in specs:
        for g in S.groups:
            bg = bb_group(g)
            groups[g['name']] = bg
            node = {'uuid': bg['uuid'], 'isOpen': True, 'children': []}
            by_name[g['name']] = node
            if g['parent']:
                by_name[g['parent']]['children'].append(node)
            else:
                outliner.append(node)
        for c in S.cubes:
            e = bb_cube(c, tex_index, uv_for)
            elements.append(e)
            by_name[c['group']]['children'].append(e['uuid'])
    anims = []
    for aname, a in animations.items():
        animators = {}
        for b, chans in a['keys'].items():
            an = animators.setdefault(groups[b]['uuid'], {'name': b, 'type': 'bone', 'rotation_global': False,
                                                         'quaternion_interpolation': False, 'keyframes': []})
            for ch, frames in chans.items():
                for t, v in sorted(frames.items()):
                    v = bb_value(ch, v)
                    an['keyframes'].append({'channel': ch, 'data_points': [{'x': str(round(v[0], 4)), 'y': str(round(v[1], 4)), 'z': str(round(v[2], 4))}],
                                            'uuid': uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        anims.append({'uuid': uid(), 'name': aname, 'loop': a['loop'], 'override': False, 'length': a['length'],
                      'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'anim_time_update': '',
                      'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})
    tex = [tex_entry(n, png, w, h, i) for i, (n, png, w, h) in enumerate(textures)]
    model = {'meta': {'format_version': '4.10', 'model_format': 'bedrock', 'box_uv': False},
             'name': name, 'model_identifier': name, 'visible_box': [4, 4, 1.5],
             'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': mode,
             'timeline_setups': [], 'unhandled_root_fields': {},
             'resolution': {'width': textures[0][2], 'height': textures[0][3]},
             'elements': elements, 'groups': list(groups.values()), 'outliner': outliner, 'textures': tex,
             'animations': anims, 'animation_variable_placeholders': ''}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(model, f, ensure_ascii=False, indent=1)


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def read_bbmodel(path):
    """-> {'groups': [..], 'cubes': [..] (with face uvs + texture index), 'textures': [...], 'animations': {...}}
    Animations come back as BEDROCK values: {name: {'loop', 'length', 'keys': {group: {channel: [(t, xyz, interp)]}}}}"""
    m = json.load(open(path, encoding='utf-8'))
    gby = {g['uuid']: g for g in m.get('groups', [])}
    eby = {e['uuid']: e for e in m.get('elements', [])}
    groups, cubes = [], []

    def walk(children, parent):
        for ch in children:
            if isinstance(ch, str):
                e = eby.get(ch)
                if e and e.get('type', 'cube') == 'cube' and e.get('export', True) is not False and parent:
                    cubes.append({'group': parent, 'name': e['name'], 'from': e['from'], 'to': e['to'],
                                  'inflate': e.get('inflate', 0) or 0, 'origin': e.get('origin', [0, 0, 0]),
                                  'rotation': e.get('rotation', [0, 0, 0]), 'faces': e['faces']})
                continue
            g = gby.get(ch['uuid'], ch)
            if g.get('export', True) is False:
                continue
            groups.append({'name': g['name'], 'parent': parent, 'origin': g.get('origin', [0, 0, 0]),
                           'rot': g.get('rotation', [0, 0, 0]), 'binding': (g.get('bedrock_binding') or '').strip()})
            walk(ch.get('children', []), g['name'])
    walk(m['outliner'], None)
    anims = {}
    for a in m.get('animations', []):
        keys = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone':
                continue
            for k in an.get('keyframes', []):
                dp = k['data_points'][0]
                v = [_num(dp.get(ax, 0)) for ax in 'xyz']
                ch = k['channel']
                if ch == 'rotation':
                    v = [-v[0], -v[1], v[2]]
                elif ch == 'position':
                    v = [-v[0], v[1], v[2]]
                keys.setdefault(an['name'], {}).setdefault(ch, []).append((round(float(k['time']), 4), v, k.get('interpolation', 'linear')))
        for b in keys.values():
            for ch in b:
                b[ch].sort(key=lambda x: x[0])
        anims[a['name']] = {'loop': a.get('loop', 'once'), 'length': float(a.get('length', 0) or 0), 'keys': keys}
    return {'groups': groups, 'cubes': cubes, 'textures': m.get('textures', []), 'animations': anims,
            'resolution': m.get('resolution', {})}


def spec_from_read(r):
    """A Spec (groups + cubes with colours guessed from uv) from read_bbmodel output, for previews."""
    S = Spec()
    S.groups = [dict(g) for g in r['groups']]
    keys = list(COLORS)
    for c in r['cubes']:
        uv = c['faces'].get('east', c['faces'].get('north'))['uv']
        u, v = min(uv[0], uv[2]), min(uv[1], uv[3])
        if u >= ATLAS and v >= ATLAS:   # bow colours pasted at (32, 32) in the person rig texture
            u, v = u - ATLAS, v - ATLAS
        i = int(v // SW) * (ATLAS // SW) + int(u // SW)
        col = keys[i] if 0 <= i < len(keys) else 'grey'
        col = next((k for k, s in SHADE.items() if s == col), col)
        S.cubes.append({'group': c['group'], 'name': c['name'], 'from': c['from'], 'to': c['to'], 'color': col,
                        'inflate': c['inflate']})
    return S


def bedrock_bones(r, uv_size=None, rename_root=None):
    """read_bbmodel output -> Bedrock geometry bones (Blockbench's own Bedrock export rules)."""
    bones = []
    cubes_by = {}
    for c in r['cubes']:
        cubes_by.setdefault(c['group'], []).append(c)
    for g in r['groups']:
        o = g['origin']
        b = {'name': g['name']}
        if g['parent']:
            b['parent'] = g['parent']
        b['pivot'] = [round(-o[0], 4), round(o[1], 4), round(o[2], 4)]
        rr = g['rot']
        if any(abs(x) > 1e-6 for x in rr):
            b['rotation'] = [round(-rr[0], 4), round(-rr[1], 4), round(rr[2], 4)]
        if g.get('binding'):
            import re
            bind = g['binding']
            b['binding'] = f"'{bind}'" if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', bind) else bind
        cl = []
        for c in cubes_by.get(g['name'], []):
            f, t = c['from'], c['to']
            cube = {'origin': [round(-t[0], 4), round(f[1], 4), round(f[2], 4)],
                    'size': [round(t[0] - f[0], 4), round(t[1] - f[1], 4), round(t[2] - f[2], 4)], 'uv': {}}
            if c['inflate']:
                cube['inflate'] = c['inflate']
            cr = c.get('rotation') or [0, 0, 0]
            if any(abs(x) > 1e-6 for x in cr):
                co = c['origin']
                cube['pivot'] = [round(-co[0], 4), round(co[1], 4), round(co[2], 4)]
                cube['rotation'] = [round(-cr[0], 4), round(-cr[1], 4), round(cr[2], 4)]
            for fn, fd in c['faces'].items():
                if fd.get('texture') is None:
                    continue
                a, bb_, cc, dd = fd['uv']
                if fn in ('up', 'down'):
                    cube['uv'][fn] = {'uv': [cc, dd], 'uv_size': [a - cc, bb_ - dd]}
                else:
                    cube['uv'][fn] = {'uv': [a, bb_], 'uv_size': [cc - a, dd - bb_]}
            cl.append(cube)
        if cl:
            b['cubes'] = cl
        bones.append(b)
    return bones

"""Violin-playing rigs: Blockbench (Bedrock entity) projects with a person, the H.R.T violin under the chin and the bow
in the right hand, plus three animations to edit: start (raise the violin), loop (bowing), end (put it down).

Two styles, both in the H.R.T addon (the user re-made both rigs on 6 Nov: violin in the left hand, bow in the right):
  normal  _source/hrt_violin_play.bbmodel       vanilla player bones (arms do not bend)
  bend    _source/hrt_violin_play_bend.bbmodel  the user's Epic Fight arms (PRightArm1/2, PLeftArm1/2: upper arm +
          forearm, elbows bend); in game drawn with the player's skin, vanilla arm cubes hidden
In game everything plays on the player (see build_hrt.violin_playing): violin + bow on the bones they sit on in the rig,
the animations replace the game's own movement on the bones they key (override_previous_animation), legs keep walking.

make_rig(style) writes a rig once (refuses to overwrite: after that it is the user's file, the master).
read_rig(style) reads it back for build_hrt.py: bones, props (any group holding meshes) in rest pose + animations.

Conventions (Bedrock entity format): Blockbench position = (-x, y, z), rotation = (-rx, -ry, rz) of the Bedrock value,
Euler order ZYX. Animation keyframes in the .bbmodel are Blockbench values too: Blockbench's Bedrock export turns them
into rotation (-x, -y, z), position (-x, y, z) (to_bedrock). make_rig() before 6 Nov wrongly wrote Bedrock values into them."""
import base64, io, json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb

HRT = r'E:\Project moon\Addon general\H.R.T'
TOOLS = os.path.dirname(os.path.abspath(__file__))
VIOLIN_SRC = os.path.join(HRT, '_source', 'pr_xop2.bbmodel')
START_LEN, LOOP_LEN, END_LEN = 0.6, 2.0, 0.6

STYLES = {
    'normal': {'path': os.path.join(HRT, '_source', 'hrt_violin_play.bbmodel'), 'prefix': 'animation.hrt.violin',
               'violin': 'violin_play', 'bow': 'bow_play', 'bow_parent': 'rightItem', 'name': 'hrt_violin_play'},
    'bend': {'path': os.path.join(HRT, '_source', 'hrt_violin_play_bend.bbmodel'), 'prefix': 'animation.hrt.violin_bend',
             'violin': 'violin_bend', 'bow': 'bow_bend', 'bow_parent': 'PRightArm2', 'name': 'hrt_violin_play_bend'},
}
PHASES = ('start', 'loop', 'end')
ITEM_BONES = ['violin_play', 'bow_play', 'violin_bend', 'bow_bend']
EF_ARMS = os.path.join(TOOLS, 'ef_arms.json')


def anim_name(style, phase):
    return f"{STYLES[style]['prefix']}_{phase}"


# ---------------------------------------------------------------- skeletons (Blockbench space, x = player's right)
# name: (parent, pivot, [cube (from, to, skin uv offset)])
VANILLA = {
    'root': (None, (0, 0, 0), []),
    'waist': ('root', (0, 12, 0), []),
    'body': ('waist', (0, 24, 0), [((-4, 12, -2), (4, 24, 2), (16, 16))]),
    'head': ('body', (0, 24, 0), [((-4, 24, -4), (4, 32, 4), (0, 0))]),
    'rightArm': ('body', (5, 22, 0), [((4, 12, -2), (8, 24, 2), (40, 16))]),
    'rightItem': ('rightArm', (6, 15, 1), []),
    'leftArm': ('body', (-5, 22, 0), [((-8, 12, -2), (-4, 24, 2), (32, 48))]),
    'leftItem': ('leftArm', (-6, 15, 1), []),
    'rightLeg': ('root', (1.9, 12, 0), [((-0.1, 0, -2), (3.9, 12, 2), (0, 16))]),
    'leftLeg': ('root', (-1.9, 12, 0), [((-3.9, 0, -2), (0.1, 12, 2), (16, 48))]),
}


def ef_skeleton():
    """Vanilla body / head / legs + the user's Epic Fight arms (parented to body, so vanilla arm animations do not move them)."""
    ef = json.load(open(EF_ARMS, encoding='utf-8'))
    sk = {k: v for k, v in VANILLA.items() if k not in ('rightArm', 'rightItem', 'leftArm', 'leftItem')}
    for b in ef['bones']:
        parent = {'PRightArm1': 'body', 'PLeftArm1': 'body'}.get(b['name'], b.get('parent'))
        p = b['pivot']
        sk[b['name']] = (parent, (-p[0], p[1], p[2]), [('bedrock', c) for c in b.get('cubes', [])])
    return sk


ARM_END = {'rightArm': np.array([6.0, 10.5, 0.0]), 'leftArm': np.array([-6.0, 10.5, 0.0]),      # vanilla fist
           'PRightArm2': np.array([5.51, 12.5, 0.0]), 'PLeftArm2': np.array([-5.5, 12.5, 0.0])}  # Epic Fight hand

# ---------------------------------------------------------------- pose
VIOLIN_END = np.array([-3.2, 24.6, -3.6])          # bottom end of the violin (chin rest), left of the chin
VIOLIN_DIR = np.array([-0.62, 0.16, -1.0])         # bottom -> scroll: forward, to the left, a little up
VIOLIN_UP = np.array([0.45, 1.0, 0.0])             # strings face up, tipped toward the player's right
NECK_AT = 0.40                                     # left hand holds the neck here (part of the length from the bottom)
BOW_AT = 0.27                                      # bow crosses the strings here (between bridge and fingerboard)
BOW_ABOVE = 1.6                                    # bow height above the strings
BOW_GRIP = 2.0                                     # fist this far up the bow from the frog end
BOW_FLIP = False                                   # True if the hair ends up above the stick
HEAD = [18, -22, 14]                               # Bedrock rotation: chin down, turned and tilted to the violin
# normal style: the right arm turns a little and the bow slides through the fist (a single-bone arm cannot move the
# bow straight). A = frog end on the strings, B = tip end.
STROKE_A, STROKE_B = 6, 10
SLIDE_A, SLIDE_B = 3.0, 7.0
# bend style: the hand really moves along the bow (elbow opens / closes), the wrist (bow_bend) keeps the bow straight
BEND_GRIP_FROM_STRINGS = 6.5                       # mid stroke: fist this far from where the bow crosses the strings
BEND_STROKE_A, BEND_STROKE_B = 2.5, 4.5            # fist moves this far toward / away from the violin
BEND_POLE = {'right': np.array([1.0, -1.0, 0.6]), 'left': np.array([-0.4, -1.0, 0.3])}  # elbows point down / out


def rot_from_to(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * (1 / (1 + c))


def axis_angle(k, deg):
    k = k / np.linalg.norm(k)
    a = math.radians(deg)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def bedrock_euler(M):
    """Blockbench-space rotation matrix -> Bedrock rotation (degrees), ZYX: M = Rz(c) Ry(b) Rx(a), Bedrock = (-a, -b, c)."""
    b = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    a = math.atan2(M[2, 1], M[2, 2])
    c = math.atan2(M[1, 0], M[0, 0])
    return [round(-math.degrees(a), 2), round(-math.degrees(b), 2), round(math.degrees(c), 2)]


def bedrock_matrix(r):
    return bb.rot_matrix(-r[0], -r[1], r[2])


def bedrock_pos(v):
    return [round(-float(v[0]), 3), round(float(v[1]), 3), round(float(v[2]), 3)]


def frame(x, y):
    """Orthonormal frame with first axis x and second axis close to y (columns)."""
    x = x / np.linalg.norm(x)
    y = y - x * np.dot(x, y)
    y = y / np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)], axis=1)


def source_parts():
    """Violin and bow meshes from the user's model (raw Blockbench space), with their own axes."""
    m = json.load(open(VIOLIN_SRC, encoding='utf-8'))
    groups, elements = {}, {e['uuid']: e for e in m['elements']}

    def walk(children, top):
        for c in children:
            if isinstance(c, str):
                groups.setdefault(top, []).append(elements[c])
            else:
                g = next((x for x in m.get('groups', []) if x['uuid'] == c['uuid']), c)
                walk(c.get('children', []), top or g['name'])
    walk(m['outliner'], None)
    tex = m['textures'][0]

    def world(e):
        R = bb.mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
        o = np.array(e.get('origin', [0, 0, 0]), float)
        return {k: R @ np.array(v, float) + o for k, v in e['vertices'].items()}

    parts = {}
    for name, key in (('violin', 'violin'), ('bow', 'bone2')):
        els = groups[key]
        pts = np.concatenate([np.array(list(world(e).values())) for e in els])
        c = pts.mean(0)
        w, vecs = np.linalg.eigh(np.cov((pts - c).T))
        axis = vecs[:, -1]
        proj = (pts - c) @ axis
        lo, hi = proj.min(), proj.max()
        if name == 'violin':
            if axis[1] < 0:  # bottom -> scroll points up in the source
                axis, proj, lo, hi = -axis, -proj, -hi, -lo
            normal = np.array([0.0, 0.0, -1.0])  # the strings face -z in the source
        else:
            n_lo, n_hi = (proj < lo + 0.15 * (hi - lo)).sum(), (proj > hi - 0.15 * (hi - lo)).sum()
            if n_hi > n_lo:  # the frog (handle) end has more geometry than the tip; axis: frog -> tip
                axis, proj, lo, hi = -axis, -proj, -hi, -lo
            normal = np.array([0.0, 0.0, 1.0])
        parts[name] = {'elements': els, 'world': world, 'axis': axis, 'normal': normal, 'start': c + axis * lo, 'length': hi - lo}
    return parts, tex


def idle_map():
    """How H.R.T shows the violin + bow normally held (right hand, arm at rest): raw source point -> Blockbench space.
    Same numbers as build_hrt.py: bone 'violin' rotation [0, 90, 0] (Bedrock) about the right-hand point."""
    import build_hrt as H
    _, violin, _, _ = H.violin_parts()
    Rb, P = bedrock_matrix([0, 90, 0]), np.array(H.RIGHT_HAND_BB, float)
    return Rb @ violin.M, Rb @ (violin.t - P) + P  # idle(p) = A p + b


def to_idle_key(Q, t, c, idle):
    """Animation rotation / position (Bedrock) for a prop group placed at Q p + t with pivot c, that puts it back where
    the normally held violin / bow is (its parent at rest)."""
    Ai, bi = idle
    A = Ai @ Q.T
    off = bi - A @ t - c + A @ c
    return bedrock_euler(A), bedrock_pos(off)


def violin_place(parts):
    V = parts['violin']
    d = VIOLIN_DIR / np.linalg.norm(VIOLIN_DIR)
    Fv = frame(d, VIOLIN_UP)
    Fs = frame(V['axis'], V['normal'])
    Qv = Fv @ Fs.T
    tv = VIOLIN_END - Qv @ V['start']
    return Qv, tv, d, Fv[:, 1], V['length']


def bow_world(parts, bow_dir, up, grip_at):
    """Bow placement (Q, t) with the fist point of the bow at grip_at, frog -> tip along bow_dir, hair under the stick."""
    B = parts['bow']
    p_raw = np.cross(B['normal'], B['axis'])
    Q = frame(bow_dir, up) @ frame(B['axis'], -p_raw if BOW_FLIP else p_raw).T
    t = grip_at - Q @ (B['start'] + B['axis'] * BOW_GRIP)
    return Q, t


def two_bone(S, E0, H0, T, pole):
    """Two-bone IK in Blockbench space: upper arm pivot S, elbow pivot E0, hand point H0 (rest) -> rotations so the hand
    reaches T with the elbow toward `pole`. Returns (R_upper, R_fore_local, hand position, elbow position)."""
    l1, l2 = np.linalg.norm(E0 - S), np.linalg.norm(H0 - E0)
    D = T - S
    d = min(max(np.linalg.norm(D), abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = D / np.linalg.norm(D)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    v = pole - u * np.dot(pole, u)
    v /= np.linalg.norm(v)
    E = S + u * a + v * h
    R1 = rot_from_to(E0 - S, E - S)
    Tn = S + u * d
    R2 = rot_from_to(H0 - E0, R1.T @ (Tn - E))  # in the upper arm's (rest) frame
    return R1, R2, Tn, E


def chain(S, E0, R1, R2):
    """Forearm-local rest point -> world, for the upper arm turned R1 about S and the forearm R2 about the elbow."""
    return lambda p: R1 @ (E0 + R2 @ (p - E0) - S) + S


def pose(style):
    parts, _ = source_parts()
    Qv, tv, d, up, L = violin_place(parts)
    C = VIOLIN_END + d * (BOW_AT * L) + up * BOW_ABOVE
    side = np.cross(d, up)
    side = side if side[0] > 0 else -side  # toward the player's right
    idle = idle_map()
    S = style
    keys = {}  # bone -> channel -> phase -> [(time, xyz)]

    def put(bone, channel, phase, seq):
        keys.setdefault(bone, {}).setdefault(channel, {})[phase] = seq

    loop_times = (0.0, LOOP_LEN / 2, LOOP_LEN)
    if style == 'normal':
        sk = VANILLA
        S_l, S_r = np.array(sk['leftArm'][1], float), np.array(sk['rightArm'][1], float)
        neck = VIOLIN_END + d * (NECK_AT * L) - up * 1.0
        left = bedrock_euler(rot_from_to(ARM_END['leftArm'] - S_l, neck - S_l))
        reach = np.linalg.norm(ARM_END['rightArm'] - S_r)
        s = max(np.roots([1, 2 * np.dot(C - S_r, side), np.dot(C - S_r, C - S_r) - reach ** 2]).real)
        H = C + side * s
        R_mid = rot_from_to(ARM_END['rightArm'] - S_r, H - S_r)
        bow_dir = (C - H) / np.linalg.norm(C - H)
        k = np.cross(H - S_r, bow_dir)
        toward = 1 if np.dot(axis_angle(k, 5) @ (H - S_r) - (H - S_r), bow_dir) > 0 else -1
        R_a, R_b = axis_angle(k, toward * STROKE_A) @ R_mid, axis_angle(k, -toward * STROKE_B) @ R_mid
        Qw, tw = bow_world(parts, bow_dir, up, H)
        Qb, tb = R_mid.T @ Qw, R_mid.T @ (tw - S_r) + S_r  # into the arm's rest frame
        axis_arm = R_mid.T @ bow_dir
        bow_a, bow_b = bedrock_pos(axis_arm * SLIDE_A), bedrock_pos(-axis_arm * SLIDE_B)
        right_a, right_b = bedrock_euler(R_a), bedrock_euler(R_b)
        props = {'violin_play': ('body', Qv, tv), 'bow_play': ('rightItem', Qb, tb)}
        pivots = {'violin_play': Qv @ parts['violin']['start'] + tv,
                  'bow_play': Qb @ (parts['bow']['start'] + parts['bow']['axis'] * BOW_GRIP) + tb}
        loop = {'head': {'rotation': [HEAD] * 3}, 'leftArm': {'rotation': [left] * 3},
                'rightArm': {'rotation': [right_a, right_b, right_a]}, 'bow_play': {'position': [bow_a, bow_b, bow_a]}}
        rest_rot = {'head': [0, 0, 0], 'leftArm': [0, 0, 0], 'rightArm': [0, 0, 0]}
        violin_idle = to_idle_key(Qv, tv, pivots['violin_play'], idle)
        bow_idle = to_idle_key(Qb, tb, pivots['bow_play'], idle)
        first = {'head': HEAD, 'leftArm': left, 'rightArm': right_a}
        prop_first = {'violin_play': ([0, 0, 0], [0, 0, 0]), 'bow_play': ([0, 0, 0], bow_a)}
        prop_idle = {'violin_play': violin_idle, 'bow_play': bow_idle}
    else:
        sk = ef_skeleton()
        piv = lambda n: np.array(sk[n][1], float)
        # left hand on the neck, elbow down
        neck = VIOLIN_END + d * (NECK_AT * L) - up * 1.0
        L1, L2, _, _ = two_bone(piv('PLeftArm1'), piv('PLeftArm2'), ARM_END['PLeftArm2'], neck, BEND_POLE['left'])
        left1, left2 = bedrock_euler(L1), bedrock_euler(L2)
        # right hand on the bow: grip on the line across the strings, moving along it
        H_mid = C + side * BEND_GRIP_FROM_STRINGS
        bow_dir = (C - H_mid) / np.linalg.norm(C - H_mid)
        Sr, Er, Hr = piv('PRightArm1'), piv('PRightArm2'), ARM_END['PRightArm2']
        sol = {}
        for nm, T in (('mid', H_mid), ('a', H_mid + bow_dir * BEND_STROKE_A), ('b', H_mid - bow_dir * BEND_STROKE_B)):
            sol[nm] = two_bone(Sr, Er, Hr, T, BEND_POLE['right'])
        R1m, R2m, Hm, _ = sol['mid']
        Wm = R1m @ R2m
        Qw, tw = bow_world(parts, bow_dir, up, Hm)
        # bow meshes in the forearm's rest frame (mid pose)
        inv = lambda w: Er + R2m.T @ (R1m.T @ (w - Sr) + Sr - Er)
        Qb = Wm.T @ Qw
        tb = inv(tw)
        grip_rest = Hr  # the bow group turns about the fist (a wrist)
        wrist = {nm: bedrock_euler((sol[nm][0] @ sol[nm][1]).T @ Wm) for nm in ('a', 'b')}
        ra1, ra2 = bedrock_euler(sol['a'][0]), bedrock_euler(sol['a'][1])
        rb1, rb2 = bedrock_euler(sol['b'][0]), bedrock_euler(sol['b'][1])
        props = {'violin_bend': ('body', Qv, tv), 'bow_bend': ('PRightArm2', Qb, tb)}
        pivots = {'violin_bend': Qv @ parts['violin']['start'] + tv, 'bow_bend': grip_rest}
        loop = {'head': {'rotation': [HEAD] * 3},
                'PLeftArm1': {'rotation': [left1] * 3}, 'PLeftArm2': {'rotation': [left2] * 3},
                'PRightArm1': {'rotation': [ra1, rb1, ra1]}, 'PRightArm2': {'rotation': [ra2, rb2, ra2]},
                'bow_bend': {'rotation': [wrist['a'], wrist['b'], wrist['a']]}}
        rest_rot = {b: [0, 0, 0] for b in ('head', 'PLeftArm1', 'PLeftArm2', 'PRightArm1', 'PRightArm2')}
        first = {'head': HEAD, 'PLeftArm1': left1, 'PLeftArm2': left2, 'PRightArm1': ra1, 'PRightArm2': ra2}
        prop_first = {'violin_bend': ([0, 0, 0], [0, 0, 0]), 'bow_bend': (wrist['a'], [0, 0, 0])}
        prop_idle = {'violin_bend': to_idle_key(Qv, tv, pivots['violin_bend'], idle),
                     'bow_bend': to_idle_key(Qb, tb, pivots['bow_bend'], idle)}

    # loop
    for bone, chans in loop.items():
        for ch, vals in chans.items():
            put(bone, ch, 'loop', list(zip(loop_times, vals)))
    # start: from standing with the violin held normally to the first frame of the loop; end: the way back
    for bone, r in first.items():
        put(bone, 'rotation', 'start', [(0.0, rest_rot[bone]), (START_LEN, r)])
        put(bone, 'rotation', 'end', [(0.0, r), (END_LEN, rest_rot[bone])])
    for bone, (rot_idle, pos_idle) in prop_idle.items():
        rot_f, pos_f = prop_first[bone]
        put(bone, 'rotation', 'start', [(0.0, rot_idle), (START_LEN, rot_f)])
        put(bone, 'position', 'start', [(0.0, pos_idle), (START_LEN, pos_f)])
        put(bone, 'rotation', 'end', [(0.0, rot_f), (END_LEN, rot_idle)])
        put(bone, 'position', 'end', [(0.0, pos_f), (END_LEN, pos_idle)])
    return {'skeleton': sk, 'parts': parts, 'props': props, 'pivots': pivots, 'keys': keys}


# ---------------------------------------------------------------- the .bbmodel

random.seed(7)


def uid():
    h = ''.join(random.choice('0123456789abcdef') for _ in range(32))
    return f'{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}'


def skin_png():
    """A plain 64x64 person skin (own drawing): skin tone, brown hair, simple face, shirt, trousers, shoes."""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    skin, hair, shirt, shirt2, pants, shoe = (226, 182, 146), (82, 56, 38), (88, 120, 186), (70, 98, 160), (54, 56, 82), (40, 34, 30)

    def box(u, v, w, h, dd, side, top=None, bottom=None):
        d.rectangle((u + dd, v, u + dd + 2 * w - 1, v + dd - 1), fill=top or side)
        if bottom:
            d.rectangle((u + dd + w, v, u + dd + 2 * w - 1, v + dd - 1), fill=bottom)
        d.rectangle((u, v + dd, u + 2 * dd + 2 * w - 1, v + dd + h - 1), fill=side)
    box(0, 0, 8, 8, 8, skin, top=hair, bottom=skin)
    d.rectangle((0, 8, 31, 10), fill=hair)
    d.rectangle((24, 8, 31, 15), fill=hair)
    d.rectangle((8, 8, 15, 9), fill=hair)
    d.rectangle((9, 12, 10, 12), fill=(255, 255, 255)); d.point((10, 12), fill=(40, 60, 120))
    d.rectangle((13, 12, 14, 12), fill=(255, 255, 255)); d.point((13, 12), fill=(40, 60, 120))
    d.line((10, 14, 13, 14), fill=(150, 90, 80))
    box(16, 16, 8, 12, 4, shirt, top=shirt2, bottom=pants)
    box(40, 16, 4, 12, 4, shirt)
    box(32, 48, 4, 12, 4, shirt)
    for u, v in ((40, 16), (32, 48)):
        d.rectangle((u, v + 4 + 9, u + 15, v + 15), fill=skin)
        d.rectangle((u + 8, v, u + 11, v + 3), fill=skin)
    box(0, 16, 4, 12, 4, pants)
    box(16, 48, 4, 12, 4, pants)
    for u, v in ((0, 16), (16, 48)):
        d.rectangle((u, v + 4 + 10, u + 15, v + 15), fill=shoe)
        d.rectangle((u + 8, v, u + 11, v + 3), fill=shoe)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return img, buf.getvalue()


def box_faces(f, t, uv):
    w, h, dd = t[0] - f[0], t[1] - f[1], t[2] - f[2]
    u, v = uv
    return {
        'north': {'uv': [u + dd, v + dd, u + dd + w, v + dd + h], 'texture': 0},
        'east': {'uv': [u, v + dd, u + dd, v + dd + h], 'texture': 0},
        'south': {'uv': [u + 2 * dd + w, v + dd, u + 2 * dd + 2 * w, v + dd + h], 'texture': 0},
        'west': {'uv': [u + dd + w, v + dd, u + 2 * dd + w, v + dd + h], 'texture': 0},
        'up': {'uv': [u + dd + w, v + dd, u + dd, v], 'texture': 0},
        'down': {'uv': [u + dd + 2 * w, v, u + dd + w, v + dd], 'texture': 0},
    }


def group(name, origin, rotation=(0, 0, 0)):
    return {'name': name, 'uuid': uid(), 'export': True, 'locked': False, 'scope': 0, 'selected': False, 'visibility': True,
            'origin': [round(float(x), 4) for x in origin], 'rotation': [round(float(x), 4) for x in rotation],
            'bedrock_binding': '', 'color': 0, 'children': [], 'reset': False, 'shade': True, 'mirror_uv': False,
            'autouv': 0, 'isOpen': True, 'primary_selected': False}


def cube_element(name, spec, pivot):
    base = {'name': name, 'box_uv': False, 'render_order': 'default', 'locked': False, 'export': True, 'scope': 0,
            'allow_mirror_modeling': True, 'autouv': 0, 'color': 0, 'origin': list(pivot), 'type': 'cube', 'uuid': uid()}
    if spec[0] == 'bedrock':  # a cube from a Bedrock geometry file (per-face uv)
        c = spec[1]
        o, s = c['origin'], c['size']
        f = [-(o[0] + s[0]), o[1], o[2]]
        t = [f[0] + s[0], o[1] + s[1], o[2] + s[2]]
        faces = {}
        for fn, u in c['uv'].items():
            x, y = u['uv']
            w, h = u['uv_size']
            if fn in ('up', 'down'):
                x, y, w, h = x + w, y + h, -w, -h
            faces[fn] = {'uv': [x, y, x + w, y + h], 'texture': 0}
        base.update({'from': f, 'to': t, 'faces': faces})
        if c.get('inflate'):
            base['inflate'] = c['inflate']
    else:
        f, t, uv = spec
        base.update({'from': list(f), 'to': list(t), 'faces': box_faces(f, t, uv)})
    return base


def placed_mesh(e, world, Q, t, tex_index, name):
    W = world(e)
    verts = {k: [round(float(x), 5) for x in (Q @ p + t)] for k, p in W.items()}
    faces = {}
    for fk, f in e['faces'].items():
        nf = {'uv': {k: list(v) for k, v in f['uv'].items()}, 'vertices': list(f['vertices'])}
        if f.get('texture') is not None:
            nf['texture'] = tex_index
        faces[fk] = nf
    return {'name': name, 'color': e.get('color', 0), 'origin': [0, 0, 0], 'rotation': [0, 0, 0], 'shading': 'smooth',
            'export': True, 'visibility': True, 'locked': False, 'render_order': 'default', 'scope': 0,
            'allow_mirror_modeling': True, 'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': uid()}


def tex_entry(name, data, w, h, uvw, uvh, tid):
    return {'name': name, 'path': '', 'folder': '', 'namespace': '', 'id': str(tid), 'group': '', 'scope': 0,
            'width': w, 'height': h, 'uv_width': uvw, 'uv_height': uvh, 'particle': False, 'use_as_default': False,
            'layers_enabled': False, 'sync_to_project': '', 'file_format': 'png', 'render_mode': 'default', 'render_sides': 'auto',
            'wrap_mode': 'limited', 'pbr_channel': 'color', 'fps': 7, 'force_translucent': False, 'frame_time': 1,
            'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'is_texture_slot': False,
            'slot_textures': [], 'visible': True, 'internal': True, 'saved': False, 'uuid': uid(),
            'source': 'data:image/png;base64,' + base64.b64encode(data).decode()}


def make_rig(style, force=False):
    cfg = STYLES[style]
    path = cfg['path']
    if os.path.exists(path) and not force:
        raise SystemExit(f'{path} already exists (it may hold your edits) - pass force=True to replace it')
    P = pose(style)
    parts, vtex = P['parts'], source_parts()[1]
    _, skin_bytes = skin_png()

    elements, groups, nodes = [], {}, {}
    for name, (parent, pivot, cubes) in P['skeleton'].items():
        g = group(name, pivot)
        groups[name] = g
        nodes[name] = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
    for name, (parent, pivot, cubes) in P['skeleton'].items():
        for spec in cubes:
            c = cube_element(name, spec, pivot)
            elements.append(c)
            nodes[name]['children'].append(c['uuid'])
        if parent:
            nodes[parent]['children'].append(nodes[name])
    for gname, (parent, Q, t) in P['props'].items():
        part = 'violin' if 'violin' in gname else 'bow'
        g = group(gname, P['pivots'][gname])
        groups[gname] = g
        node = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
        for e in parts[part]['elements']:
            me = placed_mesh(e, parts[part]['world'], Q, t, 1, f'{part}_mesh')
            elements.append(me)
            node['children'].append(me['uuid'])
        nodes[parent]['children'].append(node)

    animations = []
    for phase, length, loop in (('start', START_LEN, 'hold'), ('loop', LOOP_LEN, 'loop'), ('end', END_LEN, 'hold')):
        animators = {}
        for bone, chans in P['keys'].items():
            for ch, phases in chans.items():
                for t, v in phases.get(phase, []):
                    a = animators.setdefault(groups[bone]['uuid'], {'name': bone, 'type': 'bone', 'rotation_global': False,
                                                                    'quaternion_interpolation': False, 'keyframes': []})
                    v = [-v[0], -v[1], v[2]] if ch == 'rotation' else ([-v[0], v[1], v[2]] if ch == 'position' else v)  # Bedrock -> Blockbench
                    a['keyframes'].append({'channel': ch, 'data_points': [{'x': str(v[0]), 'y': str(v[1]), 'z': str(v[2])}],
                                           'uuid': uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        animations.append({'uuid': uid(), 'name': anim_name(style, phase), 'loop': loop, 'override': False, 'length': length,
                           'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'scope': 0, 'anim_time_update': '',
                           'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})

    vdata = base64.b64decode(vtex['source'].split(',', 1)[1])
    vimg = Image.open(io.BytesIO(vdata))
    textures = [tex_entry('person.png', skin_bytes, 64, 64, 64, 64, 0),
                tex_entry(vtex.get('name', 'violin.png'), vdata, vimg.size[0], vimg.size[1],
                          vtex.get('uv_width') or vimg.size[0], vtex.get('uv_height') or vimg.size[1], 1)]
    model = {
        'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
        'name': cfg['name'], 'model_identifier': cfg['name'], 'visible_box': [3, 3.5, 1.25],
        'variable_placeholders': '', 'multi_file_ruleset': '', 'variable_placeholder_buttons': [],
        'bedrock_animation_mode': 'entity', 'timeline_setups': [], 'unhandled_root_fields': {},
        'resolution': {'width': 64, 'height': 64}, 'elements': elements, 'groups': list(groups.values()),
        'outliner': [nodes['root']], 'textures': textures, 'animations': animations, 'animation_variable_placeholders': ''}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(model, f, ensure_ascii=False)
    print('wrote', path, os.path.getsize(path), 'bytes')
    return P


# ---------------------------------------------------------------- reading the (possibly edited) .bbmodel back



def read_rig(style):
    """Reads the user's rig as it is now (any prop names / parents / positions):
      'groups':  {name: {'parent', 'origin' (Blockbench space), 'rotation', 'cubes': [cube elements]}}
      'props':   {group name: {'parent', 'origin', 'meshes': [mesh elements, rest pose, Blockbench space]}}
                 = the groups that hold meshes themselves (violin, bow, ...); rotations made inside them are baked
      'violin_tex', 'animations': {name: {'loop', 'length', 'bones': {bone: {channel: [(t, xyz, interp)]}}}}"""
    cfg = STYLES[style]
    m = json.load(open(cfg['path'], encoding='utf-8'))
    groups = {g['uuid']: g for g in m.get('groups', [])}
    elements = {e['uuid']: e for e in m['elements']}
    out_groups, props = {}, {}

    def tf(g):
        o = np.array(g.get('origin', [0, 0, 0]), float)
        R = bb.rot_matrix(*g.get('rotation', [0, 0, 0]))
        return lambda p: (p - o) @ R.T + o

    def has_mesh(node):  # a prop = a group that holds meshes itself (sub-groups inside it are baked into it)
        return any(isinstance(c, str) and elements[c].get('type') == 'mesh' for c in node.get('children', []))

    def bake(node, chain_, prop):
        for c in node.get('children', []):
            if isinstance(c, str):
                e = elements[c]
                if e.get('type') == 'mesh' and e.get('export', True) is not False:
                    R = bb.mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
                    o = np.array(e.get('origin', [0, 0, 0]), float)
                    verts = {}
                    for k, v in e['vertices'].items():
                        p = R @ np.array(v, float) + o
                        for t in reversed(chain_):
                            p = t(p)
                        verts[k] = p.tolist()
                    props[prop]['meshes'].append(dict(e, vertices=verts, origin=[0, 0, 0], rotation=[0, 0, 0]))
            else:
                g = groups.get(c['uuid'], c)
                bake(c, chain_ + [tf(g)], prop)

    def walk(children, parent):
        for c in children:
            if isinstance(c, str):
                continue
            g = groups.get(c['uuid'], c)
            name = g['name']
            if g.get('export', True) is False:
                continue
            if has_mesh(c):
                if any(abs(float(x)) > 1e-6 for x in g.get('rotation', [0, 0, 0])) and parent is None:
                    raise SystemExit(f"{cfg['path']}: '{name}' is turned at the top level - put it inside a bone")
                props[name] = {'parent': parent, 'origin': list(g.get('origin', [0, 0, 0])), 'meshes': []}
                # the prop's own rest turn is baked into its vertices, its pivot stays where it is
                bake(c, [tf(g)], name)
                continue
            if any(abs(float(x)) > 1e-6 for x in g.get('rotation', [0, 0, 0])):
                raise SystemExit(f"{cfg['path']}: the bone '{name}' has a rest rotation {g['rotation']} - "
                                 'keep bones straight in the rest pose and turn them in the animations instead')
            out_groups[name] = {'parent': parent, 'origin': list(g.get('origin', [0, 0, 0])),
                                'cubes': [elements[x] for x in c.get('children', []) if isinstance(x, str)
                                          and elements[x].get('type', 'cube') == 'cube' and elements[x].get('export', True) is not False]}
            walk(c.get('children', []), name)
    walk(m['outliner'], None)

    vt = m['textures'][1] if len(m['textures']) > 1 else m['textures'][0]
    anims = {}
    for a in m.get('animations', []):
        bones = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone':
                continue
            chans = {}
            for k in an.get('keyframes', []):
                dps = [to_bedrock(k['channel'], dp) for dp in k['data_points'][:2]]
                chans.setdefault(k['channel'], []).append((float(k['time']), dps[0], dps[-1], k.get('interpolation', 'linear')))
            if chans:
                bones[an['name']] = chans
        anims[a['name']] = {'loop': a.get('loop', 'once'), 'length': float(a.get('length', 0) or 0), 'bones': bones}
    return {'groups': out_groups, 'props': props, 'violin_tex': vt, 'animations': anims,
            'resolution': (m.get('resolution', {}).get('width', 64), m.get('resolution', {}).get('height', 64))}


def _num(v):
    if isinstance(v, str) and not v.strip():
        return 0.0
    try:
        return float(v)
    except (TypeError, ValueError):
        return v  # Molang text stays as written


def to_bedrock(channel, dp):
    """One Blockbench keyframe data point -> Bedrock values, the same as Blockbench's own Bedrock animation export:
    rotation (-x, -y, z), position (-x, y, z), scale as it is (checked against the user's exported files, 6 Nov)."""
    v = [_num(dp.get(a, 0)) for a in 'xyz']
    neg = lambda x: -x if isinstance(x, float) else f'-({x})'
    if channel == 'rotation':
        return [neg(v[0]), neg(v[1]), v[2]]
    if channel == 'position':
        return [neg(v[0]), v[1], v[2]]
    return v


def sample(keys, t):
    """Value of one channel at time t (keys: [(t, pre, post, interp)] in Bedrock values; linear from a key's post to the
    next key's pre, held outside them)."""
    ks = sorted(((k[0], np.array([float(_num(x)) for x in k[1]]), np.array([float(_num(x)) for x in k[2]])) for k in keys),
                key=lambda k: k[0])
    if t < ks[0][0]:
        return ks[0][1]
    for (t0, _, a), (t1, b, _) in zip(ks, ks[1:]):
        if t0 <= t < t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
            return a + (b - a) * f
    return ks[-1][2]


def _near_euler(r, prev):
    """The Bedrock (ZYX) Euler triple equal to r that is closest to prev (no 360 jumps between keys)."""
    if prev is None:
        return list(r)
    best = None
    for base in (list(r), [r[0] - 180, -r[1] - 180, r[2] + 180]):
        cand = [b + 360 * round((p - b) / 360) for b, p in zip(base, prev)]
        d = sum(abs(c - p) for c, p in zip(cand, prev))
        if best is None or d < best[0]:
            best = (d, cand)
    return [round(x, 3) for x in best[1]]


def vanilla_arm_follow(rig, anim, side, step=0.1):
    """Keys for the hidden vanilla arm (rightArm / leftArm) while the Epic Fight arm plays: shoulder where the upper arm's
    shoulder is, arm pointing from the shoulder to the hand. Anything the game or other packs hang on the vanilla arm
    (armour sleeves, held-item bone, dolls, accessories) then goes along with the bent arm."""
    up, low = ('PRightArm1', 'PRightArm2') if side == 'right' else ('PLeftArm1', 'PLeftArm2')
    van = 'rightArm' if side == 'right' else 'leftArm'
    g = rig['groups']
    if up not in g or low not in g:
        return None
    S, E = np.array(g[up]['origin'], float), np.array(g[low]['origin'], float)
    # hand = bottom middle of the forearm cubes (rest pose)
    pts = [np.array(c[k], float) for c in g[low]['cubes'] if not c.get('inflate') or c['inflate'] <= 0 for k in ('from', 'to')]
    lo = np.min(pts, axis=0)
    hi = np.max(pts, axis=0)
    hand = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    P = VANILLA[van][1]
    Pv = np.array(P, float)
    c_rest = hand - Pv  # shoulder -> hand in the rest pose (the vanilla arm keeps its rest angle to it)

    bones = anim['bones']
    times = {0.0, anim['length']}
    for bn in (up, low):
        for keys in bones.get(bn, {}).values():
            times.update(k[0] for k in keys)
    times = sorted(t for t in times if 0 <= t <= max(anim['length'], 0))
    fine = []
    for a, b in zip(times, times[1:]):
        n = max(1, int(math.ceil((b - a) / step - 1e-9)))
        fine += [a + (b - a) * i / n for i in range(n)]
    fine.append(times[-1])

    def chan(bn, ch, t):
        keys = bones.get(bn, {}).get(ch)
        return sample(keys, t) if keys else np.zeros(3)

    rot_keys, pos_keys, prev = {}, {}, None
    for t in fine:
        R1 = bedrock_matrix(chan(up, 'rotation', t))
        R2 = bedrock_matrix(chan(low, 'rotation', t))
        p1, p2 = chan(up, 'position', t), chan(low, 'position', t)
        o1, o2 = np.array([-p1[0], p1[1], p1[2]]), np.array([-p2[0], p2[1], p2[2]])
        T1 = lambda p: R1 @ (p - S) + S + o1
        T2 = lambda p: R2 @ (p - E) + E + o2
        shoulder = T1(Pv)
        target = T1(T2(hand)) - shoulder
        R = rot_from_to(R1 @ c_rest, target) @ R1
        e = _near_euler(bedrock_euler(R), prev)
        assert np.allclose(bedrock_matrix(e), R, atol=2e-3), (t, e)
        prev = e
        key = str(round(t, 4))
        rot_keys[key] = e
        pos_keys[key] = bedrock_pos(shoulder - Pv)
    return {'rotation': rot_keys, 'position': pos_keys}


def animation_json(anim, extra=None, override=True):
    """bbmodel animation -> Bedrock animation entry for the player: the keys exactly as Blockbench exports them (plain
    numbers, no Molang), plus override_previous_animation, so on every bone it keys (head, arms, violin, bow) it replaces
    what the game's own animations did before it (walking swing, holding pose, attack swing). It must run after the game's
    animations (last in player.entity.json animate) and only in third person (the controller leaves it off in first person).
    Legs / body are not keyed, so they keep walking. extra: generated keys {bone: {channel: {time: xyz}}}."""
    bones = {}
    for bone, chans in anim['bones'].items():
        out = {}
        for ch, keys in chans.items():
            frames = {}
            for t, pre, post, interp in sorted(keys, key=lambda k: k[0]):
                frame = {'pre': pre, 'post': post} if pre != post else ({'post': post} if interp == 'catmullrom' else post)
                if interp == 'catmullrom':
                    frame['lerp_mode'] = 'catmullrom'
                frames[str(round(t, 4))] = frame
            only = list(frames.values())[0]
            out[ch] = only if len(frames) == 1 and isinstance(only, list) else frames
        if out:
            bones[bone] = out
    for bone, chans in (extra or {}).items():
        if bone in bones:
            raise SystemExit(f'{bone} is keyed in the rig and also generated')
        bones[bone] = {ch: dict(frames) for ch, frames in chans.items()}
    loop = anim['loop']
    entry = {'loop': True if loop in ('loop', True) else ('hold_on_last_frame' if loop == 'hold' else False)}
    if anim['length']:
        entry['animation_length'] = anim['length']
    if override:
        entry['override_previous_animation'] = True
    entry['bones'] = bones
    return entry


if __name__ == '__main__':
    styles = [s for s in STYLES if s in sys.argv] or list(STYLES)
    for s in styles:
        make_rig(s, force='--force' in sys.argv)

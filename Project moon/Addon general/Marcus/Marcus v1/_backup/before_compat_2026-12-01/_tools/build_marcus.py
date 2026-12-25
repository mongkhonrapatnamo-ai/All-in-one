"""Builds the Marcus addon (BP + RP + .mcaddon) from the user's Blockbench models.

Marcus = decorative dolls worn on the player, picked from a menu like the Wardrobe (ตู้เสื้อผ้า) addon: using the item
"ตุ๊กตา Marcus" opens a menu; every spot can hold doll 1, doll 2 or nothing, shown on the player at once (no armour
slot, nothing to hold).

Two dolls (both live in every model file):
  doll 1 = the visible doll (collar, X eyes), the user placed it at the back / right shoulder / right hip (models 23/25/24)
  doll 2 = the doll in the hidden group 'bone' (mouth, ears), the user placed it at the left hip
Four spots:  back (body)  right shoulder (right arm)  right hip (right arm)  left hip (left arm)
  doll 1: its own placements; left hip = right hip mirrored to the other side
  the shoulder doll follows the right arm, the hip dolls follow the hand on their side (rightArm / leftArm)
  doll 2: left hip = its own placement; right hip = mirrored; back / shoulder = put where doll 1's head is, turned like it

State: doll 1 = 4-bit mask in minecraft:skin_id, doll 2 = 4-bit mask in minecraft:mark_variant (component groups
mb:marcus_a_N / mb:marcus_b_N), saved in dynamic properties by the script (same idea as the Wardrobe).
Faces without a texture get the element's marker colour, like Blockbench shows them."""
import base64, datetime, hashlib, io, json, math, os, re, shutil, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, os.path.dirname(__file__))
import bb

OUT = r'E:\Project moon\Addon general\Marcus'
TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(OUT, '_source')
PREVIEW = os.path.join(TOOLS, 'preview')

NS = 'mb'
ITEM_ID = f'{NS}:marcus_doll'
ITEM_NAME = 'ตุ๊กตา Marcus'
GEO_ID = 'geometry.marcus_dolls'
TEX_PATH = 'textures/entity/marcus/marcus_doll'
DOLLS = [('1', 'ตุ๊กตา 1'), ('2', 'ตุ๊กตา 2')]
# key, menu name, bit, player bone it follows, doll 1 placement file (None = mirror of the right hip)
SPOTS = [
    ('back', 'หลัง (Back)', 1, 'body', 'doll_back (model 23).bbmodel'),
    ('shoulder', 'ไหล่ขวา (Right Shoulder)', 2, 'rightArm', 'doll_shoulder_right (model 25).bbmodel'),
    ('hip_r', 'เอวขวา (Right Hip)', 4, 'rightArm', 'doll_hip_right (model 24).bbmodel'),
    ('hip_l', 'เอวซ้าย (Left Hip)', 8, 'leftArm', None),
]
DOLL2_GROUP = 'bone'          # hidden group that holds doll 2
# doll 2 (the bear) comes from its own file since 7 Nov: the user re-textured it there (Downloads model (33)): arms, legs
# and ears dark grey like the head (they were untextured pink / bunny-ear brown), both eyes round (one was an X)
DOLL2_FILE = 'doll_2_bear (model 33).bbmodel'
NOT_DOLL1 = ('root', 'bone')  # player reference + doll 2
# the user's own UUIDs / version (set by hand on 5 Nov in BP/RP manifest.json), raise VERSION for updates
UUIDS = {'bp': 'ce8cd82f-8760-4c19-a187-a5542138a059', 'bp_data': '3e950ef6-ec63-4413-a584-f0849a8ee6c8',
         'bp_script': '7f88f057-aaf9-4b04-a716-92f29ae57455', 'rp': '5ec0ecdd-eb0f-400b-8cb0-949570b956aa',
         'rp_res': 'dd7129dc-ccc9-4377-9f85-6526fa9c6730'}
VERSION = [1, 0, 10]  # the user had set 1.0.9 by hand (5 Nov)
PACK_ICON = os.path.join(SRC, 'pack_icon.png')  # the user's Moonveil Bunny icon
# Blockbench marker colours (pastel), used for faces that have no texture
MARKER = ['#A2EBFF', '#FFF899', '#F1BB75', '#FF6161', '#E3A6FF', '#7BB9FF', '#A8F098', '#E4FFB9', '#FFB5D9', '#F4F4F4']
r4 = lambda v: [round(float(x), 4) for x in v]
PLAYER_PIVOTS = {'root': [0, 0, 0], 'waist': [0, 12, 0], 'body': [0, 24, 0], 'rightArm': [5, 22, 0], 'leftArm': [-5, 22, 0]}  # Blockbench space
PLAYER_PARENT = {'waist': 'root', 'body': 'waist', 'rightArm': 'body', 'leftArm': 'body'}


def euler(rotation, order):
    """Blockbench rotation (degrees) as a matrix. Blockbench uses three.js Euler angles: the Bedrock formats use order
    'ZYX' (matrix Rz Ry Rx), the generic 'free' model format uses 'XYZ' (matrix Rx Ry Rz). Only matters when an element
    or group is turned on more than one axis (the bunny's ear pieces): with the wrong order those pieces come apart."""
    a, b, c = (math.radians(v) for v in rotation)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz if order == 'XYZ' else Rz @ Ry @ Rx


# ---------------------------------------------------------------- reading a Blockbench 5 free model

def read_textures(m):
    textures = []
    for t in m['textures']:
        data = base64.b64decode(t['source'].split(',', 1)[1])
        textures.append({'name': t['name'], 'png': data, 'hash': hashlib.md5(data).hexdigest(),
                         'image': Image.open(io.BytesIO(data)).convert('RGBA'),
                         'uvw': t.get('uv_width') or m['resolution']['width'], 'uvh': t.get('uv_height') or m['resolution']['height']})
    for i, hexcol in enumerate(MARKER):
        rgb = tuple(int(hexcol[k:k + 2], 16) for k in (1, 3, 5))
        textures.append({'name': f'marker {i}', 'png': None, 'hash': f'marker{i}', 'image': Image.new('RGBA', (4, 4), rgb + (255,)),
                         'uvw': 1, 'uvh': 1, 'marker': True})
    return textures


def load_doll(path, pick):
    """Faces of one doll in Blockbench space, group rotations applied.
    pick(top_group_name) -> None (skip) / 'visible' (only visible parts) / 'all' (hidden ones too).
    Returns faces [(element uuid, pts (n,3), uvs (n,2) in that texture's uv units, texture index)], textures,
    and info {element uuid: (element, top group name, group transform chain)}."""
    m = json.load(open(path, encoding='utf-8'))
    textures = read_textures(m)
    n_tex = len(m['textures'])
    order = 'XYZ' if m.get('meta', {}).get('model_format') == 'free' else 'ZYX'
    groups = {g['uuid']: g for g in m.get('groups', [])}
    elements = {e['uuid']: e for e in m['elements']}
    faces, info = [], {}

    def group_tf(g):
        o = np.array(g.get('origin', [0, 0, 0]), float)
        R = euler(g.get('rotation', [0, 0, 0]), order)
        return lambda p: (p - o) @ R.T + o

    def walk(children, chain, top, mode):
        for c in children:
            if isinstance(c, str):
                e = elements[c]
                if mode is None or e.get('export') is False or (mode == 'visible' and e.get('visibility') is False):
                    continue
                info[e['uuid']] = (e, top, chain)
                for pts, uvs, ti in element_faces(e, n_tex, order):
                    for tf in reversed(chain):  # innermost group first
                        pts = tf(pts)
                    faces.append((e['uuid'], pts, uvs, ti))
            else:
                g = groups.get(c['uuid'], c)
                name = top if top is not None else g.get('name')
                mode2 = mode if top is not None else pick(name)
                if mode2 is None or g.get('export') is False or (mode2 == 'visible' and g.get('visibility') is False):
                    continue
                walk(c.get('children', []), chain + [group_tf(g)], name, mode2)

    # loose elements at the top level belong to doll 1 (the collar)
    walk(m['outliner'], [], None, pick(None))
    return faces, textures, info


def element_faces(e, n_tex, order):
    """Faces of one element. texture null = transparent (skipped); no texture = the element's marker colour."""
    def tex_of(face):
        if 'texture' not in face or face['texture'] is False:
            return n_tex + int(e.get('color', 0)) % len(MARKER)
        return face['texture'] if isinstance(face['texture'], int) else None
    out = []
    if e.get('type') == 'mesh':
        origin = np.array(e['origin'], float)
        R = euler(e.get('rotation', [0, 0, 0]), order)
        V = {k: np.array(v, float) for k, v in e['vertices'].items()}
        for face in e['faces'].values():
            ti = tex_of(face)
            if ti is None or len(face['vertices']) < 3:
                continue
            keys = bb.sorted_quad(face['vertices'], V)
            out.append((np.array([R @ V[k] + origin for k in keys]), np.array([face['uv'][k] for k in keys], float), ti))
    else:
        f = np.array(e['from'], float) - e.get('inflate', 0)
        t = np.array(e['to'], float) + e.get('inflate', 0)
        origin = np.array(e.get('origin', [0, 0, 0]), float)
        R = euler(e.get('rotation', [0, 0, 0]), order)
        for name, corners in bb.CUBE_FACES.items():
            face = e['faces'].get(name)
            if not face:
                continue
            ti = tex_of(face)
            if ti is None:
                continue
            x1, y1, x2, y2 = face['uv']
            uv = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            r = int(face.get('rotation', 0)) // 90
            uv = uv[-r:] + uv[:-r] if r else uv
            pts = np.array([R @ (np.array(p) - origin) + origin for p in corners(f, t)])
            out.append((pts, np.array(uv, float), ti))
    return out


def head_anchor(faces, textures, info):
    """Centre of the doll's head sphere (texture 'หัว') and the turn (y) of the doll's top group."""
    head_tex = [i for i, t in enumerate(textures) if t['name'] == 'หัว']
    pts = [p for eid, p, _, ti in faces if ti in head_tex]
    pts = np.concatenate(pts)
    return (pts.min(0) + pts.max(0)) / 2


def top_yaw(path, name):
    m = json.load(open(path, encoding='utf-8'))
    for g in m['groups']:
        if g['name'] == name:
            return g.get('rotation', [0, 0, 0])[1]
    return 0.0


def moved(faces, R, a, b):
    """p -> R (p - a) + b"""
    return [(eid, (p - a) @ R.T + b, uv, ti) for eid, p, uv, ti in faces]


def mirrored_side(faces, turn):
    """The same doll (not flipped) moved to the other side of the body; turn = extra y turn so its slight angle mirrors."""
    pts = np.concatenate([p for _, p, _, _ in faces])
    c = (pts.min(0) + pts.max(0)) / 2
    return moved(faces, bb.rot_matrix(0, turn, 0), c, np.array([-c[0], c[1], c[2]]))


# ---------------------------------------------------------------- one texture atlas for every doll

class Atlas:
    PAD = 2

    def __init__(self):
        self.entries, self.images = {}, {}

    def add(self, tex):
        if tex['hash'] in self.images:
            return
        img = tex['image']
        colors = img.getcolors(1 << 16) or []
        total = img.size[0] * img.size[1]
        top = max(colors)[1] if colors else None
        # one colour (or only tiny shade differences): 4 x 4 is enough; a few white dots (nose shine) still count as detail
        if colors and all(max(abs(a - b) for a, b in zip(c, top)) <= 12 for _, c in colors):
            small = Image.new('RGBA', (4, 4), top)
        else:
            size = min(256, img.size[0]), min(256, img.size[1])  # keeps the eyes' white X and the ear stripes sharp
            small = img.resize(size, Image.LANCZOS) if size != img.size else img
        self.images[tex['hash']] = small

    def pack(self):
        """Shelf packing, biggest first, every image with a PAD-pixel border copied from its edge."""
        items = sorted(self.images.items(), key=lambda kv: (-kv[1].size[1], -kv[1].size[0]))
        W = 1024
        x = y = shelf = 0
        placed = {}
        for h, img in items:
            w2, h2 = img.size[0] + 2 * self.PAD, img.size[1] + 2 * self.PAD
            if x + w2 > W:
                x, y, shelf = 0, y + shelf, 0
            placed[h] = (x, y)
            x += w2
            shelf = max(shelf, h2)
        H = 1 << max(4, math.ceil(math.log2(y + shelf)))
        atlas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for h, img in self.images.items():
            px, py = placed[h]
            a = np.asarray(img)
            atlas.paste(Image.fromarray(np.pad(a, ((self.PAD, self.PAD), (self.PAD, self.PAD), (0, 0)), mode='edge'), 'RGBA'), (px, py))
            self.entries[h] = (px + self.PAD, py + self.PAD, img.size[0], img.size[1])
        self.image, self.W, self.H = atlas, W, H
        return atlas

    def uv(self, tex, u, v):
        """Texture uv (that texture's uv units) -> atlas pixels. Out-of-range uvs are clamped to the texture."""
        x, y, w, h = self.entries[tex['hash']]
        if tex.get('marker'):
            return x + w / 2, y + h / 2
        un = min(max(u / tex['uvw'], 0.0), 1.0)
        vn = min(max(v / tex['uvh'], 0.0), 1.0)
        return x + un * w, y + vn * h


# ---------------------------------------------------------------- doll -> poly_mesh

def poly_mesh(faces, textures, atlas):
    pm = {'normalized_uvs': True, 'positions': [], 'normals': [], 'uvs': [], 'polys': []}
    pos_index, normal_index, uv_index = {}, {}, {}
    sums = {}  # smooth normals inside one element (spheres look round), flat across elements
    for eid, pts, uvs, ti in faces:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.linalg.norm(n) < 1e-12 and len(pts) > 3:
            n = np.cross(pts[2] - pts[0], pts[3] - pts[0])
        for p in pts:
            key = (eid, tuple(np.round(p, 4)))
            sums[key] = sums.get(key, np.zeros(3)) + n
    for eid, pts, uvs, ti in faces:
        tex = textures[ti]
        poly = []
        for p, (u, v) in zip(pts, uvs):
            pk = tuple(r4([-p[0], p[1], p[2]]))
            if pk not in pos_index:
                pos_index[pk] = len(pm['positions'])
                pm['positions'].append(list(pk))
            n = sums[(eid, tuple(np.round(p, 4)))]
            ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-12 else np.array([0, 1, 0])
            nk = tuple(r4([-n[0], n[1], n[2]]))
            if nk not in normal_index:
                normal_index[nk] = len(pm['normals'])
                pm['normals'].append(list(nk))
            ax, ay = atlas.uv(tex, u, v)
            uk = (round(ax / atlas.W, 6), round((atlas.H - ay) / atlas.H, 6))
            if uk not in uv_index:
                uv_index[uk] = len(pm['uvs'])
                pm['uvs'].append(list(uk))
            poly.append([pos_index[pk], normal_index[nk], uv_index[uk]])
        if len(poly) < 4:
            poly += [poly[0]] * (4 - len(poly))
        pm['polys'].append(poly)
    return pm


# ---------------------------------------------------------------- the 2 x 4 dolls

def all_dolls():
    """{(spot, doll): faces} in Blockbench space, plus the shared textures."""
    out = {}
    src = {k: os.path.join(SRC, f) for k, _, _, _, f in SPOTS if f}
    textures = None
    anchors = {}
    for spot, path in src.items():
        faces, tex, info = load_doll(path, lambda name: None if name in NOT_DOLL1 else 'visible')
        if textures is None:
            textures = tex
        assert [t['hash'] for t in tex] == [t['hash'] for t in textures], 'the model files should share their textures'
        out[(spot, '1')] = faces
        anchors[spot] = (head_anchor(faces, textures, info), top_yaw(path, 'bone7'))
    out[('hip_l', '1')] = mirrored_side(out[('hip_r', '1')], -2 * anchors['hip_r'][1])

    d2_path = os.path.join(SRC, DOLL2_FILE)
    d2, tex2, info2 = load_doll(d2_path, lambda name: 'all' if name == DOLL2_GROUP else None)
    d2 = same_textures(d2, tex2, textures)
    head2, yaw2 = head_anchor(d2, textures, info2), top_yaw(d2_path, DOLL2_GROUP)
    out[('hip_l', '2')] = d2
    out[('hip_r', '2')] = mirrored_side(d2, -2 * yaw2)
    for spot in ('back', 'shoulder'):
        head1, yaw1 = anchors[spot]
        out[(spot, '2')] = moved(d2, bb.rot_matrix(0, yaw1 - yaw2, 0), head2, head1)
    # shoulder: doll 2 is shorter, so with the heads matched it stood above the shoulder. The user asked for it lower,
    # sitting on the shoulder: drop it until its belly bottom is as low as doll 1's (doll 1 sits sunk into the shoulder)
    belly = [i for i, t in enumerate(textures) if t['name'] == 'พุง']
    low = lambda faces: min(p[:, 1].min() for _, p, _, ti in faces if ti in belly)
    drop = low(out[('shoulder', '2')]) - low(out[('shoulder', '1')])
    out[('shoulder', '2')] = moved(out[('shoulder', '2')], np.eye(3), np.zeros(3), np.array([0, -drop, 0]))
    print(f'shoulder doll 2 lowered {drop:.2f}')
    for (spot, doll), faces in sorted(out.items()):
        pts = np.concatenate([p for _, p, _, _ in faces])
        print(f'{spot:9s} doll {doll}: {len(faces)} faces, bbox {np.round(pts.min(0), 1)} .. {np.round(pts.max(0), 1)}')
    return out, textures


def same_textures(faces, tex_from, textures):
    """Faces of another file -> texture indices of the shared list (same image + uv size); new images are added."""
    key = lambda t: (t['hash'], t['uvw'], t['uvh'])
    index = {}
    for i, t in enumerate(tex_from):
        j = next((k for k, u in enumerate(textures) if key(u) == key(t)), None)
        if j is None:
            textures.append(t)
            j = len(textures) - 1
        index[i] = j
    return [(eid, pts, uvs, index[ti]) for eid, pts, uvs, ti in faces]


def bone_name(spot, doll):
    return f'marcus_{spot}_{doll}'


# ---------------------------------------------------------------- files

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent='\t')
        f.write('\n')


def compact_geo(path, data):
    """Readable geometry: the long poly_mesh lists one entry per line."""
    text = json.dumps(data, ensure_ascii=False, indent='\t')
    text = re.sub(r'\[\s+(-?[\d.e-]+),\s+(-?[\d.e-]+)(?:,\s+(-?[\d.e-]+))?\s+\]',
                  lambda mm: '[' + ', '.join(g for g in mm.groups() if g is not None) + ']', text)
    text = re.sub(r'\[\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\])\s+\]', r'[\1, \2, \3, \4]', text)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text + '\n')


def player_bp():
    """Vanilla player.json (newest version in the installed game) + component groups for the two doll masks."""
    data = json.load(open(os.path.join(TOOLS, 'vanilla', 'player.json'), encoding='utf-8'))
    ent = data['minecraft:entity']
    groups, events = ent.setdefault('component_groups', {}), ent.setdefault('events', {})
    for channel, component in (('a', 'minecraft:skin_id'), ('b', 'minecraft:mark_variant')):
        names = [f'{NS}:marcus_{channel}_{i}' for i in range(16)]
        for i, name in enumerate(names):
            groups[name] = {component: {'value': i}}
            events[name] = {'add': {'component_groups': [name]}, 'remove': {'component_groups': [n for n in names if n != name]}}
    return data


def player_rp():
    """Vanilla player.entity.json (newest version in the installed game) + the doll geometry, texture, render controller."""
    data = json.load(open(os.path.join(TOOLS, 'vanilla', 'player.entity.json'), encoding='utf-8'))
    d = data['minecraft:client_entity']['description']
    d['textures']['marcus_doll'] = TEX_PATH
    d['geometry']['marcus_doll'] = GEO_ID
    d['render_controllers'].append({'controller.render.marcus_dolls':
        '!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && (query.skin_id > 0 || query.mark_variant > 0)'})
    return data


def render_controller():
    vis = [{'*': False}]
    for spot, _, bit, _, _ in SPOTS:
        for doll, query in (('1', 'query.skin_id'), ('2', 'query.mark_variant')):
            test = f'math.mod({query}, 2) == 1' if bit == 1 else f'math.mod(math.floor({query} / {bit}), 2) == 1'
            vis.append({bone_name(spot, doll): test})
    return {'format_version': '1.8.0', 'render_controllers': {'controller.render.marcus_dolls': {
        'geometry': 'Geometry.marcus_doll', 'materials': [{'*': 'Material.default'}], 'textures': ['Texture.marcus_doll'],
        'part_visibility': vis}}}


# ---------------------------------------------------------------- pictures

def player_boxes():
    """Plain player model (Blockbench space, front = -z); texture 0 = body, 1 = face, 2 = right arm."""
    out = []
    boxes = [((-4, 12, -2), (4, 24, 2), 0), ((-4, 24, -4), (4, 32, 4), 0), ((4, 12, -2), (8, 24, 2), 2), ((-8, 12, -2), (-4, 24, 2), 0),
             ((-0.1, 0, -2), (3.9, 12, 2), 0), ((-3.9, 0, -2), (0.1, 12, 2), 0)]
    for i, (f, t, tex) in enumerate(boxes):
        for name, corners in bb.CUBE_FACES.items():
            out.append((np.array(corners(f, t), float), np.array([[1, 1]] * 4, float), 1 if (i == 1 and name == 'north') else tex))
    return out


def solid(color):
    return {'image': Image.new('RGBA', (4, 4), color), 'uvw': 4, 'uvh': 4}


def to_render(faces, offset=3):
    return [(pts, uvs, ti + offset) for _, pts, uvs, ti in faces]


def render_textures(textures, body=(190, 190, 200, 255)):
    return [solid(body), solid((240, 200, 160, 255)), solid(body)] + [{'image': t['image'], 'uvw': t['uvw'], 'uvh': t['uvh']} for t in textures]


SPOT_VIEW = {'back': (150, -12), 'shoulder': (-35, -12), 'hip_r': (-35, -12), 'hip_l': (35, -12)}


def spot_icon(faces, textures, spot, grey=False):
    yaw, pitch = SPOT_VIEW[spot]
    img = bb.render(player_boxes() + to_render(faces), render_textures(textures), bb.view_matrix(yaw, pitch), size=256, pad=0.05)
    if grey:  # empty spot: the doll as a faint grey shape
        doll_only = bb.render(to_render(faces), render_textures(textures), bb.view_matrix(yaw, pitch), size=256, pad=0.05,
                              fit=fit_of(player_boxes() + to_render(faces), yaw, pitch))
        img = bb.render(player_boxes(), render_textures(textures), bb.view_matrix(yaw, pitch), size=256, pad=0.05,
                        fit=fit_of(player_boxes() + to_render(faces), yaw, pitch))
        ghost = ImageEnhance.Brightness(ImageEnhance.Color(doll_only).enhance(0)).enhance(2.6)
        a = np.asarray(ghost).copy()
        a[..., 3] = (a[..., 3] > 0) * 150
        img.alpha_composite(Image.fromarray(a, 'RGBA'))
    return img.resize((128, 128), Image.LANCZOS)


def fit_of(polys, yaw, pitch):
    pts = np.concatenate([p for p, _, _ in polys]) @ bb.view_matrix(yaw, pitch).T
    return pts.min(0), pts.max(0)


# ---------------------------------------------------------------- build

def main():
    os.makedirs(PREVIEW, exist_ok=True)
    dolls, textures = all_dolls()

    atlas = Atlas()
    used = sorted({ti for faces in dolls.values() for _, _, _, ti in faces})
    for ti in used:
        atlas.add(textures[ti])
    atlas_img = atlas.pack()
    print(f'textures used {[textures[i]["name"] for i in used]} -> atlas {atlas.W}x{atlas.H}')

    BP, RP = os.path.join(OUT, 'BP'), os.path.join(OUT, 'RP')
    # the previous BP / RP may hold hand edits: they are moved to _backup, never deleted
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H.%M.%S')
    for d in (BP, RP):
        if os.path.exists(d):
            dest = os.path.join(OUT, '_backup', stamp, os.path.basename(d))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(d, dest)

    # ---------------- RP: geometry (player skeleton root > waist > body > rightArm, one bone per doll and spot)
    bones = []
    for name in PLAYER_PIVOTS:  # root, waist, body, rightArm, leftArm
        b = {'name': name}
        if name in PLAYER_PARENT:
            b['parent'] = PLAYER_PARENT[name]
        p = PLAYER_PIVOTS[name]
        b['pivot'] = [-p[0], p[1], p[2]]
        bones.append(b)
    for spot, _, _, parent, _ in SPOTS:
        for doll, _ in DOLLS:
            p = PLAYER_PIVOTS[parent]
            bones.append({'name': bone_name(spot, doll), 'parent': parent, 'pivot': [-p[0], p[1], p[2]],
                          'poly_mesh': poly_mesh(dolls[(spot, doll)], textures, atlas)})
    names = {b['name'] for b in bones}
    missing = [(b['name'], b['parent']) for b in bones if b.get('parent') and b['parent'] not in names]
    assert not missing, f'bones with a parent that is not in the geometry: {missing}'
    compact_geo(os.path.join(RP, 'models/entity/marcus_dolls.geo.json'), {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': GEO_ID, 'texture_width': atlas.W, 'texture_height': atlas.H,
                        'visible_bounds_width': 3, 'visible_bounds_height': 3.5, 'visible_bounds_offset': [0, 1.25, 0]},
        'bones': bones}]})
    p = os.path.join(RP, TEX_PATH + '.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    atlas_img.save(p)
    write_json(os.path.join(RP, 'render_controllers/marcus_dolls.render_controllers.json'), render_controller())
    write_json(os.path.join(RP, 'entity/player.entity.json'), player_rp())

    # ---------------- pictures: item icon, menu icons (spot x doll), pack icon = the user's own
    tex_r = render_textures(textures)
    big = bb.render(to_render(dolls[('hip_r', '1')]), tex_r, bb.view_matrix(-20, -10), size=512, pad=0.04).resize((64, 64), Image.LANCZOS)
    a = np.asarray(big).copy()
    a[..., 3] = np.where(a[..., 3] > 60, 255, 0)
    os.makedirs(os.path.join(RP, 'textures/items'), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(os.path.join(RP, 'textures/items/marcus_doll.png'))
    write_json(os.path.join(RP, 'textures/item_texture.json'), {'resource_pack_name': 'Marcus RP', 'texture_name': 'atlas.items',
                                                               'texture_data': {'marcus_doll': {'textures': 'textures/items/marcus_doll'}}})
    ui = os.path.join(RP, 'textures/ui/marcus')
    os.makedirs(ui, exist_ok=True)
    for spot, *_ in SPOTS:
        for doll, _ in DOLLS:
            spot_icon(dolls[(spot, doll)], textures, spot).save(os.path.join(ui, f'{spot}_{doll}.png'))
        spot_icon(dolls[(spot, '1')], textures, spot, grey=True).save(os.path.join(ui, f'{spot}_0.png'))
    for doll, _ in DOLLS:
        img = bb.render(to_render(dolls[('hip_r', doll)]), tex_r, bb.view_matrix(-20, -10), size=512, pad=0.06)
        img.resize((128, 128), Image.LANCZOS).save(os.path.join(ui, f'doll_{doll}.png'))
    none = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    dn = ImageDraw.Draw(none)
    dn.line((14, 14, 50, 50), fill=(200, 40, 40, 255), width=9)
    dn.line((50, 14, 14, 50), fill=(200, 40, 40, 255), width=9)
    none.save(os.path.join(ui, 'none.png'))

    # ---------------- RP manifest
    write_json(os.path.join(RP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'Marcus RP', 'description': 'Moonveil bunny RP', 'uuid': UUIDS['rp'], 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [{'description': 'Moonveil bunny RP', 'type': 'resources', 'uuid': UUIDS['rp_res'], 'version': VERSION}]})

    # ---------------- BP
    write_json(os.path.join(BP, 'entities/player.json'), player_bp())
    write_json(os.path.join(BP, 'items/marcus_doll.json'), {'format_version': '1.21.90', 'minecraft:item': {
        'description': {'identifier': ITEM_ID, 'menu_category': {'category': 'equipment'}},
        'components': {'minecraft:icon': {'textures': {'default': 'marcus_doll'}}, 'minecraft:display_name': {'value': ITEM_NAME},
                       'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': False, 'minecraft:allow_off_hand': True,
                       'minecraft:can_destroy_in_creative': False, 'minecraft:glint': True, 'minecraft:hover_text_color': 'light_purple'}}})
    os.makedirs(os.path.join(BP, 'scripts'), exist_ok=True)
    spots_js = ',\n'.join(f'    {{ key: "{k}", bit: {bit}, name: "{name}" }}' for k, name, bit, _, _ in SPOTS)
    dolls_js = ',\n'.join(f'    {{ key: "{k}", name: "{name}" }}' for k, name in DOLLS)
    script = open(os.path.join(TOOLS, 'marcus_main.js'), encoding='utf-8').read()
    script = re.sub(r'/\* SPOTS \*/.*?/\* END SPOTS \*/', lambda _: f'/* SPOTS */\n{spots_js},\n    /* END SPOTS */', script, flags=re.S)
    script = re.sub(r'/\* DOLLS \*/.*?/\* END DOLLS \*/', lambda _: f'/* DOLLS */\n{dolls_js},\n    /* END DOLLS */', script, flags=re.S)
    with open(os.path.join(TOOLS, 'marcus_main.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(script)
    shutil.copyfile(os.path.join(TOOLS, 'marcus_main.js'), os.path.join(BP, 'scripts/main.js'))
    write_json(os.path.join(BP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'Marcus BP', 'description': 'Moonveil bunny BP', 'uuid': UUIDS['bp'], 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [
            {'description': 'Moonveil bunny BP', 'type': 'data', 'uuid': UUIDS['bp_data'], 'version': VERSION},
            {'description': 'Marcus doll menu', 'language': 'javascript', 'type': 'script', 'uuid': UUIDS['bp_script'], 'version': VERSION, 'entry': 'scripts/main.js'}],
        'dependencies': [{'uuid': UUIDS['rp'], 'version': VERSION},
                         {'module_name': '@minecraft/server', 'version': '2.0.0'},
                         {'module_name': '@minecraft/server-ui', 'version': '2.0.0'}]})
    for p in (BP, RP):
        shutil.copyfile(PACK_ICON, os.path.join(p, 'pack_icon.png'))

    # ---------------- .mcaddon
    mc = os.path.join(OUT, 'Marcus.mcaddon')
    with zipfile.ZipFile(mc, 'w', zipfile.ZIP_DEFLATED) as z:
        for top in ('BP', 'RP'):
            for root, _, files in os.walk(os.path.join(OUT, top)):
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    z.write(full, os.path.relpath(full, OUT).replace(os.sep, '/'))
    print('wrote', mc, os.path.getsize(mc), 'bytes')


if __name__ == '__main__':
    main()

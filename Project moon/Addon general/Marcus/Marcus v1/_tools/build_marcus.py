"""Builds the Marcus addon (BP + RP + .mcaddon) from the user's Blockbench models.

Marcus = decorative dolls worn on the player, picked from a menu like the Wardrobe (ตู้เสื้อผ้า) addon: using the item
"ตุ๊กตา Marcus" opens a menu; every spot can hold doll 1, doll 2 or nothing.

Two dolls (both live in every model file):
  doll 1 = the visible doll (collar, X eyes), the user placed it at the back / right shoulder / right hip (models 23/25/24)
  doll 2 = the doll in the hidden group 'bone' (mouth, ears), the user placed it at the left hip
Four spots:  back (body)  right shoulder (right arm)  right hip (right arm)  left hip (left arm)
  doll 1: its own placements; left hip = right hip mirrored to the other side
  the shoulder doll follows the right arm, the hip dolls follow the hand on their side (rightArm / leftArm)
  doll 2: left hip = its own placement; right hip = mirrored; back / shoulder = put where doll 1's head is, turned like it

1 Dec 2026 - works together with other add-ons (the user's request). Up to 1.0.12 Marcus owned plain copies of the
  player files and kept the doll masks in minecraft:skin_id / minecraft:mark_variant. Only one player.json can be
  active: with Axolotl / Cat / Rabbit Ears N Tails or Wolf Fancy (they ship player.json) our events vanished, and Wolf
  Fancy sets mark_variant = 99999 at spawn = every doll-2 bit on (4 bears everywhere).
  EDITION 'v1' (Marcus v1 folder): the normal wardrobe, NO item. Dolls drawn by the player entity like 1.0.x, but
           - masks in Marcus's own entity properties mb:marcus_a / mb:marcus_b (nobody else uses them, no mark_variant)
           - BP player.json = "bridge": newest vanilla + everything the add-ons in _tools/other_addons.txt add to their
             own player.json (bridge.py; Wolf Fancy's groups / events / sensor triggers), so with Marcus ON TOP every
             add-on keeps working. Rebuild after adding another add-on with a player.json to that list.
           - RP depends on BP (an RP that depends on its BP pulls the BP up with it, see XyHeight / Xyriam)
           - the script says so in chat when another pack's player file is on top (the properties are missing)
  EDITION 'v2' (Marcus v2 folder): wardrobe of ITEMS. Every combination of dolls is ONE item (mb:marcus2_w_<a>_<b>,
           a = doll-1 mask, b = doll-2 mask, 80 items) worn in the CHEST armour slot only (the user tested: the off-hand
           does not draw attachables, the chest slot does). An attachable per item draws exactly those dolls; the
           geometry's skeleton bones carry the player's names so they follow body / arms like armour. No player files.
Faces without a texture get the element's marker colour, like Blockbench shows them."""
import base64, datetime, hashlib, io, json, math, os, re, shutil, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, os.path.dirname(__file__))
import bb

EDITION = 'v1'  # 'v1' = Marcus v1 folder (no item, bridge player files) / 'v2' = Marcus v2 folder (chest-slot items)

TOOLS = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(TOOLS)  # the edition's own folder (Marcus v1 / Marcus v2)
SRC = os.path.join(OUT, '_source')
PREVIEW = os.path.join(TOOLS, 'preview')

NS = 'mb'
ED = {
    'v1': {'tag': 'marcus', 'menu_item': 'marcus_doll', 'menu_name': 'ตุ๊กตา Marcus', 'pack': 'Marcus',
           'desc': 'Moonveil bunny - ตู้เสื้อผ้าแบบเดิม (ไม่ใช้ไอเท็ม) ใช้ร่วมกับแอดออนอื่นได้ ให้ Marcus อยู่บนสุด', 'mcaddon': 'Marcus v1.mcaddon',
           # the user's own UUIDs (set by hand on 5 Nov), 1.0.12 was the last hand-set version
           'uuids': {'bp': 'ce8cd82f-8760-4c19-a187-a5542138a059', 'bp_data': '3e950ef6-ec63-4413-a584-f0849a8ee6c8',
                     'bp_script': '7f88f057-aaf9-4b04-a716-92f29ae57455', 'rp': '5ec0ecdd-eb0f-400b-8cb0-949570b956aa',
                     'rp_res': 'dd7129dc-ccc9-4377-9f85-6526fa9c6730'},
           'version': [1, 2, 0]},
    'v2': {'tag': 'marcus2', 'menu_item': 'marcus2_doll', 'menu_name': 'ตู้ตุ๊กตา Marcus', 'pack': 'Marcus v2',
           'desc': 'Moonveil bunny - ตู้ชุดตุ๊กตา (ไอเท็มช่องเกราะอกช่องเดียว)', 'mcaddon': 'Marcus v2.mcaddon',
           'uuids': {'bp': '85c70379-1ffa-4604-b569-32fe6bd248bc', 'bp_data': '191076d3-5f41-4fcc-a3e3-ebfe9b578f0e',
                     'bp_script': '3829f036-c1f9-4e79-931e-dd367acbe07b', 'rp': '5d7169ce-3ce8-4eef-a0ea-36c4c37971de',
                     'rp_res': '1f96b78b-342d-4fb5-b5b0-93cb264420b4'},
           'version': [1, 2, 0]},
}[EDITION]
TAG = ED['tag']
ITEM_ID = f'{NS}:{ED["menu_item"]}'
ITEM_NAME = ED['menu_name']
WEAR = f'{NS}:{TAG}_w_'          # outfit / carrier items: WEAR + '<a>_<b>'
GEO_ID = f'geometry.{TAG}_dolls'
TEX_PATH = f'textures/entity/{TAG}/marcus_doll'
UI_DIR = f'textures/ui/{TAG}/'
HIDE_ANIM = f'animation.{TAG}.hide'
UUIDS = ED['uuids']
VERSION = ED['version']
DOLLS = [('1', 'ตุ๊กตา 1'), ('2', 'ตุ๊กตา 2')]
PROP_A, PROP_B = f'{NS}:marcus_a', f'{NS}:marcus_b'  # v1: doll-1 / doll-2 masks (entity properties, synced to clients)
# key, menu name, bit, player bone it follows, doll 1 placement file (None = mirror of the right hip)
SPOTS = [
    ('back', 'หลัง (Back)', 1, 'body', 'doll_back (model 23).bbmodel'),
    ('shoulder', 'ไหล่ขวา (Right Shoulder)', 2, 'rightArm', 'doll_shoulder_right (model 25).bbmodel'),
    ('hip_r', 'เอวขวา (Right Hip)', 4, 'rightArm', 'doll_hip_right (model 24).bbmodel'),
    ('hip_l', 'เอวซ้าย (Left Hip)', 8, 'leftArm', None),
]
SHORT = {'back': 'หลัง', 'shoulder': 'ไหล่', 'hip_r': 'เอวขวา', 'hip_l': 'เอวซ้าย'}
DOLL2_GROUP = 'bone'          # hidden group that holds doll 2
# doll 2 (the bear) comes from its own file since 7 Nov: the user re-textured it there (Downloads model (33)): arms, legs
# and ears dark grey like the head (they were untextured pink / bunny-ear brown), both eyes round (one was an X)
DOLL2_FILE = 'doll_2_bear (model 33).bbmodel'
NOT_DOLL1 = ('root', 'bone')  # player reference + doll 2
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


def player_bp_bridge(log=print):
    """v1: newest vanilla player.json + the other add-ons' player content (bridge.py) + Marcus's two properties."""
    import bridge
    vanilla = json.load(open(os.path.join(TOOLS, 'vanilla', 'player.json'), encoding='utf-8'))
    hist_dir = os.path.join(TOOLS, 'vanilla', 'history')
    history = [json.load(open(os.path.join(hist_dir, f), encoding='utf-8')) for f in sorted(os.listdir(hist_dir)) if f.endswith('.json')]
    addons, rp_owners = [], []
    list_file = os.path.join(TOOLS, 'other_addons.txt')
    log('bridge: add-ons in other_addons.txt')
    for path in bridge.read_list(list_file):
        if not os.path.exists(path):
            log(f'   ? not found, skipped: {path}')
            continue
        for kind, label, name, j in bridge.player_files(path):
            if kind == 'minecraft:entity':
                addons.append((label, j))
            else:
                rp_owners.append(label)
    data = bridge.merge_player_bp(vanilla, history, addons, log)
    for label in rp_owners:
        log(f'   ! {label} has its own player.entity.json: put Marcus RP above it (its player look is not merged)')
    props = data['minecraft:entity']['description'].setdefault('properties', {})
    for name in (PROP_A, PROP_B):
        props[name] = {'type': 'int', 'range': [0, 15], 'default': 0, 'client_sync': True}
    assert len(props) <= 32, 'too many entity properties on the player'
    assert bridge.check_refs(data, addons, log), 'merged player.json refers to a missing event / group'
    return data


def player_rp_v1():
    """Vanilla player.entity.json (newest in the installed game) + the doll geometry, texture, render controller."""
    data = json.load(open(os.path.join(TOOLS, 'vanilla', 'player.entity.json'), encoding='utf-8'))
    d = data['minecraft:client_entity']['description']
    d['textures']['marcus_doll'] = TEX_PATH
    d['geometry']['marcus_doll'] = GEO_ID
    d['render_controllers'].append({f'controller.render.{TAG}_dolls':
        f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && query.has_property('{PROP_A}') && "
        f"(query.property('{PROP_A}') > 0 || query.property('{PROP_B}') > 0)"})
    return data


def render_controller_v1():
    vis = [{'*': False}]
    for spot, _, bit, _, _ in SPOTS:
        for doll, prop in (('1', PROP_A), ('2', PROP_B)):
            q = f"query.property('{prop}')"
            vis.append({bone_name(spot, doll): f'math.mod({q}, 2) == 1' if bit == 1 else f'math.mod(math.floor({q} / {bit}), 2) == 1'})
    return {'format_version': '1.8.0', 'render_controllers': {f'controller.render.{TAG}_dolls': {
        'geometry': 'Geometry.marcus_doll', 'materials': [{'*': 'Material.default'}], 'textures': ['Texture.marcus_doll'],
        'part_visibility': vis}}}


def combos():
    """Every way to dress the 4 spots: (a, b) = (doll-1 mask, doll-2 mask), a spot holds at most one doll, not all empty."""
    out = []
    for a in range(16):
        for b in range(16):
            if a & b == 0 and (a | b):
                out.append((a, b))
    return out


def doll_at(a, b, bit):
    return '1' if a & bit else '2' if b & bit else '0'


def combo_key(a, b):
    return f'{a}_{b}'


def wear_name(a, b):
    parts = [f'{SHORT[s]} {doll_at(a, b, bit)}' for s, _, bit, _, _ in SPOTS if doll_at(a, b, bit) != '0']
    return f'ชุดตุ๊กตา Marcus ({", ".join(parts)})'


def wear_item(a, b):
    """The outfit item: hidden from the creative menu (the menu gives it), worn in the chest armour slot only."""
    key = combo_key(a, b)
    return {'format_version': '1.21.90', 'minecraft:item': {
        'description': {'identifier': f'{WEAR}{key}', 'menu_category': {'category': 'none'}},
        'components': {'minecraft:icon': {'textures': {'default': f'{TAG}_w_{key}'}},
                       'minecraft:display_name': {'value': wear_name(a, b)},
                       'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': False, 'minecraft:allow_off_hand': False,
                       'minecraft:wearable': {'slot': 'slot.armor.chest', 'protection': 0},
                       'minecraft:can_destroy_in_creative': False, 'minecraft:hover_text_color': 'light_purple'}}}


def wear_attachable(a, b):
    """Draws exactly the dolls of this outfit. The geometry's skeleton bones (root/waist/body/rightArm/leftArm) carry the
    player's names, so they follow the player's body and arms like armour does. Hidden in first person (the arm dolls
    would float in front of the camera) and while the item is only held in the main hand."""
    key = combo_key(a, b)
    return {'format_version': '1.10.0', 'minecraft:attachable': {'description': {
        'identifier': f'{WEAR}{key}',
        'materials': {'default': 'entity_alphatest'},
        'textures': {'default': TEX_PATH},
        'geometry': {'default': GEO_ID},
        'animations': {'hide': HIDE_ANIM},
        # never drawn from a hand: in the off-hand Bedrock draws it from the left-hand point (dolls float beside the
        # left arm - the user's screenshot 37), in the main hand it is only being carried
        'scripts': {'animate': [{'hide': "context.is_first_person || context.item_slot == 'main_hand' || context.item_slot == 'off_hand'"}]},
        'render_controllers': [f'controller.render.{TAG}_w_{key}']}}}


def render_controllers():
    """One controller per outfit with fixed part visibility (no Molang needed to pick the dolls)."""
    rcs = {}
    for a, b in combos():
        vis = [{'*': False}]
        for spot, _, bit, _, _ in SPOTS:
            d = doll_at(a, b, bit)
            if d != '0':
                vis.append({bone_name(spot, d): True})
        rcs[f'controller.render.{TAG}_w_{combo_key(a, b)}'] = {
            'geometry': 'Geometry.default', 'materials': [{'*': 'Material.default'}], 'textures': ['Texture.default'],
            'part_visibility': vis}
    return {'format_version': '1.8.0', 'render_controllers': rcs}


def hide_animation():
    bones = {bone_name(spot, doll): {'scale': 0} for spot, *_ in SPOTS for doll, _ in DOLLS}
    return {'format_version': '1.8.0', 'animations': {HIDE_ANIM: {'loop': True, 'bones': bones}}}


def combo_icon(a, b, doll_imgs):
    """64 x 64 item icon: 2 x 2 cells = back | shoulder / right hip | left hip, each with doll 1, doll 2 or a faint dot."""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (spot, _, bit, _, _) in enumerate(SPOTS):
        x, y = (i % 2) * 32, (i // 2) * 32
        doll = doll_at(a, b, bit)
        if doll == '0':
            d.ellipse((x + 12, y + 12, x + 19, y + 19), fill=(150, 150, 160, 140))
        else:
            img.alpha_composite(doll_imgs[doll], (x, y))
    return img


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
    old = [BP, RP] + [os.path.join(OUT, f) for f in os.listdir(OUT) if f.lower().endswith('.mcaddon')]
    for d in old:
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
    compact_geo(os.path.join(RP, f'models/entity/{TAG}_dolls.geo.json'), {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': GEO_ID, 'texture_width': atlas.W, 'texture_height': atlas.H,
                        'visible_bounds_width': 3, 'visible_bounds_height': 3.5, 'visible_bounds_offset': [0, 1.25, 0]},
        'bones': bones}]})
    p = os.path.join(RP, TEX_PATH + '.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    atlas_img.save(p)

    if EDITION == 'v1':
        # ---------------- RP: the dolls are drawn by the player entity (no item), shown from Marcus's properties
        write_json(os.path.join(RP, f'render_controllers/{TAG}_dolls.render_controllers.json'), render_controller_v1())
        write_json(os.path.join(RP, 'entity/player.entity.json'), player_rp_v1())
    else:
        # ---------------- RP: one attachable + render controller per outfit, the first-person / main-hand hide animation
        write_json(os.path.join(RP, f'render_controllers/{TAG}_wear.render_controllers.json'), render_controllers())
        write_json(os.path.join(RP, f'animations/{TAG}_hide.animation.json'), hide_animation())
        for a, b in combos():
            write_json(os.path.join(RP, f'attachables/{TAG}_w/{combo_key(a, b)}.json'), wear_attachable(a, b))

    # ---------------- pictures: item icons, menu icons (spot x doll), pack icon = the user's own
    tex_r = render_textures(textures)
    big = bb.render(to_render(dolls[('hip_r', '1')]), tex_r, bb.view_matrix(-20, -10), size=512, pad=0.04).resize((64, 64), Image.LANCZOS)
    a = np.asarray(big).copy()
    a[..., 3] = np.where(a[..., 3] > 60, 255, 0)
    os.makedirs(os.path.join(RP, 'textures/items'), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(os.path.join(RP, f'textures/items/{ED["menu_item"]}.png'))
    ui = os.path.join(RP, UI_DIR)
    os.makedirs(ui, exist_ok=True)
    for spot, *_ in SPOTS:
        for doll, _ in DOLLS:
            spot_icon(dolls[(spot, doll)], textures, spot).save(os.path.join(ui, f'{spot}_{doll}.png'))
        spot_icon(dolls[(spot, '1')], textures, spot, grey=True).save(os.path.join(ui, f'{spot}_0.png'))
    small = {}
    for doll, _ in DOLLS:
        img = bb.render(to_render(dolls[('hip_r', doll)]), tex_r, bb.view_matrix(-20, -10), size=512, pad=0.06)
        img.resize((128, 128), Image.LANCZOS).save(os.path.join(ui, f'doll_{doll}.png'))
        s = np.asarray(img.resize((32, 32), Image.LANCZOS)).copy()
        s[..., 3] = np.where(s[..., 3] > 70, 255, 0)  # crisp edges in the inventory
        small[doll] = Image.fromarray(s, 'RGBA')
    none = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    dn = ImageDraw.Draw(none)
    dn.line((14, 14, 50, 50), fill=(200, 40, 40, 255), width=9)
    dn.line((50, 14, 14, 50), fill=(200, 40, 40, 255), width=9)
    none.save(os.path.join(ui, 'none.png'))
    tex_data = {ED['menu_item']: {'textures': f'textures/items/{ED["menu_item"]}'}}
    if EDITION == 'v2':
        os.makedirs(os.path.join(RP, f'textures/items/{TAG}_w'), exist_ok=True)
        for a, b in combos():
            key = combo_key(a, b)
            combo_icon(a, b, small).save(os.path.join(RP, f'textures/items/{TAG}_w/{key}.png'))
            tex_data[f'{TAG}_w_{key}'] = {'textures': f'textures/items/{TAG}_w/{key}'}
    write_json(os.path.join(RP, 'textures/item_texture.json'),
               {'resource_pack_name': f'{ED["pack"]} RP', 'texture_name': 'atlas.items', 'texture_data': tex_data})

    # ---------------- RP manifest
    write_json(os.path.join(RP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': f'{ED["pack"]} RP', 'description': ED['desc'], 'uuid': UUIDS['rp'], 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [{'description': ED['desc'], 'type': 'resources', 'uuid': UUIDS['rp_res'], 'version': VERSION}],
        # v1: the RP pulls its BP (with the bridge player.json) up with it - keep Marcus RP above the other add-ons
        **({'dependencies': [{'uuid': UUIDS['bp'], 'version': VERSION}]} if EDITION == 'v1' else {})})

    # ---------------- BP: menu item, script + v1: bridge player.json / v2: outfit items
    write_json(os.path.join(BP, f'items/{ED["menu_item"]}.json'), {'format_version': '1.21.90', 'minecraft:item': {
        'description': {'identifier': ITEM_ID, 'menu_category': {'category': 'equipment'}},
        'components': {'minecraft:icon': {'textures': {'default': ED['menu_item']}}, 'minecraft:display_name': {'value': ITEM_NAME},
                       'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': False, 'minecraft:allow_off_hand': EDITION == 'v1',
                       'minecraft:can_destroy_in_creative': False, 'minecraft:glint': True, 'minecraft:hover_text_color': 'light_purple'}}})
    if EDITION == 'v1':
        write_json(os.path.join(BP, 'entities/player.json'), player_bp_bridge())
    else:
        for a, b in combos():
            write_json(os.path.join(BP, f'items/{TAG}_w/{combo_key(a, b)}.json'), wear_item(a, b))
    os.makedirs(os.path.join(BP, 'scripts'), exist_ok=True)
    spots_js = ',\n'.join(f'    {{ key: "{k}", bit: {bit}, name: "{name}" }}' for k, name, bit, _, _ in SPOTS)
    dolls_js = ',\n'.join(f'    {{ key: "{k}", name: "{name}" }}' for k, name in DOLLS)
    config_js = '\n'.join([
        f'const EDITION = "{EDITION}";',
        f'const MENU_ITEM = "{ITEM_ID}";',
        f'const WEAR = "{WEAR}";',
        f'const ICONS = "{UI_DIR}";',
        f'const MENU_NAME = "{ITEM_NAME}";',
        f'const PROP = {{ a: "{PROP_A}", b: "{PROP_B}" }};'])
    script = open(os.path.join(TOOLS, 'marcus_main.js'), encoding='utf-8').read()
    script = re.sub(r'/\* CONFIG \*/.*?/\* END CONFIG \*/', lambda _: f'/* CONFIG */\n{config_js}\n/* END CONFIG */', script, flags=re.S)
    script = re.sub(r'/\* SPOTS \*/.*?/\* END SPOTS \*/', lambda _: f'/* SPOTS */\n{spots_js},\n    /* END SPOTS */', script, flags=re.S)
    script = re.sub(r'/\* DOLLS \*/.*?/\* END DOLLS \*/', lambda _: f'/* DOLLS */\n{dolls_js},\n    /* END DOLLS */', script, flags=re.S)
    with open(os.path.join(TOOLS, 'marcus_main.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(script)
    shutil.copyfile(os.path.join(TOOLS, 'marcus_main.js'), os.path.join(BP, f'scripts/{TAG}_main.js'))
    write_json(os.path.join(BP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': f'{ED["pack"]} BP', 'description': ED['desc'], 'uuid': UUIDS['bp'], 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [
            {'description': ED['desc'], 'type': 'data', 'uuid': UUIDS['bp_data'], 'version': VERSION},
            {'description': 'Marcus doll menu', 'language': 'javascript', 'type': 'script', 'uuid': UUIDS['bp_script'], 'version': VERSION, 'entry': f'scripts/{TAG}_main.js'}],
        'dependencies': [{'uuid': UUIDS['rp'], 'version': VERSION},
                         {'module_name': '@minecraft/server', 'version': '2.0.0'},
                         {'module_name': '@minecraft/server-ui', 'version': '2.0.0'}]})
    for p in (BP, RP):
        shutil.copyfile(PACK_ICON, os.path.join(p, 'pack_icon.png'))

    # ---------------- .mcaddon (unlocked, fixed UUIDs) + a locked copy made with the user's own addon_lock.py
    files = {}
    for top in ('BP', 'RP'):
        for root, _, names_ in os.walk(os.path.join(OUT, top)):
            for fn in sorted(names_):
                full = os.path.join(root, fn)
                files[os.path.relpath(full, OUT).replace(os.sep, '/')] = open(full, 'rb').read()
    mc = os.path.join(OUT, ED['mcaddon'])
    with zipfile.ZipFile(mc, 'w', zipfile.ZIP_DEFLATED) as z:
        for k in sorted(files):
            z.writestr(k, files[k])
    print('wrote', mc, os.path.getsize(mc), 'bytes')
    if '--no-lock' not in sys.argv:
        locked_copy(files, mc)


LOCK_TOOL = r'E:\Auto Clothes\Auto Clothes - V2\tools'


def locked_copy(files, mc):
    """'<name> (ล็อก).mcaddon' = random UUIDs + obfuscated JS + encoded JSON, like the user's earlier locked Marcus.
    Only written when the JS really got locked (Deno from its cache)."""
    try:
        sys.path.insert(0, LOCK_TOOL)
        import addon_lock
    except Exception as e:
        print('no locked copy (addon_lock.py not found):', e)
        return
    log = []
    locked = addon_lock.lock_files(files, log=log.append)
    for line in log:
        print(line)
    js = [k for k in files if k.endswith('.js')]
    if any(locked[k] == files[k] for k in js):
        print('no locked copy: the JS could not be locked')
        return
    out = mc[:-len('.mcaddon')] + ' (ล็อก).mcaddon'
    addon_lock.write_mcaddon(locked, out)
    print('wrote', out, os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    main()

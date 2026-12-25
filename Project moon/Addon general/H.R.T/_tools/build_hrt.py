"""Builds the H.R.T addon (BP + RP + .mcaddon) from the three Blockbench models.

- H.R.T 10 (mb:hrt_10): twin swords, one in each hand; hits give Wither I; damage 20
- H.R.T 11 Violin (mb:hrt_11_violin) and H.R.T 11 Book (mb:hrt_11_book): decoration held in the hand
  (ids / names / file names / off hand as the user set them by hand on 5 Nov)
- violin playing = start -> loop -> end, animations from the user's rig _source/hrt_violin_play_bend.bbmodel
  (the user's Epic Fight arms, elbows bend, drawn with the player's skin).
  One violin since 7 Nov (user request): mb:hrt_11_violin plays the bend style; the second violin (normal vanilla-arm
  style, mb:hrt_11_violin_bend was the bend one) was removed. _source/hrt_violin_play.bbmodel (the old normal rig) is
  still read for the violin held in third person (its rest pose, where the bend start animation begins).
  in game: sneak + use the violin = play (start, then loop; you can walk), sneak = stop (end).
  The script only swaps the held item (playing -> ending -> violin); RP/entity/player.entity.json does the rest
  (see violin_playing below).
  The .bbmodel rigs are the user's files (made once by violin_rig.py): edit them in Blockbench, then rebuild.
"""
import base64, io, json, math, os, shutil, sys, uuid, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import bb

OUT = r'E:\Project moon\Addon general\H.R.T'
SRC = {k: os.path.join(OUT, '_source', f) for k, f in (('sword', 'pr_xop.bbmodel'), ('violin', 'pr_xop2.bbmodel'), ('book', 'pr_xop3.bbmodel'))}
PREVIEW = os.path.join(OUT, '_tools', 'preview')

# Player model points (Blockbench space: x = -Bedrock x). The item point of each hand is the player's rightItem /
# leftItem bone pivot: Bedrock [-6, 15, 1] and [6, 15, 1].
RIGHT_HAND_BB = np.array([6.0, 15.0, 1.0])
VIOLIN_TILT = 25
# fixed, so a rebuild updates the installed pack instead of adding a second one (raise VERSION for updates)
UUIDS = {'bp': '8403bee3-f633-4683-8b5b-6899835c1176', 'bp_data': 'd4d72811-cbfb-4751-b888-f32c045538c5', 'bp_script': '12ed9a16-88c0-4027-a086-2074e29a16a8',
         'rp': '0d040bd6-809f-40db-83eb-d216b76b40ca', 'rp_res': 'c054dc13-613d-423d-a47c-a5e2f1a6010d'}
VERSION = [1, 1, 9]
LEFT_HAND_BB = np.array([-6.0, 15.0, 1.0])
r4 = lambda v: [round(float(x), 4) for x in v]


def rz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def mesh_points(element):
    origin = np.array(element['origin'], float)
    R = bb.mesh_rot_matrix(*element.get('rotation', [0, 0, 0]))
    return np.array([R @ np.array(v, float) + origin for v in element['vertices'].values()])


class Content:
    """Elements of one bone, moved into place by p -> M @ p + t (Blockbench space). Cubes only take a translation."""

    def __init__(self, elements, uv_size, M=np.eye(3), t=np.zeros(3)):
        self.elements, self.uvw, self.uvh, self.M, self.t = elements, uv_size[0], uv_size[1], M, t

    def poly_mesh(self):
        meshes = [e for e in self.elements if e.get('type') == 'mesh']
        if not meshes:
            return None
        pm = {'normalized_uvs': True, 'positions': [], 'normals': [], 'uvs': [], 'polys': []}
        uv_index, normal_index = {}, {}
        for e in meshes:
            origin = np.array(e['origin'], float)
            R = bb.mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
            local = {k: np.array(v, float) for k, v in e['vertices'].items()}
            world = {k: self.M @ (R @ v + origin) + self.t for k, v in local.items()}
            sums = {k: np.zeros(3) for k in local}
            faces = []
            for face in e['faces'].values():
                keys = bb.sorted_quad(face['vertices'], local)
                if len(keys) >= 3:
                    a, b, c = (world[k] for k in keys[:3])
                    n = np.cross(b - a, c - a)
                    for k in keys:
                        sums[k] += n
                faces.append((keys, face))
            pos_index = {}
            for k, p in world.items():
                pos_index[k] = len(pm['positions'])
                pm['positions'].append(r4([-p[0], p[1], p[2]]))
                n = sums[k]
                ln = np.linalg.norm(n)
                n = n / ln if ln > 1e-12 else np.array([0, 1, 0])
                key = tuple(r4([-n[0], n[1], n[2]]))
                if key not in normal_index:
                    normal_index[key] = len(pm['normals'])
                    pm['normals'].append(list(key))
                normal_index[('v', id(e), k)] = normal_index[key]
            for keys, face in faces:
                poly = []
                for k in keys:
                    u, v = face['uv'][k]
                    uv = (round(u / self.uvw, 6), round((self.uvh - v) / self.uvh, 6))
                    if uv not in uv_index:
                        uv_index[uv] = len(pm['uvs'])
                        pm['uvs'].append(list(uv))
                    poly.append([pos_index[k], normal_index[('v', id(e), k)], uv_index[uv]])
                if len(poly) < 4:
                    poly += [poly[0]] * (4 - len(poly))
                pm['polys'].append(poly)
        return pm

    def cubes(self):
        out = []
        for e in self.elements:
            if e.get('type', 'cube') == 'mesh':
                continue
            assert np.allclose(self.M, np.eye(3)), 'cubes can only be moved, not rotated'
            f = np.array(e['from'], float) + self.t
            to = np.array(e['to'], float) + self.t
            size = to - f
            cube = {'origin': r4([-(f[0] + size[0]), f[1], f[2]]), 'size': r4(size)}
            if e.get('inflate'):
                cube['inflate'] = e['inflate']
            rot = e.get('rotation', [0, 0, 0])
            if any(rot):
                pivot = np.array(e['origin'], float) + self.t
                cube['pivot'] = r4([-pivot[0], pivot[1], pivot[2]])
                cube['rotation'] = [-rot[0], -rot[1], rot[2]]
            uv = {}
            for name, face in e['faces'].items():
                if face.get('texture') is None:
                    continue
                x1, y1, x2, y2 = face['uv']
                entry = {'uv': [x1, y1], 'uv_size': [round(x2 - x1, 4), round(y2 - y1, 4)]}
                if face.get('rotation'):
                    entry['uv_rotation'] = face['rotation']
                if name in ('up', 'down'):
                    entry['uv'] = [round(x1 + entry['uv_size'][0], 4), round(y1 + entry['uv_size'][1], 4)]
                    entry['uv_size'] = [-entry['uv_size'][0], -entry['uv_size'][1]]
                uv[name] = entry
            cube['uv'] = uv
            out.append(cube)
        return out

    def polygons(self):
        """For previews, already moved."""
        out = []
        for e in self.elements:
            for pts, uvs, ti in bb.polygons(e):
                out.append((pts @ self.M.T + self.t if e.get('type') == 'mesh' else pts + self.t, uvs, ti))
        return out


def bone(name, parent, pivot_bb, rotation=None, content=None, binding=None):
    b = {'name': name}
    if parent:
        b['parent'] = parent
    b['pivot'] = r4([-pivot_bb[0], pivot_bb[1], pivot_bb[2]])
    if rotation:
        b['rotation'] = rotation
    if binding:
        b['binding'] = binding
    if content:
        cubes = content.cubes()
        if cubes:
            b['cubes'] = cubes
        pm = content.poly_mesh()
        if pm:
            b['poly_mesh'] = pm
    return b


def geometry(identifier, tex, bones, bounds=(8, 8)):
    return {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': identifier, 'texture_width': tex[0], 'texture_height': tex[1],
                        'visible_bounds_width': bounds[0], 'visible_bounds_height': bounds[1], 'visible_bounds_offset': [0, 1.5, 0]},
        'bones': bones}]}


ARM_BONES = {
    'right': [bone('rightArm', None, [5, 22, 0]), bone('rightItem', 'rightArm', RIGHT_HAND_BB)],
    'left': [bone('leftArm', None, [-5, 22, 0]), bone('leftItem', 'leftArm', LEFT_HAND_BB)],
}


def sword_parts():
    m, tex, groups = bb.load(SRC['sword'])
    top = m['outliner'][0]['children']  # [sword 1, sword 2, music notes]
    by_uuid = {e['uuid']: e for e in m['elements']}

    def elements(group):
        out = []
        for c in group['children']:
            out += [by_uuid[c]] if isinstance(c, str) else elements(c)
        return out

    def upright(els, hand):
        """Turns one sword so the blade points +y, flat side kept, grip on the hand point."""
        blade, guard, pommel = els[0], els[1], els[5]  # long blade mesh, cross guard, pommel ornament
        g = mesh_points(guard).mean(0)
        p = mesh_points(pommel).mean(0)
        pts = mesh_points(blade)
        tip = pts[np.argmax(np.linalg.norm(pts[:, :2] - g[:2], axis=1))]
        axis = tip - p
        angle = math.degrees(math.atan2(axis[0], axis[1]))  # rotate about z so the axis points +y
        M = rz(angle)
        grip = (g + p) / 2  # the hand holds the handle between the guard and the pommel
        t = hand - M @ grip
        return M, t, angle, float(np.linalg.norm(axis))

    s1, s2, notes = elements(top[0]), elements(top[1]), elements(top[2])
    size = (tex[0]['uvw'], tex[0]['uvh'])
    M1, t1, a1, l1 = upright(s1, RIGHT_HAND_BB)
    M2, t2, a2, l2 = upright(s2, LEFT_HAND_BB)
    print(f'sword 1 turned {a1:.1f} deg, length {l1:.1f}; sword 2 turned {a2:.1f} deg, length {l2:.1f}')
    right = Content(s1, size, M1, t1)
    left = Content(s2, size, M2, t2)

    # icon: the two swords crossed corner to corner (handles at the bottom corners), fills a square slot
    def crossed(els, M, t, deg, z):
        pts = np.concatenate([p for p, _, _ in Content(els, size, M, t).polygons()])
        center = (pts.min(0) + pts.max(0)) / 2
        R = rz(deg)
        return Content(els, size, R @ M, R @ (t - center) + np.array([0, 0, z]))

    icon_polys = crossed(s1, M1, t1, 45, -1).polygons() + crossed(s2, M2, t2, -45, 1).polygons()
    return tex, right, left, icon_polys


def violin_parts():
    m, tex, groups = bb.load(SRC['violin'])
    by_uuid = {e['uuid']: e for e in m['elements']}
    violin = [e for path, e in groups if path and path[0] == 'violin']
    bow = [e for path, e in groups if path and path[0] == 'bone2']
    pts = np.concatenate([mesh_points(e) for e in violin])
    c = pts.mean(0)
    xy = pts[:, :2] - c[:2]
    w, vecs = np.linalg.eigh(np.cov(xy.T))
    d = vecs[:, np.argmax(w)]
    if d[1] < 0:
        d = -d  # body -> scroll points up
    angle = math.degrees(math.atan2(d[0], d[1]))
    # upright, then tipped 35 deg so that, once the bone turns it sideways (face out), the scroll leans forward out of
    # the arm and the body hangs back beside the leg instead of through it
    M = rz(VIOLIN_TILT) @ rz(angle)
    proj = xy @ d
    lo, hi = proj.min(), proj.max()
    neck = c[:2] + d * (lo + 0.66 * (hi - lo))  # the neck, between the body and the pegbox
    grip = np.array([neck[0], neck[1], c[2]])
    t = RIGHT_HAND_BB - M @ grip
    print(f'violin turned {angle:.1f} deg, length {hi - lo:.1f}')
    size = (tex[0]['uvw'], tex[0]['uvh'])
    return tex, Content(violin, size, M, t), Content(bow, size, M, t), Content(violin + bow, size)


def book_parts():
    m, tex, groups = bb.load(SRC['book'])
    els = [e for _, e in groups]
    pts = np.concatenate([np.concatenate([p for p, _, _ in bb.polygons(e)]) for e in els])
    lo, hi = pts.min(0), pts.max(0)
    top_edge = np.array([(lo[0] + hi[0]) / 2, hi[1], (lo[2] + hi[2]) / 2])  # held by the top edge, hanging below
    size = (tex[0]['uvw'], tex[0]['uvh'])
    print(f'book size {np.round(hi - lo, 2)}')
    return tex, Content(els, size, np.eye(3), RIGHT_HAND_BB - top_edge), Content(els, size)


# ---------------------------------------------------------------- files

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent='\t')
        f.write('\n')


def compact_geo(path, data):
    """Readable geometry: the long poly_mesh lists one entry per line."""
    text = json.dumps(data, ensure_ascii=False, indent='\t')
    import re
    text = re.sub(r'\[\s+(-?[\d.e-]+),\s+(-?[\d.e-]+)(?:,\s+(-?[\d.e-]+))?\s+\]',
                  lambda mm: '[' + ', '.join(g for g in mm.groups() if g is not None) + ']', text)
    text = re.sub(r'\[\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\]),\s+(\[[^\[\]]*\])\s+\]', r'[\1, \2, \3, \4]', text)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text + '\n')


# key: (identifier, display name, icon, BP file name, options) - as the user set them by hand on 5 Nov
ITEMS = {
    'sword': ('mb:hrt_10', 'H.R.T 10', 'hrt_10', 'H.R.T 10.json', {'damage': 20, 'group': 'itemGroup.name.sword'}),
    'book': ('mb:hrt_11_book', 'H.R.T 11 Book', 'hrt_book', 'H.R.T 11-Book.json', {'off_hand': True}),
    # plays the bend-arm (Epic Fight arms) style; 7 Nov: the only violin (the normal-arm one and "H.R.T 11 Violin Bend"
    # mb:hrt_11_violin_bend were merged into this one at the user's request)
    'violin': ('mb:hrt_11_violin', 'H.R.T 11 Violin', 'hrt_violin', 'H.R.T 11-Violin.json', {'off_hand': True}),
    # what the violin turns into while it is being played (not in the creative menu)
    'violin_playing': ('mb:hrt_11_violin_playing', 'H.R.T 11 Violin', 'hrt_violin', 'H.R.T 11-Violin Playing.json', {'category': 'none'}),
    'violin_ending': ('mb:hrt_11_violin_ending', 'H.R.T 11 Violin', 'hrt_violin', 'H.R.T 11-Violin Ending.json', {'category': 'none'}),
}


# tags of the violins while they are played: player.entity.json reads them with query.equipped_item_any_tag (like vanilla's
# spear check), which also works where there is no entity (skin / dressing room preview). query.is_item_name_any logged
# "called without a specified entity" there (1.1.6).
HELD_TAG = {k: f'mb:hrt_{k}' for k in ('violin_playing', 'violin_ending')}


def item(identifier, name, icon, damage=None, off_hand=False, group=None, category='equipment', tags=None):
    desc = {'identifier': identifier, 'menu_category': {'category': category}}
    if group:
        desc['menu_category']['group'] = group
    comps = {'minecraft:icon': {'textures': {'default': icon}}, 'minecraft:display_name': {'value': name}}
    if damage is not None:
        comps['minecraft:damage'] = {'value': damage}
    comps.update({'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': True, 'minecraft:allow_off_hand': off_hand, 'minecraft:can_destroy_in_creative': False})
    if tags:
        comps['minecraft:tags'] = {'tags': list(tags)}
    return {'format_version': '1.20.80', 'minecraft:item': {'description': desc, 'components': comps}}


def attachable(identifier, key, animations=None, animate=None):
    desc = {
        'identifier': identifier,
        'materials': {'default': 'entity_alphatest', 'enchanted': 'entity_alphatest_glint'},
        'textures': {'default': f'textures/attachables/{key}', 'enchanted': 'textures/misc/enchanted_item_glint'},
        'geometry': {'default': f'geometry.{key}'}}
    if animations:
        desc['animations'] = animations
        desc['scripts'] = {'animate': animate}
    desc['render_controllers'] = ['controller.render.item_default']
    return {'format_version': '1.10.0', 'minecraft:attachable': {'description': desc}}


def icon(polys, tex, view, size=64, supersample=8):
    big = bb.render(polys, tex, view, size=size * supersample, pad=0.03)
    small = big.resize((size, size), Image.LANCZOS)
    # thin parts (sword blades) fade when shrunk: make every visible pixel fully opaque again
    a = np.asarray(small).copy()
    a[..., 3] = np.where(a[..., 3] > 40, 255, 0)
    return Image.fromarray(a, 'RGBA')


IDLE_PREFIX = 'hrt_idle_'
VIOLIN_FIRST_PERSON = 'animation.hrt_violin.first_person'
VIOLIN_THIRD_PERSON = 'animation.hrt_violin.third_person'
VIOLIN_HIDE_ALL = 'animation.hrt_violin.hide_third_person'


def violin_idle_bones():
    """The held violin in third person = the props of the normal rig in its rest pose (where the start animation begins
    and the end animation finishes), on the same hand bones."""
    import violin_rig as VR
    rig = VR.read_rig('normal')
    vt = rig['violin_tex']
    ruv = (vt.get('uv_width') or vt['width'], vt.get('uv_height') or vt['height'])
    out = []
    for name, pr in rig['props'].items():
        if pr['parent'] not in ('rightItem', 'leftItem', 'rightArm', 'leftArm'):
            raise SystemExit(f"{VR.STYLES['normal']['path']}: '{name}' should sit under rightItem / leftItem / rightArm / leftArm")
        out.append(bone(IDLE_PREFIX + name, pr['parent'], pr['origin'], None, Content(pr['meshes'], ruv)))
    return out


def violin_idle_names():
    import violin_rig as VR
    return [IDLE_PREFIX + n for n in VR.read_rig('normal')['props']]


FP_SWORD = 'animation.hrt_10.first_person'
FP_BOOK, FP_BOOK_OFF = 'animation.hrt_book.first_person', 'animation.hrt_book.first_person_off_hand'
FP_VIOLIN_PLAY = {ph: f'animation.hrt_violin.first_person_{ph}' for ph in ('start', 'loop', 'end')}


TP_SWORD = 'animation.hrt_10.third_person'
TP_BOOK, TP_BOOK_OFF = 'animation.hrt_book.third_person', 'animation.hrt_book.third_person_off_hand'
# the user's names (6 Nov): the off hand has its own first / third person animation; third person = on the back
# (group violin-back, the user's copy of violin + bow; the root violin_hold is bound to the body in the off hand)
VIOLIN_FP_OFF = 'animation.hrt_violin.first_person_offhand'
VIOLIN_TP_OFF = 'animation.hrt_violin.third_person_offhand'
VIOLIN_ROOT = 'violin_hold'

# Blockbench's "Attachable Third Person" preview always puts a bound model on the RIGHT hand, arm turned 15 deg
# forward (js/formats/bedrock/attachable_preview.js): Blockbench space p -> AT + Rx(15) (p + OFF). In the off hand the
# violin root is bound to the body instead, so the build adds that same move to the root's key: in the game the back
# violin sits where the preview shows it.
TP_PREVIEW_AT, TP_PREVIEW_OFF, TP_PREVIEW_TILT = np.array([5.0, 22, 0]), np.array([1.0, -31, 1]), 15.0
GRIP_BB = np.array([0.0, 24, 0])


def preview_to_body(rot, pos):
    """Static root key (Bedrock rotation / position) made in the third-person preview -> the key for a body-bound root."""
    import violin_rig as VR
    R15 = bb.rot_matrix(TP_PREVIEW_TILT, 0, 0)
    R = R15 @ VR.bedrock_matrix(rot)
    off = TP_PREVIEW_AT + R15 @ (GRIP_BB + np.array([-pos[0], pos[1], pos[2]], float) + TP_PREVIEW_OFF) - GRIP_BB
    return VR.bedrock_euler(R), [round(float(-off[0]), 4), round(float(off[1]), 4), round(float(off[2]), 4)]


def body_to_preview(R_body, off_body):
    """The reverse (Blockbench-space matrix + offset of a body-bound root -> Bedrock key values for the preview)."""
    import violin_rig as VR
    R15 = bb.rot_matrix(TP_PREVIEW_TILT, 0, 0)
    off = R15.T @ (GRIP_BB + np.asarray(off_body, float) - TP_PREVIEW_AT) - GRIP_BB - TP_PREVIEW_OFF
    return VR.bedrock_euler(R15.T @ R_body), [round(float(-off[0]), 2), round(float(off[1]), 2), round(float(off[2]), 2)]


def item_rigs(stex, sword_r, sword_l, vtex, violin, bow, btex, book):
    """_source/*_item.bbmodel: the items as normal Blockbench attachables (root groups bound to the hand), made once from
    the original models, then read back every build: {key: (bones, uv size, {animation: Bedrock entry})}."""
    import item_rigs as IR
    import first_person as FP
    import violin_rig as VR

    def info(t):
        return {'name': t[0]['name'], 'png': t[0]['png'], 'w': t[0]['image'].size[0], 'h': t[0]['image'].size[1],
                'uvw': t[0]['uvw'], 'uvh': t[0]['uvh']}

    def bound(content, hand):  # the same model, moved so that the hand point is at the grip (0, 24, 0)
        return Content(content.elements, (content.uvw, content.uvh), content.M, content.t + (IR.GRIP - np.array(hand, float)))
    Z = [0, 0, 0]
    still = {'rotation': {0.0: Z}, 'position': {0.0: Z}}
    hide = {'scale': {0.0: Z}}
    G = tuple(IR.GRIP)

    IR.write('hrt_10', [
        {'name': 'hrt_right', 'pivot': G, 'rotation': [90, 0, -90], 'binding': "'rightitem'", 'content': bound(sword_r, RIGHT_HAND_BB)},
        {'name': 'hrt_left', 'pivot': G, 'rotation': [90, 0, 90], 'binding': "'leftitem'", 'content': bound(sword_l, LEFT_HAND_BB)}],
        info(stex), {FP_SWORD: {'loop': 'loop', 'length': 0, 'keys': {'hrt_right': still, 'hrt_left': hide}},
                     TP_SWORD: {'loop': 'loop', 'length': 0, 'keys': {'hrt_right': still, 'hrt_left': still}}})

    # book: one group on the hand it is held in; off hand: turned round (cover out) and, in first person, moved into
    # view on the left of the screen (the game does not raise the left arm there; a first guess to adjust)
    rot, pos = FP.guide_pose()
    T_r = FP.world_fn('book', {'book': 'rightItem', 'rightItem': 'rightArm'},
                      {'book': RIGHT_HAND_BB, 'rightItem': (6, 15, 1), 'rightArm': (5, 22, 0)}, {'book': [0, 90, 0]}, rot, pos)
    p0 = T_r(np.array(RIGHT_HAND_BB, float))
    R_r = np.stack([T_r(np.array(RIGHT_HAND_BB, float) + e) - p0 for e in np.eye(3)], 1)
    Sx = np.diag([-1.0, 1, 1])
    e_off = np.array(VR.bedrock_euler(Sx @ R_r @ Sx)) - np.array([0, 90, 0])
    q = Sx @ p0 - np.array(LEFT_HAND_BB, float) - np.array([0, 0, -1.0])
    IR.write('hrt_book', [
        {'name': 'book', 'pivot': G, 'rotation': [0, 90, 0], 'binding': IR.SLOT, 'content': bound(book, RIGHT_HAND_BB)}],
        info(btex), {FP_BOOK: {'loop': 'loop', 'length': 0, 'keys': {'book': still}},
                     FP_BOOK_OFF: {'loop': 'loop', 'length': 0, 'keys': {'book': {
                         'rotation': {0.0: [round(float(x), 2) for x in e_off]},
                         'position': {0.0: [round(float(-q[0]), 2), round(float(q[1]), 2), round(float(q[2]), 2)]}}}},
                     TP_BOOK: {'loop': 'loop', 'length': 0, 'keys': {'book': still}},
                     TP_BOOK_OFF: {'loop': 'loop', 'length': 0, 'keys': {'book': {'rotation': {0.0: [0, 180, 0]}, 'position': {0.0: Z}}}}})

    # violin: in the main hand the group is on the right hand (first person; third person shows the playing rig's rest
    # pose instead), in the off hand it is on the body: stored across the back (VIOLIN_TP_OFF, in preview space)
    vb, bb_ = bound(violin, RIGHT_HAND_BB), bound(bow, RIGHT_HAND_BB)
    R_rest = VR.bedrock_matrix([0, 90, 0])
    pts = np.concatenate([p for p, _, _ in vb.polygons()])
    pts = (pts - IR.GRIP) @ R_rest.T + IR.GRIP
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    long_, thin = vt[0], vt[2]
    # scroll end = the narrow end of the long axis: it goes up, over the left shoulder
    proj = (pts - c) @ long_
    ends = [pts[proj > np.percentile(proj, 90)], pts[proj < np.percentile(proj, 10)]]
    widths = [np.ptp((e - c) @ vt[1]) for e in ends]
    if widths[0] > widths[1]:
        long_ = -long_
    want_long = np.array([-0.42, 0.91, 0.0])
    want_long /= np.linalg.norm(want_long)
    want_thin = np.array([0.0, 0.0, 1.0])
    A = np.stack([long_, thin, np.cross(long_, thin)], 1)
    B = np.stack([want_long, want_thin, np.cross(want_long, want_thin)], 1)
    Rb = B @ A.T
    target_c = np.array([0.5, 17.5, 3.4])  # behind the back (body: x -4..4, y 12..24, z -2..2; back side z = +2)
    qb = target_c - IR.GRIP - Rb @ (c - IR.GRIP)
    rig = VR.read_rig('bend')
    loop_len = rig['animations'][VR.anim_name('bend', 'loop')]['length'] or 1.0
    bowing = first_person_bowing(bow, loop_len)['bones']['violin_bow']['position']
    IR.write('hrt_violin', [
        {'name': VIOLIN_ROOT, 'pivot': G, 'rotation': None, 'binding': "context.item_slot == 'off_hand' ? 'body' : 'rightitem'",
         'content': None, 'children': [
            {'name': 'violin', 'pivot': G, 'rotation': [0, 90, 0], 'binding': '', 'content': vb, 'children': [
                {'name': 'violin_bow', 'pivot': G, 'rotation': None, 'binding': '', 'content': bb_}]}]}],
        info(vtex), {
            VIOLIN_FIRST_PERSON: {'loop': 'loop', 'length': 0, 'keys': {'violin': still}},
            FP_VIOLIN_PLAY['start']: {'loop': 'hold', 'length': 0.5, 'keys': {'violin': {
                'rotation': {0.0: Z, 0.5: Z}, 'position': {0.0: Z, 0.5: Z}}}},
            FP_VIOLIN_PLAY['loop']: {'loop': 'loop', 'length': loop_len, 'keys': {'violin': still, 'violin_bow': {
                'position': {float(t): v for t, v in bowing.items()}}}},
            FP_VIOLIN_PLAY['end']: {'loop': 'hold', 'length': 0.5, 'keys': {'violin': {
                'rotation': {0.0: Z, 0.5: Z}, 'position': {0.0: Z, 0.5: Z}}}},
            VIOLIN_FP_OFF: {'loop': 'loop', 'length': 0, 'keys': {VIOLIN_ROOT: hide}},
            VIOLIN_THIRD_PERSON: {'loop': 'loop', 'length': 0, 'keys': {VIOLIN_ROOT: hide}},
            VIOLIN_TP_OFF: {'loop': 'loop', 'length': 0, 'keys': {VIOLIN_ROOT: {
                'rotation': {0.0: body_to_preview(Rb, qb)[0]}, 'position': {0.0: body_to_preview(Rb, qb)[1]}}}}})

    out = {k: IR.read(k, Content) for k in IR.RIGS}
    need = {'hrt_10': [FP_SWORD, TP_SWORD], 'hrt_book': [FP_BOOK, FP_BOOK_OFF, TP_BOOK, TP_BOOK_OFF],
            'hrt_violin': [VIOLIN_FIRST_PERSON, VIOLIN_FP_OFF, VIOLIN_THIRD_PERSON, VIOLIN_TP_OFF]}
    for k, names in need.items():
        missing = [n for n in names if n not in out[k][2]]
        if missing:
            raise SystemExit(f'{IR.RIGS[k]}: animations missing {missing} (keep the names)')
    # first person while playing (start / loop / end): the file's own if it has them, else the held first-person pose
    # (same bones hidden), the bow sliding in the loop
    va = out['hrt_violin'][2]
    for ph, length in (('start', 0.5), ('loop', loop_len), ('end', 0.5)):
        if FP_VIOLIN_PLAY[ph] in va:
            continue
        e = json.loads(json.dumps(va[VIOLIN_FIRST_PERSON]))
        e['loop'] = True if ph == 'loop' else 'hold_on_last_frame'
        e['animation_length'] = length
        if ph == 'loop':
            base = e['bones'].get('violin_bow', {}).get('position', [0, 0, 0])
            if not isinstance(base, list):
                raise SystemExit(f'{IR.RIGS["hrt_violin"]}: violin_bow position in {VIOLIN_FIRST_PERSON} must be one key')
            e['bones'].setdefault('violin_bow', {})['position'] = {
                t: [round(float(a) + float(b), 4) for a, b in zip(v, base)] for t, v in bowing.items()}
        va[FP_VIOLIN_PLAY[ph]] = {k: e[k] for k in ('loop', 'animation_length', 'bones')}
        print(f'  {FP_VIOLIN_PLAY[ph]}: not in hrt_violin_item.bbmodel, made from {VIOLIN_FIRST_PERSON}')
    return out


def first_person_bowing(bow, length, stroke=3.0):
    """First person: the bow (bone violin_bow, child of the held violin) slides along its own length and back,
    one stroke per loop. Offsets are in the model space of the bow's vertices (Blockbench x -> Bedrock -x)."""
    pts = np.concatenate([p for p, _, _ in bow.polygons()])
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    axis = vt[0] / np.linalg.norm(vt[0])
    v = lambda k: [round(-axis[0] * k, 3), round(axis[1] * k, 3), round(axis[2] * k, 3)]
    L = length
    return {'loop': True, 'animation_length': L, 'bones': {'violin_bow': {'position': {
        '0.0': v(0), str(round(L / 4, 4)): v(stroke), str(round(3 * L / 4, 4)): v(-stroke), str(round(L, 4)): v(0)}}}}


def violin_playing(RP, vtex, violin, bow, fp):
    """Writes everything for playing the violin (the bend style; the normal one was removed 7 Nov) into RP and returns
    the style table for the script.

    Everything runs on the player (RP/entity/player.entity.json, built from the newest vanilla one):
      - the held item tells every client what to show: mb:hrt_11_violin_playing = start -> loop,
        mb:hrt_11_violin_ending = end (the script only swaps the item)
      - controller.animation.hrt.violin_player runs after the game's own animations, so the head / arm keys
        (written as -this + value) replace walking swing, looking around, holding and attack poses; legs and body
        keep moving (you can walk while playing)
      - violin + bow are drawn on the player, on the bones they sit on in the rig (props geometry per style)
      - bend: the vanilla arm cubes are hidden (part_visibility, not scale) and the Epic Fight arms are drawn with the
        player's own skin; the hidden vanilla arm bones follow the bent arm (shoulder -> hand), so armour, items and
        other packs' accessories on the arm go along with it"""
    import violin_rig as VR
    anims, item_anims, styles, controller = {}, {}, [], {}
    idle = violin_idle_names()
    # held violin: first person keeps the violin + bow in the right hand (the left arm is not drawn there),
    # third person shows the rig's rest pose; the playing items show nothing in third person (the player draws it)
    # from _source/hrt_violin_item.bbmodel; the third-person held pose (rig rest pose bones) never shows with them
    for name in [VIOLIN_FIRST_PERSON, VIOLIN_FP_OFF, VIOLIN_TP_OFF, *FP_VIOLIN_PLAY.values()]:
        item_anims[name] = json.loads(json.dumps(fp[name]))
        for n in idle:
            item_anims[name]['bones'][n] = {'scale': 0}
    # off hand, third person: the root is on the body, not on the hand the preview shows -> add the preview's move
    root = item_anims[VIOLIN_TP_OFF]['bones'].setdefault(VIOLIN_ROOT, {})
    vals = []
    for ch in ('rotation', 'position'):
        v = root.get(ch, [0, 0, 0])
        v = [v] * 3 if isinstance(v, (int, float)) else v
        if not isinstance(v, list) or not all(isinstance(x, (int, float)) for x in v):
            raise SystemExit(f'{VIOLIN_TP_OFF}: {VIOLIN_ROOT} {ch} must be one plain key (move violin-back instead)')
        vals.append([float(x) for x in v])
    root['rotation'], root['position'] = preview_to_body(*vals)
    # first person while playing: start -> loop on the playing item, end on the ending item (from the first-person rig)
    controller['controller.animation.hrt_violin.first_person_play'] = {'initial_state': 'start', 'states': {
        'start': {'animations': ['fp_start'], 'transitions': [{'loop': 'query.all_animations_finished'}]},
        'loop': {'animations': ['fp_loop']}}}
    item_anims[VIOLIN_THIRD_PERSON] = json.loads(json.dumps(fp[VIOLIN_THIRD_PERSON]))
    hide_all = json.loads(json.dumps(fp.get(VIOLIN_HIDE_ALL) or {'loop': True, 'bones': {}}))
    for n in [VIOLIN_ROOT] + idle:
        hide_all['bones'][n] = {'scale': 0}
    item_anims[VIOLIN_HIDE_ALL] = hide_all

    tools = os.path.dirname(os.path.abspath(__file__))
    player = json.load(open(os.path.join(tools, 'vanilla', 'player.entity.json'), encoding='utf-8'))
    vanilla_rc = json.load(open(os.path.join(tools, 'vanilla', 'player.render_controllers.json'), encoding='utf-8'))['render_controllers']
    d = player['minecraft:client_entity']['description']
    d['textures']['hrt_violin'] = 'textures/attachables/hrt_violin'

    # which violin item is in the main hand: 1 playing, 2 ending (one violin since 7 Nov, the bend style)
    held = lambda key: f"query.equipped_item_any_tag('slot.weapon.mainhand', '{HELD_TAG[key]}')"
    d['scripts']['pre_animation'] += [
        f"variable.hrt_violin = {held('violin_playing')} ? 1 : ({held('violin_ending')} ? 2 : 0);",
        'variable.hrt_violin_bend = variable.hrt_violin > 0;',
        # slim (3 px arm) skin: the game sets short_arm_offset_right to 0.5 for slim skins, 0 for wide ones (it uses it in its
        # first-person arm animations; set once the player has been in first person). ?? = 0 (wide) while it is unset
        'variable.hrt_slim = (variable.short_arm_offset_right ?? 0.0) > 0.25;']
    third = '!variable.is_first_person && !variable.map_face_icon && !query.is_spectator'
    rcs, extra_rc = {}, []
    states = {'default': {'transitions': []}, 'fp': {'transitions': [{'default': '!variable.is_first_person'}]}}

    vsrc = Image.open(io.BytesIO(vtex[0]['png'])).convert('RGBA')
    for style in ('bend',):  # 7 Nov: the normal (vanilla arm) style was removed at the user's request
        cfg = VR.STYLES[style]
        rig = VR.read_rig(style)
        groups, props = rig['groups'], rig['props']
        if not props:
            raise SystemExit(f"{cfg['path']}: no violin / bow found (a group holding the mesh)")
        short = 'b'
        playing, ending = 'violin_playing', 'violin_ending'
        code_play, code_end = 1, 2

        # ---- animations (the user's keys; bend also gets keys that make the hidden vanilla arms follow)
        lengths = {}
        for phase in VR.PHASES:
            name = VR.anim_name(style, phase)
            a = rig['animations'].get(name)
            if a is None:
                raise SystemExit(f"{cfg['path']}: the animation {name} is missing (start / loop / end are all needed)")
            extra = {}
            if style == 'bend':
                # the hidden vanilla arms always follow the Epic Fight arms: their keys are made here every build;
                # rightArm / leftArm keys in the rig (e.g. imported from the pack's animation file) are not used
                a = dict(a, bones={b: c for b, c in a['bones'].items() if b not in ('rightArm', 'leftArm')})
                for side, van in (('right', 'rightArm'), ('left', 'leftArm')):
                    f = VR.vanilla_arm_follow(rig, a, side)
                    if f:
                        extra[van] = f
            anims[name] = VR.animation_json(a, extra)
            lengths[phase] = a['length']
            d['animations'][f'hrt_{short}_{phase}'] = name

        # ---- controller states (client side, from the held item); third person only: in first person ('fp') the game's
        #      own arms stay (the held violin in first person hangs on them), back in third person it goes on looping
        tp = '!variable.is_first_person'
        st = states['default']['transitions']
        st += [{f'{short}_start': f'{tp} && variable.hrt_violin == {code_play}'}, {f'{short}_end': f'{tp} && variable.hrt_violin == {code_end}'}]
        states['fp']['transitions'][:0] = [{f'{short}_loop': f'{tp} && variable.hrt_violin == {code_play}'},
                                           {f'{short}_end': f'{tp} && variable.hrt_violin == {code_end}'}]
        leave = f'variable.hrt_violin != {code_play} && variable.hrt_violin != {code_end}'
        to_fp = {'fp': 'variable.is_first_person'}
        states[f'{short}_start'] = {'animations': [f'hrt_{short}_start'], 'transitions': [to_fp,
            {f'{short}_loop': f'variable.hrt_violin == {code_play} && query.all_animations_finished'},
            {f'{short}_end': f'variable.hrt_violin == {code_end}'}, {'default': leave}]}
        states[f'{short}_loop'] = {'animations': [f'hrt_{short}_loop'], 'transitions': [to_fp,
            {f'{short}_end': f'variable.hrt_violin == {code_end}'}, {'default': leave}]}
        states[f'{short}_end'] = {'animations': [f'hrt_{short}_end'], 'transitions': [to_fp, {'default': f'variable.hrt_violin != {code_end}'}]}

        # ---- violin + bow geometry: the bones from the rig down to them (pivots only) + the props
        vt = rig['violin_tex']
        ruv = (vt.get('uv_width') or vt['width'], vt.get('uv_height') or vt['height'])
        need = set()
        for pr in props.values():
            q = pr['parent']
            while q:
                need.add(q)
                q = groups[q]['parent']
        bones_out = [bone(n, g['parent'], g['origin']) for n, g in groups.items() if n in need]
        bones_out += [bone(n, pr['parent'], pr['origin'], None, Content(pr['meshes'], ruv)) for n, pr in props.items()]
        compact_geo(os.path.join(RP, f'models/entity/hrt_violin_props_{style}.geo.json'),
                    geometry(f'geometry.hrt_violin_props_{style}', ruv, bones_out, (5, 5)))
        d['geometry'][f'hrt_props_{style}'] = f'geometry.hrt_violin_props_{style}'
        # texture: the rig's own if it was repainted, else the violin texture the held violin uses
        rimg = Image.open(io.BytesIO(base64.b64decode(vt['source'].split(',', 1)[1]))).convert('RGBA')
        tex_key = 'hrt_violin'
        if rimg.size != vsrc.size or np.any(np.asarray(rimg) != np.asarray(vsrc)):
            tex_key = f'hrt_violin_{style}'
            rimg.save(os.path.join(RP, f'textures/attachables/{tex_key}.png'))
            d['textures'][tex_key] = f'textures/attachables/{tex_key}'
        rcs[f'controller.render.hrt_violin_props_{style}'] = {
            'geometry': f'Geometry.hrt_props_{style}', 'materials': [{'*': 'Material.default'}], 'textures': [f'Texture.{tex_key}']}
        extra_rc.append({f'controller.render.hrt_violin_props_{style}': f'{third} && variable.hrt_violin_{style}'})

        if style == 'bend':
            # the Epic Fight arms from the rig (any extra bone with cubes), drawn with the player's skin
            arms = [n for n, g in groups.items() if n not in VR.VANILLA and g['cubes']]
            if not arms:
                raise SystemExit(f"{cfg['path']}: no Epic Fight arm cubes found")
            need = set()
            for n in arms:
                q = groups[n]['parent']
                while q:
                    if q not in arms:
                        need.add(q)
                    q = groups[q]['parent']
            # two versions, wide and slim skins: the arm cubes (size, position, UV) from _source/hrt_bend_arms_wide /
            # _slim.bbmodel (made once from the rig, then the user's files); bones and pivots from the rig
            import bend_arms as BA
            for p_ in BA.make():
                print('  made', p_)
            for slim in (False, True):
                sfx, kind = ('_slim', 'slim') if slim else ('', 'wide')
                fcubes, forigins, fuv = BA.read(kind)
                missing = [n for n in arms if not fcubes.get(n)]
                if missing:
                    raise SystemExit(f'{BA.FILES[kind]}: no cubes in {missing} (keep the group names)')
                for n in arms:
                    if not np.allclose(forigins[n], groups[n]['origin'], atol=1e-3):
                        print(f'  note: {os.path.basename(BA.FILES[kind])} {n} pivot {forigins[n]} differs from the rig '
                              f'{groups[n]["origin"]} - the rig\'s pivot is used (the animations turn about it)')
                arm_bones = [bone(n, g['parent'], g['origin']) for n, g in groups.items() if n in need]
                arm_bones += [bone(n, groups[n]['parent'], groups[n]['origin'], None, Content(fcubes[n], fuv)) for n in arms]
                write_json(os.path.join(RP, f'models/entity/hrt_violin_bend_arms{sfx}.geo.json'),
                           geometry(f'geometry.hrt_violin_bend_arms{sfx}', rig['resolution'], arm_bones, (3, 3.5)))
                d['geometry'][f'hrt_bend_arms{sfx}'] = f'geometry.hrt_violin_bend_arms{sfx}'
            rcs['controller.render.hrt_violin_bend_arms'] = {
                'geometry': 'variable.hrt_slim ? Geometry.hrt_bend_arms_slim : Geometry.hrt_bend_arms',
                'materials': [{'*': 'Material.default'}], 'textures': ['Texture.default']}
            extra_rc.insert(0, {'controller.render.hrt_violin_bend_arms': f'{third} && variable.hrt_violin_bend'})

        # first person: the first-person rig's playing animations (start -> loop, end); third person: hidden
        # (the player draws violin + bow)
        write_json(os.path.join(RP, f'attachables/hrt_{playing}.entity.json'), attachable(ITEMS[playing][0], 'hrt_violin', {
            'fp_play': 'controller.animation.hrt_violin.first_person_play', 'fp_start': FP_VIOLIN_PLAY['start'],
            'fp_loop': FP_VIOLIN_PLAY['loop'], 'hide': VIOLIN_HIDE_ALL}, ['fp_play', {'hide': '!context.is_first_person'}]))
        write_json(os.path.join(RP, f'attachables/hrt_{ending}.entity.json'), attachable(ITEMS[ending][0], 'hrt_violin', {
            'fp_end': FP_VIOLIN_PLAY['end'], 'hide': VIOLIN_HIDE_ALL},
            [{'fp_end': 'context.is_first_person'}, {'hide': '!context.is_first_person'}]))
        styles.append({'key': style, 'item': ITEMS['violin'][0],
                       'playing': ITEMS[playing][0], 'ending': ITEMS[ending][0],
                       # the item stays "ending" until the end animation is over (+ a little for lag)
                       'endTicks': max(1, math.ceil(lengths['end'] * 20)) + 2})

    # ---- the player's own third person model: vanilla, but the arm cubes hide while the bend style plays
    tp = json.loads(json.dumps(vanilla_rc['controller.render.player.third_person']))
    vis = []
    for entry in tp['part_visibility']:
        (k, v), = entry.items()
        if k in ('rightArmArmor', 'leftArmArmor'):
            v = f'({v}) && !variable.hrt_violin_bend'
        vis.append({k: v})
    vis += [{k: '!variable.hrt_violin_bend'} for k in ('rightArm', 'rightSleeve', 'leftArm', 'leftSleeve')]
    tp['part_visibility'] = vis
    rcs = {'controller.render.hrt_player.third_person': tp, **rcs}
    out_rc = []
    for entry in d['render_controllers']:
        (k, v), = entry.items() if isinstance(entry, dict) else ((entry, 'true'),)
        out_rc.append({'controller.render.hrt_player.third_person': v} if k == 'controller.render.player.third_person' else entry)
    assert any('controller.render.hrt_player.third_person' in e for e in out_rc if isinstance(e, dict))
    d['render_controllers'] = out_rc + extra_rc

    controller['controller.animation.hrt.violin_player'] = {'initial_state': 'default', 'states': states}
    # the game's look-around turns the head relative to the ENTITY (relative_to), so -this alone could not hold the head:
    # it swayed when the camera moved. While a playing violin is held it is switched off; the head follows the animation
    vanilla_look = d['animations']['look_at_target']
    d['animations']['hrt_vanilla_look_at_target'] = vanilla_look
    d['animations']['look_at_target'] = 'controller.animation.hrt.look_at_target'
    controller['controller.animation.hrt.look_at_target'] = {'initial_state': 'look', 'states': {
        'look': {'animations': ['hrt_vanilla_look_at_target'], 'transitions': [{'still': 'variable.hrt_violin > 0'}]},
        'still': {'transitions': [{'look': 'variable.hrt_violin == 0'}]}}}
    d['animations']['hrt_violin_player'] = 'controller.animation.hrt.violin_player'
    d['scripts']['animate'].append('hrt_violin_player')  # last: runs after the game's own animations

    write_json(os.path.join(RP, 'entity/player.entity.json'), player)
    write_json(os.path.join(RP, 'render_controllers/hrt_violin.render_controllers.json'), {'format_version': '1.8.0', 'render_controllers': rcs})
    write_json(os.path.join(RP, 'animations/hrt_violin_play.animation.json'), {'format_version': '1.8.0', 'animations': anims})
    write_json(os.path.join(RP, 'animations/hrt_violin_items.animation.json'), {'format_version': '1.8.0', 'animations': item_anims})
    write_json(os.path.join(RP, 'animation_controllers/hrt_violin.animation_controllers.json'),
               {'format_version': '1.10.0', 'animation_controllers': controller})
    return styles


def main():
    os.makedirs(PREVIEW, exist_ok=True)
    stex, sword_r, sword_l, sword_icon = sword_parts()
    vtex, violin, bow, violin_all = violin_parts()
    btex, book, book_all = book_parts()

    BP, RP = os.path.join(OUT, 'BP'), os.path.join(OUT, 'RP')
    # the previous BP / RP may hold hand edits: they are moved to _backup, never deleted
    import datetime
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H.%M.%S')
    for d in (BP, RP):
        if os.path.exists(d):
            dest = os.path.join(OUT, '_backup', stamp, os.path.basename(d))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(d, dest)

    # ---------------- RP: geometry
    sw_tex = (stex[0]['uvw'], stex[0]['uvh'])
    # the three items: _source/*_item.bbmodel (normal Blockbench attachables, the user's files once made)
    items = item_rigs(stex, sword_r, sword_l, vtex, violin, bow, btex, book)
    compact_geo(os.path.join(RP, 'models/entity/hrt_10.geo.json'), geometry('geometry.hrt_10', items['hrt_10'][1], items['hrt_10'][0]))
    # violin: the item rig + (third person, main hand) the playing rig's rest pose on the arm bones
    compact_geo(os.path.join(RP, 'models/entity/hrt_violin.geo.json'), geometry('geometry.hrt_violin', items['hrt_violin'][1], [
        *items['hrt_violin'][0], *ARM_BONES['right'], *ARM_BONES['left'], *violin_idle_bones()], (4, 4)))
    compact_geo(os.path.join(RP, 'models/entity/hrt_book.geo.json'), geometry('geometry.hrt_book', items['hrt_book'][1], items['hrt_book'][0], (4, 4)))

    # ---------------- RP: textures
    for key, tex in (('hrt_10', stex), ('hrt_violin', vtex), ('hrt_book', btex)):
        p = os.path.join(RP, f'textures/attachables/{key}.png')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(tex[0]['png'])
    os.makedirs(os.path.join(RP, 'textures/items'), exist_ok=True)
    front = bb.view_matrix(0, 0)
    icon(sword_icon, stex, front).save(os.path.join(RP, 'textures/items/hrt_10.png'))
    icon(violin_all.polygons(), vtex, front).save(os.path.join(RP, 'textures/items/hrt_violin.png'))
    icon(book_all.polygons(), btex, bb.view_matrix(30, -20)).save(os.path.join(RP, 'textures/items/hrt_book.png'))
    write_json(os.path.join(RP, 'textures/item_texture.json'), {'resource_pack_name': 'H.R.T RP', 'texture_name': 'atlas.items', 'texture_data': {
        k: {'textures': f'textures/items/{k}'} for k in ('hrt_10', 'hrt_violin', 'hrt_book')}})

    # ---------------- violin playing: two styles x (start / loop / end), from the user's rigs
    script_styles = violin_playing(RP, vtex, violin, bow, items['hrt_violin'][2])

    # ---------------- RP: attachables + animations
    fp, tp = 'context.is_first_person', '!context.is_first_person'
    main, off = "context.item_slot == 'main_hand'", "context.item_slot == 'off_hand'"
    write_json(os.path.join(RP, 'attachables/hrt_10.entity.json'), attachable(ITEMS['sword'][0], 'hrt_10',
        {'first_person': FP_SWORD, 'third_person': TP_SWORD}, [{'first_person': f'{fp} && {main}'}, {'third_person': tp}]))
    write_json(os.path.join(RP, 'animations/hrt_10.animation.json'), {'format_version': '1.8.0', 'animations': {
        n: items['hrt_10'][2][n] for n in (FP_SWORD, TP_SWORD)}})  # from _source/hrt_10_item.bbmodel
    for key in ('violin',):  # main hand: first person from the item rig, third person the playing rig's
        write_json(os.path.join(RP, f'attachables/hrt_{key}.entity.json'), attachable(ITEMS[key][0], 'hrt_violin', {
            'first_person': VIOLIN_FIRST_PERSON, 'first_person_off_hand': VIOLIN_FP_OFF,
            'third_person': VIOLIN_THIRD_PERSON, 'third_person_off_hand': VIOLIN_TP_OFF}, [
            {'first_person': f'{fp} && {main}'}, {'first_person_off_hand': f'{fp} && {off}'},
            {'third_person': f'{tp} && {main}'}, {'third_person_off_hand': f'{tp} && {off}'}]))  # off hand: on the back
    # the book shows in the hand it is held in: main hand = right, off hand = left
    write_json(os.path.join(RP, 'attachables/hrt_book.entity.json'), attachable(ITEMS['book'][0], 'hrt_book',
        {'first_person': FP_BOOK, 'first_person_off_hand': FP_BOOK_OFF, 'third_person': TP_BOOK, 'third_person_off_hand': TP_BOOK_OFF},
        [{'first_person': f'{fp} && {main}'}, {'first_person_off_hand': f'{fp} && {off}'},
         {'third_person': f'{tp} && {main}'}, {'third_person_off_hand': f'{tp} && {off}'}]))
    write_json(os.path.join(RP, 'animations/hrt_book.animation.json'), {'format_version': '1.8.0', 'animations': {
        n: items['hrt_book'][2][n] for n in (FP_BOOK, FP_BOOK_OFF, TP_BOOK, TP_BOOK_OFF)}})  # _source/hrt_book_item.bbmodel

    # ---------------- RP: manifest, icon
    rp_uuid = UUIDS['rp']
    write_json(os.path.join(RP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'H.R.T RP', 'description': 'Moonveil bunny RP', 'uuid': rp_uuid, 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [{'description': 'Moonveil bunny RP', 'type': 'resources', 'uuid': UUIDS['rp_res'], 'version': VERSION}]})

    # ---------------- BP
    for key, (identifier, name, icon_name, filename, extra) in ITEMS.items():
        write_json(os.path.join(BP, 'items', filename), item(identifier, name, icon_name, **extra,
                                                             tags=[HELD_TAG[key]] if key in HELD_TAG else None))
    os.makedirs(os.path.join(BP, 'scripts'), exist_ok=True)
    import re
    js_path = os.path.join(os.path.dirname(__file__), 'hrt_main.js')
    js = open(js_path, encoding='utf-8').read()
    table = ',\n'.join('    ' + json.dumps(st, ensure_ascii=False) for st in script_styles)
    js = re.sub(r'/\* STYLES \*/.*?/\* END STYLES \*/', lambda _: f'/* STYLES */\n{table},\n    /* END STYLES */', js, flags=re.S)
    with open(js_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(js)
    shutil.copyfile(js_path, os.path.join(BP, 'scripts/main.js'))
    write_json(os.path.join(BP, 'manifest.json'), {'format_version': 2, 'header': {
        'name': 'H.R.T BP', 'description': 'Moonveil bunny BP', 'uuid': UUIDS['bp'], 'version': VERSION, 'min_engine_version': [1, 21, 90]},
        'modules': [
            {'description': 'Moonveil bunny BP', 'type': 'data', 'uuid': UUIDS['bp_data'], 'version': VERSION},
            {'description': 'H.R.T 10: Wither on hit / H.R.T 11 Violin: sneak + use to play, sneak to stop', 'language': 'javascript', 'type': 'script', 'uuid': UUIDS['bp_script'], 'version': VERSION, 'entry': 'scripts/main.js'}],
        'dependencies': [{'uuid': rp_uuid, 'version': VERSION}, {'module_name': '@minecraft/server', 'version': '2.0.0'}]})

    # pack icons: the user's own (they replaced the generated crossed-swords icon by hand)
    for p in (BP, RP):
        shutil.copyfile(os.path.join(OUT, '_source', 'pack_icon.png'), os.path.join(p, 'pack_icon.png'))

    # ---------------- .mcaddon
    mc = os.path.join(OUT, 'H.R.T.mcaddon')
    with zipfile.ZipFile(mc, 'w', zipfile.ZIP_DEFLATED) as z:
        for top in ('BP', 'RP'):
            for root, _, files in os.walk(os.path.join(OUT, top)):
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    z.write(full, os.path.relpath(full, OUT).replace('\\', '/'))
    print('wrote', mc, os.path.getsize(mc), 'bytes')


if __name__ == '__main__':
    main()

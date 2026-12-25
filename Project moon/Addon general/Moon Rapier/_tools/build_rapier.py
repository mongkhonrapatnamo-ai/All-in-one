"""Moon Rapier (item moon:rapier, "Rapier", damage 10): builds BP + RP + "Moon Rapier.mcaddon".

Source files (each made ONCE by this script, then it is the user's file; the build reads it every time):
  _source\\rapier_model.bbmodel  the user's model as made in Blockbench (17 Nov 2026: a rough placeholder, copied from
                        Downloads\\model.bbmodel). Its first top-level group ('bone') has its pivot where the hand
                        grips the handle.
  "Rapier ท่า idle + attack.bbmodel" (project folder)  THIRD PERSON: a plain person (vanilla player bone names, like the
                        H.R.T violin rig) holding the rapier. Animations animation.moon_rapier.idle (loop) and
                        animation.moon_rapier.attack (once), keyed on rightArm / leftArm / rightItem (rightItem = the
                        wrist; the held rapier follows it in game). The rapier group in it is only for looking at
                        (locked; keys on it are ignored). Exported to RP\\animations\\moon_rapier_player.animation.json.
  _source\\rapier_item.bbmodel   FIRST PERSON + the held geometry: a normal Blockbench ATTACHABLE (Animate tab:
                        "Attachable First Person"). Root group 'rapier' is bound to the right hand ('rightitem'); inside
                        a bound group the hand point is (0, 24, 0) (same as H.R.T, checked in game there). Animations
                        animation.moon_rapier.idle_first_person (loop) / attack_first_person (once, override).
                        Exported to RP\\animations\\moon_rapier.animation.json.

In game:
  - third person: BP\\scripts\\main.js plays the person-rig animations on the player with playAnimation (no
    player.entity.json in this pack, so it does not clash with Epic Fight / wardrobe / H.R.T). Idle while the rapier is
    in the main hand (restarted every loop), attack on every attack swing (world.afterEvents.playerSwingStart,
    @minecraft/server 2.7.0, the version the user's Epic Fight packs run). Both stop in first person
    (stopExpression variable.is_first_person) and when the rapier leaves the hand. override_previous_animation, so the
    vanilla arm swing / holding pose do not add on top.
  - first person: the attachable plays idle_first_person; controller.animation.moon_rapier.attack plays
    attack_first_person when the holder swings (c.owning_entity->v.attack_time, public on the vanilla player since
    1.21.130, the same way the vanilla spear attachable reads player variables).

Usage (from the project folder):
  python _tools\\build_rapier.py                 build. First: animations the user exported from Blockbench into
                                                RP\\animations are carried into the matching bbmodel (if the export is
                                                newer); old BP/RP go to _backup.
  python _tools\\build_rapier.py model <file>    put a new model (.bbmodel) into both rigs, keeping the animations
                                                (rigs backed up first). Then build.
  python _tools\\build_rapier.py rig --force     remake the item rig from rapier_model.bbmodel (backup first)
  python _tools\\build_rapier.py person --force  remake the person rig (backup first)
  python _tools\\build_rapier.py preview         only render _tools\\preview\\*.png
"""
import base64, copy, io, json, math, os, random, re, shutil, sys, time, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, '_source')
BACKUP = os.path.join(ROOT, '_backup')
PREVIEW = os.path.join(HERE, 'preview')
MODEL = os.path.join(SRC, 'rapier_model.bbmodel')
RIG = os.path.join(SRC, 'rapier_item.bbmodel')
BP_DIR = os.path.join(ROOT, 'BP')
LAST_BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'last_build.json')  # sha of written anim files
RP_DIR = os.path.join(ROOT, 'RP')
MCADDON = os.path.join(ROOT, 'Moon Rapier.mcaddon')

ITEM_ID = 'moon:rapier'
KEY = 'moon_rapier'
NAME = 'Rapier'
DAMAGE = 10
VERSION = [1, 0, 23]  # 1.0.2 / 1.0.4 were the user's own bumps (19 Nov); 1.0.5 = smooth (client-side cross-fades)
MIN_ENGINE = [1, 21, 130]  # public variable.attack_time on the vanilla player
UUIDS = {'bp': '984ff043-cf60-47f8-8e01-dde01a94f106', 'bp_data': '03573367-3c95-44aa-a7de-35256a8e392e',
         'rp': '6acf90a7-ca28-4d2a-9811-0e057d3215f7', 'rp_res': '81faf062-3fff-434e-bbab-92d17512ba7c',
         'bp_script': 'b474c8db-2326-4afa-8e3e-945dab409d3d'}
SERVER_MODULE = '2.7.0'  # same as the user's Epic Fight packs; has world.afterEvents.playerSwingStart

ROOT_GROUP = 'rapier'
HAND = np.array([0.0, 24.0, 0.0])  # hand point inside a bound group (Blockbench space)
BINDING = "'rightitem'"
REST_BB = (-90.0, 0.0, 0.0)  # root rest rotation (Blockbench values): blade (model +y) forward, knuckle bow down
ANIM = {n: f'animation.{KEY}.{n}' for n in ('idle_first_person', 'attack_first_person')}
ATTACK_LEN = 0.35

PERSON_RIG = os.path.join(ROOT, 'Rapier ท่า idle + attack.bbmodel')
PA = f'animation.{KEY}.'  # the person-rig animation names the script looks for (the user's own names):
#   idle (loop) - required; idle2 (played after 10 s standing still); idle3 (while moving, no leg keys);
#   attack-1, attack-2, ... = the combo hits (next hit starts when the one before ends, if clicked again);
#   attack-N-end = the recovery after hit N when no further click (attack-<last>-end closes the full combo).
MOVE_SUFFIX = '_move'      # generated copies of attacks / recoveries without leg keys, used while moving
LEG_BONES = ('rightLeg', 'leftLeg')
IDLE2_EVERY = 10.0         # seconds standing still before idle2
CONVERT_TOL = 0.25         # px: max error allowed when turning rapier-group keys into rightItem keys
HEAD_KEEP = ('idle2',)     # only these keep head keys; everywhere else the game's look-at moves the head (user, 19 Nov)
SLACK_TICKS = 1            # extra tick before a chained switch, so the client has shown the clip's last frame
HOLD_TICKS = 6             # combo window: after a hit its last pose is held this long waiting for the next click
PHASE_STEP = 5             # ticks between the sampled phases of loops / idle2 for transition clips
BLEND = {'attack': 0.1, 'end': 0.1, 'idle': 0.2, 'idle2': 0.2, 'idle3': 0.25}  # seconds a transition eases in
POSE_TOL = (1.0, 0.15)     # deg / px: below this two poses count as the same (no transition clip)
PLAYER_ANIM_FILE = f'{KEY}_player.animation.json'
ITEM_ANIM_FILE = f'{KEY}.animation.json'
# vanilla player bones (Blockbench space pivots), parent
PLAYER_GROUPS = [('root', None, (0, 0, 0)), ('waist', 'root', (0, 12, 0)), ('body', 'waist', (0, 24, 0)),
                 ('head', 'body', (0, 24, 0)), ('rightArm', 'body', (5, 22, 0)), ('rightItem', 'rightArm', (6, 15, 1)),
                 ('leftArm', 'body', (-5, 22, 0)), ('leftItem', 'leftArm', (-6, 15, 1)),
                 ('rightLeg', 'root', (1.9, 12, 0)), ('leftLeg', 'root', (-1.9, 12, 0))]
PLAYER_BONES = {g[0] for g in PLAYER_GROUPS}
# cubes: group -> (from, to, box-uv offset) in the standard 64x64 skin layout
PLAYER_CUBES = {'head': ((-4, 24, -4), (4, 32, 4), (0, 0)), 'body': ((-4, 12, -2), (4, 24, 2), (16, 16)),
                'rightArm': ((4, 12, -2), (8, 24, 2), (40, 16)), 'leftArm': ((-8, 12, -2), (-4, 24, 2), (32, 48)),
                'rightLeg': ((-0.1, 0, -2), (3.9, 12, 2), (0, 16)), 'leftLeg': ((-3.9, 0, -2), (0.1, 12, 2), (16, 48))}


# ---------------------------------------------------------------- small helpers

def uid():
    h = ''.join(random.choice('0123456789abcdef') for _ in range(32))
    return f'{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}'


def num(x, nd=4):
    v = round(float(x), nd)
    return 0.0 if v == 0 else v


def r4(v):
    return [num(x) for x in v]


def sha_of(path):
    import hashlib
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def last_build():
    try:
        return load(LAST_BUILD)
    except Exception:
        return {}


def stamp():
    return time.strftime('%Y-%m-%d_%H%M%S')


def load(path):
    return json.load(open(path, encoding='utf-8'))


def save_json(path, data, indent='\t'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write('\n')


def backup(paths, label):
    """Copy files/folders into _backup/<label>_<time>/ (never deletes anything)."""
    dst = os.path.join(BACKUP, f'{label}_{stamp()}')
    os.makedirs(dst, exist_ok=True)
    for p in paths:
        if os.path.isdir(p):
            shutil.copytree(p, os.path.join(dst, os.path.basename(p)))
        elif os.path.exists(p):
            shutil.copy2(p, dst)
    return dst


def euler_zyx(R):
    """Blockbench group Euler (degrees, ZYX: R = Rz Ry Rx) of a rotation matrix."""
    b = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    a = math.atan2(R[2, 1], R[2, 2])
    c = math.atan2(R[1, 0], R[0, 0])
    return np.degrees([a, b, c])


def tex_entry(t, tid):
    keep = dict(t)
    keep.update({'id': str(tid), 'uuid': t.get('uuid') or uid(), 'internal': True})
    return keep


# ---------------------------------------------------------------- default animations (Blockbench values, root group)

def default_animations():
    """The starting first-person animations of the item rig (the user refines them in Blockbench). The blade direction
    comes from the user's own tuned H.R.T 10 sword pose (rotation (-5.04, 7.47, -0.66) on a root turned (-90, 0, -90)),
    re-expressed for this root. Attack = small pull back, thrust along the blade, back."""
    rest = np.array(REST_BB)

    def blade_dir(off):
        return bb.rot_matrix(*(rest + np.array(off))) @ np.array([0.0, 1.0, 0.0])

    k = lambda v: [num(x, 3) for x in v]
    anims = {}

    # first person: R_new = R_hrt_total @ Q with Q = R_hrt_rest^-1 @ R_new_rest (same blade direction and look,
    # only the roll differs because this root keeps the knuckle bow down)
    hrt_rest = np.array([-90.0, 0, -90.0])
    hrt_total = hrt_rest + np.array([-5.0429, 7.4713, -0.6574])
    Q = bb.rot_matrix(*hrt_rest).T @ bb.rot_matrix(*rest)
    fp_rot = euler_zyx(bb.rot_matrix(*hrt_total) @ Q) - rest
    fp_rot = np.array([((x + 180) % 360) - 180 for x in fp_rot])
    # position: the H.R.T value (0, 2, 8) put this shorter blade's guard below the screen; (2, 0, -1) shows the whole
    # rapier in the game-camera estimate (guard lower right, tip near the left edge, like a vanilla sword)
    fp_pos = np.array([2.0, 0.0, -1.0])
    d = blade_dir(fp_rot)
    anims[ANIM['idle_first_person']] = {'loop': 'loop', 'length': 2.0, 'override': False, 'keys': {ROOT_GROUP: {
        'rotation': {0.0: k(fp_rot), 1.0: k(fp_rot), 2.0: k(fp_rot)},
        'position': {0.0: k(fp_pos), 1.0: k(fp_pos + [0, 0.4, 0]), 2.0: k(fp_pos)}}}}
    anims[ANIM['attack_first_person']] = {'loop': 'once', 'length': ATTACK_LEN, 'override': True, 'keys': {ROOT_GROUP: {
        'rotation': {0.0: k(fp_rot), 0.06: k(fp_rot), 0.15: k(fp_rot), ATTACK_LEN: k(fp_rot)},
        'position': {0.0: k(fp_pos), 0.06: k(fp_pos - 1.5 * d), 0.15: k(fp_pos + 5.0 * d), ATTACK_LEN: k(fp_pos)}}}}
    return anims


def default_player_animations():
    """Starting third-person body animations (Blockbench values; the user refines them). Bones: rightArm, leftArm and
    rightItem (the wrist: the held rapier turns with it). Rule of thumb in this rig: blade lift above level ~= rightArm x
    + rightItem x (rightItem x 0 = blade forward like a vanilla sword, -90 = blade in line with the arm).
      idle   2 s loop: right arm 35 deg forward, wrist -10 (blade ~25 deg up, en garde), left arm back and out;
             a 2 deg breath at 1 s.
      attack 0.35 s: 0.08 pull back (arm 20, wrist +5), 0.18 thrust (arm level 85, wrist -85: blade straight ahead),
             back to the idle pose. Every bone keyed at the same times, linear (the user's style)."""
    idle = {'rightArm': [35, 10, 0], 'rightItem': [-10, 0, 0], 'leftArm': [-20, 0, -15]}
    breath = {'rightArm': [37, 10, 0], 'rightItem': [-9, 0, 0], 'leftArm': [-22, 0, -16]}
    pull = {'rightArm': [20, 15, 0], 'rightItem': [5, 0, 0], 'leftArm': [-30, 0, -20]}
    thrust = {'rightArm': [85, 8, 0], 'rightItem': [-85, 0, 0], 'leftArm': [-45, 0, -25]}
    bones = ('rightArm', 'rightItem', 'leftArm')
    return {
        PA + 'idle': {'loop': 'loop', 'length': 2.0, 'override': True, 'keys': {
            b: {'rotation': {0.0: idle[b], 1.0: breath[b], 2.0: idle[b]}} for b in bones}},
        PA + 'attack-1': {'loop': 'hold', 'length': 0.18, 'override': True, 'keys': {
            b: {'rotation': {0.0: idle[b], 0.08: pull[b], 0.18: thrust[b]}} for b in bones}},
        PA + 'attack-1-end': {'loop': 'hold', 'length': 0.17, 'override': True, 'keys': {
            b: {'rotation': {0.0: thrust[b], 0.17: idle[b]}} for b in bones}}}


def bb_animation(name, a, uuid_of):
    """a['keys'] = {group name: {channel: {time: Blockbench xyz}}}; uuid_of = {group name: uuid}."""
    animators = {}
    for bone, chans in a['keys'].items():
        kfs = []
        for ch, frames in chans.items():
            for t, v in sorted(frames.items()):
                kfs.append({'channel': ch, 'data_points': [{'x': str(v[0]), 'y': str(v[1]), 'z': str(v[2])}],
                            'uuid': uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        animators[uuid_of[bone]] = {'name': bone, 'type': 'bone', 'rotation_global': False,
                                    'quaternion_interpolation': False, 'keyframes': kfs}
    return {'uuid': uid(), 'name': name, 'loop': a['loop'], 'override': a['override'], 'length': a['length'],
            'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'anim_time_update': '', 'blend_weight': '',
            'start_delay': '', 'loop_delay': '', 'animators': animators}


# ---------------------------------------------------------------- rig (rapier_item.bbmodel)

def grip_of(model):
    for node in model['outliner']:
        if isinstance(node, dict):
            g = next((x for x in model.get('groups', []) if x['uuid'] == node['uuid']), node)
            return np.array(g.get('origin', [0, 0, 0]), float)
    return np.zeros(3)


def shifted_model(model):
    """The model's groups / elements / outliner moved so its grip point lands on the hand point."""
    d = HAND - grip_of(model)
    groups = copy.deepcopy(model.get('groups', []))
    for g in groups:
        g['origin'] = r4(np.array(g.get('origin', [0, 0, 0]), float) + d)
    elements = copy.deepcopy(model['elements'])
    for e in elements:
        for key in ('from', 'to', 'origin', 'position'):
            if key in e and isinstance(e[key], list) and len(e[key]) == 3:
                e[key] = r4(np.array(e[key], float) + d)
    names = [g['name'] for g in groups]
    if ROOT_GROUP in names:
        raise SystemExit(f"the model has a group named '{ROOT_GROUP}'; rename it in Blockbench (that name is the held root)")
    if len(set(names)) != len(names):
        raise SystemExit(f'two groups share a name in the model: {sorted(n for n in names if names.count(n) > 1)}')
    return groups, elements, copy.deepcopy(model['outliner']), d


def make_rig(force=False):
    if os.path.exists(RIG) and not force:
        return False
    if os.path.exists(RIG):
        print('rig backed up to', backup([RIG], 'rig_before_remake'))
    model = load(MODEL)
    groups, elements, outliner, d = shifted_model(model)
    root = {'name': ROOT_GROUP, 'uuid': uid(), 'export': True, 'locked': False, 'scope': 0, 'selected': False,
            'visibility': True, 'origin': r4(HAND), 'rotation': list(REST_BB), 'bedrock_binding': BINDING, 'color': 0,
            'children': [], 'reset': False, 'shade': True, 'mirror_uv': False, 'autouv': 0, 'isOpen': True,
            'primary_selected': False}
    rig = {
        'meta': {'format_version': model['meta'].get('format_version', '5.0'), 'model_format': 'bedrock',
                 'box_uv': model['meta'].get('box_uv', False)},
        'name': 'rapier_item', 'model_identifier': KEY, 'visible_box': [3, 3, 1.5],
        'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'attachable_first',
        'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': dict(model['resolution']),
        'elements': elements, 'groups': [root] + groups,
        'outliner': [{'uuid': root['uuid'], 'isOpen': True, 'children': outliner}],
        'textures': [tex_entry(t, i) for i, t in enumerate(model['textures'])],
        'animations': [bb_animation(n, a, {ROOT_GROUP: root['uuid']}) for n, a in default_animations().items()],
        'animation_variable_placeholders': ''}
    save_json(RIG, rig, indent=None)
    print('wrote', RIG, f'(model moved by {r4(d)} so its grip is on the hand point)')
    return True


def swap_model(path):
    """Put a new model into the rig: root group, its binding / rotation and every animation stay."""
    rig = load(RIG)
    print('rig backed up to', backup([RIG], 'rig_before_model_swap'))
    model = load(path)
    groups, elements, outliner, d = shifted_model(model)
    root = next(g for g in rig['groups'] if g['name'] == ROOT_GROUP)
    root_node = next(n for n in rig['outliner'] if isinstance(n, dict) and n['uuid'] == root['uuid'])
    root_node['children'] = outliner
    rig['groups'] = [root] + groups
    rig['elements'] = elements
    rig['textures'] = [tex_entry(t, i) for i, t in enumerate(model['textures'])]
    rig['resolution'] = dict(model['resolution'])
    by_name = {g['name']: g['uuid'] for g in rig['groups']}
    for a in rig.get('animations', []):  # animators of the old model's groups: re-link by group name
        new = {}
        for k, an in a.get('animators', {}).items():
            if an.get('type', 'bone') == 'bone' and an.get('name') in by_name:
                new[by_name[an['name']]] = an
            elif an.get('type', 'bone') != 'bone':
                new[k] = an
            else:
                print(f"  note: animation {a['name']} keyed group '{an.get('name')}' which the new model does not have (dropped)")
        a['animators'] = new
    save_json(RIG, rig, indent=None)
    print('new model in', RIG, f'(moved by {r4(d)})')
    if os.path.exists(PERSON_RIG):
        refresh_person_rapier()


# ---------------------------------------------------------------- person rig ("Rapier ท่า idle + attack.bbmodel")

def group_entry(name, origin, rotation=(0, 0, 0), locked=False):
    return {'name': name, 'uuid': uid(), 'export': True, 'locked': locked, 'scope': 0, 'selected': False,
            'visibility': True, 'origin': r4(origin), 'rotation': r4(rotation), 'bedrock_binding': '', 'color': 0,
            'children': [], 'reset': False, 'shade': True, 'mirror_uv': False, 'autouv': 0, 'isOpen': True,
            'primary_selected': False}


def box_faces(u, v, size, tex):
    w, h, d = size
    rect = {'north': (u + d, v + d, u + d + w, v + d + h), 'east': (u, v + d, u + d, v + d + h),
            'south': (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h), 'west': (u + d + w, v + d, u + 2 * d + w, v + d + h),
            'up': (u + d, v, u + d + w, v + d), 'down': (u + d + w, v, u + d + 2 * w, v + d)}
    return {f: {'uv': list(r), 'texture': tex} for f, r in rect.items()}


def person_skin_png():
    """A plain 64x64 person skin in the standard layout (own drawing: skin, navy shirt, grey trousers, simple face)."""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cols = {'head': (214, 170, 135), 'body': (52, 70, 120), 'rightArm': (214, 170, 135), 'leftArm': (214, 170, 135),
            'rightLeg': (80, 84, 96), 'leftLeg': (80, 84, 96)}
    for part, (f, t, (u, v)) in PLAYER_CUBES.items():
        w, h, dd = (int(round(t[i] - f[i])) for i in range(3))
        d.rectangle((u + dd, v, u + dd + 2 * w - 1, v + dd - 1), fill=cols[part] + (255,))
        d.rectangle((u, v + dd, u + 2 * dd + 2 * w - 1, v + dd + h - 1), fill=cols[part] + (255,))
        if part in ('rightArm', 'leftArm'):  # short navy sleeves
            d.rectangle((u, v + dd, u + 2 * dd + 2 * w - 1, v + dd + 3), fill=cols['body'] + (255,))
            d.rectangle((u + dd, v, u + dd + w - 1, v + dd - 1), fill=cols['body'] + (255,))
    d.rectangle((8, 0, 23, 7), fill=(60, 40, 30, 255))      # hair on top
    d.rectangle((0, 8, 31, 9), fill=(60, 40, 30, 255))      # hair band around
    d.rectangle((24, 8, 31, 15), fill=(60, 40, 30, 255))    # back of the head
    d.point([(9, 12), (14, 12)], fill=(255, 255, 255, 255))  # eyes
    d.point([(10, 12), (13, 12)], fill=(40, 60, 120, 255))
    d.line([(11, 14), (12, 14)], fill=(150, 90, 80, 255))   # mouth
    return to_png(img)


def texture_dict(name, png, w, h, tid, template=None):
    t = dict(template or {})
    t.update({'name': name, 'relative_path': '', 'path': '', 'folder': '', 'namespace': '', 'id': str(tid), 'group': '',
              'scope': 0, 'width': w, 'height': h, 'uv_width': w, 'uv_height': h, 'particle': False,
              'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '', 'file_format': 'png',
              'render_mode': 'default', 'render_sides': 'auto', 'wrap_mode': 'limited', 'pbr_channel': 'color',
              'fps': 7, 'force_translucent': False, 'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '',
              'frame_interpolate': False, 'is_texture_slot': False, 'slot_textures': [], 'visible': True,
              'internal': True, 'saved': True, 'uuid': uid(),
              'source': 'data:image/png;base64,' + base64.b64encode(png).decode()})
    return t


def person_rapier_parts():
    """The held rapier for the person rig, taken from the item rig (the geometry master): moved from the hand point
    (0,24,0) onto rightItem's pivot, texture indices +1 (texture 0 = the person skin), group names kept unless they
    clash with a player bone. Returns (rapier root group, its outliner node, other groups, elements, textures)."""
    item = load(RIG)
    groups = {g['uuid']: g for g in item['groups']}
    elements = {e['uuid']: e for e in item['elements']}
    root = next(g for g in item['groups'] if g['name'] == ROOT_GROUP)
    root_node = next(n for n in item['outliner'] if isinstance(n, dict) and n['uuid'] == root['uuid'])
    d = np.array(dict((g[0], g[2]) for g in PLAYER_GROUPS)['rightItem'], float) - HAND
    out_groups, out_elements = [], []

    def walk(node):
        new = {'uuid': None, 'isOpen': True, 'children': []}
        g = copy.deepcopy(groups[node['uuid']])
        g['uuid'] = uid()
        g['origin'] = r4(np.array(g.get('origin', [0, 0, 0]), float) + d)
        g['bedrock_binding'] = ''
        g['locked'] = True
        if g['name'] in PLAYER_BONES:
            g['name'] = 'rapier_' + g['name']
        new['uuid'] = g['uuid']
        out_groups.append(g)
        for c in node.get('children', []):
            if isinstance(c, str):
                e = copy.deepcopy(elements[c])
                e['uuid'] = uid()
                e['locked'] = True
                for key in ('from', 'to', 'origin', 'position'):
                    if key in e and isinstance(e[key], list) and len(e[key]) == 3:
                        e[key] = r4(np.array(e[key], float) + d)
                for f in e.get('faces', {}).values():
                    if isinstance(f.get('texture'), int):
                        f['texture'] += 1
                out_elements.append(e)
                new['children'].append(e['uuid'])
            else:
                new['children'].append(walk(c))
        return new
    node = walk(root_node)
    textures = [texture_dict(t.get('name', 'rapier.png'), base64.b64decode(t['source'].split(',', 1)[1]),
                             t.get('width') or item['resolution']['width'], t.get('height') or item['resolution']['height'],
                             i + 1, t) for i, t in enumerate(item['textures'])]
    for t, src in zip(textures, item['textures']):
        t['uv_width'] = src.get('uv_width') or item['resolution']['width']
        t['uv_height'] = src.get('uv_height') or item['resolution']['height']
    return out_groups[0], node, out_groups[1:], out_elements, textures


def make_person_rig(force=False):
    if os.path.exists(PERSON_RIG) and not force:
        return False
    if os.path.exists(PERSON_RIG):
        print('person rig backed up to', backup([PERSON_RIG], 'person_rig_before_remake'))
    groups, nodes, elements = {}, {}, []
    for name, parent, pivot in PLAYER_GROUPS:
        g = group_entry(name, pivot)
        groups[name] = g
        nodes[name] = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
        if parent:
            nodes[parent]['children'].append(nodes[name])
        if name in PLAYER_CUBES:
            f, t, (u, v) = PLAYER_CUBES[name]
            size = tuple(int(round(t[i] - f[i])) for i in range(3))
            e = {'name': name, 'box_uv': False, 'rescale': False, 'locked': True, 'render_order': 'default',
                 'allow_mirror_modeling': True, 'from': list(f), 'to': list(t), 'autouv': 0, 'color': 0,
                 'origin': list(pivot), 'faces': box_faces(u, v, size, 0), 'type': 'cube', 'uuid': uid()}
            elements.append(e)
            nodes[name]['children'].insert(0, e['uuid'])
    rroot, rnode, rgroups, relements, rtex = person_rapier_parts()
    nodes['rightItem']['children'].append(rnode)
    uuid_of = {n: g['uuid'] for n, g in groups.items()}
    rig = {
        'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
        'name': 'rapier_person', 'model_identifier': f'{KEY}_person', 'visible_box': [2, 3.5, 1.5],
        'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'entity',
        'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': {'width': 64, 'height': 64},
        'elements': elements + relements, 'groups': list(groups.values()) + [rroot] + rgroups,
        'outliner': [nodes['root']],
        'textures': [texture_dict('person.png', person_skin_png(), 64, 64, 0)] + rtex,
        'animations': [bb_animation(n, a, uuid_of) for n, a in default_player_animations().items()],
        'animation_variable_placeholders': ''}
    save_json(PERSON_RIG, rig, indent=None)
    print('wrote', PERSON_RIG)
    return True


def sync_item_geometry():
    """The user edits the rapier inside the person rig (18 Nov: longer blade, pivot moved). The held item in game is
    built from the item rig, so copy the person rig's rapier (the group named 'rapier' under rightItem and everything
    in it) into the item rig when they differ: moved from rightItem's pivot back to the hand point (0,24,0), root
    rotation / binding / first-person animations of the item rig kept, backup first. Textures: the item uses the
    person rig's non-skin textures; faces that point at the skin (texture 0) use the first of those."""
    person = load(PERSON_RIG)
    item = load(RIG)
    pg = {g['uuid']: g for g in person['groups']}
    pe = {e['uuid']: e for e in person['elements']}
    p_item = next((g for g in person['groups'] if g['name'] == 'rightItem'), None)
    root = next((g for g in person['groups'] if g['name'] == ROOT_GROUP), None)
    if p_item is None or root is None:
        print(f"  note: no '{ROOT_GROUP}' group in the person rig - the held item keeps its own model")
        return

    def find(children):
        for c in children:
            if isinstance(c, dict):
                if c['uuid'] == root['uuid']:
                    return c
                r = find(c.get('children', []))
                if r:
                    return r
    rnode = find(person['outliner'])
    d = HAND - np.array(p_item['origin'], float)
    rap_tex = person['textures'][1:]
    if not rap_tex:
        print('  note: the person rig has no rapier texture - the held item keeps its own model')
        return
    groups, elements = [], []

    def walk(node):
        new = {'uuid': None, 'isOpen': True, 'children': []}
        g = copy.deepcopy(pg[node['uuid']])
        g['origin'] = r4(np.array(g.get('origin', [0, 0, 0]), float) + d)
        g['locked'] = False
        if g['name'].startswith('rapier_') and g['name'][7:] in PLAYER_BONES:
            g['name'] = g['name'][7:]
        new['uuid'] = g['uuid']
        groups.append(g)
        for c in node.get('children', []):
            if isinstance(c, str):
                e = copy.deepcopy(pe[c])
                e['locked'] = False
                for key in ('from', 'to', 'origin', 'position'):
                    if key in e and isinstance(e[key], list) and len(e[key]) == 3:
                        e[key] = r4(np.array(e[key], float) + d)
                for f in e.get('faces', {}).values():
                    if isinstance(f.get('texture'), int):
                        f['texture'] = max(0, f['texture'] - 1)
                elements.append(e)
                new['children'].append(e['uuid'])
            else:
                new['children'].append(walk(c))
        return new
    new_root_node = walk(rnode)
    new_root = groups[0]
    old_root = next(g for g in item['groups'] if g['name'] == ROOT_GROUP)

    def shape(gs, es, tex):
        return json.dumps({'g': sorted((g['name'], r4(g.get('origin', [0, 0, 0])), r4(g.get('rotation', [0, 0, 0])))
                                       for g in gs if g['name'] != ROOT_GROUP),
                           'e': sorted(json.dumps({k: e.get(k) for k in ('from', 'to', 'origin', 'rotation', 'vertices', 'faces')},
                                                  sort_keys=True) for e in es),
                           't': [t.get('source', '')[:200] + str(len(t.get('source', ''))) for t in tex]}, sort_keys=True)
    if shape(groups, elements, rap_tex) == shape(item['groups'], item['elements'], item['textures']) and \
            r4(new_root.get('rotation', [0, 0, 0])) == r4(old_root.get('rotation', [0, 0, 0])):
        return
    dst = backup([RIG], 'item_rig_before_geometry_sync')
    keep_root = copy.deepcopy(old_root)
    keep_root['rotation'] = new_root.get('rotation', keep_root['rotation'])
    if r4(old_root.get('rotation', [0, 0, 0])) != r4(keep_root['rotation']):
        print(f"  note: the rapier's rest rotation changed to {keep_root['rotation']} - check the first-person pose")
    new_root_node['uuid'] = keep_root['uuid']
    item['groups'] = [keep_root] + groups[1:]
    item['elements'] = elements
    item['outliner'] = [new_root_node] + [n for n in item['outliner'] if not (isinstance(n, dict) and n['uuid'] == old_root['uuid'])]
    item['textures'] = [tex_entry(t, i) for i, t in enumerate(rap_tex)]
    item['resolution'] = {'width': rap_tex[0].get('uv_width') or 32, 'height': rap_tex[0].get('uv_height') or 32}
    used_skin = any(f.get('texture') == 0 for e in pe.values() if e['uuid'] in {x['uuid'] for x in elements}
                    for f in e.get('faces', {}).values())
    save_json(RIG, item, indent=None)
    print(f'  copied the rapier model from {os.path.basename(PERSON_RIG)} into {os.path.basename(RIG)} (backup: {dst})')
    if used_skin:
        print('  note: in the person rig the rapier faces use texture 0 (person.png); the held item uses texture.png')


def refresh_person_rapier():
    """After a model swap: replace the rapier inside the person rig, keep the person and every animation."""
    rig = load(PERSON_RIG)
    print('person rig backed up to', backup([PERSON_RIG], 'person_rig_before_model_swap'))
    keep_groups = [g for g in rig['groups'] if g['name'] in PLAYER_BONES]
    keep_uuids = {g['uuid'] for g in keep_groups}

    def prune(node):  # drop old rapier nodes / elements under the player bones
        node['children'] = [prune(c) if isinstance(c, dict) else c for c in node['children']
                            if not (isinstance(c, dict) and c['uuid'] not in keep_uuids)]
        return node
    rig['outliner'] = [prune(n) for n in rig['outliner'] if isinstance(n, dict) and n['uuid'] in keep_uuids]
    used = set()

    def collect(node):
        for c in node['children']:
            if isinstance(c, str):
                used.add(c)
            else:
                collect(c)
    for n in rig['outliner']:
        collect(n)
    rig['elements'] = [e for e in rig['elements'] if e['uuid'] in used]
    rroot, rnode, rgroups, relements, rtex = person_rapier_parts()
    right_item = next(g for g in keep_groups if g['name'] == 'rightItem')

    def find(node):
        if node['uuid'] == right_item['uuid']:
            return node
        for c in node['children']:
            if isinstance(c, dict):
                r = find(c)
                if r:
                    return r
    for n in rig['outliner']:
        hit = find(n)
        if hit:
            hit['children'].append(rnode)
    rig['groups'] = keep_groups + [rroot] + rgroups
    rig['elements'] += relements
    rig['textures'] = rig['textures'][:1] + rtex
    save_json(PERSON_RIG, rig, indent=None)
    print('new rapier in', PERSON_RIG)


# ---------------------------------------------------------------- reading the rig

def to_bedrock(channel, v):
    if channel == 'rotation':
        return [-v[0], -v[1], v[2]]
    if channel == 'position':
        return [-v[0], v[1], v[2]]
    return list(v)


def to_bb(channel, v):
    return to_bedrock(channel, v)  # the same flip both ways


def _val(x):
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return s  # Molang stays text


def _neg(x):
    return -x if isinstance(x, float) else f'-({x})'


def tkey(t):
    t = round(float(t), 4)
    return f'{t:.1f}' if t == int(t) else repr(t)


def rig_animations(rig):
    """{name: Bedrock animation entry}, exactly the way Blockbench's own Bedrock export writes the keys."""
    out = {}
    for a in rig.get('animations', []):
        bones = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone':
                continue
            chans = {}
            for kf in an.get('keyframes', []):
                ch = kf['channel']
                if ch not in ('rotation', 'position', 'scale'):
                    continue
                pts = []
                for dp in kf['data_points'][:2]:
                    v = [_val(dp.get(c, 0)) for c in 'xyz']
                    if ch == 'rotation':
                        v = [_neg(v[0]), _neg(v[1]), v[2]]
                    elif ch == 'position':
                        v = [_neg(v[0]), v[1], v[2]]
                    pts.append([num(x, 5) if isinstance(x, float) else x for x in v])  # Blockbench exports 5 decimals
                pre, post = pts[0], pts[-1]
                frame = {'pre': pre, 'post': post} if pre != post else post
                if kf.get('interpolation') == 'catmullrom':
                    frame = {'post': post, 'lerp_mode': 'catmullrom'} if pre == post else dict(frame, lerp_mode='catmullrom')
                elif kf.get('interpolation') == 'step':
                    frame = {'pre': pre, 'post': post, 'lerp_mode': 'step'}
                chans.setdefault(ch, {})[tkey(kf['time'])] = frame
            chans = {ch: dict(sorted(fr.items(), key=lambda kv: float(kv[0]))) for ch, fr in chans.items()}
            for ch, fr in list(chans.items()):
                if len(fr) == 1 and '0.0' in fr and isinstance(fr['0.0'], list):
                    chans[ch] = fr['0.0']
            if chans:
                bones[an['name']] = chans
        loop = a.get('loop', 'once')
        e = {'loop': True if loop == 'loop' else ('hold_on_last_frame' if loop == 'hold' else False)}
        if float(a.get('length') or 0):
            e['animation_length'] = num(a['length'])
        if a.get('override'):
            e['override_previous_animation'] = True
        for f in ('anim_time_update', 'blend_weight', 'start_delay', 'loop_delay'):
            if str(a.get(f) or '').strip():
                e[f] = a[f]
        e['bones'] = bones
        out[a['name']] = e
    return out


def import_animations(rig, data):
    """Bedrock animation file (the user's Blockbench export) -> the rig's animations (Blockbench values)."""
    by_name = {g['name']: g['uuid'] for g in rig['groups']}
    old = {a['name']: a for a in rig.get('animations', [])}
    new_list = []
    for name, e in data.get('animations', {}).items():
        a = copy.deepcopy(old.get(name)) or {'uuid': uid(), 'name': name, 'snapping': 20, 'selected': False, 'saved': True,
                                             'path': '', 'anim_time_update': '', 'blend_weight': '', 'start_delay': '',
                                             'loop_delay': ''}
        loop = e.get('loop', False)
        a['loop'] = 'loop' if loop is True else ('hold' if loop == 'hold_on_last_frame' else 'once')
        a['override'] = bool(e.get('override_previous_animation'))
        a['length'] = float(e.get('animation_length', 0) or 0)
        for f in ('anim_time_update', 'blend_weight', 'start_delay', 'loop_delay'):
            a[f] = e.get(f, '')
        animators = {}
        for bone, chans in e.get('bones', {}).items():
            if bone not in by_name:
                print(f'  note: {name} keys bone {bone}, which the rig does not have (skipped)')
                continue
            kfs = []
            for ch, frames in chans.items():
                if isinstance(frames, list) or not isinstance(frames, dict) or not any(re.fullmatch(r'[0-9.]+', k) for k in frames):
                    frames = {'0.0': frames}
                for t, fr in frames.items():
                    interp = 'linear'
                    if isinstance(fr, dict):
                        interp = fr.get('lerp_mode', 'linear')
                        pre = fr.get('pre', fr.get('post'))
                        post = fr.get('post', fr.get('pre'))
                    else:
                        pre = post = fr
                    dps = []
                    for v in ([pre, post] if pre != post else [post]):
                        v = v if isinstance(v, list) else [v, v, v]
                        v = [_val(x) for x in v]
                        v = [_neg(v[0]), _neg(v[1]), v[2]] if ch == 'rotation' else ([_neg(v[0]), v[1], v[2]] if ch == 'position' else v)
                        dps.append({c: str(num(x) if isinstance(x, float) else x) for c, x in zip('xyz', v)})
                    kfs.append({'channel': ch, 'data_points': dps, 'uuid': uid(), 'time': float(t), 'color': -1,
                                'interpolation': interp})
            animators[by_name[bone]] = {'name': bone, 'type': 'bone', 'rotation_global': False,
                                        'quaternion_interpolation': False, 'keyframes': kfs}
        a['animators'] = animators
        new_list.append(a)
    for name, a in old.items():  # animations only in the rig stay
        if name not in data.get('animations', {}):
            new_list.append(a)
    rig['animations'] = new_list


def anim_keys(rig, name):
    """{group: {channel: [(time, Blockbench xyz, interpolation)]}} of one bbmodel animation."""
    a = next(x for x in rig['animations'] if x['name'] == name)
    out = {}
    for an in a.get('animators', {}).values():
        if an.get('type', 'bone') != 'bone':
            continue
        for k in an.get('keyframes', []):
            if k['channel'] not in ('rotation', 'position'):
                continue
            v = [_val(k['data_points'][-1].get(c, 0)) for c in 'xyz']
            if any(isinstance(x, str) for x in v):
                raise SystemExit(f"{name}: {an['name']} has Molang in a key - not supported here")
            out.setdefault(an['name'], {}).setdefault(k['channel'], []).append(
                (float(k['time']), np.array(v, float), k.get('interpolation', 'linear')))
    for chans in out.values():
        for ks in chans.values():
            ks.sort(key=lambda x: x[0])
    return out


def kf_eval(keys, t):
    """Value of a keyframe channel at time t: linear, or Catmull-Rom on a segment where either key is catmullrom
    (Blockbench / Bedrock smooth keys, using the neighbouring keys)."""
    if not keys:
        return np.zeros(3)
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, p1, m1 = keys[i]
        t1, p2, m2 = keys[i + 1]
        if t0 <= t <= t1:
            a = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            if 'catmullrom' in (m1, m2):
                p0 = keys[i - 1][1] if i > 0 else p1
                p3 = keys[i + 2][1] if i + 2 < len(keys) else p2
                return 0.5 * (2 * p1 + (-p0 + p2) * a + (2 * p0 - 5 * p1 + 4 * p2 - p3) * a * a
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * a ** 3)
            return p1 + (p2 - p1) * a
    return keys[-1][1]


def _affine(R, o, off):
    """4x4 of p -> R (p - o) + o + off."""
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = -R @ o + o + off
    return M


def rapier_chain(rig):
    """(rightItem group, [groups from the rapier mesh up to (not incl.) rightItem], sample points of the mesh)."""
    groups = {g['uuid']: g for g in rig['groups']}
    elements = {e['uuid']: e for e in rig['elements']}
    found = []

    def walk(children, chain):
        for c in children:
            if isinstance(c, str):
                e = elements.get(c)
                if e and chain and 'rightItem' in [g['name'] for g in chain]:
                    found.append((e, chain))
            else:
                walk(c.get('children', []), [groups[c['uuid']]] + chain)
    walk(rig['outliner'], [])
    if not found:
        return None, [], None
    chains = {tuple(g['name'] for g in ch[:[g['name'] for g in ch].index('rightItem')]) for _, ch in found}
    e, ch = max(found, key=lambda f: len(f[0].get('vertices', {})) or 8)
    if len(chains) > 1:
        print(f'  WARNING: the rapier has parts in different groups {sorted(chains)}; '
              f'its keys are converted using {e["name"]} - other parts follow it')
    idx = [g['name'] for g in ch].index('rightItem')
    pts = np.concatenate([p for p, _, _ in bb.polygons(e)])
    lo, hi = pts.min(0), pts.max(0)
    sample = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    return ch[idx], ch[:idx], sample


def convert_rapier_keys(rig, name, keys):
    """The user animates the held rapier on its own groups (e.g. 'bone') in the person rig. In game the rapier is the
    attachable, which only follows the player's rightItem bone, so those keys are turned into rightItem rotation +
    position keys that put the rapier in the same place (exact at every sample, error checked in between).
    Returns ({'rotation': {t: BB}, 'position': {t: BB}}, max error px) or (None, 0) when the rapier is not keyed."""
    item, chain, sample = rapier_chain(rig)
    if item is None or not any(g['name'] in keys for g in chain):
        return None, 0.0
    length = float(next(a for a in rig['animations'] if a['name'] == name).get('length') or 0)
    p_i = np.array(item['origin'], float)

    def sub(t, animated=True):
        M = np.eye(4)
        for g in chain:  # innermost first
            k = keys.get(g['name'], {}) if animated else {}
            r = np.array(g.get('rotation', [0, 0, 0]), float) + kf_eval(k.get('rotation', []), t)
            M = _affine(bb.rot_matrix(*r), np.array(g['origin'], float), kf_eval(k.get('position', []), t)) @ M
        return M
    rest_inv = np.linalg.inv(sub(0, animated=False))
    ik = keys.get('rightItem', {})

    def target(t):
        RI = _affine(bb.rot_matrix(*kf_eval(ik.get('rotation', []), t)), p_i, kf_eval(ik.get('position', []), t))
        A = RI @ sub(t) @ rest_inv
        Q, c = A[:3, :3], A[:3, 3]
        return Q, c - p_i + Q @ p_i

    def world_true(t):
        RI = _affine(bb.rot_matrix(*kf_eval(ik.get('rotation', []), t)), p_i, kf_eval(ik.get('position', []), t))
        P = np.c_[sample, np.ones(len(sample))] @ (RI @ sub(t)).T
        return P[:, :3]

    def euler_near(Q, prev):
        a, b, c = euler_zyx(Q)
        cands = [np.array([a, b, c]), np.array([a + 180, 180 - b, c + 180])]
        best = None
        for e in cands:
            if prev is not None:
                e = prev + ((e - prev + 180) % 360 - 180)
            if best is None or (prev is not None and np.abs(e - prev).sum() < np.abs(best - prev).sum()):
                best = e
        return best

    times = sorted({round(k[0], 4) for g in [item] + chain for ch in keys.get(g['name'], {}).values() for k in ch}
                   | {0.0, round(length, 4)})
    samples = {}
    prev = None
    for t in times:
        Q, pos = target(t)
        prev = euler_near(Q, prev)
        samples[t] = (prev, pos)

    def world_conv(t):
        ts = sorted(samples)
        if t <= ts[0]:
            r, p = samples[ts[0]]
        elif t >= ts[-1]:
            r, p = samples[ts[-1]]
        else:
            t0 = max(x for x in ts if x <= t)
            t1 = min(x for x in ts if x >= t)
            a = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            r = samples[t0][0] + (samples[t1][0] - samples[t0][0]) * a
            p = samples[t0][1] + (samples[t1][1] - samples[t0][1]) * a
        RI = _affine(bb.rot_matrix(*r), p_i, p)
        P = np.c_[sample, np.ones(len(sample))] @ (RI @ sub(0, animated=False)).T
        return P[:, :3]

    for _ in range(8):  # add samples where linear keys drift from the user's curve
        added = False
        ts = sorted(samples)
        for t0, t1 in zip(ts, ts[1:]):
            if t1 - t0 < 0.02:
                continue
            probes = [t0 + (t1 - t0) * f for f in (0.25, 0.5, 0.75)]
            if max(np.abs(world_true(t) - world_conv(t)).max() for t in probes) > CONVERT_TOL:
                tm = round((t0 + t1) / 2, 4)
                Q, pos = target(tm)
                samples[tm] = (euler_near(Q, samples[t0][0]), pos)
                added = True
        if not added:
            break
    err = max(np.abs(world_true(t) - world_conv(t)).max() for t in np.linspace(0, max(length, 0.05), 81))
    out = {'rotation': {t: [num(x, 3) for x in r] for t, (r, p) in sorted(samples.items())},
           'position': {t: [num(x, 3) for x in p] for t, (r, p) in sorted(samples.items())}}
    return out, err


def player_animations(rig, report=False):
    """Person-rig animations as written to the pack (player bones only):
      - keys on the rapier's own groups become rightItem keys (convert_rapier_keys); the user's player-bone keys stay
        exactly as exported by Blockbench;
      - every attack-N / attack-N-end also gets a <name>_move copy without leg keys, used while walking / flying, so
        the legs keep the game's walk."""
    out = {}
    # 19 Nov: the user imported the build's own output (170 generated clips, same names) into the bbmodel - only the
    # user's clips count: the first of each name, never one that came from the pack (path RP/animations/...) or a
    # generated copy (.from. / _move)
    rig = copy.copy(rig)
    seen, mine = set(), []
    for a in rig.get('animations', []):
        p = (a.get('path') or '').replace('\\', '/')
        n = a['name']
        if '.from.' in n or n.endswith(MOVE_SUFFIX) or n in seen or p.endswith('RP/animations/' + PLAYER_ANIM_FILE) \
                or p.endswith('RP/animations/' + ITEM_ANIM_FILE):
            continue
        seen.add(n)
        mine.append(a)
    rig['animations'] = mine
    base = rig_animations(rig)
    for name, e in base.items():
        e = copy.deepcopy(e)
        keys = anim_keys(rig, name)
        conv, err = convert_rapier_keys(rig, name, keys)
        dropped = [b for b in e['bones'] if b not in PLAYER_BONES]
        e['bones'] = {b: v for b, v in e['bones'].items() if b in PLAYER_BONES}
        if conv:
            item = {}
            for ch in ('rotation', 'position'):
                fr = {tkey(t): to_bedrock(ch, v) for t, v in conv[ch].items()}
                item[ch] = fr
            e['bones']['rightItem'] = item
            if report:
                print(f'  {name}: rapier keys on {dropped} -> rightItem ({len(conv["rotation"])} keys, max error {err:.2f} px)')
        elif dropped and report:
            print(f'  note: {name} keys {dropped} (not a player bone, not the held rapier) - left out')
        out[name] = e
    for name, e in out.items():  # the head follows the camera (look-at) except in HEAD_KEEP
        if name[len(PA):] not in HEAD_KEEP:
            e['bones'].pop('head', None)
    for name in list(out):
        short = name[len(PA):] if name.startswith(PA) else ''
        if re.fullmatch(r'attack-\d+(-end)?', short):
            m = copy.deepcopy(out[name])
            m['bones'] = {b: v for b, v in m['bones'].items() if b not in LEG_BONES}
            out[name + MOVE_SUFFIX] = m
    return out


def entry_keys(e):
    """Bedrock animation entry -> {bone: {channel: [(time, Bedrock xyz, lerp mode)]}}."""
    out = {}
    for bone, chans in e['bones'].items():
        for ch, fr in chans.items():
            if isinstance(fr, list):
                ks = [(0.0, np.array(fr, float), 'linear')]
            elif any(re.fullmatch(r'[0-9.]+', k) for k in fr):
                ks = []
                for t, v in fr.items():
                    if isinstance(v, dict):
                        ks.append((float(t), np.array(v.get('post', v.get('pre')), float), v.get('lerp_mode', 'linear')))
                    else:
                        ks.append((float(t), np.array(v, float), 'linear'))
                ks.sort(key=lambda k: k[0])
            else:
                ks = [(0.0, np.array(fr.get('post', fr.get('pre')), float), fr.get('lerp_mode', 'linear'))]
            out.setdefault(bone, {})[ch] = ks
    return out


def entry_pose(e, t):
    return {b: {ch: kf_eval(ks, t) for ch, ks in chans.items()} for b, chans in entry_keys(e).items()}


def frames_json(keys):
    fr = {}
    for t, v, mode in keys:
        val = [num(x, 5) for x in v]
        fr[tkey(t)] = {'post': val, 'lerp_mode': 'catmullrom'} if mode == 'catmullrom' else val
    return fr


def pose_differs(a, b):
    for bone, chans in b.items():
        for ch, v in chans.items():
            w = a.get(bone, {}).get(ch)
            if w is not None and np.abs(w - v).max() > (POSE_TOL[0] if ch == 'rotation' else POSE_TOL[1]):
                return True
    return False


def blend_in(e, from_pose, dur):
    """Copy of e whose first `dur` seconds ease from from_pose into e (only bones / channels that e keys and the
    from pose has; e's own keys after `dur` stay as they are)."""
    new = copy.deepcopy(e)
    for bone, chans in entry_keys(e).items():
        for ch, keys in chans.items():
            vf = from_pose.get(bone, {}).get(ch)
            if vf is None:
                continue
            v0 = kf_eval(keys, 0)
            if np.abs(vf - v0).max() <= (POSE_TOL[0] if ch == 'rotation' else POSE_TOL[1]) / 2:
                continue
            vm = vf + (kf_eval(keys, dur / 2) - vf) * 0.5
            nk = [(0.0, vf, 'linear'), (dur / 2, vm, 'linear'), (dur, kf_eval(keys, dur), 'linear')]
            nk += [k for k in keys if k[0] > dur + 1e-6]
            new['bones'][bone][ch] = frames_json(nk)
    return new


def add_transitions(panims):
    """Transition clips. playAnimation replaces the running clip at once (no cross-fade - the user's in-game video,
    19 Nov), so wherever the script switches between two DIFFERENT poses it plays a copy of the target clip that eases
    in from the pose shown at that moment. The script knows that pose: the source clip and how many ticks it has run.
    Loops are sampled every PHASE_STEP ticks, idle2 too, recoveries every tick, a hit at its last (held) frame.
    Returns (all animations for the pack, {target short: {source short: {'loop': ticks or 0, 'ticks': {tick: name}}}})."""
    S = {n[len(PA):]: e for n, e in panims.items() if n.startswith(PA)}
    ticks = lambda s: max(1, int(math.ceil(float(S[s].get('animation_length') or 0) * 20 - 1e-6)))
    hits = sorted((s for s in S if re.fullmatch(r'attack-\d+', s)), key=lambda s: int(s.split('-')[1]))
    ends = [s + '-end' for s in hits if s + '-end' in S]
    mv = lambda s: s + MOVE_SUFFIX if s + MOVE_SUFFIX in S else s

    def src_ticks(s, mode):
        L = ticks(s)
        if mode == 'loop':
            return list(range(0, L, PHASE_STEP)), L, L, PHASE_STEP
        if mode == 'all':
            return list(range(0, L + 1)), 0, L, 1
        if mode == 'phases':
            return sorted(set(list(range(0, L + 1, PHASE_STEP)) + [L])), 0, L, PHASE_STEP
        return [L], 0, L, 1  # 'end' (a hit held on its last frame)

    plan = {}
    out = dict(panims)

    def add(target, source, mode, kind):
        if target not in S or source not in S:
            return
        tks, loop, length, step = src_ticks(source, mode)
        names = {}
        p0 = entry_pose(S[target], 0)
        for k in tks:
            fp = entry_pose(S[source], k / 20)
            if not pose_differs(fp, p0):
                continue
            name = f'{PA}{target}.from.{source}.{k}'
            out[name] = blend_in(S[target], fp, BLEND[kind])
            if out[name].get('loop') is True:  # never loop a transition copy: it would ease in again at the wrap;
                out[name]['loop'] = 'hold_on_last_frame'  # the script replays the plain loop at that moment
            names[str(k)] = name
        if names:
            plan.setdefault(target, {})[source] = {'loop': loop, 'len': length, 'step': step, 'ticks': names}

    if hits:
        first = hits[0]
        for src, mode in (('idle', 'loop'), ('idle2', 'phases'), ('idle3', 'loop')):
            add(first, src, mode, 'attack')
            add(mv(first), src, mode, 'attack')
        for e in ends:
            for se in {e, mv(e)}:
                add(first, se, 'all', 'attack')
                add(mv(first), se, 'all', 'attack')
    for a, b in zip(hits, hits[1:]):
        for sa in {a, mv(a)}:
            add(b, sa, 'end', 'attack')
            add(mv(b), sa, 'end', 'attack')
    for h in hits:
        e = h + '-end'
        for sh in {h, mv(h)}:
            add(e, sh, 'end', 'end')
            add(mv(e), sh, 'end', 'end')
    for e in ends:
        for se in {e, mv(e)}:
            add('idle', se, 'end', 'idle')
            add('idle3', se, 'end', 'idle3')
    add('idle', 'idle3', 'loop', 'idle')
    add('idle', 'idle2', 'end', 'idle')
    add('idle', 'idle', 'end', 'idle')
    add('idle3', 'idle', 'loop', 'idle3')
    add('idle3', 'idle2', 'phases', 'idle3')
    add('idle3', 'idle3', 'end', 'idle3')
    add('idle2', 'idle', 'loop', 'idle2')
    return out, plan


def combo_plan(panims, variants=None):
    """What the script plays, from the animation names in the person rig."""
    def ticks(n):
        return max(1, int(math.ceil(float(panims[n].get('animation_length') or 0) * 20 - 1e-6)))
    if PA + 'idle' not in panims:
        raise SystemExit(f'the person rig needs {PA}idle; it has {sorted(panims)}')
    hits = []
    n = 1
    while PA + f'attack-{n}' in panims:
        h = PA + f'attack-{n}'
        end = h + '-end' if h + '-end' in panims else None
        hits.append({'name': h, 'move': h + MOVE_SUFFIX, 'ticks': ticks(h),
                     'end': end, 'end_move': (end + MOVE_SUFFIX) if end else None, 'end_ticks': ticks(end) if end else 0})
        n += 1
    if not hits:
        raise SystemExit(f'the person rig needs {PA}attack-1 (and attack-2, attack-3 ... for a combo); it has {sorted(panims)}')
    plan = {'idle': {'name': PA + 'idle', 'ticks': ticks(PA + 'idle')}, 'hits': hits,
            'idle2': {'name': PA + 'idle2', 'ticks': ticks(PA + 'idle2')} if PA + 'idle2' in panims else None,
            'idle3': {'name': PA + 'idle3', 'ticks': ticks(PA + 'idle3')} if PA + 'idle3' in panims else None,
            'idle2_every': int(IDLE2_EVERY * 20), 'slack': SLACK_TICKS, 'hold': HOLD_TICKS,
            'variants': variants or {}}
    if plan['idle3'] and any(b in panims[PA + 'idle3']['bones'] for b in LEG_BONES):
        print('  note: idle3 keys the legs - they will not walk while moving')
    return plan


def carry_exported_animations(rig_path, file_name, export_fn):
    """The user tunes animations in Blockbench and often EXPORTS them straight into RP\\animations (then tests in game)
    without saving the bbmodel. Carry such edits into the rig before rebuilding (both files are backed up first)."""
    f = os.path.join(RP_DIR, 'animations', file_name)
    if not (os.path.exists(f) and os.path.exists(rig_path)):
        return
    # the build's own output is never a user export (18 Nov: an old build output, newer than the rig and rounded
    # differently, was imported into the user's bbmodel - restored from backup; this guard stops that)
    rel = f'RP/animations/{file_name}'
    if last_build().get(rel) == sha_of(f):
        return
    rig = load(rig_path)
    try:
        data = load(f)
    except Exception as ex:
        print('  WARNING: could not read', f, ex, '- not carried')
        return
    if any(n.endswith(MOVE_SUFFIX) for n in data.get('animations', {})):
        print(f'  WARNING: RP\\animations\\{file_name} holds generated {MOVE_SUFFIX} animations - it is a build output, '
              f'not a Blockbench export; NOT carried into {os.path.basename(rig_path)} (edit the bbmodel instead)')
        return
    mine = export_fn(rig)

    def norm(v):
        if isinstance(v, dict):
            return {k: norm(x) for k, x in v.items()}
        if isinstance(v, list):
            return [norm(x) for x in v]
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return num(v)
        return v
    if json.dumps(norm(data.get('animations', {})), sort_keys=True) == json.dumps(norm(mine), sort_keys=True):
        return
    if os.path.getmtime(f) <= os.path.getmtime(rig_path):
        print(f'  RP\\animations\\{file_name} differs from {os.path.basename(rig_path)} but the bbmodel is newer: '
              'the bbmodel wins (old file is in the RP backup)')
        return
    dst = backup([rig_path, f], 'user_anim_edits')
    import_animations(rig, data)
    save_json(rig_path, rig, indent=None)
    print(f'  carried RP\\animations\\{file_name} into {os.path.basename(rig_path)} (backup: {dst})')


# ---------------------------------------------------------------- geometry export

class Content:
    """Elements of one group -> Bedrock poly_mesh (like the Meshy plugin / H.R.T: x mirrored, normalized uvs with v
    flipped, triangles padded to quads) and cubes (like Blockbench's own Bedrock cube export, per-face uv)."""

    def __init__(self, elements, uv_size):
        self.elements, (self.uvw, self.uvh) = elements, uv_size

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
            world = {k: R @ v + origin for k, v in local.items()}
            sums = {k: np.zeros(3) for k in local}
            faces = []
            for face in e['faces'].values():
                if face.get('texture', 0) is None:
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
                    uv = (num(u / self.uvw, 6), num((self.uvh - v) / self.uvh, 6))
                    if uv not in uv_index:
                        uv_index[uv] = len(pm['uvs'])
                        pm['uvs'].append(list(uv))
                    poly.append([pos_index[x], nrm[x], uv_index[uv]])
                if len(poly) < 4:
                    poly += [poly[0]] * (4 - len(poly))
                pm['polys'].append(poly)
        return pm

    def cubes(self):
        out = []
        for e in self.elements:
            if e.get('type', 'cube') != 'cube':
                continue
            f = np.array(e['from'], float)
            to = np.array(e['to'], float)
            size = to - f
            cube = {'origin': r4([-(f[0] + size[0]), f[1], f[2]]), 'size': r4(size)}
            if e.get('inflate'):
                cube['inflate'] = e['inflate']
            rot = e.get('rotation', [0, 0, 0])
            if any(rot):
                pv = np.array(e['origin'], float)
                cube['pivot'] = r4([-pv[0], pv[1], pv[2]])
                cube['rotation'] = r4([-rot[0], -rot[1], rot[2]])
            uv = {}
            for name, face in e['faces'].items():
                if face.get('texture') is None:
                    continue
                x1, y1, x2, y2 = face['uv']
                entry = {'uv': r4([x1, y1]), 'uv_size': r4([x2 - x1, y2 - y1])}
                if face.get('rotation'):
                    entry['uv_rotation'] = face['rotation']
                if name in ('up', 'down'):
                    entry['uv'] = r4([x1 + (x2 - x1), y1 + (y2 - y1)])
                    entry['uv_size'] = r4([-(x2 - x1), -(y2 - y1)])
                uv[name] = entry
            cube['uv'] = uv
            out.append(cube)
        return out


def rig_geometry(rig):
    groups = {g['uuid']: g for g in rig.get('groups', [])}
    elements = {e['uuid']: e for e in rig['elements']}
    t0 = rig['textures'][0] if rig.get('textures') else {}
    uv = (t0.get('uv_width') or rig['resolution']['width'], t0.get('uv_height') or rig['resolution']['height'])
    bones = []

    def walk(children, parent):
        for c in children:
            if isinstance(c, str):
                continue
            g = groups.get(c['uuid'], c)
            if g.get('export', True) is False:
                continue
            o = g.get('origin', [0, 0, 0])
            b = {'name': g['name']}
            if parent:
                b['parent'] = parent
            b['pivot'] = r4([-float(o[0]), o[1], o[2]])
            r = [float(x) for x in g.get('rotation', [0, 0, 0])]
            if any(abs(x) > 1e-6 for x in r):
                b['rotation'] = r4([-r[0], -r[1], r[2]])
            bind = (g.get('bedrock_binding') or '').strip()
            if bind:
                b['binding'] = f"'{bind}'" if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', bind) else bind
            els = [elements[x] for x in c.get('children', []) if isinstance(x, str) and x in elements
                   and elements[x].get('export', True) is not False]
            if els:
                content = Content(els, uv)
                cubes = content.cubes()
                if cubes:
                    b['cubes'] = cubes
                pm = content.poly_mesh()
                if pm:
                    b['poly_mesh'] = pm
            bones.append(b)
            walk(c.get('children', []), g['name'])
    walk(rig['outliner'], None)
    loose = [x for x in rig['outliner'] if isinstance(x, str)]
    if loose:
        print(f'  WARNING: {len(loose)} element(s) sit outside every group in the rig and are not exported')
    used = {f.get('texture') for e in rig['elements'] for f in e.get('faces', {}).values() if f.get('texture') is not None}
    if len(used - {0}) > 0:
        raise SystemExit(f'the model uses {len(used)} textures; the held item can use one texture (texture 0) - '
                         'merge them in Blockbench (or ask Claude to atlas them)')
    return {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': f'geometry.{KEY}', 'texture_width': uv[0], 'texture_height': uv[1],
                        'visible_bounds_width': 3, 'visible_bounds_height': 3.5, 'visible_bounds_offset': [0, 1.25, 0]},
        'bones': bones}]}


def texture_png(rig):
    t = rig['textures'][0]
    return base64.b64decode(t['source'].split(',', 1)[1])


# ---------------------------------------------------------------- posing + previews (Blockbench space)

def keyed(entry, t, channel):
    """Bedrock animation entry -> {bone: Bedrock xyz at time t} (linear)."""
    out = {}
    for bone, chans in entry['bones'].items():
        fr = chans.get(channel)
        if fr is None:
            continue
        if isinstance(fr, list):
            out[bone] = np.array(fr, float)
            continue
        pts = sorted((float(k), np.array(v['post'] if isinstance(v, dict) else v, float),
                      np.array(v['pre'] if isinstance(v, dict) and 'pre' in v else (v['post'] if isinstance(v, dict) else v), float))
                     for k, v in fr.items())
        if t <= pts[0][0]:
            out[bone] = pts[0][1]
        elif t >= pts[-1][0]:
            out[bone] = pts[-1][1]
        else:
            for (t0, p0, _), (t1, _, q1) in zip(pts, pts[1:]):
                if t0 <= t <= t1:
                    out[bone] = p0 + (q1 - p0) * (t - t0) / (t1 - t0)
                    break
    return out


def bedrock_matrix(r):
    return bb.rot_matrix(-r[0], -r[1], r[2])


def item_polys(geo, rot, pos, rig_textures_n=1):
    """Polygons of the exported geometry posed with Bedrock anim values, in the bound root's frame
    (root pivot (0,24,0)), i.e. before the hand transform."""
    bones = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}
    desc = geo['minecraft:geometry'][0]['description']
    W, H = desc['texture_width'], desc['texture_height']

    def chain(name):
        out = []
        while name:
            b = bones[name]
            o = np.array([-b['pivot'][0], b['pivot'][1], b['pivot'][2]], float)
            r = np.array(b.get('rotation', [0, 0, 0]), float) + rot.get(name, np.zeros(3))
            q = pos.get(name)
            off = np.array([-q[0], q[1], q[2]], float) if q is not None else np.zeros(3)
            out.append((o, bedrock_matrix(r), off))
            name = b.get('parent')
        return out

    polys = []
    for name, b in bones.items():
        ch = chain(name)

        def T(p, ch=ch):
            for o, R, off in ch:
                p = (p - o) @ R.T + o + off
            return p
        pm = b.get('poly_mesh')
        if pm:
            P = np.array(pm['positions'], float) * [-1, 1, 1]
            UV = np.array(pm['uvs'], float)
            for poly in pm['polys']:
                uniq = []
                for pt in poly:
                    if tuple(pt) not in uniq:
                        uniq.append(tuple(pt))
                polys.append((T(P[[p[0] for p in uniq]]), np.array([[UV[p[2]][0] * W, (1 - UV[p[2]][1]) * H] for p in uniq]), 0))
        for c in b.get('cubes', []):
            o, s = np.array(c['origin'], float), np.array(c['size'], float)
            f = np.array([-(o[0] + s[0]), o[1], o[2]])
            to = f + s
            cR, cp = np.eye(3), np.zeros(3)
            if c.get('rotation'):
                cR = bedrock_matrix(c['rotation'])
                cp = np.array([-c['pivot'][0], c['pivot'][1], c['pivot'][2]], float)
            for fname, corners in bb.CUBE_FACES.items():
                uv = c['uv'].get(fname)
                if uv is None:
                    continue
                (u, v), (w, h) = uv['uv'], uv['uv_size']
                pts = (np.array(corners(f, to), float) - cp) @ cR.T + cp
                polys.append((T(pts), np.array([[u, v], [u + w, v], [u + w, v + h], [u, v + h]], float), 0))
    return polys


PIVOTS = {'rightArm': (5, 22, 0), 'rightItem': (6, 15, 1), 'leftArm': (-5, 22, 0)}
ITEM_TEX = None


def rig_pose(rig, name, t):
    """{group name: {'rotation'/'position': Blockbench xyz}} of a bbmodel animation at time t (linear / catmullrom)."""
    return {b: {ch: kf_eval(ks, t) for ch, ks in chans.items()} for b, chans in anim_keys(rig, name).items()}


def game_pose(rig, name, panims, t):
    """What the pack plays: the user's player-bone keys, rightItem from the pack file, the rapier's own groups at rest."""
    pose = {b: v for b, v in rig_pose(rig, name, t).items() if b in PLAYER_BONES and b != 'rightItem'}
    e = panims[name]['bones'].get('rightItem')
    if e:
        one = {'bones': {'rightItem': e}}
        pose['rightItem'] = {ch: np.array(to_bb(ch, keyed(one, t, ch)['rightItem'])) for ch in e}
    return pose


def rig_polys(rig, pose):
    """Polygons of a bbmodel posed like Blockbench's Animate tab (group rest + keyframe rotation, Euler ZYX, about
    the group origin, then the keyframe position)."""
    groups = {g['uuid']: g for g in rig['groups']}
    elements = {e['uuid']: e for e in rig['elements']}
    chain_of = {}

    def walk(children, chain):
        for c in children:
            if isinstance(c, str):
                chain_of[c] = chain
            else:
                walk(c.get('children', []), [groups[c['uuid']]] + chain)
    walk(rig['outliner'], [])
    out = []
    for eid, chain in chain_of.items():
        e = elements.get(eid)
        if e is None or e.get('visibility') is False:
            continue
        for pts, uv, ti in bb.polygons(e):
            for g in chain:
                p = pose.get(g['name'], {})
                R = bb.rot_matrix(*(np.array(g.get('rotation', [0, 0, 0]), float) + p.get('rotation', np.zeros(3))))
                o = np.array(g.get('origin', [0, 0, 0]), float)
                pts = (pts - o) @ R.T + o + p.get('position', np.zeros(3))
            out.append((pts, uv, ti))
    return out


def person_frame(person, textures, name, t, view):
    polys = rig_polys(person, rig_pose(person, name, t))
    fit = (np.array([-24, -4, 0]), np.array([24, 40, 0]))
    return bb.render(polys, textures, view, size=300, bg=(70, 74, 82, 255), fit=fit)


def first_person_game(geo, anims, name, t):
    """Game estimate (same model as H.R.T first_person.py): eye (0, 25.92, 0) looking +z (Blockbench space), screen
    right = -x, vertical FOV 60; rightArm posed (95, -45, 115) / (13.5, -10, 12), rightItem position (0, 0, -1)."""
    rot = keyed(anims[name], t, 'rotation')
    pos = keyed(anims[name], t, 'position')
    item = item_polys(geo, rot, pos)
    arm_R = bedrock_matrix([95, -45, 115])
    arm_off = np.array([-13.5, -10, 12], float)
    piv = np.array(PIVOTS['rightArm'], float)
    item_off = np.array([0, 0, -1], float)
    cam = np.array([0.0, 25.92, 0.0])
    th = math.tan(math.radians(30))
    out = []
    for pts, uv, ti in item:
        p = pts - HAND + np.array(PIVOTS['rightItem'], float) + item_off
        p = (p - piv) @ arm_R.T + piv + arm_off
        c = p - cam
        z = c[:, 2]
        if (z < 0.6).any():
            continue
        out.append((np.stack([-c[:, 0] / z, c[:, 1] / z, z], 1), uv, ti))
    W, H = 480, 270
    half = th * 16 / 9
    img = bb.render(out, [ITEM_TEX], np.eye(3), size=W, pad=0.0, bg=(110, 150, 200, 255),
                    fit=(np.array([-half, -half, 0]), np.array([half, half, 0]))) if out else Image.new('RGBA', (W, W), (110, 150, 200, 255))
    top = (W - H) // 2
    return img.crop((0, top, W, top + H))


def first_person_blockbench(geo, anims, name, t):
    """Blockbench's own "Attachable First Person" preview (attachable_preview.js; simulated as in H.R.T): the bound
    model at (-20, 21, 0) turned ZYX (-95, 45, 115), camera (0, 19, -40) looking at (0, 16, 0), focal length 18."""
    rot = keyed(anims[name], t, 'rotation')
    pos = keyed(anims[name], t, 'position')
    item = item_polys(geo, rot, pos)
    R = bb.rot_matrix(-95, 45, 115)
    off = np.array([-20.0, 21, 0])
    cam, tgt = np.array([0.0, 19, -40]), np.array([0.0, 16, 0])
    f = (tgt - cam) / np.linalg.norm(tgt - cam)
    right = np.cross(f, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, f)
    vfov = 2 * math.atan((35 / (16 / 9)) / 2 / 18)
    th = math.tan(vfov / 2)
    out = []
    for pts, uv, ti in item:
        w = pts @ R.T + off - cam  # rig coordinates as they are (same as H.R.T's checked simulation)
        z = w @ f
        if (z < 0.6).any():
            continue
        out.append((np.stack([(w @ right) / z, (w @ up) / z, z], 1), uv, ti))
    W, H = 480, 270
    half = th * 16 / 9
    img = bb.render(out, [ITEM_TEX], np.eye(3), size=W, pad=0.0, bg=(70, 74, 82, 255),
                    fit=(np.array([-half, -half, 0]), np.array([half, half, 0]))) if out else Image.new('RGBA', (W, W), (70, 74, 82, 255))
    top = (W - H) // 2
    return img.crop((0, top, W, top + H))


def label(img, text):
    ImageDraw.Draw(img).text((6, 5), text, fill=(255, 255, 255, 255))
    return img


def previews(geo, anims, png, person):
    global ITEM_TEX
    ITEM_TEX = {'name': 't', 'image': Image.open(io.BytesIO(png)).convert('RGBA'), 'png': png,
                'uvw': geo['minecraft:geometry'][0]['description']['texture_width'],
                'uvh': geo['minecraft:geometry'][0]['description']['texture_height']}
    os.makedirs(PREVIEW, exist_ok=True)
    _, ptex, _ = bb.load(PERSON_RIG)
    side = bb.view_matrix(yaw=-90)   # from the player's right side
    three_q = bb.view_matrix(yaw=-35, pitch=12)
    panims = player_animations(person)
    plan = combo_plan(panims)
    L = lambda n: float(panims[n].get('animation_length') or 0)
    shots = [(plan['idle']['name'], 0.0, 'idle')]
    for h in plan['hits']:
        shots += [(h['name'], L(h['name']) / 2, h['name'][len(PA):] + ' mid'), (h['name'], L(h['name']), h['name'][len(PA):] + ' end')]
        if h['end']:
            shots.append((h['end'], L(h['end']) / 2, h['end'][len(PA):] + ' mid'))
    for k in ('idle2', 'idle3'):
        if plan.get(k):
            shots += [(plan[k]['name'], L(plan[k]['name']) * f, f'{k} {f:.2f}') for f in (0.33, 0.66)]
    rows = []
    for view, vname in ((three_q, 'front 3/4'), (side, 'side (right)')):
        for src_name, posef in (('your bbmodel keys', lambda n, t: rig_pose(person, n, t)),
                                ('in game (pack)', lambda n, t: game_pose(person, n, panims, t))):
            frames = []
            for n, t, txt in shots:
                img = bb.render(rig_polys(person, posef(n, t)), ptex, view, size=300, bg=(70, 74, 82, 255),
                                fit=(np.array([-24, -4, 0]), np.array([24, 40, 0])))
                frames.append(label(img, f'{txt}' + (f'  [{src_name}, {vname}]' if not frames else '')))
            row = Image.new('RGBA', (300 * len(frames), 300))
            for k, fr in enumerate(frames):
                row.paste(fr, (300 * k, 0))
            rows.append(row)
    full = Image.new('RGBA', (rows[0].width, 300 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 300 * i))
    full.save(os.path.join(PREVIEW, 'third_person.png'))

    fp = []
    for nm, t, txt in ((ANIM['idle_first_person'], 0.0, 'idle'), (ANIM['attack_first_person'], 0.06, 'attack 0.06 wind-up'),
                       (ANIM['attack_first_person'], 0.15, 'attack 0.15 thrust')):
        a = label(first_person_game(geo, anims, nm, t), f'game estimate: {txt}')
        b = label(first_person_blockbench(geo, anims, nm, t), f'Blockbench Attachable First Person: {txt}')
        row = Image.new('RGBA', (970, 270), (0, 0, 0, 255))
        row.paste(a, (0, 0))
        row.paste(b, (490, 0))
        fp.append(row)
    full = Image.new('RGBA', (970, 270 * len(fp)))
    for i, r in enumerate(fp):
        full.paste(r, (0, 270 * i))
    full.save(os.path.join(PREVIEW, 'first_person.png'))
    print('previews:', os.path.join(PREVIEW, 'third_person.png'), os.path.join(PREVIEW, 'first_person.png'))


# ---------------------------------------------------------------- icons

def model_polys_upright(rig):
    """The model as made (root rotation not applied), with its own group rotations."""
    geo = rig_geometry(rig)
    bones = geo['minecraft:geometry'][0]['bones']
    for b in bones:
        if b['name'] == ROOT_GROUP:
            b.pop('rotation', None)
    return item_polys(geo, {}, {})


def icon_png(rig, png, size, outline=True):
    tex = {'name': 't', 'image': Image.open(io.BytesIO(png)).convert('RGBA'), 'png': png,
           'uvw': rig['textures'][0].get('uv_width') or rig['resolution']['width'],
           'uvh': rig['textures'][0].get('uv_height') or rig['resolution']['height']}
    polys = model_polys_upright(rig)
    # diagonal like vanilla sword icons: handle bottom-left, tip top-right; seen slightly from the side
    R = bb.rot_matrix(0, 0, 45) @ bb.rot_matrix(0, 25, 0)
    polys = [((pts - HAND) @ R.T, uv, ti) for pts, uv, ti in polys]
    big = bb.render(polys, [tex], bb.view_matrix(), size=size * 4, pad=0.06, light=(0.4, 0.6, -0.7))
    small = big.resize((size, size), Image.LANCZOS)
    if not outline:
        return small
    # thin light outline so a dark blade still reads on the grey inventory slot
    a = small.getchannel('A').point(lambda v: 255 if v > 60 else 0)
    ring = a.filter(ImageFilter.MaxFilter(3))
    out = Image.new('RGBA', small.size, (0, 0, 0, 0))
    out.paste(Image.new('RGBA', small.size, (214, 218, 230, 255)), (0, 0), ring)
    out.alpha_composite(small)
    return out


def pack_icon(rig, png):
    S = 256
    img = Image.new('RGBA', (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):  # night sky
        k = y / S
        d.line([(0, y), (S, y)], fill=(int(18 + 22 * k), int(20 + 26 * k), int(48 + 40 * k), 255))
    moon = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon)
    md.ellipse((96, 22, 236, 162), fill=(236, 232, 210, 255))
    md.ellipse((70, 8, 200, 138), fill=(0, 0, 0, 0))
    glow = moon.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, moon)
    sword = icon_png(rig, png, 236, outline=False)
    img.alpha_composite(sword, (10, 12))
    return img


def to_png(img):
    b = io.BytesIO()
    img.save(b, 'PNG')
    return b.getvalue()


# ---------------------------------------------------------------- packs

def manifest_versions():
    """Keep a version / uuid the user set by hand in the existing manifests (they sometimes bump them themselves)."""
    out = {}
    for key, d in (('bp', BP_DIR), ('rp', RP_DIR)):
        f = os.path.join(d, 'manifest.json')
        if os.path.exists(f):
            try:
                m = load(f)
                out[key] = {'version': m['header']['version'], 'uuid': m['header']['uuid'],
                            'module': m['modules'][0]['uuid']}
            except Exception:
                pass
    return out


MAIN_JS = r'''// Moon Rapier - third-person body animations (from "Rapier ท่า idle + attack.bbmodel") for players holding
// moon:rapier. Made by _tools/build_rapier.py from the animation names in the bbmodel (edit the build, not this file).
// No player.entity.json: playAnimation works next to any other pack's player files.
//
// playAnimation replaces the running clip at once (no cross-fade), so this script only switches clips where the poses
// join, or plays a transition copy of the next clip that eases in from the pose shown right now (PLAN.variants: built
// for every source clip and tick where the poses differ).
//   standing still : idle (loop); after PLAN.idle2_every ticks standing still, idle2 once on an idle loop boundary
//   moving / flying / swimming / riding : idle3 (no leg keys, so the legs keep the game's walk)
//   attack swings  : hit 1 -> hit 2 -> hit 3 ...; a click during a hit, or within PLAN.hold ticks after it (the last
//                    pose is held), goes on with the next hit (the poses join). No click: the hit's -end recovery,
//                    then idle. The last hit always goes on to its -end. A click during a recovery starts a new combo.
//                    While moving the hits use their _move copies (no legs).
//   Everything stops in first person (the item's own first-person animations take over) and when the rapier leaves
//   the hand.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "moon:rapier";
const PLAN = __PLAN__;
const PA = "animation.moon_rapier.";
const CONTROLLER = "moon_rapier";
const HOLDING = "q.is_item_name_any('slot.weapon.mainhand', 'moon:rapier')";
const STOP = "variable.is_first_person || !" + HOLDING;
const BLEND_OUT = 0.2; // only used when a clip stops (first person / rapier put away)
const MOVE_SPEED = 0.04; // blocks per tick (sneaking is ~0.065)
const HITS = PLAN.hits;
const short = (full) => full.slice(PA.length);

const state = new Map(); // player id -> state

function holding(player) {
  try {
    return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM;
  } catch {
    return false;
  }
}

function stateOf(player) {
  let s = state.get(player.id);
  if (!s) {
    s = { mode: "none", step: 0, until: 0, queued: false, still: system.currentTick, cur: "", curStart: 0,
          last: undefined, moveHold: 0, moving: false, lastSwing: -100 };
    state.set(player.id, s);
  }
  return s;
}

// the clip to play for `target` coming from what is on screen now (s.cur, playing for now - s.curStart ticks)
function pick(s, target) {
  const v = PLAN.variants[target] && PLAN.variants[target][s.cur];
  if (!v) return PA + target;
  let k = system.currentTick - s.curStart;
  k = v.loop ? ((k % v.loop) + v.loop) % v.loop : Math.min(k, v.len); // a non-loop clip holds its last frame
  let best = null;
  let bestD = 1e9;
  for (const key of Object.keys(v.ticks)) {
    let d = Math.abs(k - Number(key));
    if (v.loop) d = Math.min(d, v.loop - d);
    if (d < bestD) { bestD = d; best = key; }
  }
  // no transition clip near this tick: the poses already join there, play the clip itself
  if (best === null || bestD > v.step / 2) return PA + target;
  return v.ticks[best];
}

function play(player, s, target) {
  const name = pick(s, target);
  try {
    player.playAnimation(name, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: BLEND_OUT });
  } catch {}
  s.cur = target;
  s.curStart = system.currentTick;
}

const hitName = (s, n) => (s.moving ? short(HITS[n - 1].move) : short(HITS[n - 1].name));

function startHit(player, s, n) {
  const h = HITS[n - 1];
  play(player, s, hitName(s, n));
  s.mode = "hit"; s.step = n; s.queued = false;
  s.until = system.currentTick + h.ticks + PLAN.slack;
}

function startEnd(player, s) {
  const h = HITS[s.step - 1];
  s.queued = false;
  if (!h.end) { toRest(player, s); return; }
  play(player, s, s.moving ? short(h.end_move) : short(h.end));
  s.mode = "end";
  s.until = system.currentTick + h.end_ticks + PLAN.slack;
}

function toRest(player, s) {
  const now = system.currentTick;
  if (s.moving && PLAN.idle3) {
    play(player, s, "idle3");
    s.mode = "move";
  } else {
    play(player, s, "idle");
    s.mode = "idle";
    s.still = now;
  }
}

function isMoving(player, s) {
  const loc = player.location;
  let speed = 0;
  if (s.last) speed = Math.hypot(loc.x - s.last.x, loc.z - s.last.z);
  s.last = { x: loc.x, y: loc.y, z: loc.z };
  let riding = false;
  try { riding = !!player.getComponent("minecraft:riding"); } catch {}
  const now = speed > MOVE_SPEED || player.isFlying || player.isGliding || player.isSwimming || riding;
  if (now) s.moveHold = 4; else if (s.moveHold > 0) s.moveHold--;
  return now || s.moveHold > 0; // a few ticks of grace so it does not flicker between steps
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    if (!holding(player)) {
      state.delete(player.id);
      continue;
    }
    const s = stateOf(player);
    s.moving = isMoving(player, s);

    if (s.mode === "hit") {
      if (now < s.until) continue;
      if (s.queued && s.step < HITS.length) startHit(player, s, s.step + 1);
      else if (s.step >= HITS.length) startEnd(player, s);
      else { s.mode = "hold"; s.until = now + PLAN.hold; }
      continue;
    }
    if (s.mode === "hold") {
      if (now >= s.until) startEnd(player, s);
      continue;
    }
    if (s.mode === "end") {
      if (now >= s.until) toRest(player, s);
      continue;
    }

    if (s.moving && PLAN.idle3) {
      if (s.mode !== "move" || now - s.curStart >= PLAN.idle3.ticks) {
        play(player, s, "idle3");
        s.mode = "move";
      }
      s.still = now;
      continue;
    }
    if (s.mode === "idle2") {
      if (now < s.until) continue;
      play(player, s, "idle");
      s.mode = "idle";
      s.still = now;
      continue;
    }
    if (s.mode !== "idle") {
      play(player, s, "idle");
      s.mode = "idle";
      s.still = now;
      continue;
    }
    if (now - s.curStart >= PLAN.idle.ticks) { // idle loop boundary: same pose as idle's start / idle2's start
      if (PLAN.idle2 && now - s.still >= PLAN.idle2_every) {
        play(player, s, "idle2");
        s.mode = "idle2";
        s.until = now + PLAN.idle2.ticks + PLAN.slack;
      } else {
        play(player, s, "idle"); // replay each loop: comes back after F5 / first person
      }
    }
  }
}, 1);

// attack swings (also at air) with the rapier in hand
world.afterEvents.playerSwingStart.subscribe((event) => {
  if (event.swingSource !== "Attack" && event.swingSource !== "Mine") return;
  if (event.heldItemStack?.typeId !== ITEM) return;
  const player = event.player;
  const s = stateOf(player);
  const now = system.currentTick;
  if (now - s.lastSwing < 2) return; // the same swing reported twice
  s.lastSwing = now;
  if (s.mode === "hit") {
    if (s.step < HITS.length) s.queued = true; // goes on when this hit ends
  } else if (s.mode === "hold") {
    startHit(player, s, s.step + 1); // within the combo window: the held pose joins the next hit
  } else {
    startHit(player, s, 1); // from idle / idle2 / idle3 / a recovery (transition clip if the poses differ)
  }
});

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
'''


def build_files(rig, person):
    files = {}
    geo = rig_geometry(rig)
    anims = rig_animations(rig)
    png = texture_png(rig)
    for n in ANIM.values():
        if n not in anims:
            raise SystemExit(f'{os.path.basename(RIG)} has no animation {n} (the attachable needs it); names: {sorted(anims)}')
    unused = sorted(set(anims) - set(ANIM.values()))
    if unused:
        print(f'  note: {os.path.basename(RIG)} also has {unused} - not used in game (only first person plays from it)')
    panims = player_animations(person, report=True)
    import smooth
    allp, plan = smooth.build(sys.modules[__name__], panims)
    err = smooth.selfcheck(sys.modules[__name__], panims, allp)
    bad = smooth.molang_ok(allp)
    if bad or err > 0.01:
        raise SystemExit(f'smooth clips check failed: max error {err:.4f}; ' + '; '.join(bad[:10]))
    print(f'  {len(allp)} player clips (procedural idle/idle3 + cross-fades), Molang twin matches the keys '
          f'(max error {err:.5f})')

    old = manifest_versions()
    ver = VERSION
    for k in ('bp', 'rp'):
        if k in old and list(old[k]['version']) > list(ver):
            ver = list(old[k]['version'])
    if ver != VERSION:
        print(f'  using the hand-set manifest version {ver} (script VERSION {VERSION})')
    bp_uuid = old.get('bp', {}).get('uuid', UUIDS['bp'])
    bp_mod = old.get('bp', {}).get('module', UUIDS['bp_data'])
    rp_uuid = old.get('rp', {}).get('uuid', UUIDS['rp'])
    rp_mod = old.get('rp', {}).get('module', UUIDS['rp_res'])

    files['RP/manifest.json'] = {'format_version': 2, 'header': {
        'name': 'Moon Rapier RP', 'description': 'Rapier (moon:rapier) - model + animations', 'uuid': rp_uuid,
        'version': ver, 'min_engine_version': MIN_ENGINE},
        'modules': [{'description': 'Moon Rapier RP', 'type': 'resources', 'uuid': rp_mod, 'version': ver}]}
    files['BP/manifest.json'] = {'format_version': 2, 'header': {
        'name': 'Moon Rapier BP', 'description': f'Rapier (moon:rapier) - damage {DAMAGE}', 'uuid': bp_uuid,
        'version': ver, 'min_engine_version': MIN_ENGINE},
        'modules': [{'description': 'Moon Rapier BP', 'type': 'data', 'uuid': bp_mod, 'version': ver},
                    {'description': 'Rapier body animations (idle / attack)', 'language': 'javascript', 'type': 'script',
                     'uuid': UUIDS['bp_script'], 'version': ver, 'entry': 'scripts/main.js'}],
        'dependencies': [{'uuid': rp_uuid, 'version': ver},
                         {'module_name': '@minecraft/server', 'version': SERVER_MODULE}]}
    files['BP/scripts/main.js'] = open(os.path.join(HERE, 'main_smooth.js'), encoding='utf-8').read().replace('__PLAN__', json.dumps(plan))

    files['BP/items/rapier.json'] = {'format_version': '1.20.80', 'minecraft:item': {
        'description': {'identifier': ITEM_ID, 'menu_category': {'category': 'equipment', 'group': 'itemGroup.name.sword'}},
        'components': {
            'minecraft:icon': {'textures': {'default': KEY}},
            'minecraft:display_name': {'value': NAME},
            'minecraft:damage': {'value': DAMAGE},
            'minecraft:max_stack_size': 1,
            'minecraft:hand_equipped': True,
            'minecraft:allow_off_hand': False,
            'minecraft:can_destroy_in_creative': False}}}

    files['RP/attachables/rapier.entity.json'] = {'format_version': '1.10.0', 'minecraft:attachable': {'description': {
        'identifier': ITEM_ID,
        'materials': {'default': 'entity_alphatest', 'enchanted': 'entity_alphatest_glint'},
        'textures': {'default': f'textures/attachables/{KEY}', 'enchanted': 'textures/misc/enchanted_item_glint'},
        'geometry': {'default': f'geometry.{KEY}'},
        # 20 Nov: the user wants NO rapier in first person - it is scaled to 0 there (the first-person anims stay in
        # the files, unused)
        'animations': {'hide_first_person': f'animation.{KEY}.hide_first_person'},
        'scripts': {'animate': [{'hide_first_person': 'c.is_first_person'}]},
        'render_controllers': ['controller.render.item_default']}}}

    files['RP/animation_controllers/rapier.animation_controllers.json'] = {
        'format_version': '1.10.0', 'animation_controllers': {f'controller.animation.{KEY}.attack': {
            'initial_state': 'default',
            'states': {
                'default': {'transitions': [{'attack': 'c.is_first_person && c.owning_entity->v.attack_time > 0.0'}]},
                'attack': {'animations': [{'attack_first_person': 'c.is_first_person'}],
                           'transitions': [{'default': 'q.all_animations_finished && c.owning_entity->v.attack_time <= 0.0'}]}}}}}

    anims = dict(anims)
    anims[f'animation.{KEY}.hide_first_person'] = {'loop': True, 'override_previous_animation': True,
                                                   'bones': {ROOT_GROUP: {'scale': 0}}}
    files[f'RP/animations/{ITEM_ANIM_FILE}'] = {'format_version': '1.8.0', 'animations': anims}
    files[f'RP/animations/{PLAYER_ANIM_FILE}'] = {'format_version': '1.8.0', 'animations': allp}
    files[f'RP/models/entity/{KEY}.geo.json'] = geo
    files[f'RP/textures/attachables/{KEY}.png'] = png
    files['RP/textures/item_texture.json'] = {'resource_pack_name': 'Moon Rapier RP', 'texture_name': 'atlas.items',
                                              'texture_data': {KEY: {'textures': f'textures/items/{KEY}'}}}
    files[f'RP/textures/items/{KEY}.png'] = to_png(icon_png(rig, png, 64))
    pi = to_png(pack_icon(rig, png))
    custom_icon = os.path.join(SRC, 'pack_icon.png')  # the user's own pack icon wins if they add one
    if os.path.exists(custom_icon):
        pi = open(custom_icon, 'rb').read()
    files['RP/pack_icon.png'] = pi
    files['BP/pack_icon.png'] = pi
    return files, geo, anims, png


def encode(v):
    if isinstance(v, bytes):
        return v
    if isinstance(v, str):
        return v.encode('utf-8')
    return (json.dumps(v, ensure_ascii=False, indent='\t') + '\n').encode('utf-8')


def report_hand_edits(files):
    """List output files that differ from what the build writes (the user sometimes edits the packs directly)."""
    changed = []
    for top in (BP_DIR, RP_DIR):
        if not os.path.isdir(top):
            continue
        for dp, _, fns in os.walk(top):
            for fn in fns:
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, ROOT).replace('\\', '/')
                new = files.get(rel)
                if new is None:
                    changed.append(rel + '  (not made by the build)')
                    continue
                cur = open(p, 'rb').read()
                if rel.endswith('.json'):
                    try:
                        same = json.loads(cur.decode('utf-8')) == json.loads(encode(new).decode('utf-8'))
                    except Exception:
                        same = False
                else:
                    same = cur == encode(new)
                if not same and not rel.endswith('.png'):
                    changed.append(rel)
    return changed


def write_packs(files):
    changed = report_hand_edits(files)
    if os.path.isdir(BP_DIR) or os.path.isdir(RP_DIR):
        dst = os.path.join(BACKUP, f'packs_before_build_{stamp()}')
        os.makedirs(dst, exist_ok=True)
        for d in (BP_DIR, RP_DIR):  # moved, not deleted
            if os.path.isdir(d):
                shutil.move(d, os.path.join(dst, os.path.basename(d)))
        if changed:
            print('  NOTE: these files differed from the build (old copies kept in', dst + '):')
            for c in changed:
                print('   -', c)
    for rel, v in files.items():
        p = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(encode(v))
    if os.path.exists(MCADDON):
        backup([MCADDON], 'mcaddon_before_build')
    save_json(LAST_BUILD, {rel: sha_of(os.path.join(ROOT, rel)) for rel in files if rel.startswith('RP/animations/')},
              indent=1)
    with zipfile.ZipFile(MCADDON, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            z.writestr(rel, encode(files[rel]))
    print('wrote BP, RP and', MCADDON)


# ---------------------------------------------------------------- checks

def validate(files):
    errs = []
    for rel, v in files.items():
        if rel.endswith('.json'):
            try:
                json.loads(encode(v).decode('utf-8'))
            except Exception as ex:
                errs.append(f'{rel}: {ex}')
    bp, rp = files['BP/manifest.json'], files['RP/manifest.json']
    if bp['dependencies'][0]['uuid'] != rp['header']['uuid']:
        errs.append('BP does not depend on the RP uuid')
    ids = [bp['header']['uuid'], bp['modules'][0]['uuid'], rp['header']['uuid'], rp['modules'][0]['uuid']]
    ids += [m['uuid'] for m in bp['modules'][1:]]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', u) for u in ids):
        errs.append(f'manifest uuids not 4 distinct v4 uuids: {ids}')
    item = files['BP/items/rapier.json']['minecraft:item']
    att = files['RP/attachables/rapier.entity.json']['minecraft:attachable']['description']
    if att['identifier'] != item['description']['identifier']:
        errs.append('attachable identifier != item identifier')
    icon = item['components']['minecraft:icon']['textures']['default']
    if icon not in files['RP/textures/item_texture.json']['texture_data']:
        errs.append('item icon not in item_texture.json')
    if f"RP/{files['RP/textures/item_texture.json']['texture_data'][icon]['textures']}.png" not in files:
        errs.append('item icon png missing')
    if f"RP/{att['textures']['default']}.png" not in files:
        errs.append('attachable texture png missing')
    geo = files[f'RP/models/entity/{KEY}.geo.json']
    gid = geo['minecraft:geometry'][0]['description']['identifier']
    if att['geometry']['default'] != gid:
        errs.append('attachable geometry id != geometry file')
    bone_names = {b['name'] for b in geo['minecraft:geometry'][0]['bones']}
    for b in geo['minecraft:geometry'][0]['bones']:
        if b.get('parent') and b['parent'] not in bone_names:
            errs.append(f"bone {b['name']} parent {b['parent']} missing")
        pm = b.get('poly_mesh')
        if pm:
            n = (len(pm['positions']), len(pm['normals']), len(pm['uvs']))
            for poly in pm['polys']:
                for p, nn, u in poly:
                    if not (p < n[0] and nn < n[1] and u < n[2]):
                        errs.append(f"bone {b['name']} poly index out of range")
                        break
    anims = files[f'RP/animations/{KEY}.animation.json']['animations']
    ctrl = files['RP/animation_controllers/rapier.animation_controllers.json']['animation_controllers']
    for short, full in att['animations'].items():
        if full.startswith('controller.'):
            if full not in ctrl:
                errs.append(f'controller {full} missing')
            for st in ctrl.get(full, {}).get('states', {}).values():
                for a in st.get('animations', []):
                    for k in (a if isinstance(a, dict) else {a: 1}):
                        if k not in att['animations']:
                            errs.append(f'controller uses {k}, not in the attachable animations')
        elif full not in anims:
            errs.append(f'animation {full} missing')
        else:
            for bone in anims[full]['bones']:
                if bone not in bone_names:
                    errs.append(f'{full} keys bone {bone}, not in the geometry')
    for a in att['scripts']['animate']:
        for k in (a if isinstance(a, dict) else {a: 1}):
            if k not in att['animations']:
                errs.append(f'animate uses {k}, not in the attachable animations')
    panims = files[f'RP/animations/{PLAYER_ANIM_FILE}']['animations']
    js = files['BP/scripts/main.js']
    m = re.search(r'const PLAN = (\{.*?\});\n', js)
    plan = json.loads(m.group(1)) if m else None
    if not plan:
        errs.append('main.js has no PLAN')
        plan = {'hits': []}
    played = [plan['idle']['name']] + [plan[k]['name'] for k in ('idle2', 'idle3') if plan.get(k)]
    for h in plan['hits']:
        played += [h['name'], h['move']] + ([h['end'], h['end_move']] if h['end'] else [])
    for target, srcs in plan.get('variants', {}).items():
        if PA + target not in panims:
            errs.append(f'transition target {target} is not an animation')
        for src, v in srcs.items():
            if PA + src not in panims:
                errs.append(f'transition source {src} is not an animation')
            played += list(v['ticks'].values())
    for n, e in panims.items():
        if 'head' in e['bones'] and not any(n == PA + k or n.startswith(PA + k + '.') for k in HEAD_KEEP):
            errs.append(f'{n} still keys the head (the head must follow the camera)')
    played += plan.get('clips', [])
    for n in played:
        if n not in panims:
            errs.append(f'main.js plays {n}, not in {PLAYER_ANIM_FILE}')
    for n, e in panims.items():
        bad = [b for b in e['bones'] if b not in PLAYER_BONES]
        if bad:
            errs.append(f'{n} keys non-player bones {bad}')
        if n.endswith(MOVE_SUFFIX) or (plan.get('idle3') and n == plan['idle3']['name']):
            if any(b in e['bones'] for b in LEG_BONES) and n.endswith(MOVE_SUFFIX) and '.from.' not in n:
                errs.append(f'{n} still keys the legs')
        if not e.get('override_previous_animation'):
            print(f'  note: {n} has Override off - the vanilla arm swing / holding pose will add on top in game')
    for h in plan['hits']:
        if h['ticks'] < 1 or (h['end'] and h['end_ticks'] < 1):
            errs.append(f"{h['name']} has no length")
    stop = re.search(r'const STOP = (.*);', js)
    if not stop or 'variable.is_first_person' not in stop.group(1):
        errs.append('main.js STOP must stop in first person')
    if set(panims) & set(anims):
        errs.append(f'the same animation name is in both animation files: {sorted(set(panims) & set(anims))}')
    mods = {m['type']: m for m in bp['modules']}
    if 'script' not in mods or f"BP/{mods['script']['entry']}" not in files:
        errs.append('script module / entry missing')
    if not any(d.get('module_name') == '@minecraft/server' for d in bp['dependencies']):
        errs.append('@minecraft/server dependency missing')
    if len({m['uuid'] for m in bp['modules']} | {rp['header']['uuid'], bp['header']['uuid'], rp['modules'][0]['uuid']}) != 5:
        errs.append('uuids are not all different')
    with zipfile.ZipFile(MCADDON) as z:
        names = z.namelist()
        if z.testzip() is not None or 'BP/manifest.json' not in names or 'RP/manifest.json' not in names:
            errs.append('mcaddon broken')
    if errs:
        print('CHECK FAILED:')
        for e in errs:
            print('  -', e)
        raise SystemExit(1)
    print(f'check ok: {len(files)} files, JSON parses, manifests/uuids, item <-> attachable <-> geometry <-> '
          f'animations <-> controller, player animations <-> main.js all match; mcaddon has {len(names)} entries')


def main(argv):
    if argv[:1] == ['rig']:
        print('rig made' if make_rig(force='--force' in argv) else 'rig exists (use rig --force to remake; backup is automatic)')
        return
    if argv[:1] == ['person']:
        print('person rig made' if make_person_rig(force='--force' in argv)
              else 'person rig exists (use person --force to remake; backup is automatic)')
        return
    if argv[:1] == ['model']:
        if len(argv) < 2:
            raise SystemExit('usage: build_rapier.py model <file.bbmodel>')
        swap_model(argv[1])
        return
    make_rig()
    make_person_rig()
    carry_exported_animations(RIG, ITEM_ANIM_FILE, rig_animations)
    import smooth
    carry_exported_animations(PERSON_RIG, PLAYER_ANIM_FILE, lambda r: smooth.build(sys.modules[__name__], player_animations(r))[0])
    # 8 Dec: no person -> item sync any more: the user adjusts the held sword (grip) in the item rig / pack geo;
    # the `model` command still puts a new model into both rigs
    rig = load(RIG)
    person = load(PERSON_RIG)
    files, geo, anims, png = build_files(rig, person)
    if argv[:1] != ['preview']:
        write_packs(files)
        validate(files)
    previews(geo, anims, png, person)


if __name__ == '__main__':
    main(sys.argv[1:])

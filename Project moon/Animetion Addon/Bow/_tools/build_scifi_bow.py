"""Sci-Fi Bow add-on (E:\\Project moon\\Animetion Addon\\Bow) - one build script.

  python _tools\\build_scifi_bow.py make [--force]   write the two Blockbench files once (then they are YOUR files)
  python _tools\\build_scifi_bow.py remodel          remake the bow parts in both files, KEEP their animations
  python _tools\\build_scifi_bow.py                  build BP/RP from the Blockbench files (+ previews)
  python _tools\\build_scifi_bow.py pack             build + Sci-Fi Bow.mcaddon

Blockbench files (edit these, save, rebuild):
  _source\\scifi_bow_item.bbmodel    the bow (every part its own group) + item animations:
                                    first_person_hold, first_person_draw, pull (string/bolt), back, hide, no_bolt
  _source\\scifi_bow_person.bbmodel  vanilla player rig + the bow on rightItem; player animations:
                                    hold, draw, release (arm keys -> player; scifi_bow keys -> third-person bow)

The manifests are NEVER written. The build backs up BP/RP to _backup before writing.
"""
import json, math, os, shutil, subprocess, sys, time, zipfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sbmodel as M
import person as PS
import fp as FP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP, RP = os.path.join(ROOT, 'BP'), os.path.join(ROOT, 'RP')
SRC = os.path.join(ROOT, '_source')
ITEM_RIG = os.path.join(SRC, 'scifi_bow_item.bbmodel')
PERSON_RIG = os.path.join(SRC, 'scifi_bow_person.bbmodel')
PREVIEW = os.path.join(ROOT, '_tools', 'preview')
SOUND_LIB = r'E:\All Sound'
FFMPEG = r'C:\Users\Admin\AppData\Local\CapCut\Apps\9.8.0.4213\ffmpeg.exe'

ID = 'mb:scifi_bow'
BACK_ID = 'mb:scifi_bow_back'
AMMO_ID = 'mb:scifi_bolt_ammo'
BOLT_ID = 'mb:scifi_bolt'
NAME = 'Sci-Fi Bow'
BINDING = "c.item_slot == 'off_hand' ? 'body' : 'rightitem'"
A = 'animation.scifi_bow.'

# --------------------------------------------------------------- starting poses (Bedrock values)
PULL = 2.5
STRING_ANG = round(math.degrees(math.atan(PULL / 10.152)), 2)
HOLD = {'rightArm': {'rotation': [-12, 0, 0]}, 'leftArm': {'rotation': [0, 0, 0]},
        'scifi_bow': {'rotation': [35, 0, -14], 'position': [-1.6, -2, 0]}}
DRAW = {'rightArm': {'rotation': [-90, -20, 0]}, 'leftArm': {'rotation': [-84, 68, 0]},
        'scifi_bow': {'rotation': [90, 0, 20], 'position': [0, -5, 0]}}
RECOIL = {'rightArm': {'rotation': [-96, -20, 0]}, 'leftArm': {'rotation': [-80, 82, 0]},
          'scifi_bow': {'rotation': [90, 0, 20], 'position': [0, -5, 0]}}
SOUNDS = {  # id: (source file in E:\All Sound, start s, length s, volume in sound_definitions)
    'mb.scifi_bow.equip': ('rescopicsound-sci-fi-weapon-recharge-reload-pulse-03-233848.mp3', 0.0, 1.1, 0.4),
    'mb.scifi_bow.draw': ('yodguard-energy-charge-4-482504.mp3', 0.0, 1.4, 0.35),
    'mb.scifi_bow.shoot': ('rescopicsound-sci-fi-weapon-shoot-firing-plasma-pp-02-233830.mp3', 0.0, 1.0, 0.45),
    'mb.scifi_bow.hit': ('dragon-studio-lightning-spell-impact-393920.mp3', 0.0, 0.9, 0.45),
}


def keys_of(pose, t):
    return {b: {ch: {t: v} for ch, v in chans.items()} for b, chans in pose.items()}


def merge(*ks):
    out = {}
    for k in ks:
        for b, chans in k.items():
            for ch, frames in chans.items():
                out.setdefault(b, {}).setdefault(ch, {}).update(frames)
    return out


# --------------------------------------------------------------- make (once)

def make(force=False, keep_anims=False):
    """keep_anims: rebuild the model parts but keep the animations already in the two Blockbench files."""
    os.makedirs(SRC, exist_ok=True)
    wrote = []
    atlas = M.atlas_png()
    kept = {}
    if keep_anims:
        for path in (ITEM_RIG, PERSON_RIG):
            if os.path.exists(path):
                kept[path] = M.anims_for_write(M.read_bbmodel(path)['animations'])
                stamp = time.strftime('%Y-%m-%d_%H%M%S')
                dst = os.path.join(ROOT, '_backup', f'{os.path.splitext(os.path.basename(path))[0]}_{stamp}.bbmodel')
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(path, dst)
                print('backup', dst)
    if force or keep_anims or not os.path.exists(ITEM_RIG):
        bow = M.bow_spec(root_origin=M.HAND, binding=BINDING)
        fh = FP.solve(axis=[0.25, 0.95, 0.15], string_dir=[0.8, 0.0, -0.5], grip_world=[-10.5, 15.5, 21])
        fd = FP.solve(axis=[0.15, 1.0, 0.0], string_dir=[0.12, 0.05, -1.0], grip_world=[2.2, 22.6, 22])
        # back: bound to body; content at (0,24,0) = body pivot
        Rw = FP.frame([0.55, 0.835, 0.0], [0.835, -0.55, 0.0])
        e = FP.euler_zyx(Rw)
        off = np.array([0.0, 19.5, 3.2]) - M.HAND
        back = {'rotation': [round(-e[0], 2), round(-e[1], 2), round(e[2], 2)], 'position': [round(-off[0], 2), round(off[1], 2), round(off[2], 2)]}
        anims = {
            A + 'first_person_hold': {'loop': 'loop', 'length': 1.0, 'keys': {'scifi_bow': {'rotation': {0.0: fh[0]}, 'position': {0.0: fh[1]}}}},
            A + 'first_person_draw': {'loop': 'loop', 'length': 1.0, 'keys': {'scifi_bow': {'rotation': {0.0: fd[0]}, 'position': {0.0: fd[1]}}}},
            A + 'pull': {'loop': 'hold', 'length': 1.0, 'keys': {
                'string_up': {'rotation': {0.0: [0, 0, 0], 1.0: [STRING_ANG, 0, 0]}, 'scale': {0.0: [1, 1, 1], 1.0: [1, 1.03, 1]}},
                'string_dn': {'rotation': {0.0: [0, 0, 0], 1.0: [-STRING_ANG, 0, 0]}, 'scale': {0.0: [1, 1, 1], 1.0: [1, 1.03, 1]}},
                'nock_bolt': {'position': {0.0: [0, 0, 0], 1.0: [0, 0, PULL]}, 'scale': {0.0: [0, 0, 0], 0.15: [1, 1, 1]}}}},
            A + 'back': {'loop': 'loop', 'length': 1.0, 'keys': {'scifi_bow': {'rotation': {0.0: back['rotation']}, 'position': {0.0: back['position']}}}},
            A + 'hide': {'loop': 'loop', 'length': 1.0, 'keys': {'scifi_bow': {'scale': {0.0: [0, 0, 0]}}}},
            A + 'no_bolt': {'loop': 'loop', 'length': 1.0, 'keys': {'nock_bolt': {'scale': {0.0: [0, 0, 0]}}}},
        }
        M.write_bbmodel(ITEM_RIG, 'scifi_bow', [(bow, 0, M.atlas_uv)], [('scifi_bow.png', atlas, M.ATLAS, M.ATLAS)],
                        kept.get(ITEM_RIG, anims), mode='attachable_first')
        wrote.append(ITEM_RIG)
    if force or keep_anims or not os.path.exists(PERSON_RIG):
        bow = M.bow_spec(root_origin=PS.ITEM_PIVOT)
        person = PS.person_spec()
        # one texture: the plain skin + the bow colours at (32, 32)
        skin = Image.open(__import__('io').BytesIO(PS.skin_png())).convert('RGBA')
        at = Image.open(__import__('io').BytesIO(atlas)).convert('RGBA').crop((0, 0, 32, 8))
        skin.paste(at, (32, 32))
        import io
        buf = io.BytesIO(); skin.save(buf, 'PNG')

        def bow_uv(c, fn):
            u = M.atlas_uv(c, fn)
            return [u[0] + 32, u[1] + 32, u[2] + 32, u[3] + 32]
        anims = {
            A + 'hold': {'loop': 'loop', 'length': 1.0, 'keys': merge(keys_of(HOLD, 0.0), keys_of(HOLD, 1.0))},
            A + 'draw': {'loop': 'hold', 'length': 0.35, 'keys': merge(keys_of(HOLD, 0.0), keys_of(DRAW, 0.35))},
            A + 'release': {'loop': 'hold', 'length': 0.35, 'keys': merge(keys_of(DRAW, 0.0), keys_of(RECOIL, 0.08), keys_of(HOLD, 0.35))},
        }
        # the bow root hangs under rightItem in this rig
        for g in bow.groups:
            if g['parent'] is None:
                g['parent'] = 'rightItem'
        M.write_bbmodel(PERSON_RIG, 'scifi_bow_person', [(person, 0, PS.skin_uv), (bow, 0, bow_uv, 32)],
                        [('scifi_bow_person.png', buf.getvalue(), 64, 64)], kept.get(PERSON_RIG, anims), mode='entity')
        wrote.append(PERSON_RIG)
    for w in wrote:
        print('wrote', w)
    if not wrote:
        print('nothing written (the Blockbench files exist; use --force to remake them)')


# --------------------------------------------------------------- read the rigs

ARM_BONES = ('rightArm', 'leftArm', 'body', 'head', 'rightLeg', 'leftLeg', 'waist', 'root')


def read_rigs():
    item = M.read_bbmodel(ITEM_RIG)
    person = M.read_bbmodel(PERSON_RIG)
    return item, person


def anim_json_keys(chans, loop):
    """{channel: [(t, xyz, interp)]} -> Bedrock bone entry (keyframes as in Blockbench's export)."""
    out = {}
    for ch, ks in chans.items():
        if len(ks) == 1:
            out[ch] = [round(x, 4) + 0.0 for x in ks[0][1]]
        else:
            out[ch] = {f'{t:g}': [round(x, 4) + 0.0 for x in v] for t, v, _ in ks}
    return out


def loop_value(l):
    return {'loop': True, 'hold': 'hold_on_last_frame', 'once': False}.get(l, False)


# --------------------------------------------------------------- generated player clips (Molang)

def lin_expr(ks, axis, T='q.anim_time'):
    """piecewise linear of keyframes (t, xyz, _) on one axis, as Molang; holds the last value."""
    pts = [(t, v[axis] + 0.0) for t, v, _ in ks]
    if all(abs(v - pts[0][1]) < 1e-6 for _, v in pts):
        return f'{pts[0][1]:g}'
    expr = f'{pts[-1][1]:g}'
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        seg = f'{v0:g} + {(v1 - v0) / (t1 - t0):.5g} * ({T} - {t0:g})' if t1 > t0 else f'{v1:g}'
        expr = f'({T} < {t1:g} ? ({seg}) : ({expr}))'
    return expr


def player_clip(src, aim):
    """src: rig animation (Bedrock keys). aim: None | 'in' | 'out' (arms follow the camera pitch/yaw).
    Every channel is 0 in first person; draw/release hold their last pose (looping 600 s clip, q.anim_time clamped)."""
    L = max((ks[-1][0] for chans in src['keys'].values() for ks in chans.values()), default=0.0)
    bones = {}
    for b, chans in src['keys'].items():
        if b not in ARM_BONES or b == 'head':
            continue
        e = {}
        for ch, ks in chans.items():
            if ch not in ('rotation', 'position'):
                continue
            axes = [lin_expr(ks, i) for i in range(3)]
            if aim and ch == 'rotation' and b in ('rightArm', 'leftArm') and L > 0:
                w = f'math.clamp(q.anim_time / {L:g}, 0, 1)' if aim == 'in' else f'(1 - math.clamp(q.anim_time / {L:g}, 0, 1))'
                axes[0] = f'{axes[0]} + q.target_x_rotation * {w}'
                axes[1] = f'{axes[1]} + q.target_y_rotation * {w}'
            e[ch] = [f'(v.is_first_person ?? 0) ? 0 : ({a})' for a in axes]
        if e:
            bones[b] = e
    return {'loop': True, 'animation_length': 600 if aim else max(L, 1.0), 'bones': bones}


# --------------------------------------------------------------- texture / icon

def icon_png(S):
    W = M.world_transforms(S, scale={'nock_bolt': [0, 0, 0]})
    pol = M.polys(S, W, hidden=('nock_bolt',))
    V = M.rot_matrix(0, 0, -38) @ np.array(M.VIEW_SIDE_R, float)
    big = M.render(pol, V, size=(256, 256), bg=(0, 0, 0, 0))
    return big.convert('RGBa').resize((64, 64), Image.Resampling.LANCZOS).convert('RGBA')


def bolt_png():
    img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for x in range(16):
        for y in range(8):
            img.putpixel((x, y), (150, 245, 255, 20))      # core, strong glow
        for y in range(8, 16):
            img.putpixel((x, y), (60, 190, 255, 60))       # outer shell
    return img


def glow_particle_png():
    img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for x in range(16):
        for y in range(16):
            d = math.hypot(x - 7.5, y - 7.5) / 7.5
            a = max(0.0, 1 - d) ** 1.6
            img.putpixel((x, y), (140, 235, 255, int(255 * a)))
    return img


# --------------------------------------------------------------- sounds

def make_sounds(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    defs = {}
    for sid, (src, start, length, vol) in SOUNDS.items():
        name = sid.split('.')[-1]
        dst = os.path.join(out_dir, name + '.ogg')
        if not os.path.exists(dst):
            fade = max(0.1, length * 0.25)
            cmd = [FFMPEG, '-y', '-loglevel', 'error', '-ss', str(start), '-t', str(length), '-i', os.path.join(SOUND_LIB, src),
                   '-af', f'afade=t=out:st={length - fade:.2f}:d={fade:.2f},loudnorm=I=-16:TP=-2,aresample=44100', '-ac', '2', '-ar', '44100',
                   '-c:a', 'vorbis', '-strict', '-2', '-q:a', '5', dst]
            subprocess.run(cmd, check=True)
        defs[sid] = {'category': 'player', 'sounds': [{'name': f'sounds/scifi_bow/{name}', 'volume': vol, 'load_on_low_memory': True}]}
    return defs


# --------------------------------------------------------------- write the packs

def jdump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def jdump_geo(path, obj):
    """geometry json: indented, but every innermost list of numbers on one line (poly_mesh stays readable/small)."""
    import re
    os.makedirs(os.path.dirname(path), exist_ok=True)
    txt = json.dumps(obj, ensure_ascii=False, indent=1)
    txt = re.sub(r'\[[^\[\]{}"]*\]', lambda m: re.sub(r'\s+', '', m.group(0)).replace(',', ', '), txt)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(txt)


def backup():
    stamp = time.strftime('%Y-%m-%d_%H%M%S')
    dst = os.path.join(ROOT, '_backup', f'packs_before_build_{stamp}')
    os.makedirs(dst, exist_ok=True)
    for d in ('BP', 'RP'):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(dst, d))
    return dst


def clean_generated():
    """Remove only the files this build writes (never the manifests or pack icons)."""
    keep = {os.path.join(BP, 'manifest.json'), os.path.join(RP, 'manifest.json'),
            os.path.join(BP, 'pack_icon.png'), os.path.join(RP, 'pack_icon.png')}
    for d in (BP, RP):
        for dp, dn, fn in os.walk(d):
            for f in fn:
                p = os.path.join(dp, f)
                if p not in keep:
                    os.remove(p)


def build():
    item, person = read_rigs()
    bk = backup()
    print('backup', bk)
    # the leftover loki item (copied from the loki pack) stays only in _backup: it would clash with the real loki add-on
    clean_generated()

    # ---- geometry
    bones = M.bedrock_bones(item)
    root = bones[0]['name']
    geo = {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': 'geometry.scifi_bow', 'texture_width': M.ATLAS, 'texture_height': M.ATLAS,
                        'visible_bounds_width': 4, 'visible_bounds_height': 4, 'visible_bounds_offset': [0, 1, 0]},
        'bones': bones}]}
    back_bones = json.loads(json.dumps(bones))
    back_bones[0]['binding'] = "'body'"
    geo_back = json.loads(json.dumps(geo))
    geo_back['minecraft:geometry'][0]['description']['identifier'] = 'geometry.scifi_bow_back'
    geo_back['minecraft:geometry'][0]['bones'] = back_bones
    jdump_geo(os.path.join(RP, 'models', 'entity', 'scifi_bow.geo.json'), geo)
    jdump_geo(os.path.join(RP, 'models', 'entity', 'scifi_bow_back.geo.json'), geo_back)

    # bolt projectile geometry (along z, like the vanilla arrow)
    bolt_geo = {'format_version': '1.16.0', 'minecraft:geometry': [{
        'description': {'identifier': 'geometry.scifi_bolt', 'texture_width': 16, 'texture_height': 16,
                        'visible_bounds_width': 2, 'visible_bounds_height': 2, 'visible_bounds_offset': [0, 0.5, 0]},
        'bones': [{'name': 'body', 'pivot': [0, 1, 0], 'cubes': [
            {'origin': [-0.5, 0.5, -6], 'size': [1, 1, 12], 'uv': {f: {'uv': [0, 0], 'uv_size': [4, 4]} for f in ('north', 'south', 'east', 'west', 'up', 'down')}},
            {'origin': [-1, 0, -4.5], 'size': [2, 2, 9], 'uv': {f: {'uv': [0, 8], 'uv_size': [4, 4]} for f in ('north', 'south', 'east', 'west', 'up', 'down')}}]}]}]}
    jdump(os.path.join(RP, 'models', 'entity', 'scifi_bolt.geo.json'), bolt_geo)

    # ---- textures
    os.makedirs(os.path.join(RP, 'textures', 'attachables'), exist_ok=True)
    os.makedirs(os.path.join(RP, 'textures', 'items'), exist_ok=True)
    os.makedirs(os.path.join(RP, 'textures', 'entity'), exist_ok=True)
    os.makedirs(os.path.join(RP, 'textures', 'particle'), exist_ok=True)
    src_tex = item['textures'][0]['source']
    import base64, io
    tex_bytes = base64.b64decode(src_tex.split(',', 1)[1])
    Image.open(io.BytesIO(tex_bytes)).save(os.path.join(RP, 'textures', 'attachables', 'scifi_bow.png'))
    spec = M.spec_from_read(item)
    icon_png(spec).save(os.path.join(RP, 'textures', 'items', 'scifi_bow.png'))
    bolt_png().save(os.path.join(RP, 'textures', 'entity', 'scifi_bolt.png'))
    glow_particle_png().save(os.path.join(RP, 'textures', 'particle', 'scifi_glow.png'))
    jdump(os.path.join(RP, 'textures', 'item_texture.json'), {
        'resource_pack_name': 'Bow RP', 'texture_name': 'atlas.items',
        'texture_data': {'scifi_bow': {'textures': 'textures/items/scifi_bow'}}})

    # ---- item animations (from the item rig) + third person bow (from the person rig's scifi_bow keys)
    item_anims = {}
    for name, a in item['animations'].items():
        bones_a = {b: anim_json_keys(ch, a['loop']) for b, ch in a['keys'].items()}
        item_anims[name] = {'loop': loop_value(a['loop']), 'animation_length': a['length'] or 1.0, 'bones': bones_a}
    pa = person['animations']
    # every arm/bow bone keyed in one of hold/draw/release must be keyed in all three, or the pose jumps
    keyed = {b for n in ('hold', 'draw', 'release') for b in pa[A + n]['keys']}
    for n in ('hold', 'draw', 'release'):
        miss = sorted(keyed - set(pa[A + n]['keys']))
        if miss:
            print(f'WARNING: {n} has no keys on {miss} (pose will jump); key them in scifi_bow_person.bbmodel')
    for src_name, dst in ((A + 'hold', A + 'third_person_hold'), (A + 'draw', A + 'third_person_draw')):
        a = pa[src_name]
        bow_keys = {b: ch for b, ch in a['keys'].items() if b not in ARM_BONES and b not in ('rightItem', 'leftItem')}
        item_anims[dst] = {'loop': loop_value(a['loop']), 'animation_length': a['length'] or 1.0,
                           'bones': {b: anim_json_keys(ch, a['loop']) for b, ch in bow_keys.items()}}
    jdump(os.path.join(RP, 'animations', 'scifi_bow.animation.json'), {'format_version': '1.8.0', 'animations': item_anims})

    # ---- player clips (generated Molang, played by the script)
    pclips = {A + 'player.hold': player_clip(pa[A + 'hold'], None),
              A + 'player.draw': player_clip(pa[A + 'draw'], 'in'),
              A + 'player.release': player_clip(pa[A + 'release'], 'out')}
    jdump(os.path.join(RP, 'animations', 'scifi_bow_player.animation.json'), {'format_version': '1.8.0', 'animations': pclips})
    release_len = max(ks[-1][0] for chans in pa[A + 'release']['keys'].values() for ks in chans.values())

    # ---- attachable controller
    modes = {'fp_hold': 1, 'fp_draw': 2, 'back': 3, 'hidden': 4, 'tp_hold': 5, 'tp_draw': 6}
    state_anims = {'fp_hold': ['first_person_hold', 'no_bolt'], 'fp_draw': ['first_person_draw', 'pull'],
                   'back': ['back', 'no_bolt'], 'hidden': ['hide'], 'tp_hold': ['third_person_hold', 'no_bolt'],
                   'tp_draw': ['third_person_draw', 'pull']}
    blend = {'fp_hold': 0.15, 'fp_draw': 0.12, 'back': 0.0, 'hidden': 0.0, 'tp_hold': 0.25, 'tp_draw': 0.15}
    states = {'start': {'animations': ['hide'], 'transitions': [{s: f'v.scifi_bow_mode == {k}'} for s, k in modes.items()]}}
    for s, k in modes.items():
        st = {'animations': state_anims[s], 'transitions': [{o: f'v.scifi_bow_mode == {ok}'} for o, ok in modes.items() if o != s]}
        if blend[s]:
            st['blend_transition'] = blend[s]
        states[s] = st
    jdump(os.path.join(RP, 'animation_controllers', 'scifi_bow.ac.json'), {'format_version': '1.10.0', 'animation_controllers': {
        'controller.animation.scifi_bow.item': {'initial_state': 'start', 'states': states},
        'controller.animation.scifi_bow.back_item': {'initial_state': 'back', 'states': {
            'back': {'animations': ['back', 'no_bolt'], 'transitions': [{'hidden': 'c.is_first_person'}]},
            'hidden': {'animations': ['hide'], 'transitions': [{'back': '!c.is_first_person'}]}}}}})

    anim_map = {}
    for n in item_anims:
        anim_map[n.split('.')[-1]] = n
    using = 'q.main_hand_item_use_duration > 0.0'
    pre = [f"v.scifi_bow_mode = c.item_slot == 'off_hand' ? (c.is_first_person ? 4 : 3) : "
           f"(c.is_first_person ? ({using} ? 2 : 1) : ({using} ? 6 : 5));"]
    att = {'format_version': '1.10.0', 'minecraft:attachable': {'description': {
        'identifier': ID,
        'materials': {'default': 'entity_emissive_alpha', 'enchanted': 'entity_alphatest_glint'},
        'textures': {'default': 'textures/attachables/scifi_bow', 'enchanted': 'textures/misc/enchanted_item_glint'},
        'geometry': {'default': 'geometry.scifi_bow'},
        'animations': dict(anim_map, controller='controller.animation.scifi_bow.item'),
        'scripts': {'pre_animation': pre, 'animate': ['controller']},
        'render_controllers': ['controller.render.item_default']}}}
    jdump(os.path.join(RP, 'attachables', 'scifi_bow.json'), att)
    att_back = json.loads(json.dumps(att))
    d = att_back['minecraft:attachable']['description']
    d['identifier'] = BACK_ID
    d['geometry'] = {'default': 'geometry.scifi_bow_back'}
    d['animations'] = {'back': anim_map['back'], 'hide': anim_map['hide'], 'no_bolt': anim_map['no_bolt'],
                       'controller': 'controller.animation.scifi_bow.back_item'}
    d['scripts'] = {'animate': ['controller']}
    jdump(os.path.join(RP, 'attachables', 'scifi_bow_back.json'), att_back)

    # ---- bolt: client entity, animation, particles
    jdump(os.path.join(RP, 'entity', 'scifi_bolt.entity.json'), {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {
        'identifier': BOLT_ID, 'materials': {'default': 'entity_emissive_alpha'},
        'textures': {'default': 'textures/entity/scifi_bolt'}, 'geometry': {'default': 'geometry.scifi_bolt'},
        'animations': {'move': 'animation.scifi_bolt.move', 'trail': 'animation.scifi_bolt.trail'},
        'particle_effects': {'trail': 'mb:scifi_bolt_trail'},
        'scripts': {'animate': ['move', 'trail']},
        'render_controllers': ['controller.render.default']}}})
    jdump(os.path.join(RP, 'animations', 'scifi_bolt.animation.json'), {'format_version': '1.8.0', 'animations': {
        'animation.scifi_bolt.move': {'loop': True, 'bones': {'body': {'rotation': ['-query.target_x_rotation', '-query.target_y_rotation', 0.0]}}},
        'animation.scifi_bolt.trail': {'loop': 'hold_on_last_frame', 'animation_length': 0.05, 'particle_effects': {'0.0': {'effect': 'trail'}}}}})
    jdump(os.path.join(RP, 'particles', 'scifi_bolt_trail.json'), {'format_version': '1.10.0', 'particle_effect': {
        'description': {'identifier': 'mb:scifi_bolt_trail', 'basic_render_parameters': {'material': 'particles_add', 'texture': 'textures/particle/scifi_glow'}},
        'components': {
            'minecraft:emitter_rate_steady': {'spawn_rate': 60, 'max_particles': 200},
            'minecraft:emitter_lifetime_expression': {'activation_expression': 1, 'expiration_expression': 0},
            'minecraft:emitter_shape_point': {'offset': [0, 0, 0]},
            'minecraft:particle_lifetime_expression': {'max_lifetime': 0.35},
            'minecraft:particle_initial_speed': 0,
            'minecraft:particle_appearance_billboard': {'size': ['0.16 * (1 - v.particle_age / v.particle_lifetime)', '0.16 * (1 - v.particle_age / v.particle_lifetime)'],
                                                        'facing_camera_mode': 'rotate_xyz', 'uv': {'texture_width': 16, 'texture_height': 16, 'uv': [0, 0], 'uv_size': [16, 16]}},
            'minecraft:particle_appearance_tinting': {'color': [0.55, 0.92, 1.0, 1.0]},
            'minecraft:particle_appearance_lighting': {}}}})
    jdump(os.path.join(RP, 'particles', 'scifi_bolt_hit.json'), {'format_version': '1.10.0', 'particle_effect': {
        'description': {'identifier': 'mb:scifi_bolt_hit', 'basic_render_parameters': {'material': 'particles_add', 'texture': 'textures/particle/scifi_glow'}},
        'components': {
            'minecraft:emitter_rate_instant': {'num_particles': 18},
            'minecraft:emitter_lifetime_once': {'active_time': 0.05},
            'minecraft:emitter_shape_sphere': {'radius': 0.15, 'direction': 'outwards'},
            'minecraft:particle_lifetime_expression': {'max_lifetime': 'math.random(0.25, 0.45)'},
            'minecraft:particle_initial_speed': 'math.random(2, 5)',
            'minecraft:particle_motion_dynamic': {'linear_drag_coefficient': 4},
            'minecraft:particle_appearance_billboard': {'size': ['0.14 * (1 - v.particle_age / v.particle_lifetime)', '0.14 * (1 - v.particle_age / v.particle_lifetime)'],
                                                        'facing_camera_mode': 'rotate_xyz', 'uv': {'texture_width': 16, 'texture_height': 16, 'uv': [0, 0], 'uv_size': [16, 16]}},
            'minecraft:particle_appearance_tinting': {'color': [0.55, 0.92, 1.0, 1.0]}}}})

    # ---- sounds
    sdefs = make_sounds(os.path.join(SRC, 'sounds'))
    shutil.copytree(os.path.join(SRC, 'sounds'), os.path.join(RP, 'sounds', 'scifi_bow'), dirs_exist_ok=True)
    jdump(os.path.join(RP, 'sounds', 'sound_definitions.json'), {'format_version': '1.14.0', 'sound_definitions': sdefs})

    # ---- BP
    jdump(os.path.join(BP, 'items', 'scifi_bow.json'), {'format_version': '1.21.40', 'minecraft:item': {
        'description': {'identifier': ID, 'menu_category': {'category': 'equipment', 'group': 'itemGroup.name.bow'}},
        'components': {
            'minecraft:icon': 'scifi_bow',
            'minecraft:display_name': {'value': NAME},
            'minecraft:max_stack_size': 1,
            'minecraft:hand_equipped': True,
            'minecraft:allow_off_hand': True,
            'minecraft:can_destroy_in_creative': False,
            'minecraft:tags': {'tags': ['mb:scifi_bow']},
            'minecraft:use_modifiers': {'use_duration': 3600, 'movement_modifier': 0.35},
            # no real ammunition: the script shoots the bolt (custom shooters still draw without ammo, MCPE-228331)
            'minecraft:shooter': {'ammunition': [{'item': AMMO_ID, 'use_offhand': False, 'search_inventory': False, 'use_in_creative': False}],
                                  'scale_power_by_draw_duration': True}}}})
    jdump(os.path.join(BP, 'items', 'scifi_bow_back.json'), {'format_version': '1.21.40', 'minecraft:item': {
        'description': {'identifier': BACK_ID, 'menu_category': {'category': 'none', 'is_hidden_in_commands': True}},
        'components': {'minecraft:icon': 'scifi_bow', 'minecraft:display_name': {'value': NAME + ' (back)'},
                       'minecraft:max_stack_size': 1, 'minecraft:allow_off_hand': True, 'minecraft:can_destroy_in_creative': False,
                       'minecraft:tags': {'tags': ['mb:scifi_bow_back']}}}})
    jdump(os.path.join(BP, 'items', 'scifi_bolt_ammo.json'), {'format_version': '1.21.40', 'minecraft:item': {
        'description': {'identifier': AMMO_ID, 'menu_category': {'category': 'none', 'is_hidden_in_commands': True}},
        'components': {'minecraft:icon': 'scifi_bow', 'minecraft:display_name': {'value': 'Sci-Fi Bolt'},
                       'minecraft:projectile': {'projectile_entity': BOLT_ID, 'minimum_critical_power': 1.0}}}})
    jdump(os.path.join(BP, 'entities', 'scifi_bolt.json'), {'format_version': '1.21.40', 'minecraft:entity': {
        'description': {'identifier': BOLT_ID, 'is_spawnable': False, 'is_summonable': True, 'runtime_identifier': 'minecraft:snowball'},
        'component_groups': {'despawn': {'minecraft:instant_despawn': {}}},
        'components': {
            'minecraft:collision_box': {'width': 0.25, 'height': 0.25},
            'minecraft:projectile': {'on_hit': {'remove_on_hit': {}}, 'power': 3.0, 'gravity': 0.01, 'inertia': 1.0,
                                     'liquid_inertia': 0.8, 'uncertainty_base': 0, 'uncertainty_multiplier': 0,
                                     'anchor': 1, 'offset': [0, -0.1, 0], 'should_bounce': False},
            'minecraft:physics': {},
            'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False},
            'minecraft:timer': {'looping': False, 'time': 6, 'time_down_event': {'event': 'mb:despawn'}},
            'minecraft:type_family': {'family': ['scifi_bolt', 'projectile', 'inanimate']}},
        'events': {'mb:despawn': {'add': {'component_groups': ['despawn']}}}}})
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'main.js'), encoding='utf-8') as f:
        js = f.read()
    js = js.replace('__RELEASE_TICKS__', str(int(round(release_len * 20)) + 1))
    os.makedirs(os.path.join(BP, 'scripts'), exist_ok=True)
    with open(os.path.join(BP, 'scripts', 'main.js'), 'w', encoding='utf-8') as f:
        f.write(js)
    print('built', ROOT)
    previews(item, person)


# --------------------------------------------------------------- previews

def anim_values(a, t):
    """rig animation -> {bone: {channel: xyz}} at time t (linear)."""
    out = {}
    for b, chans in a['keys'].items():
        for ch, ks in chans.items():
            v = ks[-1][1]
            if t <= ks[0][0]:
                v = ks[0][1]
            elif t >= ks[-1][0]:
                v = ks[-1][1]
            else:
                for (t0, v0, _), (t1, v1, _) in zip(ks, ks[1:]):
                    if t0 <= t <= t1:
                        w = (t - t0) / (t1 - t0) if t1 > t0 else 1
                        v = [a0 + (a1 - a0) * w for a0, a1 in zip(v0, v1)]
                        break
            out.setdefault(b, {})[ch] = v
    return out


def previews(item, person):
    os.makedirs(PREVIEW, exist_ok=True)
    bowS = M.spec_from_read(item)
    # side view of the model
    W = M.world_transforms(bowS, scale={'nock_bolt': [0, 0, 0]})
    M.render(M.polys(bowS, W, hidden=('nock_bolt',)), M.VIEW_SIDE_R, size=(420, 620)).save(os.path.join(PREVIEW, 'bow_side.png'))
    # third person poses from the person rig
    personS = M.spec_from_read(person)
    rows = []
    for name, t in ((A + 'hold', 0), (A + 'draw', 0.35), (A + 'release', 0.08)):
        v = anim_values(person['animations'][name], t)
        pull = item['animations'][A + 'pull']
        pv = anim_values(pull, 1.0) if 'draw' in name else {'nock_bolt': {'scale': [0, 0, 0]}}
        allv = dict(v); allv.update(pv)
        rot = {b: c['rotation'] for b, c in allv.items() if 'rotation' in c}
        pos = {b: c['position'] for b, c in allv.items() if 'position' in c}
        sc = {b: c['scale'] for b, c in allv.items() if 'scale' in c}
        rows.append(rig_pose_image(personS, rot, pos, sc, f'{name.split(".")[-1]} (t={t})'))
    full = Image.new('RGB', (rows[0].width, sum(r.height for r in rows)), 'white')
    y = 0
    for r in rows:
        full.paste(r, (0, y)); y += r.height
    full.save(os.path.join(PREVIEW, 'third_person.png'))
    # first person (estimate)
    ims = []
    for name, extra in ((A + 'first_person_hold', A + 'no_bolt'), (A + 'first_person_draw', A + 'pull')):
        v = anim_values(item['animations'][name], 0)
        v2 = anim_values(item['animations'][extra], 1.0)
        allv = dict(v); allv.update(v2)
        rot = {b: c['rotation'] for b, c in allv.items() if 'rotation' in c}
        pos = {b: c['position'] for b, c in allv.items() if 'position' in c}
        sc = {b: c['scale'] for b, c in allv.items() if 'scale' in c}
        ims.append(fp_from_item(bowS, rot, pos, sc, name.split('.')[-1]))
    full = Image.new('RGB', (640, 730), 'white'); full.paste(ims[0], (0, 0)); full.paste(ims[1], (0, 370))
    full.save(os.path.join(PREVIEW, 'first_person.png'))
    # bow on the back (bound to body: item-rig content is in player model space)
    v = anim_values(item['animations'][A + 'back'], 0)
    v.update(anim_values(item['animations'][A + 'no_bolt'], 0))
    W = M.world_transforms(bowS, {b: c['rotation'] for b, c in v.items() if 'rotation' in c},
                           {b: c['position'] for b, c in v.items() if 'position' in c}, {b: c['scale'] for b, c in v.items() if 'scale' in c})
    pW = M.world_transforms(PS.person_spec())
    pp = PS.person_polys(PS.person_spec(), pW)
    bp = M.polys(bowS, W, hidden=('nock_bolt',))
    from PIL import ImageDraw
    out = Image.new('RGB', (1080, 440), 'white')
    for i, (yaw, pitch) in enumerate(((150, 10), (180, 5), (250, 10))):
        V = M.view_yaw(yaw, pitch)
        out.paste(M.render(pp + bp, V, size=(360, 420), scale=9.0, center=np.array([0, 18, 0]) @ V.T), (i * 360, 20))
    ImageDraw.Draw(out).text((6, 4), 'back (off hand slot / not held)', fill='black')
    out.save(os.path.join(PREVIEW, 'back.png'))
    print('previews in', PREVIEW)


def rig_pose_image(S, rot, pos, sc, title):
    W = M.world_transforms(S, rot, pos, sc)
    person_names = {b[0] for b in PS.BONES}
    hidden = {k for k, v in sc.items() if max(abs(x) for x in v) < 1e-6}
    pc = M.Spec(); pc.cubes = [c for c in S.cubes if c['group'] in person_names]
    bc = M.Spec(); bc.cubes = [c for c in S.cubes if c['group'] not in person_names and c['group'] not in hidden]
    bc.meshes = [m for m in S.meshes if m['group'] not in person_names and m['group'] not in hidden]
    pp = []
    for c in pc.cubes:
        f, t = np.array(c['from']), np.array(c['to'])
        col = {'head': 'skin', 'rightArm': 'skin', 'leftArm': 'skin', 'body': 'shirt'}.get(c['group'], 'pants')
        for fn, corners in M.FACES.items():
            pp.append((np.array([W[c['group']](np.array(p)) for p in corners(f, t)]), PS.SKIN_C[col]))
    imgs = []
    for yaw, pitch in ((25, 10), (90, 5), (200, 10)):
        V = M.view_yaw(yaw, pitch)
        imgs.append(M.render(pp + M.polys(bc, W), V, size=(360, 420), scale=9.0, center=np.array([0, 18, 0]) @ V.T))
    from PIL import ImageDraw
    out = Image.new('RGB', (360 * 3, 440), 'white')
    for i, im in enumerate(imgs):
        out.paste(im, (i * 360, 20))
    ImageDraw.Draw(out).text((6, 4), title, fill='black')
    return out


def fp_from_item(bowS, rot, pos, sc, title):
    """first-person estimate using the item rig (root origin = hand point (0,24,0) -> shifted onto the item pivot)."""
    S = M.Spec()
    shift = PS.ITEM_PIVOT - M.HAND
    for g in bowS.groups:
        g2 = dict(g); g2['origin'] = list(np.array(g['origin']) + shift)
        S.groups.append(g2)
    for c in bowS.cubes:
        c2 = dict(c); c2['from'] = list(np.array(c['from']) + shift); c2['to'] = list(np.array(c['to']) + shift)
        S.cubes.append(c2)
    for m in bowS.meshes:
        m2 = dict(m); m2['verts'] = np.asarray(m['verts']) + shift; m2['origin'] = list(np.array(m['origin']) + shift)
        S.meshes.append(m2)
    return FP.fp_image(S, rot, pos, sc, title=title)


# --------------------------------------------------------------- pack

def pack():
    out = os.path.join(ROOT, 'Sci-Fi Bow.mcaddon')
    if os.path.exists(out):
        os.makedirs(os.path.join(ROOT, '_backup'), exist_ok=True)
        shutil.move(out, os.path.join(ROOT, '_backup', time.strftime('Sci-Fi Bow_%Y-%m-%d_%H%M%S.mcaddon')))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, arc in ((BP, 'Sci-Fi Bow BP'), (RP, 'Sci-Fi Bow RP')):
            for dp, dn, fn in os.walk(d):
                for f in fn:
                    p = os.path.join(dp, f)
                    z.write(p, os.path.join(arc, os.path.relpath(p, d)))
    print('packed', out)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'make':
        make(force='--force' in args)
    elif args and args[0] == 'remodel':
        make(keep_anims=True)
    else:
        build()
        if args and args[0] == 'pack':
            pack()

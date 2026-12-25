"""The H.R.T items as normal Blockbench attachable models (Bedrock entity format), one file per item:
  _source/hrt_10_item.bbmodel      H.R.T 10 (two swords)
  _source/hrt_book_item.bbmodel    H.R.T 11 Book
  _source/hrt_violin_item.bbmodel  H.R.T 11 Violin (both violins)

Each root group has a Bedrock binding (Outliner: right click > Edit Binding), like vanilla attachables: the game puts the
group on that bone (q.item_slot_to_bone_name(context.item_slot) = right hand in the main hand, left hand in the off
hand). In a bound group the hand point is at (0, 24, 0) (Blockbench's attachable preview and the bedrock.dev guide use
the same 24 offset). The files open in Blockbench's Animate tab in "Attachable First Person" mode; the toolbar select
switches to "Attachable Third Person" (player reference) or "Entity".

Written once (make), then they are the user's files: build_hrt.py reads the geometry (groups, meshes, cubes, bindings)
and the animations back from them every build."""
import json, os, re, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb
import violin_rig as VR
import first_person as FP

HRT = VR.HRT
RIGS = {
    'hrt_10': os.path.join(HRT, '_source', 'hrt_10_item.bbmodel'),
    'hrt_book': os.path.join(HRT, '_source', 'hrt_book_item.bbmodel'),
    'hrt_violin': os.path.join(HRT, '_source', 'hrt_violin_item.bbmodel'),
}
GRIP = np.array([0.0, 24.0, 0.0])  # the hand point inside a bound group (Blockbench space)
SLOT = 'q.item_slot_to_bone_name(context.item_slot)'


def write(key, roots, item_tex, animations, force=False):
    """roots: [{'name', 'pivot' (Blockbench), 'rotation' (Bedrock rest) or None, 'binding' or '', 'content' or None,
    'children': [same]}]; animations: {name: {'loop', 'length', 'keys': {group: {channel: {time: Bedrock xyz}}}}}"""
    path = RIGS[key]
    if os.path.exists(path) and not force:
        return False
    textures = [VR.tex_entry(item_tex['name'], item_tex['png'], item_tex['w'], item_tex['h'], item_tex['uvw'], item_tex['uvh'], 0)]
    groups, elements = {}, []

    def node(spec):
        r = spec.get('rotation') or [0, 0, 0]
        g = VR.group(spec['name'], spec['pivot'], (-r[0], -r[1], r[2]))
        g['bedrock_binding'] = spec.get('binding') or ''
        groups[spec['name']] = g
        n = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
        if spec.get('content') is not None:
            for e in FP.content_elements(spec['content'], 0, spec['name'] + '_model'):
                elements.append(e)
                n['children'].append(e['uuid'])
        for c in spec.get('children', []):
            n['children'].append(node(c))
        return n
    outliner = [node(r) for r in roots]

    anims = []
    for name, a in animations.items():
        animators = {}
        for b, chans in a['keys'].items():
            an = animators.setdefault(groups[b]['uuid'], {'name': b, 'type': 'bone', 'rotation_global': False,
                                                         'quaternion_interpolation': False, 'keyframes': []})
            for ch, frames in chans.items():
                for t, v in sorted(frames.items()):
                    v = FP._bb_values(ch, v)
                    an['keyframes'].append({'channel': ch, 'data_points': [{'x': str(v[0]), 'y': str(v[1]), 'z': str(v[2])}],
                                            'uuid': VR.uid(), 'time': t, 'color': -1, 'interpolation': 'linear'})
        anims.append({'uuid': VR.uid(), 'name': name, 'loop': a['loop'], 'override': False, 'length': a['length'],
                      'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'anim_time_update': '',
                      'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})
    model = {
        'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': False},
        'name': key, 'model_identifier': key, 'visible_box': [4, 4, 1.5],
        'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': 'attachable_first',
        'timeline_setups': [], 'unhandled_root_fields': {}, 'resolution': {'width': item_tex['uvw'], 'height': item_tex['uvh']},
        'elements': elements, 'groups': list(groups.values()), 'outliner': outliner, 'textures': textures,
        'animations': anims, 'animation_variable_placeholders': ''}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(model, f, ensure_ascii=False)
    print('wrote', path, os.path.getsize(path), 'bytes')
    return True


def read(key, content_cls):
    """-> (bones for a Bedrock geometry, uv size, {animation name: Bedrock entry}). content_cls = build_hrt.Content."""
    m = json.load(open(RIGS[key], encoding='utf-8'))
    groups = {g['uuid']: g for g in m.get('groups', [])}
    elements = {e['uuid']: e for e in m['elements']}
    t0 = m['textures'][0] if m.get('textures') else {}
    uv = (t0.get('uv_width') or m['resolution']['width'], t0.get('uv_height') or m['resolution']['height'])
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
            b['pivot'] = [round(-float(o[0]), 4), round(float(o[1]), 4), round(float(o[2]), 4)]
            r = [float(x) for x in g.get('rotation', [0, 0, 0])]
            if any(abs(x) > 1e-6 for x in r):
                b['rotation'] = [round(-r[0], 4), round(-r[1], 4), round(r[2], 4)]
            if g.get('bedrock_binding'):
                bind = g['bedrock_binding'].strip()
                # a binding is Molang: a bare bone name (rightitem) must be a string ('rightitem')
                b['binding'] = f"'{bind}'" if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', bind) else bind
            els = [elements[x] for x in c.get('children', []) if isinstance(x, str) and elements[x].get('export', True) is not False]
            if els:
                content = content_cls(els, uv)
                cubes = content.cubes()
                if cubes:
                    b['cubes'] = cubes
                pm = content.poly_mesh()
                if pm:
                    b['poly_mesh'] = pm
            bones.append(b)
            walk(c.get('children', []), g['name'])
    walk(m['outliner'], None)

    anims = {}
    for a in m.get('animations', []):
        bones_a = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone':
                continue
            chans = {}
            for k in an.get('keyframes', []):
                dps = [VR.to_bedrock(k['channel'], dp) for dp in k['data_points'][:2]]
                chans.setdefault(k['channel'], []).append((float(k['time']), dps[0], dps[-1], k.get('interpolation', 'linear')))
            if chans:
                bones_a[an['name']] = chans
        anim = {'loop': a.get('loop', 'once'), 'length': float(a.get('length', 0) or 0), 'bones': bones_a}
        anims[a['name']] = VR.animation_json(anim, override=False)
    return bones, uv, anims

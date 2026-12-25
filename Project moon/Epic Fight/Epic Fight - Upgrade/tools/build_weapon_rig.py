# -*- coding: utf-8 -*-
# build_weapon_rig.py — สร้างโปรเจกต์ Blockbench "ตัวคน + อาวุธในมือ" ไว้ทำอนิเมชั่นชุด A/D + ท่าสกิล
#   E:/Project moon/Epic Fight/Epic Fight - Upgrade/last-model.bbmodel   (ตัวคนของผู้ใช้ — ตัดกระดูกคาตานะออก)
#   + RP/models/entity/mb_player_axe.geo.json / mb_player_dagger.geo.json (จาก build_weapon_geo.py)
#   -> E:/Project moon/Epic Fight/Epic Fight - Upgrade/axe-model.bbmodel / dagger-model.bbmodel
#      + all-weapons-model.bbmodel (คาตานะ + ขวาน + มีดคู่ ในโปรเจกต์เดียว ไว้ทำอนิเมชั่นทุกชุดที่เดียว)
#
# ชื่อ bone / pivot / rotation ของอาวุธเหมือนในเกมเป๊ะ -> คีย์ bone อาวุธ (axe-main, main-dagger-1 ...)
# ในคลิปเดียวกับตัวคนได้เลย แล้ว export ทับไฟล์ Axe-*/Dagger-*/Skill-EpicFight.animation.json
#
# สูตรแปลง (ตรวจกับดาบใน last-model แล้ว): ตำแหน่ง bb = (-x, y, z) / rotation bb = (-x, -y, z)
#   uv ของ mesh: bb_u = u * res, bb_v = (1 - v) * res   (res = resolution ของโปรเจกต์ผู้ใช้ = 128)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_weapon_rig.py"

import json, os, sys, base64, random, string, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/'
RP = _pp.pack_str(ROOT + 'EpicFight - YKatana - Scythe/RP/')
BASE = ROOT + 'last-model.bbmodel'
SKELETON = {'PRoot', 'PWaist', 'PBody1', 'PBody2', 'PRightArm1', 'PRightArm2', 'PLeftArm1', 'PLeftArm2',
            'PRightLeg1', 'PRightLeg2', 'PLeftLeg1', 'PLeftLeg2', 'PHead'}

random.seed(23)
ALPH = string.ascii_letters + string.digits
def sid(n=4): return ''.join(random.choice(ALPH) for _ in range(n))
def uuid():
    h = ''.join(random.choice('0123456789abcdef') for _ in range(32))
    return '%s-%s-%s-%s-%s' % (h[:8], h[8:12], h[12:16], h[16:20], h[20:])
def bb_pivot(p): return [-p[0], p[1], p[2]]
def bb_rot(r): return [-r[0], -r[1], r[2]]

def poly_to_mesh(pm, res, tex_index, name):
    P, UV = pm['positions'], pm['uvs']
    ids = [sid() for _ in P]
    verts = {ids[i]: [-p[0], p[1], p[2]] for i, p in enumerate(P)}
    faces = {}
    for poly in pm['polys']:
        f = {'uv': {}, 'vertices': [], 'texture': tex_index}
        for pi, ni, ui in poly:
            vid = ids[pi]; u, v = UV[ui]
            f['vertices'].append(vid); f['uv'][vid] = [u * res, (1 - v) * res]
        faces[sid(8)] = f
    return {'name': name, 'color': 0, 'origin': [0, 0, 0], 'rotation': [0, 0, 0], 'shading': True, 'export': True,
            'visibility': True, 'locked': False, 'render_order': 'default', 'scope': 0, 'allow_mirror_modeling': True,
            'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': uuid()}

def png_size(path):
    import struct
    b = open(path, 'rb').read(32)
    return struct.unpack('>II', b[16:24])

def make_rig(out, weapons, keep_katana=False):
    d = json.load(open(BASE, encoding='utf-8'))
    res = d['resolution']['width']
    groups = {g['uuid']: g for g in d['groups']}
    elems = {e['uuid']: e for e in d['elements']}

    def find_node(nodes, name):
        for n in nodes:
            if isinstance(n, dict):
                if groups[n['uuid']]['name'] == name: return n, nodes
                r = find_node(n.get('children', []), name)
                if r: return r
        return None
    def collect(node, gs, es):
        for ch in node.get('children', []):
            if isinstance(ch, dict): gs.add(ch['uuid']); collect(ch, gs, es)
            else: es.add(ch)

    # ตัดกระดูกคาตานะออก (ยกเว้น rig รวมทุกอาวุธ)
    rg, re_ = set(), set()
    for name in (() if keep_katana else ('bone3', 'bone2')):
        r = find_node(d['outliner'], name)
        if not r: continue
        node, plist = r
        rg.add(node['uuid']); collect(node, rg, re_); plist.remove(node)
    d['groups'] = [g for g in d['groups'] if g['uuid'] not in rg]
    d['elements'] = [e for e in d['elements'] if e['uuid'] not in re_]

    tmpl = copy.deepcopy(groups[list(groups)[0]])
    node_of = {}   # ชื่อ bone -> outliner node
    made = 0
    names_done = []
    for wi, (w, geo_name, tex_rel) in enumerate(weapons):
      tex_index = 1 + wi
      # ใส่ bone อาวุธ (ทุก bone ที่ไม่ใช่โครง P*) ตามลำดับพ่อก่อนลูก
      geo = jsonc.load(RP + 'models/entity/' + geo_name)['minecraft:geometry'][0]
      wb = [b for b in geo['bones'] if b['name'] not in SKELETON]
      pending = list(wb)
      while pending:
          b = pending.pop(0)
          par = b['parent']
          if par in SKELETON:
              pnode, _ = find_node(d['outliner'], par)
          elif par in node_of:
              pnode = node_of[par]
          else:
              pending.append(b); continue
          g = copy.deepcopy(tmpl)
          g.update({'name': b['name'], 'uuid': uuid(), 'origin': bb_pivot(b['pivot']), 'rotation': bb_rot(b.get('rotation', [0, 0, 0])),
                    'children': [], 'isOpen': True, 'selected': False})
          d['groups'].append(g); groups[g['uuid']] = g
          node = {'uuid': g['uuid'], 'isOpen': True, 'children': []}
          pnode.setdefault('children', []).append(node)
          node_of[b['name']] = node
          if 'poly_mesh' in b:
              mesh = poly_to_mesh(b['poly_mesh'], res, tex_index, b['name'] + '_mesh')
              d['elements'].append(mesh); node['children'].append(mesh['uuid'])
          made += 1

      # เท็กซ์เจอร์อาวุธ (โหลดจากไฟล์ในแพ็กตรง ๆ — Blockbench ใช้ relative_path ก่อน source ที่ฝัง)
      tw, th = png_size(RP + tex_rel)
      t = copy.deepcopy(d['textures'][0])
      t.update({'name': os.path.basename(tex_rel), 'relative_path': os.path.relpath(RP + tex_rel, os.path.dirname(out)).replace('\\', '/'),
                'folder': 'attachables', 'id': str(3 + wi), 'width': tw, 'height': th, 'uv_width': res, 'uv_height': res,
                'source': 'data:image/png;base64,' + base64.b64encode(open(RP + tex_rel, 'rb').read()).decode('ascii'),
                'uuid': uuid(), 'saved': True})
      d['textures'].append(t)
      names_done.append('%s(%dx%d)' % (os.path.basename(tex_rel), tw, th))

    d['name'] = os.path.basename(out).replace('.bbmodel', '')
    d['model_identifier'] = 'mb_%s_anim_rig' % os.path.basename(out).split('-')[0]
    d['visible_box'] = [3, 5, 1.25]
    json.dump(d, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('เขียน %s: bone อาวุธ %d ตัว, เท็กซ์เจอร์ %s%s' % (os.path.basename(out), made, ', '.join(names_done), ' + คาตานะของ last-model' if keep_katana else ''))

AXE = ('axe', 'mb_player_axe.geo.json', 'textures/attachables/axe-epicfight.png')
DAGGER = ('dagger', 'mb_player_dagger.geo.json', 'textures/attachables/dagger-epicfight.png')
# make_rig(ROOT + 'axe-model.bbmodel', [AXE])      # (18 ก.ย.) ผู้ใช้ทำอนิเมชั่นขวานใน rig นี้แล้ว ห้ามทับ — เปิดเฉพาะตอนอยากสร้างใหม่จากศูนย์
# make_rig(ROOT + 'dagger-model.bbmodel', [DAGGER])   # (17 ก.ย.) ผู้ใช้แก้ rig มีดคู่เองแล้ว ห้ามทับ — เปิดบรรทัดนี้เฉพาะตอนอยากสร้างใหม่จากศูนย์
# rig รวม: คาตานะ (จาก last-model) + ขวาน + มีดคู่ ในโปรเจกต์เดียว — ซ่อน/โชว์กลุ่มอาวุธเอาตามที่กำลังทำ
make_rig(ROOT + 'all-weapons-model.bbmodel', [AXE, DAGGER], keep_katana=True)

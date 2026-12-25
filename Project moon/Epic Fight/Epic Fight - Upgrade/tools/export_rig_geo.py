# -*- coding: utf-8 -*-
# export_rig_geo.py — "File > Export > Bedrock Geometry" ของ Blockbench แบบไม่ต้องเปิด Blockbench
#   <w>-model.bbmodel (rig ที่ผู้ใช้แก้โมเดลอาวุธ) -> source-models/<w>-model.geo.json
#   แล้วค่อยรัน build_weapon_geo.py ต่อ (มันหยิบไฟล์ใน source-models/ ไปทำ mb_player_<w>.geo.json เอง)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/export_rig_geo.py" axe        (หรือ dagger / all)
#   python ... export_rig_geo.py --verify dagger    เทียบผลกับไฟล์ที่ Blockbench export ไว้ (ต้องเท่ากัน)
#
# ทำไมต้องมี (18 ก.ย. ค่ำ): ผู้ใช้ย้าย/หมุนเมชขวานใน axe-model.bbmodel แล้วทำอนิเมชั่นต่อ แต่ไม่ได้ export
#   -> ในเกมยังใช้ geometry ขวานตัวเดิม (attachable EF4) ตำแหน่งไม่ตรงกับที่เห็นใน rig = "โมเดลขวานไม่ขึ้น"
#
# สูตร (ตรวจกับ dagger-model.geo.json ที่ Blockbench export ไว้จริง ๆ ด้วย --verify):
#   bone:   pivot = (-ox, oy, oz)   rotation = (-rx, -ry, rz)   parent ตาม outliner
#   mesh:   world = origin + R(rotation)·v (หมุนแบบ ZYX ของ three.js) -> position = (-wx, wy, wz)
#           ลำดับ vertex ใน poly คงเดิม, uv = (u / res_w, 1 - v / res_h) + normalized_uvs
#           normal = ตั้งฉากหน้า (คำนวณเองแบบเรียบ) — Blockbench ส่ง normal ต่อ vertex แบบเฉลี่ย ใช้แค่แสงเงา ไม่ต้องเท่ากัน
#   cube ในกลุ่มโครง P* ไม่ export (build_weapon_geo ใช้แต่ bone อาวุธ) — ถ้าอาวุธเป็น cube ต้องเพิ่มโค้ด
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsonc

ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/'
OUT = ROOT + 'source-models/'


def rot_matrix(rx, ry, rz):
    """three.js Euler order ZYX (Blockbench): M = Rz * Ry * Rx  (องศา)"""
    ax, ay, az = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    def mul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(Rz, mul(Ry, Rx))


def apply(M, v): return [sum(M[i][k] * v[k] for k in range(3)) for i in range(3)]


def r5(x): return round(x + 0.0, 5) + 0.0


def export(bb_path, out_path):
    d = json.load(open(bb_path, encoding='utf-8'))
    res = d.get('resolution', {'width': 128, 'height': 128})
    groups = {g['uuid']: g for g in d.get('groups', [])}     # bbmodel รุ่นเก่า (4.x) เก็บ group ไว้ใน outliner เอง
    elements = {e['uuid']: e for e in d['elements']}
    order, parent, mesh_of = [], {}, {}

    def walk(items, par):
        for it in items:
            if isinstance(it, dict):
                gid = it['uuid'] if 'uuid' in it else it.get('name')
                g = groups.get(gid)
                if g is None:
                    g = it; groups[gid] = g
                order.append(gid); parent[gid] = par
                walk(it.get('children', []), gid)
            else:
                mesh_of.setdefault(par, []).append(it)
    walk(d['outliner'], None)

    bones = []
    for gid in order:
        g = groups[gid]
        b = {'name': g['name'], 'pivot': [r5(-g['origin'][0]), r5(g['origin'][1]), r5(g['origin'][2])]}
        if parent[gid] is not None:
            b['parent'] = groups[parent[gid]]['name']
        rot = g.get('rotation', [0, 0, 0])
        if any(abs(x) > 1e-9 for x in rot):
            b['rotation'] = [r5(-rot[0]), r5(-rot[1]), r5(rot[2])]
        if g.get('bedrock_binding'):
            b['binding'] = g['bedrock_binding']
        meshes = [elements[e] for e in mesh_of.get(gid, []) if elements.get(e, {}).get('type') == 'mesh']
        if meshes:
            P, N, U, polys = [], [], [], []
            pidx, uidx, nidx = {}, {}, {}
            for el in meshes:
                O = el.get('origin', [0, 0, 0]); M = rot_matrix(*el.get('rotation', [0, 0, 0]))
                wpos = {}
                for vid, v in el['vertices'].items():
                    w = apply(M, v); wpos[vid] = [O[0] + w[0], O[1] + w[1], O[2] + w[2]]
                for fid, f in el['faces'].items():
                    vs = list(f['vertices'])
                    if len(vs) < 3: continue
                    # normal เรียบจากพิกัด Blockbench (ก่อนกลับ x) แล้วกลับ x ให้ตรงกับตำแหน่ง
                    a, b_, c = wpos[vs[0]], wpos[vs[1]], wpos[vs[2]]
                    e1 = [b_[i] - a[i] for i in range(3)]; e2 = [c[i] - a[i] for i in range(3)]
                    n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                    l = math.sqrt(sum(x * x for x in n)) or 1.0
                    n = [r5(-n[0] / l), r5(n[1] / l), r5(n[2] / l)]
                    nk = tuple(n)
                    if nk not in nidx: nidx[nk] = len(N); N.append(n)
                    poly = []
                    for vid in vs:
                        w = wpos[vid]; p = [r5(-w[0]), r5(w[1]), r5(w[2])]
                        pk = tuple(p)
                        if pk not in pidx: pidx[pk] = len(P); P.append(p)
                        uv = f['uv'][vid]; u = [r5(uv[0] / res['width']), r5(1 - uv[1] / res['height'])]
                        uk = tuple(u)
                        if uk not in uidx: uidx[uk] = len(U); U.append(u)
                        poly.append([pidx[pk], nidx[nk], uidx[uk]])
                    if len(poly) == 3:
                        poly.append(poly[2])   # Bedrock ต้องการ 4 จุดต่อ poly (สามเหลี่ยม = ซ้ำจุดสุดท้าย)
                    polys.append(poly)
            b['poly_mesh'] = {'normalized_uvs': True, 'positions': P, 'normals': N, 'uvs': U, 'polys': polys}
        bones.append(b)

    ident = d.get('model_identifier') or os.path.basename(bb_path).split('.')[0]
    geo = {'format_version': '1.12.0', 'minecraft:geometry': [{
        'description': {'identifier': 'geometry.' + ident, 'texture_width': res['width'], 'texture_height': res['height'],
                        'visible_bounds_width': 8, 'visible_bounds_height': 8, 'visible_bounds_offset': [0, 1.5, 0]},
        'bones': bones}]}
    with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(geo, ensure_ascii=False, indent='\t') + '\n')
    return geo


def verify(w):
    mine = export(ROOT + '%s-model.bbmodel' % w, OUT + '_verify_%s.geo.json' % w)['minecraft:geometry'][0]
    ref = jsonc.load(OUT + '%s-model.geo.json' % w)['minecraft:geometry'][0]
    rb = {b['name']: b for b in ref['bones']}
    bad = 0
    for b in mine['bones']:
        r = rb.get(b['name'])
        if r is None:
            print('  ref ไม่มี bone', b['name']); bad += 1; continue
        for k in ('pivot', 'rotation', 'parent'):
            a, c = b.get(k), r.get(k)
            if isinstance(a, list):
                if c is None or any(abs(x - y) > 0.01 for x, y in zip(a, c)): print('  ', b['name'], k, a, '!=', c); bad += 1
            elif a != c: print('  ', b['name'], k, a, '!=', c); bad += 1
        if 'poly_mesh' in b or 'poly_mesh' in r:
            pm, pr = b.get('poly_mesh'), r.get('poly_mesh')
            if not pm or not pr: print('  ', b['name'], 'poly_mesh มี/ไม่มี ไม่ตรง'); bad += 1; continue
            if len(pm['polys']) != len(pr['polys']): print('  ', b['name'], 'polys', len(pm['polys']), len(pr['polys'])); bad += 1; continue
            for i, (p1, p2) in enumerate(zip(pm['polys'], pr['polys'])):
                a = [pm['positions'][t[0]] for t in p1]; c = [pr['positions'][t[0]] for t in p2]
                ua = [pm['uvs'][t[2]] for t in p1]; uc = [pr['uvs'][t[2]] for t in p2]
                # quad เสื่อม (มีจุดซ้ำ) Blockbench เรียงจุดใหม่ตามใจมัน — เทียบเป็นเซตแทนลำดับ
                if sorted(map(tuple, a)) == sorted(map(tuple, c)) and sorted(map(tuple, ua)) == sorted(map(tuple, uc)) and len(set(map(tuple, a))) < 4:
                    continue
                if any(abs(x - y) > 0.01 for va, vc in zip(a, c) for x, y in zip(va, vc)) or \
                   any(abs(x - y) > 0.002 for va, vc in zip(ua, uc) for x, y in zip(va, vc)):
                    print('  ', b['name'], 'poly', i, a, c, ua, uc); bad += 1
                    if bad > 5: break
    print('verify %s: %s' % (w, 'ตรงกับที่ Blockbench export ทุก bone/poly' if bad == 0 else 'ต่างกัน %d จุด' % bad))
    os.remove(OUT + '_verify_%s.geo.json' % w)
    return bad == 0


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--verify':
        sys.exit(0 if verify(args[1] if len(args) > 1 else 'dagger') else 1)
    ws = args or ['axe']
    if ws == ['all']: ws = ['axe', 'dagger']
    for w in ws:
        p = ROOT + '%s-model.bbmodel' % w
        out = OUT + '%s-model.geo.json' % w
        g = export(p, out)
        print('เขียน %s (%d bones, mesh: %s)' % (out, len(g['minecraft:geometry'][0]['bones']),
              [b['name'] for b in g['minecraft:geometry'][0]['bones'] if 'poly_mesh' in b]))

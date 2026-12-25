# -*- coding: utf-8 -*-
"""ตรวจว่าตัวแปลง .bbmodel ให้ผลตรงกับที่ Blockbench export เองไหม

วิธีตรวจ: เอาไฟล์ .bbmodel กับไฟล์ .geo.json ที่ export จากไฟล์เดียวกัน
มาเทียบทีละค่า - ชื่อ bone, pivot, rotation, กล่องทุกใบ, และผิว mesh ทุกหน้า

รัน:
  python "ตรวจการแปลง.py" <ไฟล์.bbmodel> <ไฟล์ที่ export ไว้.geo.json>

ไม่ใส่พารามิเตอร์ = ใช้คู่ Epic Fight ที่มีอยู่ในเครื่อง
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbmodel                                                # noqa: E402
from jsonc import load                                        # noqa: E402

TOL = 0.002


def close(a, b, tol=TOL):
    try:
        return all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b)) \
            and len(a) == len(b)
    except Exception:
        return a == b


def poly_points(pm):
    """คลี่ poly_mesh ออกเป็นชุดของหน้า - แต่ละหน้าเป็น (จุด, uv) เรียงตามมุม"""
    out = set()
    for poly in pm['polys']:
        face = []
        for p, n, u in poly:
            pos = tuple(round(float(c), 3) for c in pm['positions'][p])
            uv = tuple(round(float(c), 4) for c in pm['uvs'][u])
            face.append(pos + uv)
        out.add(tuple(face))
    return out


def normal_dev(a, b):
    """normal ต่างกันเฉลี่ยเท่าไหร่ - เทียบทีละมุมของทุกหน้า

    ตัวแปลงเฉลี่ย normal ต่อจุดแบบถ่วงพื้นที่ ซึ่งใกล้ของ Blockbench มาก
    แต่ไม่เป๊ะ 100% (มันมีเกณฑ์มุมเรียบของมันอีกชั้น) ต่างกันนิดหน่อย
    มีผลแค่แสงเงานุ่ม/แข็ง ไม่ทำให้รูปทรงหรือลายเพี้ยน
    """
    tot = n = 0.0
    for pa, pb in zip(a['polys'], b['polys']):
        for (_, na, _), (_, nb, _) in zip(pa, pb):
            va, vb = a['normals'][na], b['normals'][nb]
            tot += max(abs(float(x) - float(y)) for x, y in zip(va, vb))
            n += 1
    return tot / n if n else 0.0


def main():
    if len(sys.argv) >= 3:
        bb_path, geo_path = sys.argv[1], sys.argv[2]
    else:
        base = r'D:\Project moon\Epic Fight'
        bb_path = os.path.join(base, '1', 'EpicFight.geo.bbmodel')
        geo_path = os.path.join(base, 'Epic Fight - Copy (2)', 'RP', 'models',
                                'player-model', 'EpicFight.geo.json')

    print('bbmodel :', bb_path)
    print('เทียบกับ:', geo_path)
    doc = bbmodel.load(bb_path)
    want = load(geo_path)['minecraft:geometry'][0]
    ident = want['description']['identifier']
    got = bbmodel.geometry(doc, ident)['minecraft:geometry'][0]

    wb = {b['name']: b for b in want['bones']}
    gb = {b['name']: b for b in got['bones']}
    print('\nbone: ของจริง %d  แปลงได้ %d' % (len(wb), len(gb)))
    missing = sorted(set(wb) - set(gb))
    extra = sorted(set(gb) - set(wb))
    if missing:
        print('  ขาด :', missing)
    if extra:
        print('  เกิน:', extra)

    bad = 0
    for name in sorted(set(wb) & set(gb)):
        w, g = wb[name], gb[name]
        notes = []
        if not close(w.get('pivot', [0, 0, 0]), g.get('pivot', [0, 0, 0])):
            notes.append('pivot %s != %s' % (w.get('pivot'), g.get('pivot')))
        if not close(w.get('rotation', [0, 0, 0]), g.get('rotation', [0, 0, 0])):
            notes.append('rotation %s != %s' % (w.get('rotation'), g.get('rotation')))
        if (w.get('parent') or None) != (g.get('parent') or None):
            notes.append('parent %s != %s' % (w.get('parent'), g.get('parent')))

        wc, gc = w.get('cubes') or [], g.get('cubes') or []
        if len(wc) != len(gc):
            notes.append('จำนวนกล่อง %d != %d' % (len(wc), len(gc)))
        else:
            for i, (a, b) in enumerate(zip(wc, gc)):
                if not close(a['origin'], b['origin']):
                    notes.append('กล่อง %d origin %s != %s' % (i, a['origin'], b['origin']))
                if not close(a['size'], b['size']):
                    notes.append('กล่อง %d size %s != %s' % (i, a['size'], b['size']))
                if abs(float(a.get('inflate') or 0) - float(b.get('inflate') or 0)) > TOL:
                    notes.append('กล่อง %d inflate %s != %s'
                                 % (i, a.get('inflate'), b.get('inflate')))
                aw, bw = a.get('uv'), b.get('uv')
                if isinstance(aw, dict) and isinstance(bw, dict):
                    for face in set(aw) | set(bw):
                        fa, fb = aw.get(face), bw.get(face)
                        if not fa or not fb:
                            notes.append('กล่อง %d ขาดหน้า %s' % (i, face))
                            continue
                        # ช่อง uv เขียนจากมุมไหนก็ได้ ขอให้ครอบพื้นที่เดียวกัน
                        ra = _rect(fa)
                        rb = _rect(fb)
                        if not close(ra, rb):
                            notes.append('กล่อง %d uv %s %s != %s' % (i, face, ra, rb))

        wp, gp = w.get('poly_mesh'), g.get('poly_mesh')
        if bool(wp) != bool(gp):
            notes.append('poly_mesh มี/ไม่มี ไม่ตรงกัน')
        elif wp:
            fw, fg = poly_points(wp), poly_points(gp)
            if fw != fg:
                notes.append('หน้าของ mesh ต่างกัน: ของจริง %d หน้า แปลงได้ %d หน้า '
                             'ตรงกัน %d' % (len(fw), len(fg), len(fw & fg)))
            dev = normal_dev(wp, gp)
            if dev > 0.15:
                notes.append('normal เพี้ยนเฉลี่ย %.3f (เกิน 0.15)' % dev)
            else:
                print('    %-12s normal เพี้ยนเฉลี่ย %.3f (รับได้)' % (name, dev))

        if notes:
            bad += 1
            print('  ! %-12s %s' % (name, ' | '.join(notes[:4])))

    print('\nสรุป: bone ที่ค่าไม่ตรง %d จาก %d' % (bad, len(set(wb) & set(gb))))
    if not bad and not missing and not extra:
        print('ผ่านทั้งหมด - ตัวแปลงให้ผลเหมือน Blockbench export เอง')
    return 0 if not bad else 1


def _rect(f):
    u, v = f['uv']
    du, dv = f.get('uv_size', [0, 0])
    return [min(u, u + du), min(v, v + dv), abs(du), abs(dv)]


if __name__ == '__main__':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.exit(main())

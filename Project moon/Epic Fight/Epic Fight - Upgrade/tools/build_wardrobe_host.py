# -*- coding: utf-8 -*-
# build_wardrobe_host.py — "ช่องเสียบตู้เสื้อผ้า" ฝั่ง Epic Fight (19 ก.ย.)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_wardrobe_host.py"
#
# โจทย์: ตู้เสื้อผ้าเป็น "แอดออนแยก" (Auto Clothes โหมด companion) ไม่รวมกับ Epic Fight
#   แต่เกมยอมให้มี player.entity.json / player.json ได้ไฟล์เดียว -> แพ็กตู้เสื้อผ้าห้ามมีไฟล์ผู้เล่นเอง
#   ทางออก: Epic Fight เปิด "ช่อง" ไว้ล่วงหน้า แล้วแพ็กตู้เสื้อผ้าแค่ "เสียบไฟล์" + "ตั้งค่า property" จากสคริปต์ของมันเอง
#
#   ฝั่ง Epic Fight (ไฟล์นี้สร้างให้):
#     BP  entities/player.json     property client_sync: mb:wd_skin (0..N) / mb:wd_1..3 (0..N) / mb:wd_1m..3m (0..2)
#     RP  entity/player.entity.json  texture key wd_skin_i -> textures/wardrobe/skin_i, wd_cK_i -> textures/wardrobe/cK_i
#                                     geometry key wd_cK_i -> geometry.wd_cK_i  + RC ตู้เสื้อผ้า 3 ตัวในลิสต์
#         render_controllers/mb_wardrobe.rc.json   RC โมเดลซ้อน 3 หมวด (geometry/texture เลือกจาก q.property)
#         render_controllers/mb_player.rc.json     ตัวคน steve/Epic Fight ใช้ Array.wd_skins[q.property('mb:wd_skin')]
#         models/entity/wardrobe_placeholders.geo.json   geometry.wd_cK_i เปล่า (แพ็กตู้เสื้อผ้าที่อยู่ "บน" นิยามชื่อเดียวกันทับ)
#         textures/wardrobe/*.png                  รูปโปร่งใส 1x1 ทุกช่อง (แพ็กตู้เสื้อผ้าวางไฟล์ path เดียวกันทับ)
#         wardrobe_protocol.json                   สเปกให้เครื่องมือ Auto Clothes อ่าน (จำนวนช่อง / ชื่อ / โครง bone)
#   ฝั่งแพ็กตู้เสื้อผ้า (Auto Clothes tools/companion_mode.py): ไฟล์ path เดียวกัน + geometry ชื่อเดียวกัน + สคริปต์ setProperty
#   *** ในเกมต้องวาง RP ของตู้เสื้อผ้า "เหนือ" Epic Fight *** (ไฟล์/geometry ชื่อซ้ำ แพ็กบนชนะ)
#
# แก้จำนวนช่องที่ N_SKIN / N_MODEL แล้วรันใหม่ (แพ็กตู้เสื้อผ้าต้อง build ใหม่ด้วย)
import json, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc, skeleton

ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/'
E = _pp.pack_str(ROOT + 'EpicFight - YKatana - Scythe/')
RP, BP = E + 'RP/', E + 'BP/'
N_SKIN = 32     # สกินทั้งตัว (ชุด) สูงสุด
N_MODEL = 32    # โมเดลซ้อนต่อหมวด สูงสุด
K = 3           # หมวดโมเดลซ้อน (ทรงผม / หน้าอก / ปีก ...)
NS = 'mb'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8', newline='\n').write(s)
def rep(s, old, new, label, count=1):
    n = s.count(old); assert n == count, (label, n); return s.replace(old, new)
def block(text, start, end, body, anchor_before):
    pat = re.compile(re.escape(start) + r'.*?' + re.escape(end), re.S)
    if pat.search(text): return pat.sub(lambda m: start + body + end, text)
    assert text.count(anchor_before) == 1, ('anchor', start[:40])
    return text.replace(anchor_before, start + body + end + anchor_before)

# ---------- 1) รูปโปร่งใส 1x1 ----------
def png1x1():
    raw = b'\x00' + b'\x00\x00\x00\x00'
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
os.makedirs(RP + 'textures/wardrobe', exist_ok=True)
png = png1x1()
names = ['skin_%d' % i for i in range(1, N_SKIN + 1)] + ['c%d_%d' % (k, i) for k in range(1, K + 1) for i in range(1, N_MODEL + 1)]
made = 0
for n in names:
    p = RP + 'textures/wardrobe/%s.png' % n
    if not os.path.exists(p):
        open(p, 'wb').write(png); made += 1
wr(RP + 'textures/wardrobe/README.txt', 'รูปโปร่งใส 1x1 = ช่องว่างของตู้เสื้อผ้า (tools/build_wardrobe_host.py) — แพ็กตู้เสื้อผ้า (Auto Clothes โหมด companion) วางไฟล์ชื่อเดียวกันทับจากแพ็กที่อยู่บนกว่า\n')

# ---------- 2) geometry เปล่า ----------
geos = []
for k in range(1, K + 1):
    for i in range(0, N_MODEL + 1):
        geos.append({'description': {'identifier': 'geometry.wd_c%d_%d' % (k, i), 'texture_width': 64, 'texture_height': 64},
                     'bones': [{'name': 'PRoot', 'pivot': [0, 0, 0]}]})
wr(RP + 'models/entity/wardrobe_placeholders.geo.json',
   '// ช่องว่างของโมเดลซ้อนตู้เสื้อผ้า (tools/build_wardrobe_host.py) — แพ็กตู้เสื้อผ้าที่อยู่บนกว่านิยาม geometry.wd_cK_i ชื่อเดียวกันทับ\n'
   + json.dumps({'format_version': '1.12.0', 'minecraft:geometry': geos}, ensure_ascii=False, separators=(',', ':')) + '\n')

# ---------- 3) RC โมเดลซ้อน ----------
#
# *** เลิกใช้ "arrays" ทั้งแพ็กแล้ว (23 ก.ย.) ***
#   เกมฟ้อง  child 'Array.xxx' not valid here.  แล้วทิ้ง render controller ทั้งไฟล์
#   -> [Geometry][error] Invalid render controller: ... = ตัวละคร/อาวุธไม่ถูกวาดเลย
#   ลองตัดตัวแปรมา 4 รอบแล้วไม่ใช่ (ลำดับคีย์ / ชื่อซ้ำ / คอมเมนต์ / format_version) — ดู §5 ใน CLAUDE.md
#   เปลี่ยนมาใช้ ternary ไล่ค่าแทน = แพตเทิร์นที่เกมใช้เอง 36 ที่
#   (เช่น armadillo.v2:  query.is_baby ? Texture.baby : Texture.default)
#   ค่าถูกอ่านมาเก็บใน v.mb_wd_* ที่ pre_animation แล้ว นิพจน์เลยสั้นลงมาก
rcs = {}


def pick(var, items, fallback):
    """ternary ไล่ค่า: var == 1 ? items[0] : (var == 2 ? items[1] : ( ... : fallback))"""
    expr = fallback
    for i in range(len(items), 0, -1):
        expr = '%s == %d ? %s : (%s)' % (var, i, items[i - 1], expr)
    return expr


# สกินทั้งตัว (0 = สกินผู้เล่น = Texture.default)
SKIN_PICK = pick('v.%s_wd_skin' % NS,
                 ['Texture.wd_skin_%d' % i for i in range(1, N_SKIN + 1)], 'Texture.default')

for k in range(1, K + 1):
    sel = 'v.%s_wd_%d' % (NS, k)          # เลขโมเดลที่ใส่ (0 = ไม่ใส่)
    mode = 'v.%s_wd_%dm' % (NS, k)        # โหมดลาย 0 ของชิ้น / 1 ตามลายตัว / 2 สกินผู้เล่น
    geo = pick(sel, ['Geometry.wd_c%d_%d' % (k, i) for i in range(1, N_MODEL + 1)],
               'Geometry.wd_c%d_0' % k)   # 0 = geometry เปล่า
    tex = pick(sel, ['Texture.wd_c%d_%d' % (k, i) for i in range(1, N_MODEL + 1)], 'Texture.default')
    rcs['controller.render.mb_wd_%d' % k] = {
        'geometry': geo,
        'materials': [{'*': 'Material.default'}],
        'textures': ['%s == 1 ? (%s) : (%s == 2 ? Texture.default : (%s))' % (mode, SKIN_PICK, mode, tex)],
        'is_hurt_color': {},
    }
wr(RP + 'render_controllers/mb_wardrobe.rc.json',
   '// RC โมเดลซ้อนของตู้เสื้อผ้า (สร้างโดย tools/build_wardrobe_host.py ห้ามแก้มือ) — เลือกโมเดล/ลายจาก entity property ที่แพ็กตู้เสื้อผ้าตั้ง\n'
   '//   mb:wd_K = เลขโมเดล (0 = ไม่ใส่)   mb:wd_Km = โหมดลาย 0 ลายของชิ้น / 1 ตามลายตัว (ชุด/สกิน) / 2 สกินผู้เล่น\n'
   + json.dumps({'format_version': '1.10.0', 'render_controllers': rcs}, ensure_ascii=False, indent=2) + '\n')

# ---------- 4) ตัวคน/steve ใช้สกินของตู้เสื้อผ้า ----------
#   ใช้ ternary ตัวเดียวกับหัวข้อ 3 (ไม่มี arrays แล้ว)
#   ไฟล์ mb_player.rc.json มี "หัวคอมเมนต์" อยู่เหนือปีกกาเปิด แล้วเป็น JSON ล้วน
#   -> ตัดหัวออก แก้ด้วย json.loads/json.dumps แล้วต่อหัวกลับ (ไม่ใช้ regex)
p = RP + 'render_controllers/mb_player.rc.json'
SKIN_CTRLS = ['controller.render.player.first_person',
              'controller.render.player.third_person',
              'controller.render.mb_player_body']

raw = rd(p)
cut = raw.index('{')            # หัวไฟล์ = คอมเมนต์ล้วน (ห้ามมีปีกกา) / ตัวไฟล์ = JSON ล้วน
head_txt, body_txt = raw[:cut], raw[cut:]
assert '//' not in body_txt, 'mb_player.rc.json: ห้ามมีคอมเมนต์ // ในก้อน JSON (ดูหัวข้อ 4)'
doc = json.loads(body_txt)      # dict ของ python 3.7+ คงลำดับคีย์อยู่แล้ว
rcmap = doc['render_controllers']
for cname in SKIN_CTRLS:
    rc = rcmap[cname]
    rc.pop('arrays', None)          # ล้าง arrays ของรุ่นก่อนทิ้ง (รันซ้ำได้)
    rc['textures'] = [SKIN_PICK]
wr(p, head_txt + json.dumps(doc, ensure_ascii=False, indent=2) + '\n')

# 4.4 กันพลาดซ้ำ: **ห้ามมี "arrays" ในไฟล์ RC ของเราเลย** (ดู §5 "Render controller" ใน CLAUDE.md)
for _p in (RP + 'render_controllers/mb_player.rc.json', RP + 'render_controllers/mb_wardrobe.rc.json',
           RP + 'render_controllers/mb_default.rc.json', RP + 'render_controllers/mb_weapon.rc.json'):
    for name, rc in jsonc.load(_p)['render_controllers'].items():
        assert 'arrays' not in rc, ('ห้ามใช้ arrays ใน render controller ของเรา', _p, name)

# ---------- 5) player.entity.json ----------
p = RP + 'entity/player.entity.json'
s = rd(p)
tex_lines = ''.join('        "wd_skin_%d": "textures/wardrobe/skin_%d",\n' % (i, i) for i in range(1, N_SKIN + 1))
tex_lines += ''.join('        "wd_c%d_%d": "textures/wardrobe/c%d_%d",\n' % (k, i, k, i) for k in range(1, K + 1) for i in range(1, N_MODEL + 1))
s = block(s, '        // >>> mb_wd textures (สร้างโดย tools/build_wardrobe_host.py ห้ามแก้มือ) — ช่องสกิน/ลายของตู้เสื้อผ้าแยกแพ็ก\n',
          '        // <<< mb_wd textures\n', tex_lines,
          anchor_before='        "mb_sword": "textures/entity/epicfight_player",\n')
geo_lines = ''.join('        "wd_c%d_%d": "geometry.wd_c%d_%d",\n' % (k, i, k, i) for k in range(1, K + 1) for i in range(0, N_MODEL + 1))
s = block(s, '        // >>> mb_wd geometry (สร้างโดย tools/build_wardrobe_host.py ห้ามแก้มือ) — ช่องโมเดลซ้อนของตู้เสื้อผ้าแยกแพ็ก\n',
          '        // <<< mb_wd geometry\n', geo_lines,
          anchor_before='        "mb_player_body": "geometry.mb_player_body",\n')
rc_lines = ''.join('        { "controller.render.mb_wd_%d": "!variable.is_first_person && !variable.map_face_icon && q.property(\'%s:wd_%d\') > 0" },\n' % (k, NS, k) for k in range(1, K + 1))
s = block(s, '        // >>> mb_wd render (สร้างโดย tools/build_wardrobe_host.py ห้ามแก้มือ) — โมเดลซ้อนตู้เสื้อผ้า วาดทั้งโหมดต่อสู้และ paperdoll\n',
          '        // <<< mb_wd render\n', rc_lines,
          anchor_before='        // ---- Epic Fight ----\n        // ตัวคน: วาดตอนเปิดโหมดต่อสู้')
wr(p, s); jsonc.load(p)

# ---------- 6) BP property ----------
p = BP + 'entities/player.json'
s = rd(p)
props = '        "%s:wd_skin": { "type": "int", "range": [ 0, %d ], "default": 0, "client_sync": true },\n' % (NS, N_SKIN)
for k in range(1, K + 1):
    props += '        "%s:wd_%d": { "type": "int", "range": [ 0, %d ], "default": 0, "client_sync": true },\n' % (NS, k, N_MODEL)
    props += '        "%s:wd_%dm": { "type": "int", "range": [ 0, 2 ], "default": 0, "client_sync": true },\n' % (NS, k)
# (21 ก.ย.) ซ่อนท่อนของตัวเรา (โมเดลของชุด "แทนที่" ท่อนนั้น) = บิต 1 หัว / 2 ลำตัว / 4 แขน / 8 ขา
props += '        "%s:wd_hide": { "type": "int", "range": [ 0, 15 ], "default": 0, "client_sync": true },\n' % NS
# (21 ก.ย.) ทรงแขน 0 = โมเดลตัวจริงของผู้ใช้ / 1 = แขนเล็ก (Alex) / 2 = แขนใหญ่ (Steve)
props += '        "%s:wd_arms": { "type": "int", "range": [ 0, 2 ], "default": 0, "client_sync": true },\n' % NS
s = block(s, '        // >>> mb_wd properties (สร้างโดย tools/build_wardrobe_host.py ห้ามแก้มือ) — แพ็กตู้เสื้อผ้าแยกตั้งค่าด้วย player.setProperty()\n',
          '        // <<< mb_wd properties\n', props,
          anchor_before='        "mb:skill": { "type": "int", "range": [ 0, 9 ], "default": 0, "client_sync": true }\n')
wr(p, s); jsonc.load(p)

# ---------- 7) โปรโตคอลให้ Auto Clothes ----------
sk = skeleton.load_skeleton()
proto = {
    'version': 2, 'namespace': NS,
    'skin': {'property': '%s:wd_skin' % NS, 'max': N_SKIN, 'texture': 'textures/wardrobe/skin_{i}'},
    # (21 ก.ย.) "แทนที่หัว": โมเดลของชุดบางชิ้นใช้แทนหัว/ตัวจริง -> บอกให้ Epic Fight ซ่อนท่อนนั้น
    #   ค่าเป็นบิตรวมกัน (แต่ละหมวดที่ใส่อยู่ OR กัน) — ฝั่งตู้เสื้อผ้าคำนวณแล้ว setProperty ทีเดียว
    'hide': {'property': '%s:wd_hide' % NS, 'max': 15,
             'bits': {'head': 1, 'body': 2, 'arms': 4, 'legs': 8},
             'note': 'ซ่อน bone ของตัวผู้เล่น (ทั้งโมเดล Epic Fight และ steve) — ใช้กับโมเดลที่เป็น "หัวแทนหัว"'},
    # (21 ก.ย.) ทรงแขนของโมเดลผู้เล่น — Molang ไม่มี query บอกว่าสกินเป็น slim/classic เลยต้องมีปุ่มเลือก
    'arms': {'property': '%s:wd_arms' % NS, 'max': 2,
             'values': {'0': 'ตามโมเดลของ Epic Fight (เท่าเดิม)', '1': 'แขนเล็ก (slim / Alex)', '2': 'แขนใหญ่ (classic / Steve)'}},
    'overlays': [{'property': '%s:wd_%d' % (NS, k), 'mode_property': '%s:wd_%dm' % (NS, k), 'max': N_MODEL,
                  'geometry': 'geometry.wd_c%d_{i}' % k, 'texture': 'textures/wardrobe/c%d_{i}' % k} for k in range(1, K + 1)],
    'modes': {'0': 'ลายของชิ้นเอง (Array.wdK_tex)', '1': 'ตามลายตัว = ชุดที่ใส่อยู่ หรือสกินผู้เล่น', '2': 'สกินผู้เล่นเสมอ'},
    'skeleton': sk,
    'attach': {'root': 'PRoot', 'waist': 'PWaist', 'body': 'PBody2', 'head': 'PHead', 'hat': 'PHead',
               'rightArm': 'PRightArm1', 'leftArm': 'PLeftArm1', 'rightLeg': 'PRightLeg1', 'leftLeg': 'PLeftLeg1',
               'rightItem': 'PRightArm2', 'leftItem': 'PLeftArm2', 'cape': 'PBody2'},
    'note': 'วาง RP ของตู้เสื้อผ้าเหนือ Epic Fight ในโลก / ต้องมี BP Epic Fight (property อยู่ที่นั่น)',
}
wr(E + 'wardrobe_protocol.json', json.dumps(proto, ensure_ascii=False, indent=2) + '\n')
print('wardrobe host ok: รูปเปล่าใหม่ %d, geometry เปล่า %d, RC %d, property %d' % (made, len(geos), len(rcs), 1 + 2 * K))

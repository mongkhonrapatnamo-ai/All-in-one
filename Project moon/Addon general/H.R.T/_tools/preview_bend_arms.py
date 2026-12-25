"""Picture of _source/hrt_bend_arms_wide / _slim.bbmodel (front, back, the texture): preview/bend_arms.png"""
import base64, io, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb
import bend_arms as BA
from build_hrt import Content

rows = []
for kind in ('wide', 'slim'):
    cubes, origins, uv = BA.read(kind)
    m = json.load(open(BA.FILES[kind], encoding='utf-8'))
    src = m['textures'][0]['source'].split(',', 1)[1]
    img = Image.open(io.BytesIO(base64.b64decode(src))).convert('RGBA')
    tex = {'image': img, 'uvw': uv[0], 'uvh': uv[1]}
    polys = []
    for name, cs in cubes.items():
        for P, U, _ in Content(cs, uv).polygons():
            polys.append((P, U, 0))
    row = Image.new('RGBA', (300 * 3, 300), (40, 44, 52, 255))
    for i, (yaw, label) in enumerate(((0, 'front'), (180, 'back'))):
        r = bb.render(polys, [tex], bb.view_matrix(yaw, -10), size=300, bg=(40, 44, 52, 255),
                      fit=(np.array([-10, 0, 0]), np.array([10, 33, 0])))
        ImageDraw.Draw(r).text((5, 5), f'{kind}: {label}', fill=(255, 255, 255, 255))
        row.paste(r, (300 * i, 0))
    big = img.resize((256, 256), Image.NEAREST)
    row.paste(big, (600 + 22, 22), big)
    ImageDraw.Draw(row).text((610, 5), f'skin_template_{kind}.png', fill=(255, 255, 255, 255))
    rows.append(row)
out = Image.new('RGBA', (900, 600))
for i, r in enumerate(rows):
    out.paste(r, (0, 300 * i))
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview', 'bend_arms.png')
out.save(p)
print(p)

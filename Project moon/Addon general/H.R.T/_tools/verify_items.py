"""Checks the H.R.T items in third person on a player (box model): the RP attachables as the game would place them
(bound groups on their bones, see first_person.geo_polys), main hand and off hand, plus the first-person estimate.
Optional: python verify_items.py <old RP folder> to put an older build next to it.
Output: preview/items_third_person.png"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bb
import first_person as FP

HRT = FP.HRT


def sample_anim(anim, t=0.0):
    rot, pos, hidden = {}, {}, []
    for bone, chans in (anim or {}).get('bones', {}).items():
        for ch, v in chans.items():
            val = FP._sample(v, t)
            if ch == 'scale' and max(abs(x) for x in val) < 1e-6:
                hidden.append(bone)
            elif ch == 'rotation':
                rot[bone] = val
            elif ch == 'position':
                pos[bone] = val
    return rot, pos, hidden


def item_polys(RP, key, anim_names, slot):
    geo = json.load(open(os.path.join(RP, 'models/entity', f'{key}.geo.json'), encoding='utf-8'))['minecraft:geometry'][0]
    anims = {}
    for f in os.listdir(os.path.join(RP, 'animations')):
        anims.update(json.load(open(os.path.join(RP, 'animations', f), encoding='utf-8'))['animations'])
    rot, pos, hidden = {}, {}, []
    for n in anim_names:
        r, p, h = sample_anim(anims.get(n))
        rot.update(r), pos.update(p), hidden.extend(h)
    tex = {'image': Image.open(os.path.join(RP, 'textures/attachables', f'{key}.png')).convert('RGBA'),
           'uvw': geo['description']['texture_width'], 'uvh': geo['description']['texture_height']}
    return FP.geo_polys(geo, rot, pos, hidden, tex_index=1, slot=slot), tex


def player_polys():
    out = []
    for f, t in (((-4, 12, -2), (4, 24, 2)), ((-4, 24, -4), (4, 32, 4)), ((4, 12, -2), (8, 24, 2)), ((-8, 12, -2), (-4, 24, 2)),
                 ((-0.1, 0, -2), (3.9, 12, 2)), ((-3.9, 0, -2), (0.1, 12, 2))):
        for name, corners in bb.CUBE_FACES.items():
            out.append((np.array(corners(f, t), float), np.array([[1, 1]] * 4, float), 0))
    return out


CASES = [('hrt_10', ['animation.hrt_10.third_person'], 'main_hand', 'H.R.T 10'),
         ('hrt_book', ['animation.hrt_book.third_person', 'animation.hrt_book.main_hand'], 'main_hand', 'Book main hand'),
         ('hrt_book', ['animation.hrt_book.third_person_off_hand', 'animation.hrt_book.off_hand'], 'off_hand', 'Book off hand'),
         ('hrt_violin', ['animation.hrt_violin.third_person'], 'main_hand', 'Violin main hand'),
         ('hrt_violin', ['animation.hrt_violin.third_person_offhand'], 'off_hand', 'Violin off hand (back)')]

if __name__ == '__main__':
    rps = [('new', os.path.join(HRT, 'RP'))] + ([('old', sys.argv[1])] if len(sys.argv) > 1 else [])
    gray = {'image': Image.new('RGBA', (4, 4), (150, 150, 165, 255)), 'uvw': 4, 'uvh': 4}
    rows = []
    for key, names, slot, label in CASES:
        row = Image.new('RGBA', (300 * 2 * len(rps), 300), (0, 0, 0, 255))
        for j, (tag, RP) in enumerate(rps):
            try:
                polys, tex = item_polys(RP, key, names, slot)
            except Exception as e:  # an old build may not have the animation
                polys, tex = [], gray
            allp = player_polys() + polys
            for i, (yaw, pitch, view) in enumerate(((0, 0, 'front'), (150, -15, 'back 3/4'))):
                img = bb.render(allp, [gray, tex], bb.view_matrix(yaw, pitch), size=300, bg=(40, 44, 52, 255),
                                fit=(np.array([-22, -2, 0]), np.array([22, 36, 0])))
                ImageDraw.Draw(img).text((5, 5), f'{tag}: {label} ({view})', fill=(255, 255, 255, 255))
                row.paste(img, (300 * (2 * j + i), 0))
        rows.append(row)
    full = Image.new('RGBA', (rows[0].size[0], 300 * len(rows)))
    for i, r in enumerate(rows):
        full.paste(r, (0, 300 * i))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview', 'items_third_person.png')
    full.save(out)
    print('ok', out)

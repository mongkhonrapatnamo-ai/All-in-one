import sys, sbmodel as M, person as PS
bow = M.bow_spec(root_name='scifi_bow', root_origin=PS.ITEM_PIVOT)
poses = {
 'hold': ({'rightArm': [-12, 0, 0], 'scifi_bow': [35, 0, -14]}, {'scifi_bow': [-1.6, -2.0, 0]}),
 'draw': ({'rightArm': [-90, -20, 0], 'leftArm': [-84, 68, 0], 'scifi_bow': [90, 0, 20],
           'string_up': [13.83, 0, 0], 'string_dn': [-13.83, 0, 0]}, {'nock_bolt': [0, 0, 2.5], 'scifi_bow': [0, -5, 0]}),
}
from PIL import Image
rows = []
for k, (rot, pos) in poses.items():
    sc = {} if k == 'draw' else {'nock_bolt': [0, 0, 0]}
    rows.append(PS.pose_image(bow, rot, pos, sc, title=k))
full = Image.new('RGB', (rows[0].width, sum(r.height for r in rows)), 'white')
y = 0
for r in rows:
    full.paste(r, (0, y)); y += r.height
full.save('preview/poses.png')

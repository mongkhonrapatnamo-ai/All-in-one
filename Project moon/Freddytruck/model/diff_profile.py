# -*- coding: utf-8 -*-
"""Side-profile diff: my .bbmodel against the reference mesh, 1u slices."""
import json, math, sys, numpy as np
SC = r"C:\Users\mongk\AppData\Local\Temp\claude\D--Project-moon-Freddytruck-model\24c6b483-8b52-4803-abd7-0404c76b6404\scratchpad"

d = json.load(open(SC + r"\van_tris.json"))
tris = np.array(d["tris"], float); mats = np.array(d["mats"], int); names = d["mat_names"]
U = 16.0; g = tris[..., 2].min()
V = np.stack([tris[..., 0]*U, (tris[..., 2]-g)*U, tris[..., 1]*U], -1)
V[..., 0] -= (V[..., 0].min() + V[..., 0].max()) / 2
skin = np.array([names[m] in ("VW_Lack_Blau", "Schwatzebereiche", "Autoglas") for m in mats])
T = V[skin]; per = 6
B = np.array([(i/per, j/per, 1-i/per-j/per) for i in range(per+1) for j in range(per+1-i)])
REF = np.einsum('kj,njc->nkc', B, T).reshape(-1, 3)


def rot(p, o, r):
    x, y, z = p[0]-o[0], p[1]-o[1], p[2]-o[2]
    a, b, c = (math.radians(v) for v in r)
    y, z = y*math.cos(a)-z*math.sin(a), y*math.sin(a)+z*math.cos(a)
    x, z = x*math.cos(b)+z*math.sin(b), -x*math.sin(b)+z*math.cos(b)
    x, y = x*math.cos(c)-y*math.sin(c), x*math.sin(c)+y*math.cos(c)
    return (x+o[0], y+o[1], z+o[2])


m = json.load(open(r"D:\Project moon\Freddytruck\model\VAN.bbmodel", encoding='utf-8'))
pts = []
for e in m['elements']:
    f, t, o = e['from'], e['to'], e['origin']; r = e.get('rotation')
    n = [max(2, int(abs(t[i]-f[i])) + 1) for i in range(3)]      # ~1u sampling
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                p = (f[0]+(t[0]-f[0])*i/(n[0]-1), f[1]+(t[1]-f[1])*j/(n[1]-1),
                     f[2]+(t[2]-f[2])*k/(n[2]-1))
                pts.append(rot(p, o, r) if r else p)
MINE = np.array(pts)

print("     Z   ref_top  mine_top    diff      ref_hw  mine_hw   diff")
for z in range(-38, 39):
    a = REF[(REF[:, 2] >= z-.5) & (REF[:, 2] < z+.5)]
    b = MINE[(MINE[:, 2] >= z-.5) & (MINE[:, 2] < z+.5)]
    if len(a) < 5 or len(b) < 5:
        continue
    rt, mt = a[:, 1].max(), b[:, 1].max()
    rw, mw = np.abs(a[:, 0]).max(), np.abs(b[:, 0]).max()
    f1 = '<' if abs(mt-rt) > 1.5 else ' '
    f2 = '<' if abs(mw-rw) > 1.2 else ' '
    print("  %4d   %6.2f   %6.2f  %+6.2f %s   %6.2f  %6.2f  %+6.2f %s"
          % (z, rt, mt, mt-rt, f1, rw, mw, mw-rw, f2))

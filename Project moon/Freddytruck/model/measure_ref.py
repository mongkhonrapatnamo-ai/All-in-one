# -*- coding: utf-8 -*-
"""Exact profile curves of the reference van, in Blockbench units."""
import json, numpy as np, collections

SC = r"C:\Users\mongk\AppData\Local\Temp\claude\D--Project-moon-Freddytruck-model\24c6b483-8b52-4803-abd7-0404c76b6404\scratchpad"
d = json.load(open(SC + r"\van_tris.json"))
tris = np.array(d["tris"], float)
mats = np.array(d["mats"], int)
names = d["mat_names"]

U = 16.0
ground = tris[..., 2].min()
V = np.stack([tris[..., 0] * U, (tris[..., 2] - ground) * U, tris[..., 1] * U], -1)
V[..., 0] -= (V[..., 0].min() + V[..., 0].max()) / 2


def sample(mask, per=6):
    """Dense point cloud over the selected triangles."""
    T = V[mask]
    bary = [(i / per, j / per, 1 - i / per - j / per)
            for i in range(per + 1) for j in range(per + 1 - i)]
    B = np.array(bary)                                  # (k,3)
    return np.einsum('kj,njc->nkc', B, T).reshape(-1, 3)


SKIN = np.array([names[m] in ("VW_Lack_Blau", "Schwatzebereiche") for m in mats])
PAINT = np.array([names[m] == "VW_Lack_Blau" for m in mats])
P = sample(SKIN)

print("=== body outline: min/max height at each Z (1u steps) ===")
print("   Z     ymin   ymax")
for z in range(-38, 39):
    m = (P[:, 2] >= z - .5) & (P[:, 2] < z + .5)
    if m.sum() < 5:
        continue
    q = P[m]
    print("  %4d  %6.2f %6.2f   %s" % (z, q[:, 1].min(), q[:, 1].max(),
                                       " " * int(q[:, 1].max() / 1.05) + "*"))

print("\n=== half-width of the paint shell at each Z, per height band ===")
Q = sample(PAINT)
bands = [(6, 10), (12, 16), (18, 21), (22, 26), (27, 30)]
print("    Z  " + "".join("  y%2d-%2d" % b for b in bands))
for z in range(-38, 39, 2):
    row = "  %4d " % z
    for y0, y1 in bands:
        m = (Q[:, 2] >= z - 1) & (Q[:, 2] < z + 1) & (Q[:, 1] >= y0) & (Q[:, 1] < y1)
        row += "  %6.2f" % (np.abs(Q[m][:, 0]).max() if m.sum() > 4 else float('nan'))
    print(row)

print("\n=== glass pieces (fine clustering) ===")
gi = names.index("Autoglas")
G = V[mats == gi]
cen = G.mean(1)
lab = -np.ones(len(cen), int)
nxt = 0
for i in range(len(cen)):
    if lab[i] >= 0:
        continue
    stack, lab[i], nxt = [i], nxt, nxt + 1
    while stack:
        j = stack.pop()
        near = np.where((lab < 0) & (np.abs(cen - cen[j]).max(1) < 2.0))[0]
        lab[near] = lab[i]
        stack.extend(near.tolist())
for L in range(nxt):
    S = G[lab == L].reshape(-1, 3)
    if len(S) < 24:
        continue
    a, b = S.min(0), S.max(0)
    print("   %4d tri  X[%7.2f %7.2f]  Y[%7.2f %7.2f]  Z[%7.2f %7.2f]"
          % ((lab == L).sum(), a[0], b[0], a[1], b[1], a[2], b[2]))

print("\n=== wheels (tyre material), symmetrised ===")
ti = names.index("Rad_Gummi")
T = V[mats == ti]
for lo, hi, tag in ((-40, 0, "front"), (0, 40, "rear")):
    m = (T.mean(1)[:, 2] >= lo) & (T.mean(1)[:, 2] < hi)
    S = T[m].reshape(-1, 3)
    print("  %-5s  axleZ %7.2f  axleY %6.2f  R %5.2f  tread %5.2f  outerX %6.2f  innerX %6.2f"
          % (tag, (S[:, 2].min() + S[:, 2].max()) / 2, (S[:, 1].min() + S[:, 1].max()) / 2,
             (S[:, 2].max() - S[:, 2].min()) / 2, (np.abs(S[:, 0]).max() - np.abs(S[:, 0]).min()),
             np.abs(S[:, 0]).max(), np.abs(S[:, 0]).min()))

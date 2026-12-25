"""Sci-Fi Bow: model spec (Blockbench MESH parts), texture atlas, Blockbench (.bbmodel) writer/reader, Bedrock geometry
export (cubes + poly_mesh) and a small z-buffered preview renderer.

Spaces
- Everything here is in BLOCKBENCH space (x is mirrored compared with Bedrock files):
  Bedrock pivot/origin x = -Blockbench x, Bedrock rotation = (-x, -y, z) of the Blockbench rotation.
- Blockbench groups/cubes in Bedrock-format projects rotate in Euler ZYX order (matrix Rz.Ry.Rx).
  Blockbench MESH elements rotate in Euler XYZ (matrix Rx.Ry.Rz), even in Bedrock-format projects (H.R.T, 6 Nov 2026).
- Inside a bound attachable group the hand point is (0, 24, 0) (same convention as H.R.T / loki, tested in game).
- poly_mesh export = the Meshy plugin's rules (used by H.R.T, works in game): positions/normals x mirrored,
  normalized uvs with v flipped, triangles padded to quads by repeating their first corner.

The bow is built in its HOLD rest pose: long axis = y, string at +z (behind the hand), belly/fins toward -z.
Every part is a mesh inside its own group; the generated meshes have rotation 0 (vertices already in place).
"""
import base64, io, json, math, random, re
import numpy as np
from PIL import Image, ImageDraw

HAND = np.array([0.0, 24.0, 0.0])

# ------------------------------------------------------------------ colours / atlas
# (r, g, b, a). a < 255 = glow under entity_emissive_alpha (less alpha = more glow; never 0).
COLORS = {
    'white':   (238, 242, 247, 255),
    'white2':  (204, 212, 222, 255),   # bevels / edges of the plates
    'grey':    (150, 160, 172, 255),
    'dark':    (34, 37, 44, 255),
    'dark2':   (58, 62, 72, 255),
    'blue':    (30, 110, 220, 255),
    'navy':    (28, 52, 140, 255),
    'cyan':    (120, 230, 255, 60),    # lights (glow)
    'crystal': (176, 222, 250, 110),   # tip crystals (soft glow)
    'crystal2': (140, 200, 245, 110),
    'string':  (40, 44, 52, 255),
    'bolt':    (150, 245, 255, 25),    # nocked bolt core (strong glow)
    'bolt2':   (70, 200, 255, 50),
}
SHADE = {'white': 'white2', 'crystal': 'crystal2', 'dark': 'dark2', 'bolt': 'bolt2'}
SW = 4          # swatch size (px)
ATLAS = 32      # atlas size (px)


def swatch_uv(key):
    keys = list(COLORS)
    i = keys.index(key)
    u, v = (i % (ATLAS // SW)) * SW, (i // (ATLAS // SW)) * SW
    return u + 1, v + 1, u + SW - 1, v + SW - 1   # inner 2x2 (no bleeding)


def atlas_png():
    img = Image.new('RGBA', (ATLAS, ATLAS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, c in enumerate(COLORS.values()):
        u, v = (i % (ATLAS // SW)) * SW, (i // (ATLAS // SW)) * SW
        d.rectangle((u, v, u + SW - 1, v + SW - 1), fill=c)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


def colour_at(u, v):
    """atlas colour name under a uv point (bow colours pasted at (32, 32) in the person rig are moved back)."""
    if u >= ATLAS and v >= ATLAS:
        u, v = u - ATLAS, v - ATLAS
    keys = list(COLORS)
    i = int(v // SW) * (ATLAS // SW) + int(u // SW)
    return keys[i] if 0 <= i < len(keys) else 'grey'


# ------------------------------------------------------------------ the model (spec)

class Spec:
    def __init__(self):
        self.meta = {}
        self.groups = []   # dict(name, parent, origin, rot, binding)
        self.cubes = []    # dict(group, name, from, to, color, inflate)
        self.meshes = []   # dict(group, name, origin, verts (n,3) model space before group rotations, faces [(idx, colour)])

    def g(self, name, parent, origin, rot=(0, 0, 0), binding=''):
        self.groups.append({'name': name, 'parent': parent, 'origin': [float(x) for x in origin],
                            'rot': [float(x) for x in rot], 'binding': binding})
        return name

    def c(self, group, name, f, t, color, inflate=0.0):
        f, t = np.array(f, float), np.array(t, float)
        self.cubes.append({'group': group, 'name': name, 'from': list(np.minimum(f, t)), 'to': list(np.maximum(f, t)),
                           'color': color, 'inflate': inflate})

    def m(self, group, name, mesh):
        V, F = mesh
        origin = next(g['origin'] for g in self.groups if g['name'] == group)
        self.meshes.append({'group': group, 'name': name, 'origin': list(origin), 'verts': np.array(V, float),
                            'faces': [(tuple(int(i) for i in idx), col) for idx, col in F]})


def rot_matrix(rx, ry, rz):
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def mesh_rot_matrix(rx, ry, rz):
    """Blockbench MESH element rotation: Euler XYZ (matrix Rx.Ry.Rz)."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


# ------------------------------------------------------------------ mesh building blocks

def newell(P):
    """Polygon normal (right-hand rule over the corner order), not normalised."""
    P = np.asarray(P, float)
    n = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    return n


def area2d(P):
    P = np.asarray(P, float)
    return 0.5 * sum(P[i, 0] * P[(i + 1) % len(P), 1] - P[(i + 1) % len(P), 0] * P[i, 1] for i in range(len(P)))


def is_convex(P):
    P = np.asarray(P, float)
    n = len(P)
    cr = lambda a, b: a[0] * b[1] - a[1] * b[0]
    s = [cr(P[(i + 1) % n] - P[i], P[(i + 2) % n] - P[(i + 1) % n]) for i in range(n)]
    return all(x > -1e-9 for x in s) or all(x < 1e-9 for x in s)


def inset2d(P, b, clamp=2.5):
    """Convex polygon moved inward by b (each edge parallel); very sharp corners move at most clamp*b."""
    P = np.asarray(P, float)
    n = len(P)
    s = 1.0 if area2d(P) > 0 else -1.0
    out = []
    for i in range(n):
        a0, a1, a2 = P[i - 1], P[i], P[(i + 1) % n]
        d1 = (a1 - a0) / np.linalg.norm(a1 - a0)
        d2 = (a2 - a1) / np.linalg.norm(a2 - a1)
        n1 = s * np.array([-d1[1], d1[0]])
        n2 = s * np.array([-d2[1], d2[0]])
        p1, p2 = a0 + n1 * b, a1 + n2 * b
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-9:
            q = a1 + n1 * b
        else:
            t = np.linalg.solve(A, p2 - p1)[0]
            q = p1 + t * d1
        disp = q - a1
        L = np.linalg.norm(disp)
        if L > clamp * b:
            q = a1 + disp * (clamp * b / L)
        out.append(q)
    out = np.array(out)
    if area2d(out) * area2d(P) <= 0 or abs(area2d(out)) < 0.1 * abs(area2d(P)) or not is_convex(out):
        c = P.mean(0)
        out = c + (P - c) * 0.7
    return out


def fan(n):
    """Split a convex n-gon (0..n-1) into quads (+ one triangle)."""
    out, k = [], 1
    while k + 2 <= n - 1:
        out.append((0, k, k + 1, k + 2))
        k += 2
    if k + 1 <= n - 1:
        out.append((0, k, k + 1))
    return out


def finish(V, F, center=None):
    """Wind every face outward (away from the part centre); split clearly non-planar quads into triangles."""
    V = np.asarray(V, float)
    c = V.mean(0) if center is None else np.asarray(center, float)
    out = []
    for idx, col in F:
        P = V[list(idx)]
        n = newell(P)
        ln = np.linalg.norm(n)
        if ln < 1e-10:
            continue
        if n @ (P.mean(0) - c) < 0:
            idx = tuple(reversed(idx))
            P = P[::-1]
            n = -n
        if len(idx) == 4:
            dev = np.abs((P - P.mean(0)) @ (n / ln)).max()
            if dev > 0.003:
                out += [((idx[0], idx[1], idx[2]), col), ((idx[0], idx[2], idx[3]), col)]
                continue
        out.append((tuple(idx), col))
    return V, out


def loft(outline, layers, to3d, cap, side):
    """A solid from a convex outline (u, v) through layers [(x, inset)]: an inset > 0 bevels that layer.
    to3d(u, v, x) -> Blockbench point. Side faces between the layers, caps on the first and last layer."""
    O = np.asarray(outline, float)
    assert is_convex(O), outline
    if area2d(O) < 0:
        O = O[::-1]
    n = len(O)
    V = []
    for x, b in layers:
        R = inset2d(O, b) if b > 0 else O
        V += [to3d(u, v, x) for u, v in R]
    F = []
    for li in range(len(layers) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append(((li * n + i, li * n + j, (li + 1) * n + j, (li + 1) * n + i), side))
    for li in (0, len(layers) - 1):
        F += [(tuple(li * n + k for k in p), cap) for p in fan(n)]
    return finish(V, F)


def tube(rings, side_cols, cap):
    """Rings (same corner count) joined by side quads; both ends capped. side_cols: one colour per ring edge."""
    k = len(rings[0])
    V = np.concatenate([np.asarray(r, float) for r in rings])
    F = []
    for ri in range(len(rings) - 1):
        for i in range(k):
            j = (i + 1) % k
            F.append(((ri * k + i, ri * k + j, (ri + 1) * k + j, (ri + 1) * k + i), side_cols[i]))
    for ri in (0, len(rings) - 1):
        F += [(tuple(ri * k + q for q in p), cap) for p in fan(k)]
    return finish(V, F)


def kite(base, ang, L, at, w_l, w_r):
    """Pointed blade outline (u, v): from base along angle ang (deg, from +u toward +v), widest at fraction `at`."""
    B = np.array(base, float)
    e = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    nl = np.array([-e[1], e[0]])
    return [B, B + e * at * L - nl * w_r, B + e * L, B + e * at * L + nl * w_l]


def oct_ring(w, d):
    """Chamfered rectangle (x, z): edges 1 and 5 are the flat sides (x = +-w), edge 7 the string side, edge 3 the belly."""
    c = 0.38 * min(w, d)
    return [(w - c, d), (w, d - c), (w, -d + c), (w - c, -d), (-w + c, -d), (-w, -d + c), (-w, d - c), (-w + c, d)]


CORE_COLS = ['dark2', 'dark', 'dark2', 'dark2', 'dark2', 'dark', 'dark2', 'dark2']


def ring_on_plane(xz, y, O, plane=None, axis=(0, 1, 0)):
    """Cross-section points at height y (model space); optionally slid along the axis onto a mitre plane (p, n)."""
    pts = np.array([[O[0] + x, y, O[2] + z] for x, z in xz], float)
    if plane is not None:
        p, n = plane
        d = np.asarray(axis, float)
        t = -((pts - p) @ n) / (n @ d)
        pts = pts + np.outer(t, d)
    return pts


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------ the bow

SEG_LEN = 3.3
SEG_ANG = [17, 11, 8, 6]          # incremental bend of each limb segment (deg)
TIP_ANG = -6
GRIP_HALF = 2.5
FIN = [(3.4, 2.2), (4.2, 2.8), (4.0, 2.5), (3.2, 2.0)]   # (long fin, short fin) per segment
BOW_SCALE = 0.72                    # whole bow size (1.0 = the first draft, ~42 px tall)
PULL = 4.5                          # string pull at full draw (px)
CORE_W = [0.5, 0.465, 0.43, 0.395, 0.36]    # core half width at the joints (grip end .. tip)
CORE_D = [0.6, 0.55, 0.5, 0.45, 0.4]        # core half depth at the joints


def bow_spec(root_name='scifi_bow', root_origin=HAND, binding=''):
    """All bow parts as meshes, each part in its own group. Coordinates relative to the grip at root_origin."""
    S = Spec()
    O = np.array(root_origin, float)
    P = lambda x, y, z: list(O + np.array([x, y, z], float))
    root = S.g(root_name, None, O, binding=binding)
    body = S.g('bow_body', root, O)

    # ---------------- grip
    grip = S.g('grip', body, P(0, 0, 0))
    gpt = lambda u, v, x: O + np.array([x, u, -v])
    up_flow = rot_matrix(SEG_ANG[0], 0, 0) @ np.array([0, 1.0, 0])
    dn_flow = rot_matrix(-SEG_ANG[0], 0, 0) @ np.array([0, -1.0, 0])
    pl_up = (O + [0, GRIP_HALF, 0], unit(np.array([0, 1.0, 0]) + up_flow))
    pl_dn = (O + [0, -GRIP_HALF, 0], unit(np.array([0, -1.0, 0]) + dn_flow))
    rings = [ring_on_plane(oct_ring(CORE_W[0], CORE_D[0]), O[1] - GRIP_HALF, O, pl_dn),
             ring_on_plane(oct_ring(0.6, 0.74), O[1] - 1.5, O),
             ring_on_plane(oct_ring(0.6, 0.74), O[1] + 1.5, O),
             ring_on_plane(oct_ring(CORE_W[0], CORE_D[0]), O[1] + GRIP_HALF, O, pl_up)]
    S.m(grip, 'grip_core', tube(rings, CORE_COLS, 'dark2'))
    sleeve = [ring_on_plane(oct_ring(0.7, 0.84), O[1] + y, O) for y in (-1.25, 1.25)]
    S.m(grip, 'grip_wrap', tube(sleeve, ['dark2', 'dark', 'dark2', 'dark2', 'dark2', 'dark', 'dark2', 'grey'], 'dark2'))
    for k, (y0, y1) in enumerate(((-1.5, -1.18), (1.18, 1.5))):
        band = [ring_on_plane(oct_ring(0.74, 0.88), O[1] + y, O) for y in (y0, y1)]
        S.m(grip, f'grip_band_{k + 1}', tube(band, ['navy'] * 8, 'navy'))
    gp = S.g('grip_plate', grip, P(0, 0, -1))
    shield = [(-2.0, 0.45), (2.0, 0.45), (2.7, 1.1), (1.3, 1.95), (-1.3, 1.95), (-2.7, 1.1)]
    S.m(gp, 'grip_plate', loft(shield, [(-0.56, 0.16), (-0.42, 0), (0.42, 0), (0.56, 0.16)], gpt, 'white', 'white2'))
    block = [(-1.0, 1.55), (1.0, 1.55), (1.35, 2.05), (0.8, 2.6), (-0.8, 2.6), (-1.35, 2.05)]
    S.m(gp, 'grip_block', loft(block, [(-0.64, 0.1), (-0.54, 0), (0.54, 0), (0.64, 0.1)], gpt, 'blue', 'navy'))
    gl = S.g('grip_light', gp, P(0, 0, -1.9))
    S.m(gl, 'grip_light', loft([(-0.55, 2.08), (0, 1.8), (0.55, 2.08), (0, 2.36)], [(-0.68, 0), (0.68, 0)], gpt, 'cyan', 'cyan'))

    tips = {}
    for side, sgn in (('up', 1), ('dn', -1)):
        limb = S.g(f'limb_{side}', body, P(0, sgn * GRIP_HALF, 0))
        parent = limb
        y = GRIP_HALF
        d = np.array([0, sgn, 0], float)
        for i in range(4):
            L = SEG_LEN
            ys = y
            y0, y1 = sgn * y, sgn * (y + L)
            seg = S.g(f'seg_{side}_{i + 1}', parent, P(0, y0, 0), (sgn * SEG_ANG[i], 0, 0))
            spt = lambda u, v, x, ys=ys, sgn=sgn: O + np.array([x, sgn * (ys + u), -v])
            # core: one tapered piece, mitred against the parts before and after it
            R_prev = rot_matrix(sgn * SEG_ANG[i], 0, 0)
            R_next = rot_matrix(sgn * (SEG_ANG[i + 1] if i < 3 else TIP_ANG), 0, 0)
            pl0 = (O + [0, y0, 0], unit(R_prev.T @ d + d))
            pl1 = (O + [0, y1, 0], unit(d + R_next @ d))
            rings = [ring_on_plane(oct_ring(CORE_W[i], CORE_D[i]), O[1] + y0, O, pl0, d),
                     ring_on_plane(oct_ring(CORE_W[i + 1], CORE_D[i + 1]), O[1] + y1, O, pl1, d)]
            S.m(seg, 'core', tube(rings, CORE_COLS, 'dark2'))
            # light line along the string side of the core
            xh = max(CORE_W[i], CORE_W[i + 1]) + 0.035
            de = CORE_D[i + 1]
            S.m(seg, 'stripe', loft([(0.35, -0.55 * de), (L - 0.35, -0.55 * de), (L - 0.35, -0.14 * de), (0.35, -0.14 * de)],
                                    [(-xh, 0), (xh, 0)], spt, 'blue', 'blue'))
            if i in (1, 2):
                S.m(seg, 'stripe_light', loft([(0.4 * L, -0.5 * de), (0.62 * L, -0.5 * de), (0.62 * L, -0.19 * de), (0.4 * L, -0.19 * de)],
                                              [(-xh - 0.03, 0), (xh + 0.03, 0)], spt, 'cyan', 'cyan'))
            # armour plate on the belly side (odd/even plates differ in thickness: no flicker where they overlap)
            vi = CORE_D[i + 1] - 0.12
            ph = 0.52 if i % 2 == 0 else 0.46
            pl = S.g(f'plate_{side}_{i + 1}', seg, P(0, (y0 + y1) / 2, -0.6))
            pent = [(0.15, vi), (L + 0.05, vi), (L + 0.6, vi + 0.55), (0.62 * L, vi + 1.4), (-0.15, vi + 1.0)]
            S.m(pl, 'plate', loft(pent, [(-ph, 0.16), (-ph + 0.12, 0), (ph - 0.12, 0), (ph, 0.16)], spt, 'white', 'white2'))
            if i in (0, 2):
                acc = [(0.62 * L, vi + 0.5), (0.8 * L, vi + 0.5), (0.86 * L, vi + 0.75), (0.68 * L, vi + 0.75)]
                S.m(pl, 'accent', loft(acc, [(-ph - 0.06, 0.05), (-ph - 0.01, 0), (ph + 0.01, 0), (ph + 0.06, 0.05)], spt, 'blue', 'navy'))
            else:
                dash = [(0.62 * L, vi + 0.3), (0.85 * L, vi + 0.3), (0.85 * L, vi + 0.42), (0.62 * L, vi + 0.42)]
                S.m(pl, 'dash', loft(dash, [(-ph - 0.05, 0), (ph + 0.05, 0)], spt, 'navy', 'navy'))
            # two swept blades, pointing outward and toward the tip
            lf, sf = FIN[i]
            la = lf * 1.45
            ka = kite((0.4 * L, vi + 0.9), 15, la, 0.3, 0.5, 0.55)
            fa = S.g(f'fin_{side}_{i + 1}a', pl, list(spt(0.4 * L, vi + 0.9, 0)))
            fh = 0.17 if i % 2 == 0 else 0.2      # neighbours differ: no flicker where blades overlap
            S.m(fa, 'fin', loft(ka, [(-fh, 0.1), (0, 0), (fh, 0.1)], spt, 'white', 'white2'))
            B, e = np.array(ka[0]), (np.array(ka[2]) - np.array(ka[0])) / la
            nl = np.array([-e[1], e[0]])
            q0, q1 = B + e * 0.42 * la + nl * 0.08, B + e * 0.66 * la + nl * 0.02
            S.m(fa, 'fin_mark', loft([q0 - nl * 0.07, q1 - nl * 0.07, q1 + nl * 0.07, q0 + nl * 0.07],
                                     [(-fh - 0.04, 0), (fh + 0.04, 0)], spt, 'navy', 'navy'))
            kb = kite((0.08 * L, vi + 0.8), 29, sf * 1.55, 0.32, 0.42, 0.5)
            fb = S.g(f'fin_{side}_{i + 1}b', pl, list(spt(0.08 * L, vi + 0.8, 0)))
            gh = 0.13 if i % 2 == 0 else 0.15
            S.m(fb, 'fin', loft(kb, [(-gh, 0.08), (0, 0), (gh, 0.08)], spt, 'white2', 'white2'))
            # triangle light on the plate, pointing to the tip
            uc, vc = 0.42 * L, vi + 0.5
            li = S.g(f'light_{side}_{i + 1}', pl, list(spt(uc, vc, 0)))
            S.m(li, 'light', loft([(uc - 0.32, vc - 0.28), (uc + 0.4, vc), (uc - 0.32, vc + 0.28)],
                                  [(-ph - 0.05, 0), (ph + 0.05, 0)], spt, 'cyan', 'cyan'))
            parent = seg
            y += L
        yT = sgn * y
        tpt = lambda u, v, x, ys=y, sgn=sgn: O + np.array([x, sgn * (ys + u), -v])
        tip = S.g(f'tip_{side}', parent, P(0, yT, 0), (sgn * TIP_ANG, 0, 0))
        R_tip = rot_matrix(sgn * TIP_ANG, 0, 0)
        plT = (O + [0, yT, 0], unit(R_tip.T @ d + d))
        stub = [ring_on_plane(oct_ring(CORE_W[4], CORE_D[4]), O[1] + yT, O, plT, d),
                ring_on_plane(oct_ring(0.3, 0.32), O[1] + yT + sgn * 0.9, O)]
        S.m(tip, 'core_end', tube(stub, CORE_COLS, 'dark2'))
        nock = [(-0.1, -0.95), (1.15, -0.95), (1.45, -0.55), (1.45, 0.4), (1.05, 0.7), (-0.1, 0.7)]
        S.m(tip, 'nock', loft(nock, [(-0.58, 0.1), (-0.48, 0), (0.48, 0), (0.58, 0.1)], tpt, 'blue', 'navy'))
        kt = kite((-0.2, 0.55), 30, 4.4, 0.3, 0.55, 0.4)
        tb = S.g(f'tip_blade_{side}', tip, list(tpt(-0.2, 0.55, 0)))
        S.m(tb, 'blade', loft(kt, [(-0.3, 0.14), (0, 0), (0.3, 0.14)], tpt, 'white', 'white2'))
        kc = kite((0.8, 0.7), 22, 8.6, 0.24, 0.72, 0.5)
        cr = S.g(f'crystal_{side}', tip, list(tpt(0.8, 0.7, 0)))
        S.m(cr, 'crystal', loft(kc, [(-0.24, 0.18), (0, 0), (0.24, 0.18)], tpt, 'crystal', 'crystal2'))
        tips[side] = (tip, P(0, yT + sgn * 0.65, 0.2))   # nock point in tip-local rest space

    # shrink everything about the grip
    for g in S.groups:
        g['origin'] = list(O + (np.array(g['origin']) - O) * BOW_SCALE)
    for m in S.meshes:
        m['origin'] = list(O + (np.array(m['origin']) - O) * BOW_SCALE)
        m['verts'] = O + (m['verts'] - O) * BOW_SCALE
    for k in tips:
        tips[k] = (tips[k][0], list(O + (np.array(tips[k][1]) - O) * BOW_SCALE))

    # where the nock points really are (after the limb bends) -> straight string halves
    W = world_transforms(S)
    nu = W[tips['up'][0]](np.array(tips['up'][1]))
    nd = W[tips['dn'][0]](np.array(tips['dn'][1]))
    Z = (nu[2] + nd[2]) / 2
    mid = np.array([O[0], (nu[1] + nd[1]) / 2, Z])
    st = S.g('string', root, mid)
    diamond = [(0.13, 0), (0, 0.13), (-0.13, 0), (0, -0.13)]
    so = np.array([O[0], 0, Z])
    su = S.g('string_up', st, [O[0], nu[1], Z])
    S.m(su, 'string', tube([ring_on_plane(diamond, mid[1], so), ring_on_plane(diamond, nu[1], so)], ['string'] * 4, 'string'))
    sd = S.g('string_dn', st, [O[0], nd[1], Z])
    S.m(sd, 'string', tube([ring_on_plane(diamond, nd[1], so), ring_on_plane(diamond, mid[1], so)], ['string'] * 4, 'string'))
    # the nocked energy bolt (shown while drawing): hexagonal core + pointed head + glow sheath, pointing to -z
    nb = S.g('nock_bolt', root, mid)
    hexr = lambda r: [(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    zr = lambda xy, z: np.array([[O[0] + x, mid[1] + y, z] for x, y in xy])
    S.m(nb, 'bolt_core', tube([zr(hexr(0.2), Z + 0.3), zr(hexr(0.2), Z - 9.3)], ['bolt'] * 6, 'bolt'))
    head = np.concatenate([zr(hexr(0.3), Z - 8.9), zr(hexr(0.46), Z - 9.5), [[O[0], mid[1], Z - 11.2]]])
    hf = [((k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k), 'bolt') for k in range(6)]
    hf += [((6 + k, 6 + (k + 1) % 6, 12), 'bolt2') for k in range(6)] + [(p, 'bolt') for p in fan(6)]
    S.m(nb, 'bolt_head', finish(head, hf))
    S.m(nb, 'bolt_glow', tube([zr(hexr(0.42), Z - 1.0), zr(hexr(0.42), Z - 8.6)], ['bolt2'] * 6, 'bolt2'))
    S.meta = {'string_z': Z - O[2], 'string_half': nu[1] - mid[1], 'mid': list(mid)}
    return S


# ------------------------------------------------------------------ transforms / preview

def world_transforms(S, rot=None, pos=None, scale=None):
    """{group: f(p)} in Blockbench space (p may be one point or an (n,3) array). rot/pos/scale = animation values per
    group (BEDROCK values, as in the game files: rotation added to the rest rotation as Bedrock Euler, position (-x, y, z)
    in Blockbench)."""
    rot, pos, scale = rot or {}, pos or {}, scale or {}
    by = {g['name']: g for g in S.groups}
    cache = {}

    def f_of(name):
        if name in cache:
            return cache[name]
        g = by[name]
        o = np.array(g['origin'])
        r_bb = np.array(g['rot'])
        if name in rot:
            a = rot[name]
            r_bb = r_bb + np.array([-a[0], -a[1], a[2]])
        R = rot_matrix(*r_bb)
        q = pos.get(name)
        off = np.array([-q[0], q[1], q[2]]) if q is not None else np.zeros(3)
        s = np.array(scale.get(name, [1, 1, 1]), float)
        parent = f_of(g['parent']) if g['parent'] else (lambda p: p)

        def f(p, o=o, R=R, off=off, s=s, parent=parent):
            return parent(((p - o) * s) @ R.T + o + off)
        cache[name] = f
        return f
    for g in S.groups:
        f_of(g['name'])
    return cache


FACES = {  # name: (axis, side, corner order)
    'north': lambda f, t: [(f[0], f[1], f[2]), (t[0], f[1], f[2]), (t[0], t[1], f[2]), (f[0], t[1], f[2])],
    'south': lambda f, t: [(f[0], f[1], t[2]), (t[0], f[1], t[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    'east': lambda f, t: [(t[0], f[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (t[0], f[1], t[2])],
    'west': lambda f, t: [(f[0], f[1], f[2]), (f[0], t[1], f[2]), (f[0], t[1], t[2]), (f[0], f[1], t[2])],
    'up': lambda f, t: [(f[0], t[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    'down': lambda f, t: [(f[0], f[1], f[2]), (t[0], f[1], f[2]), (t[0], f[1], t[2]), (f[0], f[1], t[2])],
}


def face_color(cube_color, face):
    k = cube_color
    if face not in ('east', 'west') and k in SHADE:
        k = SHADE[k]
    return k


def polys(S, W, extra=None, hidden=()):
    """[(points (n,3), rgba)] for the cubes and mesh faces of a Spec, posed by W."""
    out = []
    for c in S.cubes:
        if c['group'] in hidden:
            continue
        f = np.array(c['from']) - c['inflate']
        t = np.array(c['to']) + c['inflate']
        for fn, corners in FACES.items():
            pts = np.array([W[c['group']](np.array(p)) for p in corners(f, t)])
            out.append((pts, COLORS[face_color(c['color'], fn)]))
    for m in S.meshes:
        if m['group'] in hidden:
            continue
        Pw = W[m['group']](m['verts'])
        for idx, col in m['faces']:
            out.append((Pw[list(idx)], COLORS[col] if isinstance(col, str) else col))
    return out + (extra or [])


LIGHT = np.array([-0.35, 0.55, 0.76]) / np.linalg.norm([-0.35, 0.55, 0.76])


def shade(rgba, n_cam):
    """flat shading for previews; glow colours (alpha < 255) stay bright."""
    if rgba[3] < 255:
        return tuple(int(v) for v in rgba[:3])
    ln = np.linalg.norm(n_cam)
    k = 0.7 + 0.3 * abs(n_cam @ LIGHT) / ln if ln > 1e-12 else 0.85
    return tuple(int(min(255, v * k)) for v in rgba[:3])


def raster(items, size, bg, ss=2):
    """Z-buffered fill of convex polygons. items: [(xy (n,2) pixels, depth (n,) larger = nearer, rgb)]."""
    W, H = size[0] * ss, size[1] * ss
    C = len(bg)
    img = np.empty((H, W, C), np.float32)
    img[:] = bg
    zb = np.full((H, W), -np.inf, np.float32)
    for xy, z, col in items:
        xy = np.asarray(xy, float) * ss
        z = np.asarray(z, float)
        colv = np.array(list(col[:3]) + ([255] if C == 4 else []), np.float32)
        for k in range(1, len(xy) - 1):
            X, Y, Z = xy[[0, k, k + 1], 0], xy[[0, k, k + 1], 1], z[[0, k, k + 1]]
            x0, x1 = max(int(math.floor(X.min())), 0), min(int(math.ceil(X.max())), W - 1)
            y0, y1 = max(int(math.floor(Y.min())), 0), min(int(math.ceil(Y.max())), H - 1)
            if x0 > x1 or y0 > y1:
                continue
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den
            w1 = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            zz = w0 * Z[0] + w1 * Z[1] + w2 * Z[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            ok = inside & (zz > sub)
            sub[ok] = zz[ok]
            img[y0:y1 + 1, x0:x1 + 1][ok] = colv
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA' if C == 4 else 'RGB')
    if ss == 1:
        return im
    if C == 4:   # premultiplied, so see-through edges do not pick up the background colour
        return im.convert('RGBa').resize(tuple(size), Image.Resampling.LANCZOS).convert('RGBA')
    return im.resize(tuple(size), Image.Resampling.LANCZOS)


def render(polys_, view, size=(600, 600), bg=(245, 247, 250), scale=None, center=None, light=True):
    """Orthographic render. view: 3x3 (rows = screen x, screen y(up), depth toward viewer)."""
    V = np.array(view, float)
    P = [(pts @ V.T, col) for pts, col in polys_]
    if not P:
        return Image.new('RGBA' if len(bg) == 4 else 'RGB', size, bg)
    allp = np.concatenate([p for p, _ in P])
    lo, hi = allp.min(0), allp.max(0)
    W, H = size
    if scale is None:
        scale = 0.9 * min(W / max(hi[0] - lo[0], 1e-6), H / max(hi[1] - lo[1], 1e-6))
    if center is None:
        center = (lo + hi) / 2
    items = []
    for pts, col in P:
        rgb = shade(col, newell(pts)) if light else col[:3]
        xy = np.stack([(pts[:, 0] - center[0]) * scale + W / 2, H / 2 - (pts[:, 1] - center[1]) * scale], 1)
        items.append((xy, pts[:, 2], rgb))
    return raster(items, size, bg)


VIEW_SIDE = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]        # looking from -x toward +x (string on the right)
VIEW_SIDE_R = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
VIEW_FRONT = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]      # looking at the player's face (player faces -z)
VIEW_34 = None


def view_yaw(yaw_deg, pitch_deg=10):
    """A camera orbiting the model: yaw 0 = in front of a player (looking toward +z)."""
    R = rot_matrix(0, yaw_deg, 0)
    base = np.array(VIEW_FRONT, float)
    V = base @ R.T
    Rp = rot_matrix(pitch_deg, 0, 0)
    return Rp @ V


# ------------------------------------------------------------------ Blockbench file

def uid():
    h = ''.join(random.choice('0123456789abcdef') for _ in range(32))
    return f'{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}'


def bb_group(g):
    return {'name': g['name'], 'uuid': uid(), 'export': True, 'locked': False, 'scope': 0, 'selected': False,
            'visibility': True, 'origin': [round(x, 4) for x in g['origin']], 'rotation': [round(x, 4) for x in g['rot']],
            'bedrock_binding': g.get('binding', ''), 'color': 0, 'children': [], 'reset': False, 'shade': True,
            'mirror_uv': False, 'autouv': 0, 'isOpen': True, 'primary_selected': False}


def bb_cube(c, tex_index, uv_for):
    faces = {}
    for fn in FACES:
        faces[fn] = {'uv': list(uv_for(c, fn)), 'texture': tex_index}
    return {'name': c['name'], 'box_uv': False, 'render_order': 'default', 'locked': False, 'export': True, 'scope': 0,
            'allow_mirror_modeling': True, 'autouv': 0, 'color': 0, 'origin': [round(x, 4) for x in c.get('pivot', c['from'])],
            'rotation': [0, 0, 0], 'type': 'cube', 'uuid': uid(), 'inflate': c['inflate'],
            'from': [round(x, 4) for x in c['from']], 'to': [round(x, 4) for x in c['to']], 'faces': faces}


def bb_mesh(m, tex_index, uv_off=0):
    """A Blockbench mesh element (rotation 0, vertices relative to origin); every face takes its colour swatch."""
    o = np.array(m['origin'], float)
    vk = [f'v{i}' for i in range(len(m['verts']))]
    verts = {k: [round(float(x), 4) for x in (p - o)] for k, p in zip(vk, m['verts'])}
    faces = {}
    for fi, (idx, col) in enumerate(m['faces']):
        u1, v1, u2, v2 = swatch_uv(col)
        corners = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]
        faces[f'f{fi}'] = {'uv': {vk[i]: [corners[j][0] + uv_off, corners[j][1] + uv_off] for j, i in enumerate(idx)},
                           'vertices': [vk[i] for i in idx], 'texture': tex_index}
    return {'name': m['name'], 'color': 0, 'origin': [round(float(x), 4) for x in o], 'rotation': [0, 0, 0],
            'export': True, 'shading': 'flat', 'scope': 0, 'visibility': True, 'locked': False, 'render_order': 'default',
            'allow_mirror_modeling': True, 'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': uid()}


def atlas_uv(c, fn):
    u1, v1, u2, v2 = swatch_uv(face_color(c['color'], fn))
    if fn in ('up', 'down'):
        return [u2, v2, u1, v1]
    return [u1, v1, u2, v2]


def tex_entry(name, png, w, h, tid):
    return {'name': name, 'path': '', 'folder': '', 'namespace': '', 'id': str(tid), 'group': '', 'scope': 0,
            'width': w, 'height': h, 'uv_width': w, 'uv_height': h, 'particle': False, 'use_as_default': False,
            'layers_enabled': False, 'sync_to_project': '', 'file_format': 'png', 'render_mode': 'default',
            'render_sides': 'auto', 'wrap_mode': 'limited', 'pbr_channel': 'color', 'fps': 7, 'force_translucent': False,
            'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False,
            'is_texture_slot': False, 'slot_textures': [], 'visible': True, 'internal': True, 'saved': False, 'uuid': uid(),
            'source': 'data:image/png;base64,' + base64.b64encode(png).decode()}


def bb_value(channel, v):
    """Bedrock animation value -> Blockbench keyframe value (rotation -x,-y,z; position -x,y,z)."""
    if channel == 'rotation':
        return [-v[0], -v[1], v[2]]
    if channel == 'position':
        return [-v[0], v[1], v[2]]
    return list(v)


def write_bbmodel(path, name, specs, textures, animations, mode='entity'):
    """specs: list of (Spec, tex_index, uv_for[, mesh uv offset]). textures: list of (name, png, w, h).
    animations: {name: {'loop': 'loop'|'once'|'hold', 'length': s, 'keys': {group: {channel: {time: Bedrock xyz}}}}}"""
    groups, elements, by_name, outliner = {}, [], {}, []
    for entry in specs:
        S, tex_index, uv_for = entry[:3]
        uv_off = entry[3] if len(entry) > 3 else 0
        for g in S.groups:
            bg = bb_group(g)
            groups[g['name']] = bg
            node = {'uuid': bg['uuid'], 'isOpen': True, 'children': []}
            by_name[g['name']] = node
            if g['parent']:
                by_name[g['parent']]['children'].append(node)
            else:
                outliner.append(node)
        for c in S.cubes:
            e = bb_cube(c, tex_index, uv_for)
            elements.append(e)
            by_name[c['group']]['children'].append(e['uuid'])
        for m in S.meshes:
            e = bb_mesh(m, tex_index, uv_off)
            elements.append(e)
            by_name[m['group']]['children'].append(e['uuid'])
    anims = []
    for aname, a in animations.items():
        animators = {}
        for b, chans in a['keys'].items():
            if b not in groups:
                print(f'  (animation {aname}: no group {b}, keys dropped)')
                continue
            an = animators.setdefault(groups[b]['uuid'], {'name': b, 'type': 'bone', 'rotation_global': False,
                                                         'quaternion_interpolation': False, 'keyframes': []})
            for ch, frames in chans.items():
                for t, v in sorted(frames.items()):
                    interp = 'linear'
                    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
                        v, interp = v
                    v = bb_value(ch, v)
                    an['keyframes'].append({'channel': ch, 'data_points': [{'x': str(round(v[0], 4)), 'y': str(round(v[1], 4)), 'z': str(round(v[2], 4))}],
                                            'uuid': uid(), 'time': t, 'color': -1, 'interpolation': interp})
        anims.append({'uuid': uid(), 'name': aname, 'loop': a['loop'], 'override': False, 'length': a['length'],
                      'snapping': 20, 'selected': False, 'saved': True, 'path': '', 'anim_time_update': '',
                      'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})
    tex = [tex_entry(n, png, w, h, i) for i, (n, png, w, h) in enumerate(textures)]
    model = {'meta': {'format_version': '4.10', 'model_format': 'bedrock', 'box_uv': False},
             'name': name, 'model_identifier': name, 'visible_box': [4, 4, 1.5],
             'variable_placeholders': '', 'variable_placeholder_buttons': [], 'bedrock_animation_mode': mode,
             'timeline_setups': [], 'unhandled_root_fields': {},
             'resolution': {'width': textures[0][2], 'height': textures[0][3]},
             'elements': elements, 'groups': list(groups.values()), 'outliner': outliner, 'textures': tex,
             'animations': anims, 'animation_variable_placeholders': ''}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(model, f, ensure_ascii=False, indent=1)


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def sorted_quad(keys, V):
    """Blockbench MeshFace.getSortedVertices (the corner order Blockbench draws a 4-corner face with)."""
    if len(keys) < 4:
        return list(keys)

    def test(a, o, r, s):
        a, o, r, s = (np.asarray(x, float) for x in (a, o, r, s))
        d = o - a
        t = np.dot(r - a, d) / max(np.dot(d, d), 1e-12)
        normal = a + d * t - r
        return np.dot(normal, s - o) > 0

    n = keys
    if test(V[n[1]], V[n[2]], V[n[0]], V[n[3]]):
        return [n[2], n[0], n[1], n[3]]
    if test(V[n[0]], V[n[1]], V[n[2]], V[n[3]]):
        return [n[0], n[2], n[1], n[3]]
    return list(n)


def read_bbmodel(path):
    """-> {'groups', 'cubes' (face uvs + texture index), 'meshes' (model-space vertices, faces [(idx, uvs, texture)]),
    'textures', 'animations', 'resolution'}.
    Animations come back as BEDROCK values: {name: {'loop', 'length', 'keys': {group: {channel: [(t, xyz, interp)]}}}}"""
    m = json.load(open(path, encoding='utf-8'))
    gby = {g['uuid']: g for g in m.get('groups', [])}
    eby = {e['uuid']: e for e in m.get('elements', [])}
    groups, cubes, meshes = [], [], []

    def walk(children, parent):
        for ch in children:
            if isinstance(ch, str):
                e = eby.get(ch)
                if not e or e.get('export', True) is False or not parent:
                    continue
                if e.get('type', 'cube') == 'cube':
                    cubes.append({'group': parent, 'name': e['name'], 'from': e['from'], 'to': e['to'],
                                  'inflate': e.get('inflate', 0) or 0, 'origin': e.get('origin', [0, 0, 0]),
                                  'rotation': e.get('rotation', [0, 0, 0]), 'faces': e['faces']})
                elif e.get('type') == 'mesh':
                    o = np.array(e.get('origin', [0, 0, 0]), float)
                    R = mesh_rot_matrix(*e.get('rotation', [0, 0, 0]))
                    keys = list(e['vertices'])
                    loc = {k: np.array(v, float) for k, v in e['vertices'].items()}
                    ki = {k: i for i, k in enumerate(keys)}
                    V = np.array([R @ loc[k] + o for k in keys]) if keys else np.zeros((0, 3))
                    faces = []
                    for fd in e.get('faces', {}).values():
                        if fd.get('texture', 0) is None or fd.get('texture', 0) is False:
                            continue
                        ks = sorted_quad(fd['vertices'], loc)
                        if len(ks) < 3:
                            continue
                        faces.append(([ki[k] for k in ks], [list(fd['uv'].get(k, [0, 0])) for k in ks], fd.get('texture', 0)))
                    meshes.append({'group': parent, 'name': e['name'], 'origin': list(o), 'verts': V, 'faces': faces})
                continue
            g = gby.get(ch['uuid'], ch)
            if g.get('export', True) is False:
                continue
            groups.append({'name': g['name'], 'parent': parent, 'origin': g.get('origin', [0, 0, 0]),
                           'rot': g.get('rotation', [0, 0, 0]), 'binding': (g.get('bedrock_binding') or '').strip()})
            walk(ch.get('children', []), g['name'])
    walk(m['outliner'], None)
    anims = {}
    for a in m.get('animations', []):
        keys = {}
        for an in a.get('animators', {}).values():
            if an.get('type', 'bone') != 'bone':
                continue
            for k in an.get('keyframes', []):
                dp = k['data_points'][0]
                v = [_num(dp.get(ax, 0)) for ax in 'xyz']
                ch = k['channel']
                if ch == 'rotation':
                    v = [-v[0], -v[1], v[2]]
                elif ch == 'position':
                    v = [-v[0], v[1], v[2]]
                keys.setdefault(an['name'], {}).setdefault(ch, []).append((round(float(k['time']), 4), v, k.get('interpolation', 'linear')))
        for b in keys.values():
            for ch in b:
                b[ch].sort(key=lambda x: x[0])
        anims[a['name']] = {'loop': a.get('loop', 'once'), 'length': float(a.get('length', 0) or 0), 'keys': keys}
    return {'groups': groups, 'cubes': cubes, 'meshes': meshes, 'textures': m.get('textures', []), 'animations': anims,
            'resolution': m.get('resolution', {})}


def anims_for_write(read_anims):
    """read_bbmodel animations -> write_bbmodel animations (same values, interpolation kept)."""
    out = {}
    for name, a in read_anims.items():
        keys = {}
        for b, chans in a['keys'].items():
            for ch, ks in chans.items():
                keys.setdefault(b, {})[ch] = {t: (v, interp) for t, v, interp in ks}
        out[name] = {'loop': a['loop'], 'length': a['length'], 'keys': keys}
    return out


def spec_from_read(r):
    """A Spec (groups + cubes + meshes with colours guessed from uv) from read_bbmodel output, for previews."""
    S = Spec()
    S.groups = [dict(g) for g in r['groups']]
    for c in r['cubes']:
        uv = c['faces'].get('east', c['faces'].get('north'))['uv']
        col = colour_at(min(uv[0], uv[2]), min(uv[1], uv[3]))
        col = next((k for k, s in SHADE.items() if s == col), col)
        S.cubes.append({'group': c['group'], 'name': c['name'], 'from': c['from'], 'to': c['to'], 'color': col,
                        'inflate': c['inflate']})
    for m in r.get('meshes', []):
        faces = []
        for idx, uvs, _t in m['faces']:
            u, v = np.mean(np.array(uvs, float), 0)
            faces.append((tuple(idx), colour_at(u, v)))
        S.meshes.append({'group': m['group'], 'name': m['name'], 'origin': m['origin'], 'verts': np.array(m['verts'], float),
                         'faces': faces})
    return S


def r4(v):
    return [round(float(x), 4) + 0.0 for x in v]


def poly_mesh(meshes, tw, th):
    """Bedrock poly_mesh of one bone (Meshy rules): x mirrored, flat normal per face, normalized uvs (v flipped),
    triangles padded to quads."""
    pm = {'normalized_uvs': True, 'positions': [], 'normals': [], 'uvs': [], 'polys': []}
    tables = {'positions': {}, 'normals': {}, 'uvs': {}}

    def index(table, value):
        key = tuple(value)
        t = tables[table]
        if key not in t:
            t[key] = len(pm[table])
            pm[table].append(list(value))
        return t[key]
    for m in meshes:
        V = np.asarray(m['verts'], float)
        for idx, uvs, _t in m['faces']:
            n = newell(V[idx])
            ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-12 else np.array([0.0, 1.0, 0.0])
            ni = index('normals', r4([-n[0], n[1], n[2]]))
            poly = []
            for k, (u, v) in zip(idx, uvs):
                p = V[k]
                pi = index('positions', r4([-p[0], p[1], p[2]]))
                ui = index('uvs', [round(u / tw, 6) + 0.0, round((th - v) / th, 6) + 0.0])
                poly.append([pi, ni, ui])
            while len(poly) < 4:
                poly.append(poly[0])
            pm['polys'].append(poly)
    return pm


def bedrock_bones(r, uv_size=None, rename_root=None):
    """read_bbmodel output -> Bedrock geometry bones (cubes = Blockbench's own export rules, meshes = poly_mesh)."""
    bones = []
    cubes_by, meshes_by = {}, {}
    for c in r['cubes']:
        cubes_by.setdefault(c['group'], []).append(c)
    for m in r.get('meshes', []):
        meshes_by.setdefault(m['group'], []).append(m)
    res = r.get('resolution') or {}
    tw, th = uv_size or (res.get('width', ATLAS), res.get('height', ATLAS))
    for g in r['groups']:
        o = g['origin']
        b = {'name': g['name']}
        if g['parent']:
            b['parent'] = g['parent']
        b['pivot'] = r4([-o[0], o[1], o[2]])
        rr = g['rot']
        if any(abs(x) > 1e-6 for x in rr):
            b['rotation'] = r4([-rr[0], -rr[1], rr[2]])
        if g.get('binding'):
            bind = g['binding']
            b['binding'] = f"'{bind}'" if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', bind) else bind
        cl = []
        for c in cubes_by.get(g['name'], []):
            f, t = c['from'], c['to']
            cube = {'origin': [round(-t[0], 4), round(f[1], 4), round(f[2], 4)],
                    'size': [round(t[0] - f[0], 4), round(t[1] - f[1], 4), round(t[2] - f[2], 4)], 'uv': {}}
            if c['inflate']:
                cube['inflate'] = c['inflate']
            cr = c.get('rotation') or [0, 0, 0]
            if any(abs(x) > 1e-6 for x in cr):
                co = c['origin']
                cube['pivot'] = [round(-co[0], 4), round(co[1], 4), round(co[2], 4)]
                cube['rotation'] = [round(-cr[0], 4), round(-cr[1], 4), round(cr[2], 4)]
            for fn, fd in c['faces'].items():
                if fd.get('texture') is None:
                    continue
                a, bb_, cc, dd = fd['uv']
                if fn in ('up', 'down'):
                    cube['uv'][fn] = {'uv': [cc, dd], 'uv_size': [a - cc, bb_ - dd]}
                else:
                    cube['uv'][fn] = {'uv': [a, bb_], 'uv_size': [cc - a, dd - bb_]}
            cl.append(cube)
        if cl:
            b['cubes'] = cl
        ms = meshes_by.get(g['name'])
        if ms:
            b['poly_mesh'] = poly_mesh(ms, tw, th)
        bones.append(b)
    return bones

"""Blockbench (free model, meshes + cubes) -> polygons in Blockbench space, a software preview renderer,
and Bedrock geometry export that matches the Meshy plugin (poly_mesh) and Blockbench's own cube export."""
import base64, io, json, math
import numpy as np
from PIL import Image


def rot_matrix(rx, ry, rz):
    """Blockbench element/group rotation (degrees), applied X then Y then Z (Euler ZYX), like Meshy's rotatePoint."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def mesh_rot_matrix(rx, ry, rz):
    """Blockbench MESH rotation (degrees): Euler XYZ (matrix Rx Ry Rz), also in Bedrock-format projects.
    Found 6 Nov 2026: the user's violin/bow meshes turned on 3 axes only sit where Blockbench shows them with this order
    (with ZYX they were tilted in game). Groups/cubes in Bedrock projects stay ZYX (rot_matrix)."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


def sorted_quad(keys, V):
    """Blockbench MeshFace.getSortedVertices."""
    if len(keys) < 4:
        return list(keys)

    def test(a, o, r, s):
        a, o, r, s = (np.asarray(x, float) for x in (a, o, r, s))
        d = o - a
        t = np.dot(r - a, d) / max(np.dot(d, d), 1e-12)
        closest = a + d * t
        normal = closest - r
        return np.dot(normal, s - o) > 0

    n = keys
    if test(V[n[1]], V[n[2]], V[n[0]], V[n[3]]):
        return [n[2], n[0], n[1], n[3]]
    if test(V[n[0]], V[n[1]], V[n[2]], V[n[3]]):
        return [n[0], n[2], n[1], n[3]]
    return list(n)


def load(path):
    m = json.load(open(path, encoding='utf-8'))
    textures = []
    for t in m['textures']:
        data = base64.b64decode(t['source'].split(',', 1)[1])
        img = Image.open(io.BytesIO(data)).convert('RGBA')
        textures.append({'name': t['name'], 'image': img, 'png': data,
                         'uvw': t.get('uv_width') or m['resolution']['width'], 'uvh': t.get('uv_height') or m['resolution']['height']})
    elements = {e['uuid']: e for e in m['elements']}

    groups = []  # (path, element)

    def walk(children, path):
        for c in children:
            if isinstance(c, str):
                groups.append((tuple(path), elements[c]))
            else:
                walk(c.get('children', []), path + [c.get('name')])

    walk(m['outliner'], [])
    return m, textures, groups


CUBE_FACES = {
    'north': lambda f, t: [(t[0], t[1], f[2]), (f[0], t[1], f[2]), (f[0], f[1], f[2]), (t[0], f[1], f[2])],
    'south': lambda f, t: [(f[0], t[1], t[2]), (t[0], t[1], t[2]), (t[0], f[1], t[2]), (f[0], f[1], t[2])],
    'east': lambda f, t: [(t[0], t[1], t[2]), (t[0], t[1], f[2]), (t[0], f[1], f[2]), (t[0], f[1], t[2])],
    'west': lambda f, t: [(f[0], t[1], f[2]), (f[0], t[1], t[2]), (f[0], f[1], t[2]), (f[0], f[1], f[2])],
    'up': lambda f, t: [(f[0], t[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    'down': lambda f, t: [(f[0], f[1], t[2]), (t[0], f[1], t[2]), (t[0], f[1], f[2]), (f[0], f[1], f[2])],
}


def polygons(element):
    """[(points (n,3) in Blockbench space, uvs (n,2) texture pixels, texture index)] for one element."""
    out = []
    if element.get('type') == 'mesh':
        origin = np.array(element['origin'], float)
        R = mesh_rot_matrix(*element.get('rotation', [0, 0, 0]))
        V = {k: np.array(v, float) for k, v in element['vertices'].items()}
        for face in element['faces'].values():
            if face.get('texture') is None and 'texture' in face and face['texture'] is None:
                continue
            keys = sorted_quad(face['vertices'], V)
            pts = np.array([R @ V[k] + origin for k in keys])
            uvs = np.array([face['uv'][k] for k in keys], float)
            out.append((pts, uvs, face.get('texture', 0)))
    else:
        f = np.array(element['from'], float) - element.get('inflate', 0)
        t = np.array(element['to'], float) + element.get('inflate', 0)
        origin = np.array(element.get('origin', [0, 0, 0]), float)
        R = rot_matrix(*element.get('rotation', [0, 0, 0]))
        for name, corners in CUBE_FACES.items():
            face = element['faces'].get(name)
            if not face or face.get('texture') is None:
                continue
            x1, y1, x2, y2 = face['uv']
            uv = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            r = int(face.get('rotation', 0)) // 90
            uv = uv[-r:] + uv[:-r] if r else uv
            pts = np.array([R @ (np.array(p) - origin) + origin for p in corners(f, t)])
            out.append((pts, np.array(uv, float), face.get('texture', 0)))
    return out


def render(polys, textures, view, size=512, pad=0.06, light=(0.3, 0.5, -0.8), bg=(0, 0, 0, 0), fit=None):
    """Orthographic render. view: 3x3 matrix taking Blockbench space to camera space (x right, y up, z into screen)."""
    allp = np.concatenate([p for p, _, _ in polys]) @ view.T
    lo, hi = allp.min(0), allp.max(0)
    if fit is not None:
        lo, hi = fit
    span = max(hi[0] - lo[0], hi[1] - lo[1]) * (1 + 2 * pad)
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    scale = size / span
    img = np.zeros((size, size, 4), float)
    img[:] = np.array(bg, float)
    zbuf = np.full((size, size), np.inf)
    texarr = [np.asarray(t['image'], float) for t in textures]
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    for pts, uvs, ti in polys:
        tex = texarr[ti if isinstance(ti, int) and ti < len(texarr) else 0]
        th, tw = tex.shape[:2]
        tinfo = textures[ti if isinstance(ti, int) and ti < len(textures) else 0]
        sx, sy = tw / tinfo['uvw'], th / tinfo['uvh']
        cam = pts @ view.T
        n = np.cross(cam[1] - cam[0], cam[2] - cam[0])
        if np.linalg.norm(n) < 1e-12 and len(cam) > 3:
            n = np.cross(cam[2] - cam[0], cam[3] - cam[0])
        nn = np.linalg.norm(n)
        shade = 0.55 + 0.45 * abs(np.dot(n / nn, L)) if nn > 1e-12 else 0.8
        for tri in ([0, 1, 2], [0, 2, 3])[: (2 if len(pts) == 4 else 1)]:
            P = cam[tri]
            U = uvs[tri]
            X = (P[:, 0] - cx) * scale + size / 2
            Y = size / 2 - (P[:, 1] - cy) * scale
            x0, x1 = int(max(0, math.floor(X.min()))), int(min(size - 1, math.ceil(X.max())))
            y0, y1 = int(max(0, math.floor(Y.min()))), int(min(size - 1, math.ceil(Y.max())))
            if x0 > x1 or y0 > y1:
                continue
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den
            w1 = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            z = w0 * P[0, 2] + w1 * P[1, 2] + w2 * P[2, 2]
            u = (w0 * U[0, 0] + w1 * U[1, 0] + w2 * U[2, 0]) * sx
            v = (w0 * U[0, 1] + w1 * U[1, 1] + w2 * U[2, 1]) * sy
            ui = np.clip(u.astype(int), 0, tw - 1)
            vi = np.clip(v.astype(int), 0, th - 1)
            col = tex[vi, ui]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            ok = inside & (z < sub) & (col[..., 3] >= 128)
            sub[ok] = z[ok]
            pix = img[y0:y1 + 1, x0:x1 + 1]
            c = col.copy()
            c[..., :3] *= shade
            c[..., 3] = 255
            pix[ok] = c[ok]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')


def view_matrix(yaw=0, pitch=0):
    """Camera looking at the model's front (Blockbench north, -z side) by default; yaw/pitch in degrees."""
    a, b = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    # front view: viewer at -z looking +z; screen x = -x (Blockbench) so the model is not mirrored
    base = np.array([[-1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    return Rx @ Ry @ base

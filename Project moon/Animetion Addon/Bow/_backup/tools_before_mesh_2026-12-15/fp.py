"""First-person estimate (same camera model as H.R.T first_person.py, checked in game there):
camera at the eye (0, 25.92, 0) looking +z (Blockbench space), screen right = -x, vertical FOV 60, 16:9.
The game's first-person arm pose (Bedrock): rightArm rot (95,-45,115) pos (13.5,-10,12); rightItem pos (0,0,-1)."""
import math
import numpy as np
from PIL import Image, ImageDraw
import sbmodel as M, person as PS

CAM = np.array([0.0, 25.92, 0.0])
VFOV, ASPECT = 60.0, 16 / 9
FP_ROT = {'rightArm': [95, -45, 115]}
FP_POS = {'rightArm': [13.5, -10, 12], 'rightItem': [0, 0, -1]}


def item_frame():
    """rightItem world transform in first person: p -> A p + b."""
    S = PS.person_spec()
    W = M.world_transforms(S, FP_ROT, FP_POS)
    f = W['rightItem']
    b = f(np.zeros(3))
    A = np.stack([f(e) - b for e in np.eye(3)], 1)
    return A, b


def euler_zyx(R):
    """Blockbench Euler (degrees) of R = Rz.Ry.Rx; at gimbal lock (ry = +-90) rz is set to 0."""
    sy = max(-1.0, min(1.0, -R[2, 0]))
    ry = math.degrees(math.asin(sy))
    if abs(sy) > 0.9999:
        rz = 0.0
        rx = math.degrees(math.atan2(R[0, 1], R[1, 1])) if sy > 0 else math.degrees(math.atan2(-R[0, 1], R[1, 1]))
    else:
        rx = math.degrees(math.atan2(R[2, 1], R[2, 2]))
        rz = math.degrees(math.atan2(R[1, 0], R[0, 0]))
    return np.array([rx, ry, rz])


def frame(axis, string_dir):
    """Rotation taking bow-local y (long axis) -> axis, +z (string side) -> string_dir (orthogonalised)."""
    y = np.array(axis, float); y /= np.linalg.norm(y)
    z = np.array(string_dir, float); z -= y * (z @ y); z /= np.linalg.norm(z)
    x = np.cross(y, z)
    return np.stack([x, y, z], 1)


def solve(axis, string_dir, grip_world):
    """-> Bedrock animation rotation/position for the scifi_bow root (rest rotation 0, origin = item pivot)."""
    A, b = item_frame()
    Rw = frame(axis, string_dir)
    R = A.T @ Rw
    e = euler_zyx(R)                         # Blockbench Euler
    o = PS.ITEM_PIVOT
    off = A.T @ (np.array(grip_world) - b) - o
    rot = [round(-e[0], 2), round(-e[1], 2), round(e[2], 2)]
    pos = [round(-off[0], 2), round(off[1], 2), round(off[2], 2)]
    return rot, pos


def fp_image(bow_spec, rot, pos, scale=None, size=(640, 360), title=''):
    S = PS.combined(bow_spec)
    r = dict(FP_ROT); r.update(rot)
    p = dict(FP_POS); p.update(pos)
    W = M.world_transforms(S, r, p, scale)
    names = {b[0] for b in PS.BONES}
    hidden = [k for k, v in (scale or {}).items() if max(abs(x) for x in v) < 1e-6]
    tmp = M.Spec(); tmp.cubes = [c for c in S.cubes if c['group'] not in names and c['group'] not in hidden]
    arm = M.Spec(); arm.cubes = [c for c in PS.person_spec().cubes if c['group'] == 'rightArm']
    polys = M.polys(tmp, W) + PS.person_polys(arm, W)
    th = math.tan(math.radians(VFOV / 2))
    Wd, Hd = size
    img = Image.new('RGB', size, (120, 160, 210))
    d = ImageDraw.Draw(img)
    out = []
    for pts, col in polys:
        c = pts - CAM
        if (c[:, 2] < 0.6).any():
            continue
        sx = -c[:, 0] / c[:, 2] / (th * ASPECT)
        sy = c[:, 1] / c[:, 2] / th
        out.append((c[:, 2].mean(), sx, sy, col, pts))
    out.sort(key=lambda x: -x[0])
    for z, sx, sy, col, pts in out:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); k = 1.0
        if np.linalg.norm(n) > 1e-9 and col[3] == 255:
            k = 0.6 + 0.4 * abs(n @ (CAM - pts.mean(0))) / np.linalg.norm(n) / np.linalg.norm(CAM - pts.mean(0))
        cc = tuple(int(min(255, v * k)) for v in col[:3])
        d.polygon([((x + 1) / 2 * Wd, (1 - y) / 2 * Hd) for x, y in zip(sx, sy)], fill=cc)
    d.line((Wd / 2 - 6, Hd / 2, Wd / 2 + 6, Hd / 2), fill='white'); d.line((Wd / 2, Hd / 2 - 6, Wd / 2, Hd / 2 + 6), fill='white')
    d.text((6, 6), title, fill='black')
    return img

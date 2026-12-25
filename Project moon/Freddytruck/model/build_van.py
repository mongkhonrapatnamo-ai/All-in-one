# -*- coding: utf-8 -*-
"""VW Transporter T4 panel van as a Blockbench 5.0 `free` format .bbmodel.

Every dimension below was measured off the reference .blend with measure_ref.py
and is quoted in Blockbench units, 16 u = 1 m.
"""
import json, math, uuid, os

OUT = r"D:\Project moon\Freddytruck\model\VAN.bbmodel"

BODY, AMBER, ORANGE, RED, DARK, GLASS, GREEN, LIGHT = 0, 1, 2, 3, 4, 5, 6, 7

# --- vertical tiers ---------------------------------------------------------
# The measured flank curves from hw 15.9 over the arches to 11.9 at the roof.
# Tracing that with many small steps turns the side into corrugated iron, so it
# is stylised as two deliberate creases placed where the real van has them:
# the shoulder just under the beltline, and the roof radius.
TIERS = [(15.60,  5.0, 19.0),
         (14.40, 19.0, 28.5),
         (13.00, 28.5, 31.2)]
HW_MAX = max(t[0] for t in TIERS)
Y_FLOOR, Y_ROOF = 5.0, 31.2
Y_BELT = 21.0                    # window sills / windshield base

Z_NOSE    = -36.5                # front face of the sheet metal
Z_COWL    = -26.0                # windshield base
Z_APILLAR = -16.0                # windshield top, roof starts
Z_TAIL    =  35.0                # rear face of the sheet metal
Z_DOOR_R  =  -7.3                # front door trailing edge / B-pillar
Z_SLIDE0, Z_SLIDE1 = -2.4, 10.2  # sliding-door edges

AXLE_F, AXLE_R = -24.5, 25.6     # wheelbase 50.1 u = 3.13 m
WHEEL_R = 5.36
WHEEL_Y = WHEEL_R * math.cos(math.radians(22.5))   # octagon rests flat on y=0
TYRE_IN, TYRE_OUT = 11.0, 15.8

elements, groups, outliner = [], [], []


class G:
    def __init__(self, name, origin=(0, 0, 0), parent=None):
        self.uuid, self.children = str(uuid.uuid4()), []
        groups.append({
            "name": name, "uuid": self.uuid, "export": True, "locked": False,
            "scope": 0, "selected": False,
            "_static": {"properties": {}, "temp_data": {}},
            "origin": list(origin), "rotation": [0, 0, 0], "color": 0,
            "children": [], "reset": False, "shade": True, "mirror_uv": False,
            "visibility": True, "autouv": 0, "isOpen": True, "primary_selected": False,
        })
        (parent.children if parent else outliner).append(
            {"uuid": self.uuid, "isOpen": True, "children": self.children})


def box(g, name, frm, to, color=BODY, rot=None, origin=None):
    uid = str(uuid.uuid4())
    e = {"name": name, "box_uv": False, "render_order": "default", "locked": False,
         "export": True, "scope": 0, "allow_mirror_modeling": True,
         "from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to],
         "autouv": 0, "color": color,
         "origin": [round(v, 4) for v in (origin or [(a + b) / 2 for a, b in zip(frm, to)])],
         "faces": {f: {"uv": [0, 0, 16, 16]} for f in
                   ("north", "east", "south", "west", "up", "down")},
         "type": "cube", "uuid": uid}
    if rot:
        e["rotation"] = [round(v, 4) for v in rot]
    elements.append(e)
    g.children.append(uid)
    return e


def pair(g, name, frm, to, **kw):
    box(g, name + "_L", frm, to, **kw)
    o = kw.pop("origin", None)
    if o is not None:
        kw["origin"] = [-o[0], o[1], o[2]]
    box(g, name + "_R", [-to[0], frm[1], frm[2]], [-frm[0], to[1], to[2]], **kw)


def banded(g, name, y0, y1, z0, z1, out=0.0, color=BODY, depth=0.9):
    """Trim on both flanks, one box per tier the y-range crosses so it follows
    the shell taper. `out` pushes it proud of the skin, `depth` is how far it
    reaches back into the body -- keep that small, a box spanning the whole
    width would bury enormous faces inside the shell."""
    for i, (hw, ty0, ty1) in enumerate(TIERS):
        a, b = max(y0, ty0), min(y1, ty1)
        if b - a < 0.15:
            continue
        x1, x0 = hw + out, hw + out - depth
        box(g, "%s_%d_L" % (name, i), [-x1, a, z0], [-x0, b, z1], color=color)
        box(g, "%s_%d_R" % (name, i), [x0, a, z0], [x1, b, z1], color=color)


def slope_rot_y(dy, dz):
    """Rotation about X putting the box's local +Y along (0,dy,dz)."""
    return math.degrees(math.atan2(dz, dy))


def slope_rot_z(dy, dz):
    """Rotation about X putting the box's local +Z along (0,dy,dz)."""
    L = math.hypot(dy, dz)
    return math.degrees(math.atan2(-dy / L, dz / L))


def slab(g, name, z0, y0, z1, y1, half_w, thick, color=BODY, extra=None):
    """Sloped panel whose TOP face runs exactly (z0,y0) -> (z1,y1)."""
    L = math.hypot(y1 - y0, z1 - z0)
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    rot, org = [slope_rot_z(y1 - y0, z1 - z0), 0, 0], [0, cy, cz]
    box(g, name, [-half_w, cy - thick, cz - L / 2], [half_w, cy, cz + L / 2],
        color=color, rot=rot, origin=org)
    for nm, ex0, ex1, ey, ez0, ez1, col in (extra or []):
        box(g, nm, [ex0, cy, cz + ez0], [ex1, cy + ey, cz + ez1], color=col,
            rot=rot, origin=org)
    return rot, org, cy, cz


# A regular octagon is exactly the union of four congruent rectangles rotated
# 0/45/90/135 deg, each with half-extents (R*cos22.5, R*sin22.5).
OCT_A, OCT_B = math.cos(math.radians(22.5)), math.sin(math.radians(22.5))
OCT_ANGLES = (0, 45, 90, 135)


def octagon(g, name, R, cy, cz, x0, x1, color, org, stagger=0.02):
    for i, a in enumerate(OCT_ANGLES):
        d = i * stagger                       # keep the outer faces off each other
        box(g, "%s_%d" % (name, i),
            [x0 + d, cy - R * OCT_B, cz - R * OCT_A],
            [x1 - d, cy + R * OCT_B, cz + R * OCT_A],
            color=color, rot=[a, 0, 0], origin=org)


van = G("van")

# =============================================================================
# BODY SHELL — cab + cargo box, stacked in tapering tiers
# =============================================================================
gb = G("body", parent=van)


def ws_plane(y):
    """Z of the windshield plane at height y (base -26/21 -> top -16/29.4)."""
    return Z_COWL + (y - Y_BELT) * (Z_APILLAR - Z_COWL) / (29.4 - Y_BELT)


# (half width, y0, y1, front z).  Above the beltline the cab front has to step
# back with the raked screen -- a single vertical face there either pokes
# through the glass at the top or leaves the cab open at the sides.
SHELL = [(TIERS[0][0], TIERS[0][1], TIERS[0][2], Z_COWL),
         (TIERS[1][0], 19.0, 24.0, ws_plane(24.0) + .15),
         (TIERS[1][0], 24.0, 27.0, ws_plane(27.0) + .15),
         (TIERS[1][0], 27.0, TIERS[1][2], ws_plane(TIERS[1][2]) + .15),
         (TIERS[2][0], TIERS[2][1], Y_ROOF, -16.2)]
for i, (hw, y0, y1, zf) in enumerate(SHELL):
    box(gb, "shell_%d" % i, [-hw, y0, zf], [hw, y1, Z_TAIL])

# --- nose ------------------------------------------------------------------
# The real nose is round in plan as well as profile: the grille panel juts
# forward while the corners sweep back to meet the headlamps. These blocks
# track the measured (top, half-width) pairs to within ~0.4 u:
#   z-36 (15.44, 11.65)  z-35 (17.05, 13.96)  z-34 (17.79, 14.92)
#   z-33 (18.52, 15.41)  z-31 (19.73, 16.01)  z-28 (21.56, 15.95)
box(gb, "nose_face",   [-14.0, 10.5, -35.4], [14.0, 17.4, -33.8])
# keep this below the lamp/grille row -- it stands proud of the fascia and
# was burying the grille behind body colour
box(gb, "nose_centre", [-10.5, 10.4, -36.2], [10.5, 12.9, -35.4])
box(gb, "nose_mid",    [-15.6, Y_FLOOR, -33.8], [15.6, 18.6, -30.0])
box(gb, "nose_rear",   [-15.6, Y_FLOOR, -30.0], [15.6, 20.3, Z_COWL])

box(gb, "cowl", [-15.2, 19.0, -27.0], [15.2, 21.6, -22.3])
slab(gb, "nose_curve", -35.5, 16.8, -33.2, 18.7, 13.4, 3.5)
hrot, horg, hcy, hcz = slab(
    gb, "bonnet", -33.6, 18.6, Z_COWL, 21.9, 15.0, 4.0,
    # cowl intake slot: measured z -29.3..-25.7, y 20.4..21.7, x +-9
    extra=[("bonnet_vent", -9.0, 9.0, 0.3, 0.4, 3.2, DARK)])

# =============================================================================
# GLASS
# =============================================================================
gg = G("glass", parent=van)
wL = math.hypot(29.4 - Y_BELT, Z_APILLAR - Z_COWL)
wcy, wcz = (Y_BELT + 29.4) / 2, (Z_COWL + Z_APILLAR) / 2
wrot = [slope_rot_y(29.4 - Y_BELT, Z_APILLAR - Z_COWL), 0, 0]
worg = [0, wcy, wcz]
box(gg, "windshield_frame", [-14.4, wcy - wL / 2, wcz - .9],
    [14.4, wcy + wL / 2 - .6, wcz + .9], color=DARK, rot=wrot, origin=worg)
box(gg, "windshield_glass", [-13.0, wcy - wL / 2 + .7, wcz - 1.3],
    [13.0, wcy + wL / 2 - 1.4, wcz + 1.3], color=GLASS, rot=wrot, origin=worg)

# door window: measured opening z -18.7..-7.3, y 21.0..28.7
banded(gg, "door_window_frame", 21.0, 28.4, -17.2, Z_DOOR_R, out=0.15, color=DARK, depth=1.0)
banded(gg, "door_window_glass", 21.7, 27.7, -16.5, Z_DOOR_R - .7, out=0.35, color=GLASS, depth=0.9)

box(gg, "wiper_L", [-9.8, 21.4, -26.6], [-0.8, 21.9, -25.6], color=DARK)
box(gg, "wiper_R", [0.8, 21.4, -26.6], [9.8, 21.9, -25.6], color=DARK)

# =============================================================================
# FRONT END
# =============================================================================
gf = G("front", parent=van)
box(gf, "bumper",      [-14.6, 4.7, -36.2], [14.6, 10.8, -33.0], color=DARK)
box(gf, "bumper_mid",  [-11.5, 4.9, -36.6], [11.5, 10.6, -36.2], color=DARK)
box(gf, "bumper_nose", [-9.5, 5.0, -37.4], [9.5, 10.4, -36.6], color=DARK)
box(gf, "bumper_slot", [-8.0, 7.8, -37.6], [8.0, 9.5, -37.2], color=DARK)
box(gf, "plate_front", [-4.7, 5.6, -37.7], [4.7, 7.5, -37.3], color=LIGHT)
box(gf, "grille",      [-8.4, 13.0, -35.6], [8.4, 16.2, -35.1], color=DARK)
# lamp lens measured at z -35.60..-32.12, y 13.05..16.34, x +-8.4..14.5
pair(gf, "headlight",  [-13.7, 13.1, -35.55], [-8.6, 16.3, -35.1], color=LIGHT)
BR, BY, BZ = 1.9, 14.5, -35.75                      # round badge on the grille
for i, a in enumerate(OCT_ANGLES):
    box(gf, "badge_%d" % i, [-BR * OCT_A, BY - BR * OCT_B, BZ - i * .012],
        [BR * OCT_A, BY + BR * OCT_B, -35.4], color=LIGHT, rot=[0, 0, a],
        origin=[0, BY, BZ])

# =============================================================================
# REAR END
# =============================================================================
gr = G("rear", parent=van)
# measured tail profile: z35 (28.87)  z36 (25.25)  z37 (21.32)  z38 (11.21)
box(gr, "tail_cap0",   [-15.3, 12.0, Z_TAIL], [15.3, 25.2, 36.3])
box(gr, "tail_cap1",   [-14.7, 12.0, 36.3], [14.7, 21.3, 37.3])
box(gr, "bumper_rear", [-15.5, 4.7, 34.0], [15.5, 12.4, 38.2], color=DARK)
banded(gr, "rear_cladding", 5.2, 12.4, 29.5, 35.0, out=0.1, color=DARK, depth=0.7)
box(gr, "plate_rear",  [-4.7, 7.4, 38.2], [4.7, 9.3, 38.6], color=LIGHT)
box(gr, "door_seam",   [-0.3, 12.2, 36.3], [0.3, 25.0, 36.6], color=DARK)
box(gr, "door_handle", [-2.6, 18.6, 36.3], [2.6, 20.0, 36.7], color=DARK)
# lamp cluster sits on the rear face of the tail cap, just above the bumper,
# and wraps a little onto the flank the way the reference one does
pair(gr, "lamp_red",     [-14.5, 13.9, 37.3], [-11.3, 16.0, 37.7], color=RED)
pair(gr, "lamp_amber",   [-14.5, 12.3, 37.3], [-12.6, 13.9, 37.7], color=AMBER)
pair(gr, "lamp_white",   [-12.6, 12.3, 37.3], [-11.3, 13.9, 37.7], color=LIGHT)
pair(gr, "marker_red",   [-15.55, 14.2, 35.2], [-15.25, 16.2, 36.3], color=RED)
pair(gr, "marker_amber", [-15.55, 12.6, 35.2], [-15.25, 14.2, 36.3], color=AMBER)
box(gr, "exhaust", [7.0, 4.6, 30.0], [9.2, 6.4, 38.3], color=DARK)

# =============================================================================
# DOOR SEAMS, SILL, MIRRORS
# =============================================================================
gd = G("doors_trim", parent=van)
banded(gd, "sill", Y_FLOOR + .3, 6.9, -19.5, 31.0, out=0.2, color=DARK, depth=0.6)
for nm, z in (("seam_door_rear", Z_DOOR_R), ("seam_slider_rear", Z_SLIDE1)):
    banded(gd, nm, 6.8, 28.4, z - .2, z + .2, out=0.1, color=DARK, depth=0.5)
banded(gd, "handle_front",  17.6, 19.4, -9.6, -6.6, out=0.45, color=DARK, depth=0.8)
banded(gd, "handle_slider", 17.6, 19.4, 6.0, 9.0, out=0.45, color=DARK, depth=0.8)

gm = G("mirrors", parent=van)
pair(gm, "mirror_arm",  [-15.9, 22.0, -19.6], [-14.0, 23.4, -17.6], color=DARK)
pair(gm, "mirror_head", [-17.3, 21.3, -20.0], [-15.5, 27.4, -18.0], color=DARK)

# =============================================================================
# WHEELS + ARCHES
# =============================================================================
gw = G("wheels", parent=van)


def wheel(name, side, az):
    org = [side * 13.4, WHEEL_Y, az]
    g = G(name, origin=tuple(org), parent=gw)
    sgn = (lambda a, b: (a, b)) if side > 0 else (lambda a, b: (-b, -a))

    octagon(g, "tyre", WHEEL_R, WHEEL_Y, az, *sgn(TYRE_IN, TYRE_OUT), color=DARK, org=org)
    octagon(g, "rim", 3.9, WHEEL_Y, az, *sgn(14.9, 15.95), color=LIGHT, org=org, stagger=.012)
    hx = sgn(15.9, 16.25)
    box(g, "hubcap", [hx[0], WHEEL_Y - 1.3, az - 1.3], [hx[1], WHEEL_Y + 1.3, az + 1.3],
        color=LIGHT, origin=org)
    ax = sgn(15.60, 15.95)
    for i, a in enumerate((-58, -29, 0, 29, 58)):
        box(g, "arch_%d" % i, [ax[0], WHEEL_Y + 5.6, az - 1.9],
            [ax[1], WHEEL_Y + 6.6, az + 1.9], color=DARK, rot=[a, 0, 0], origin=org)


for side in (-1, 1):
    for tag, az in (("f", AXLE_F), ("r", AXLE_R)):
        wheel("wheel_%s%s" % (tag, "l" if side < 0 else "r"), side, az)


# =============================================================================
def rot_x(p, org, deg):
    t = math.radians(deg)
    y, z = p[1] - org[1], p[2] - org[2]
    return (p[0], org[1] + y * math.cos(t) - z * math.sin(t),
            org[2] + y * math.sin(t) + z * math.cos(t))


print("sloped panels land at (want -> got):")
ws = next(e for e in elements if e["name"] == "windshield_frame")
zc = (ws["from"][2] + ws["to"][2]) / 2
for lbl, yv, w in (("base", ws["from"][1], (Y_BELT, Z_COWL)),
                   ("top", ws["to"][1] + .6, (29.4, Z_APILLAR))):
    p = rot_x([0, yv, zc], worg, wrot[0])
    print("  windshield %-5s  want y %.1f z %.1f -> got y %.2f z %.2f" % (lbl, w[0], w[1], p[1], p[2]))
hd = next(e for e in elements if e["name"] == "bonnet")
for lbl, zv, w in (("front", hd["from"][2], (18.3, -33.4)), ("rear", hd["to"][2], (21.6, Z_COWL))):
    p = rot_x([0, hd["to"][1], zv], horg, hrot[0])
    print("  bonnet     %-5s  want y %.1f z %.1f -> got y %.2f z %.2f" % (lbl, w[0], w[1], p[1], p[2]))

model = {"meta": {"format_version": "5.0", "model_format": "free", "box_uv": False},
         "name": "VAN", "model_identifier": "van", "visible_box": [8, 4, 0],
         "variable_placeholders": "", "multi_file_ruleset": None,
         "variable_placeholder_buttons": [], "timeline_setups": [],
         "unhandled_root_fields": {}, "resolution": {"width": 16, "height": 16},
         "elements": elements, "groups": groups, "outliner": outliner,
         "textures": [], "reference_images": []}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(model, open(OUT, "w", encoding="utf-8"), indent=2)
print("\nwrote %s  (%d elements, %d groups)" % (OUT, len(elements), len(groups)))

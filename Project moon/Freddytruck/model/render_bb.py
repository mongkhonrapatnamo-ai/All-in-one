# blender --background --factory-startup --python render_bb.py
# Builds the .bbmodel in Blender and renders it with the reference's cameras,
# so the comparison is a real z-buffered render rather than my painter's sort.
#
# Corner positions are computed here rather than handed to Blender as a
# location+euler: bbmodel rotates a cube about an arbitrary origin point, which
# is not what object-level rotation does.
import bpy, json, math, os
from mathutils import Vector, Euler

SC = r"C:\Users\mongk\AppData\Local\Temp\claude\D--Project-moon-Freddytruck-model\24c6b483-8b52-4803-abd7-0404c76b6404\scratchpad"
SRC = r"D:\Project moon\Freddytruck\model\VAN.bbmodel"
S = 1 / 16.0

PAL = {0: (0.44, 0.42, 0.48), 1: (0.80, 0.69, 0.0), 2: (0.85, 0.45, 0.1),
       3: (0.62, 0.03, 0.02), 4: (0.035, 0.035, 0.04), 5: (0.30, 0.40, 0.50),
       6: (0.2, 0.6, 0.25), 7: (0.72, 0.72, 0.74)}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
mats = {}
for k, c in PAL.items():
    m = bpy.data.materials.new("c%d" % k)
    m.diffuse_color = (c[0], c[1], c[2], 1.0)
    mats[k] = m

CORNERS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
           (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
FACES = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
         (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]


def rot(p, o, r):
    """bbmodel applies XYZ euler about `o`, in model axes."""
    x, y, z = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    a, b, c = (math.radians(v) for v in r)
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
    x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
    return (x + o[0], y + o[1], z + o[2])


model = json.load(open(SRC, encoding="utf-8"))
for e in model["elements"]:
    f, t, o = e["from"], e["to"], e["origin"]
    r = e.get("rotation")
    verts = []
    for cx, cy, cz in CORNERS:
        p = (f[0] + (t[0] - f[0]) * cx, f[1] + (t[1] - f[1]) * cy, f[2] + (t[2] - f[2]) * cz)
        if r:
            p = rot(p, o, r)
        # model (x width, y up, z length) -> blender (x width, y length, z up)
        verts.append((p[0] * S, p[2] * S, p[1] * S))
    me = bpy.data.meshes.new(e["name"])
    me.from_pydata(verts, [], FACES)
    me.update()
    ob = bpy.data.objects.new(e["name"], me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mats.get(e.get("color", 0), mats[0]))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x, sc.render.resolution_y = 1100, 680
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = False
if sc.world:
    sc.world.color = (0.9, 0.9, 0.9)

cd = bpy.data.cameras.new("ortho")
cd.type, cd.ortho_scale = 'ORTHO', 5.6
cam = bpy.data.objects.new("ortho", cd)
sc.collection.objects.link(cam)
sc.camera = cam
centre, D = Vector((0.0, 0.0, 0.95)), 12.0

for name, (az, el) in {"me_front": (0, 0), "me_side": (90, 0),
                       "me_rear": (180, 0), "me_34": (-38, 17)}.items():
    a, e = math.radians(az), math.radians(el)
    cam.location = centre + Vector((math.cos(e) * math.sin(a) * D,
                                    -math.cos(e) * math.cos(a) * D,
                                    math.sin(e) * D))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    sc.render.filepath = os.path.join(SC, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)

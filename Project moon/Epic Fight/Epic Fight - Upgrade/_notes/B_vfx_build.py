# -*- coding: utf-8 -*-
"""Workstream B: builds mb_u:* particles, textures, preview. Re-runnable."""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

U = Path(r"E:\Project moon\Epic Fight\Epic Fight - Upgrade")
RP = U / "EpicFight - YKatana - Scythe" / "RP"
TEX = RP / "textures/particle/upgrade"
UITEX = RP / "textures/ui/upgrade"
PAR = RP / "particles/upgrade"
for d in (TEX, UITEX, PAR, U / "_notes"):
    d.mkdir(parents=True, exist_ok=True)
random.seed(7)


def radial(w, h, power=1.0):
    im = Image.radial_gradient("L").resize((w, h), Image.BILINEAR)  # 0 centre -> 255 edge
    return im.point(lambda v: int(255 * (1 - v / 255) ** power))


def save(img, p):
    img.save(p)
    return img


# ---------------- textures ----------------
def tex_streak():  # 64x8 horizontal streak, bright centre, tapered tips
    W, H = 64, 8
    im = Image.new("RGBA", (W, H))
    px = im.load()
    for x in range(W):
        for y in range(H):
            fx = abs((x + .5) / W - .5) * 2
            fy = abs((y + .5) / H - .5) * 2
            a = max(0.0, 1 - fx ** 1.3) * max(0.0, 1 - fy ** 1.6)
            px[x, y] = (255, 255, 255, int(255 * min(1, a * 1.3)))
    return save(im, TEX / "spark_streak.png")


def tex_flash():  # 128x128 starburst
    S = 4
    N = 128 * S
    im = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(im)
    c = N / 2
    spikes = [(0, 1.0, .05), (90, 1.0, .05), (45, .62, .045), (135, .62, .045),
              (22.5, .38, .03), (67.5, .38, .03), (112.5, .38, .03), (157.5, .38, .03)]
    for a0, ln, wd in spikes:
        for sgn in (0, 180):
            a = math.radians(a0 + sgn)
            L = ln * c * .98
            W = wd * c
            tip = (c + math.cos(a) * L, c + math.sin(a) * L)
            p1 = (c + math.cos(a + math.pi / 2) * W, c + math.sin(a + math.pi / 2) * W)
            p2 = (c + math.cos(a - math.pi / 2) * W, c + math.sin(a - math.pi / 2) * W)
            d.polygon([p1, tip, p2], fill=255)
    im = im.resize((128, 128), Image.LANCZOS)
    glow = radial(128, 128, 2.2).point(lambda v: int(v * .95))
    core = radial(128, 128, 5).point(lambda v: 255 if v > 200 else int(v * 1.2))
    a = ImageChops.lighter(ImageChops.lighter(im.point(lambda v: int(v * .9)), glow), core)
    rgb = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
    rgb.putalpha(a)
    return save(rgb, TEX / "hit_flash.png")


def tex_debris():  # 8x8 solid pixel
    im = Image.new("RGBA", (8, 8), (255, 255, 255, 255))
    ImageDraw.Draw(im).rectangle([5, 5, 7, 7], fill=(205, 205, 205, 255))
    return save(im, TEX / "debris_pixel.png")


def tex_aura():  # 32x16 atlas: [0..16) mote, [16..32) vertical shimmer
    im = Image.new("RGBA", (32, 16), (255, 255, 255, 0))
    m = radial(16, 16, 1.6).point(lambda v: min(255, int(v * 1.25)))
    mote = Image.new("RGBA", (16, 16), (255, 255, 255, 0))
    mote.putalpha(m)
    im.paste(mote, (0, 0))
    px = im.load()
    for x in range(16):
        for y in range(16):
            fx = abs((x + .5) / 16 - .5) * 2
            fy = abs((y + .5) / 16 - .5) * 2
            a = max(0, 1 - fx ** 0.8) * max(0, 1 - fy ** 1.4)
            px[16 + x, y] = (255, 255, 255, int(255 * min(1, a * 1.1)))
    return save(im, TEX / "aura_atlas.png")


def tex_ghost():  # 64x128 pale humanoid silhouette
    S = 4
    W, H = 64 * S, 128 * S
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)

    def R(x0, y0, x1, y1):
        return [x0 * S, y0 * S, x1 * S, y1 * S]
    d.ellipse(R(23, 4, 41, 24), fill=255)
    d.rectangle(R(28, 23, 36, 29), fill=255)
    d.polygon([(19 * S, 29 * S), (45 * S, 29 * S), (42 * S, 72 * S), (22 * S, 72 * S)], fill=255)
    d.polygon([(19 * S, 30 * S), (12 * S, 33 * S), (6 * S, 70 * S), (11 * S, 72 * S), (17 * S, 42 * S)], fill=255)
    d.polygon([(45 * S, 30 * S), (52 * S, 33 * S), (58 * S, 70 * S), (53 * S, 72 * S), (47 * S, 42 * S)], fill=255)
    d.polygon([(22 * S, 70 * S), (33 * S, 70 * S), (31 * S, 124 * S), (22 * S, 124 * S)], fill=255)
    d.polygon([(31 * S, 70 * S), (42 * S, 70 * S), (42 * S, 124 * S), (33 * S, 124 * S)], fill=255)
    m = im.resize((64, 128), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: int(v * .9))
    rgba = Image.new("RGBA", (64, 128), (232, 242, 255, 0))
    rgba.putalpha(m)
    return save(rgba, TEX / "dodge_ghost.png")


def tex_dust():  # 16x16 soft puff
    m = radial(16, 16, 1.2).point(lambda v: int(v * .8))
    im = Image.new("RGBA", (16, 16), (235, 235, 235, 0))
    im.putalpha(m)
    return save(im, TEX / "dust_puff.png")


def tex_speedlines():  # 512x256 black/white manga speed lines, transparent centre
    W, H = 512, 256
    S = 2
    rgb = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(rgb)
    cx, cy = W * S / 2, H * S / 2
    far = math.hypot(cx, cy) * 1.2
    for i in range(130):
        a = random.uniform(0, 2 * math.pi)
        hw = random.choice([.002, .003, .004, .006, .009]) * (1 + random.random())
        r0 = random.uniform(.18, .55) * far * .55
        p1 = (cx + math.cos(a - hw) * r0, cy + math.sin(a - hw) * r0 * .62)
        p2 = (cx + math.cos(a + hw) * r0, cy + math.sin(a + hw) * r0 * .62)
        e1 = (cx + math.cos(a - hw * 2.6) * far, cy + math.sin(a - hw * 2.6) * far * .62)
        e2 = (cx + math.cos(a + hw * 2.6) * far, cy + math.sin(a + hw * 2.6) * far * .62)
        d.polygon([p1, e1, e2, p2], fill=255)
    rgb = rgb.resize((W, H), Image.LANCZOS)
    grad = Image.radial_gradient("L").resize((W, H), Image.BILINEAR)
    alpha = grad.point(lambda v: 0 if v < 70 else min(255, int((v - 70) * 2.2)))
    ink = rgb.point(lambda v: 255 if v > 90 else 0)
    out = Image.merge("RGB", (ink, ink, ink)).convert("RGBA")
    a_gap = alpha.point(lambda v: int(v * .78))
    out.putalpha(Image.composite(alpha, a_gap, ink))
    return save(out, UITEX / "mbu_speedlines.png")


imgs = {"spark_streak": tex_streak(), "hit_flash": tex_flash(), "debris_pixel": tex_debris(),
        "aura_atlas": tex_aura(), "dodge_ghost": tex_ghost(), "dust_puff": tex_dust()}
speed = tex_speedlines()

# ---------------- particles ----------------
CR = "((v.cr + v.cg + v.cb) > 0 ? v.cr : 1)"
CG = "((v.cr + v.cg + v.cb) > 0 ? v.cg : 1)"
CB = "((v.cr + v.cg + v.cb) > 0 ? v.cb : 1)"
T = "(v.particle_age / v.particle_lifetime)"


def uvblock(w, h, uv=None, size=None):
    return {"texture_width": w, "texture_height": h, "uv": uv or [0, 0], "uv_size": size or [w, h]}


def effect(ident, material, texture, comps):
    return {"format_version": "1.10.0", "particle_effect": {"description": {"identifier": ident,
            "basic_render_parameters": {"material": material, "texture": texture}}, "components": comps}}


def write(name, obj):
    (PAR / f"{name}.particle.json").write_text(json.dumps(obj, indent="\t"), encoding="utf-8")


def burst(n):
    return {"minecraft:emitter_rate_instant": {"num_particles": n},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05}}


def mix(c, k):  # lerp colour channel toward white
    return f"math.lerp({c}, 1.0, {k})"


# 1 hit_spark
write("mb_u_hit_spark", effect("mb_u:hit_spark", "particles_add", "textures/particle/upgrade/spark_streak", {
    **burst(8),
    "minecraft:emitter_shape_sphere": {"radius": 0.05, "direction": "outwards"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.3)"},
    "minecraft:particle_initial_speed": "math.random(5, 9)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -5, 0], "linear_drag_coefficient": 3.0},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.16 + v.particle_random_1 * 0.14", 0.03], "facing_camera_mode": "lookat_direction",
        "uv": uvblock(64, 8)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, f"0.35 * (1 - {T})"), mix(CG, f"0.35 * (1 - {T})"), mix(CB, f"0.35 * (1 - {T})"), f"1.0 - {T}"]}}))

# 2 hit_flash
write("mb_u_hit_flash", effect("mb_u:hit_flash", "particles_add", "textures/particle/upgrade/hit_flash", {
    **burst(1),
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.12},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 90)", "rotation_rate": 0},
    "minecraft:particle_motion_dynamic": {},
    "minecraft:particle_appearance_billboard": {
        "size": [f"0.28 + {T} * 0.42", f"0.28 + {T} * 0.42"], "facing_camera_mode": "rotate_xyz",
        "uv": uvblock(128, 128)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.5), mix(CG, 0.5), mix(CB, 0.5), f"1.0 - {T} * {T}"]}}))

# 3 hit_debris
write("mb_u_hit_debris", effect("mb_u:hit_debris", "particles_alpha", "textures/particle/upgrade/debris_pixel", {
    **burst(6),
    "minecraft:emitter_shape_point": {"direction": ["math.random(-1, 1)", "math.random(0.3, 1.3)", "math.random(-1, 1)"]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.6)"},
    "minecraft:particle_initial_speed": "math.random(2.5, 5)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -14, 0], "linear_drag_coefficient": 0.8},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.025 + v.particle_random_2 * 0.025", "0.025 + v.particle_random_2 * 0.025"],
        "facing_camera_mode": "rotate_xyz", "uv": uvblock(8, 8)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.5), mix(CG, 0.5), mix(CB, 0.5), f"math.clamp((1 - {T}) * 3, 0, 1)"]}}))

# 4 skill_aura (atlas: mote uv 0, shimmer uv 16)
SH = "(v.particle_random_2 > 0.6)"
write("mb_u_skill_aura", effect("mb_u:skill_aura", "particles_add", "textures/particle/upgrade/aura_atlas", {
    "minecraft:emitter_rate_steady": {"spawn_rate": 24, "max_particles": 14},
    "minecraft:emitter_lifetime_once": {"active_time": 0.3},
    "minecraft:emitter_shape_box": {"offset": [0, 0.9, 0], "half_dimensions": [0.3, 0.9, 0.3],
                                    "surface_only": True, "direction": [0, 1, 0]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.8)"},
    "minecraft:particle_initial_speed": "math.random(0.5, 1.2)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6, 0], "linear_drag_coefficient": 0.6},
    "minecraft:particle_appearance_billboard": {
        "size": [f"{SH} ? 0.03 : (0.05 + v.particle_random_1 * 0.05)", f"{SH} ? 0.2 : (0.05 + v.particle_random_1 * 0.05)"],
        "facing_camera_mode": "lookat_y",
        "uv": {"texture_width": 32, "texture_height": 16, "uv": [f"{SH} ? 16 : 0", 0], "uv_size": [16, 16]}},
    "minecraft:particle_appearance_tinting": {"color": [CR, CG, CB, f"math.sin(math.clamp({T} * 180, 0, 180)) * 0.9"]}}))

# 5 dodge_ghost (+ dust via creation event) and dodge_dust
ghost = effect("mb_u:dodge_ghost", "particles_blend", "textures/particle/upgrade/dodge_ghost", {
    "minecraft:emitter_lifetime_events": {"creation_event": "puff"},
    **burst(1),
    "minecraft:emitter_shape_point": {"offset": [0, 0.9, 0]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
    "minecraft:particle_motion_dynamic": {},
    "minecraft:particle_appearance_billboard": {"size": [0.45, 0.9], "facing_camera_mode": "lookat_y",
                                                "uv": uvblock(64, 128)},
    "minecraft:particle_appearance_tinting": {"color": [
        f"math.lerp(1.0, {CR}, 0.25)", f"math.lerp(1.0, {CG}, 0.25)", f"math.lerp(1.0, {CB}, 0.25)",
        f"0.55 * (1 - {T}) * (1 - {T})"]}})
ghost["particle_effect"]["events"] = {"puff": {"particle_effect": {"effect": "mb_u:dodge_dust", "type": "emitter"}}}
write("mb_u_dodge_ghost", ghost)

write("mb_u_dodge_dust", effect("mb_u:dodge_dust", "particles_blend", "textures/particle/upgrade/dust_puff", {
    **burst(6),
    "minecraft:emitter_shape_point": {"offset": [0, 0.08, 0], "direction": ["math.random(-1, 1)", 0.15, "math.random(-1, 1)"]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35, 0.5)"},
    "minecraft:particle_initial_speed": "math.random(0.6, 1.4)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.4, 0], "linear_drag_coefficient": 2.5},
    "minecraft:particle_appearance_billboard": {
        "size": [f"0.12 + {T} * 0.2", f"0.12 + {T} * 0.2"], "facing_camera_mode": "rotate_xyz", "uv": uvblock(16, 16)},
    "minecraft:particle_appearance_tinting": {"color": [
        f"math.lerp(0.92, {CR}, 0.2)", f"math.lerp(0.92, {CG}, 0.2)", f"math.lerp(0.92, {CB}, 0.2)", f"0.5 * (1 - {T})"]}}))

# ---------------- preview ----------------
names = ["spark_streak", "hit_flash", "debris_pixel", "aura_atlas", "dodge_ghost", "dust_puff"]
sheet = Image.new("RGB", (1040, 660), (36, 38, 48))
d = ImageDraw.Draw(sheet)
f = ImageFont.load_default()
sc = {"spark_streak": 4, "hit_flash": 2, "debris_pixel": 8, "aura_atlas": 6, "dodge_ghost": 2, "dust_puff": 8}
x, rowy, rowh = 10, 10, 0
for n in names:
    im = imgs[n]
    k = sc[n]
    big = im.resize((im.width * k, im.height * k), Image.NEAREST)
    if x + big.width > 1030:
        x = 10
        rowy += rowh + 30
        rowh = 0
    bg = Image.new("RGB", big.size, (20, 20, 28))
    bg.paste(big, (0, 0), big)
    sheet.paste(bg, (x, rowy + 14))
    d.text((x, rowy), n, fill=(255, 255, 255), font=f)
    x += big.width + 14
    rowh = max(rowh, big.height + 14)
sp = Image.new("RGB", (512, 256), (120, 140, 170))
sp.paste(speed, (0, 0), speed)
sheet.paste(sp, (10, 390))
d.text((10, 376), "mbu_speedlines (over a mid-tone background)", fill=(255, 255, 255), font=f)
sheet.save(U / "_notes" / "B_vfx_preview.png")
print("ok")

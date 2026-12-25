# -*- coding: utf-8 -*-
"""R2-S: builds the 'clear' preset particles (mb_u:hit_*_big, hit_ring, dodge_wind) + hit_ring texture.
Re-runnable. Does NOT touch the round-1 particles (mb_u:hit_spark / hit_flash / hit_debris = 'subtle' preset)
nor B_vfx_build.py textures."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops

U = Path(r"E:\Project moon\Epic Fight\Epic Fight - Upgrade")
RP = U / "EpicFight - YKatana - Scythe" / "RP"
TEX = RP / "textures/particle/upgrade"
PAR = RP / "particles/upgrade"

CR = "((v.cr + v.cg + v.cb) > 0 ? v.cr : 1)"
CG = "((v.cr + v.cg + v.cb) > 0 ? v.cg : 1)"
CB = "((v.cr + v.cg + v.cb) > 0 ? v.cb : 1)"
T = "(v.particle_age / v.particle_lifetime)"


def radial(w, h, power=1.0):
    im = Image.radial_gradient("L").resize((w, h), Image.BILINEAR)
    return im.point(lambda v: int(255 * (1 - v / 255) ** power))


def tex_ring():  # 128x128: bright ring + diagonal slash mark through the middle
    S = 4
    N = 128 * S
    c = N / 2
    ring = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(ring)
    d.ellipse([c - 0.92 * c, c - 0.92 * c, c + 0.92 * c, c + 0.92 * c], fill=255)
    d.ellipse([c - 0.74 * c, c - 0.74 * c, c + 0.74 * c, c + 0.74 * c], fill=0)
    slash = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(slash)
    a = math.radians(-35)
    L = c * 0.98
    w = 0.075
    tip1 = (c + math.cos(a) * L, c + math.sin(a) * L)
    tip2 = (c - math.cos(a) * L, c - math.sin(a) * L)
    nx, ny = -math.sin(a) * w * c, math.cos(a) * w * c
    d.polygon([tip1, (c + nx, c + ny), tip2, (c - nx, c - ny)], fill=255)
    ring = ring.resize((128, 128), Image.LANCZOS)
    slash = slash.resize((128, 128), Image.LANCZOS)
    glow = radial(128, 128, 3.0).point(lambda v: int(v * 0.6))
    a_ = ImageChops.lighter(ImageChops.lighter(ring.point(lambda v: int(v * 0.9)), slash), glow)
    im = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
    im.putalpha(a_)
    im.save(TEX / "hit_ring.png")


def uvblock(w, h):
    return {"texture_width": w, "texture_height": h, "uv": [0, 0], "uv_size": [w, h]}


def effect(ident, material, texture, comps):
    return {"format_version": "1.10.0", "particle_effect": {"description": {"identifier": ident,
            "basic_render_parameters": {"material": material, "texture": texture}}, "components": comps}}


def write(name, obj):
    (PAR / f"{name}.particle.json").write_text(json.dumps(obj, indent="\t"), encoding="utf-8")


def burst(n):
    return {"minecraft:emitter_rate_instant": {"num_particles": n},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05}}


def mix(c, k):
    return f"math.lerp({c}, 1.0, {k})"


tex_ring()

# ---- clear preset ----
write("mb_u_hit_spark_big", effect("mb_u:hit_spark_big", "particles_add", "textures/particle/upgrade/spark_streak", {
    **burst(12),
    "minecraft:emitter_shape_sphere": {"radius": 0.06, "direction": "outwards"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.45)"},
    "minecraft:particle_initial_speed": "math.random(6, 11)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -4, 0], "linear_drag_coefficient": 2.6},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.4 + v.particle_random_1 * 0.35", 0.055], "facing_camera_mode": "lookat_direction",
        "uv": uvblock(64, 8)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, f"0.35 * (1 - {T})"), mix(CG, f"0.35 * (1 - {T})"), mix(CB, f"0.35 * (1 - {T})"),
        f"1.0 - {T} * {T}"]}}))

write("mb_u_hit_flash_big", effect("mb_u:hit_flash_big", "particles_add", "textures/particle/upgrade/hit_flash", {
    **burst(1),
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.18},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 90)", "rotation_rate": 0},
    "minecraft:particle_motion_dynamic": {},
    "minecraft:particle_appearance_billboard": {
        "size": [f"0.55 + {T} * 0.85", f"0.55 + {T} * 0.85"], "facing_camera_mode": "rotate_xyz",
        "uv": uvblock(128, 128)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.5), mix(CG, 0.5), mix(CB, 0.5), f"1.0 - {T} * {T}"]}}))

write("mb_u_hit_debris_big", effect("mb_u:hit_debris_big", "particles_alpha", "textures/particle/upgrade/debris_pixel", {
    **burst(8),
    "minecraft:emitter_shape_point": {"direction": ["math.random(-1, 1)", "math.random(0.3, 1.3)", "math.random(-1, 1)"]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 0.9)"},
    "minecraft:particle_initial_speed": "math.random(3, 6)",
    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -14, 0], "linear_drag_coefficient": 0.8},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.06 + v.particle_random_2 * 0.05", "0.06 + v.particle_random_2 * 0.05"],
        "facing_camera_mode": "rotate_xyz", "uv": uvblock(8, 8)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.5), mix(CG, 0.5), mix(CB, 0.5), f"math.clamp((1 - {T}) * 3, 0, 1)"]}}))

# heavy / crit only: bright expanding ring with a slash mark, camera-facing, random roll
write("mb_u_hit_ring", effect("mb_u:hit_ring", "particles_add", "textures/particle/upgrade/hit_ring", {
    **burst(1),
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.22},
    "minecraft:particle_initial_spin": {"rotation": "math.random(0, 180)", "rotation_rate": 0},
    "minecraft:particle_motion_dynamic": {},
    "minecraft:particle_appearance_billboard": {
        "size": [f"0.4 + {T} * 0.8", f"0.4 + {T} * 0.8"], "facing_camera_mode": "rotate_xyz",
        "uv": uvblock(128, 128)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.45), mix(CG, 0.45), mix(CB, 0.45), f"1.0 - {T} * {T}"]}}))

# ---- dodge wind: speed lines streaming PAST the dodger (opposite to dir_*), spread around the body axis ----
# lookat_direction: the streak is a camera-facing quad stretched along the particle's motion, so it is never edge-on
# (direction_x planes are).  From a camera behind the player, streaks parallel to the view axis converge to the
# vanishing point = classic radial speed lines; they are therefore spread wide (+-1.3 lateral, long 0.9-1.6 blocks).
N2 = "(v.dir_x * v.dir_x + v.dir_y * v.dir_y + v.dir_z * v.dir_z)"
DX = f"({N2} > 0 ? v.dir_x : 0)"
DY = f"({N2} > 0 ? v.dir_y : 0)"
DZ = f"({N2} > 0 ? v.dir_z : 1)"
LAT = "(v.particle_random_1 - 0.5) * 2.6"   # lateral spread along the horizontal perpendicular (-dz, 0, dx)
write("mb_u_dodge_wind", effect("mb_u:dodge_wind", "particles_add", "textures/particle/upgrade/spark_streak", {
    **burst(8),
    "minecraft:emitter_shape_point": {
        # y base 1.1 = chest height when spawned at the feet; x/z: lateral spread + start 0..1.6 ahead of the player
        "offset": [f"-{DZ} * ({LAT}) + {DX} * (v.particle_random_3 * 1.6)",
                   "1.1 + (v.particle_random_2 - 0.5) * 1.3",
                   f"{DX} * ({LAT}) + {DZ} * (v.particle_random_3 * 1.6)"],
        "direction": [f"-{DX}", f"-{DY}", f"-{DZ}"]},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.25},
    "minecraft:particle_initial_speed": 7,
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 0.5},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.9 + v.particle_random_4 * 0.7", "0.03 + v.particle_random_2 * 0.015"],
        "facing_camera_mode": "lookat_direction", "uv": uvblock(64, 8)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.6), mix(CG, 0.6), mix(CB, 0.6), f"math.sin(math.clamp({T} * 180, 0, 180)) * 0.9"]}}))

# ---- slash arc (script-only swing trail) ----
from PIL import ImageFilter


def tex_arc():  # 256x128: smile-shaped crescent band, bright core, soft glow, tapered ends, brighter "head" on the right
    S = 3
    W, H = 256 * S, 128 * S

    def band(thick, power):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        top, bot = [], []
        n = 160
        for i in range(n + 1):
            u = i / n * 2 - 1
            x = W / 2 + u * W * 0.47
            cy = H * 0.30 + (u * u) * H * 0.40            # smile: ends low, middle high
            t = thick * (1 - abs(u) ** power) * H
            top.append((x, cy - t / 2))
            bot.append((x, cy + t / 2))
        d.polygon(top + bot[::-1], fill=255)
        return im
    glow = band(0.34, 1.2).filter(ImageFilter.GaussianBlur(7 * S))
    mid = band(0.16, 1.4).filter(ImageFilter.GaussianBlur(1.5 * S))
    core = band(0.07, 1.7)
    a = ImageChops.lighter(ImageChops.lighter(glow.point(lambda v: int(v * 0.55)), mid.point(lambda v: int(v * 0.85))), core)
    grad = Image.linear_gradient("L").rotate(90).resize((W, H))          # 255 left -> 0 right after rotate; invert for head on right
    head = grad.point(lambda v: int(150 + 105 * (1 - v / 255)))
    a = ImageChops.multiply(a, head.point(lambda v: v)).point(lambda v: min(255, int(v * 1.0)))
    a = ImageChops.lighter(a, ImageChops.multiply(core, head))
    a = a.resize((256, 128), Image.LANCZOS)
    im = Image.new("RGBA", (256, 128), (255, 255, 255, 0))
    im.putalpha(a)
    im.save(TEX / "slash_arc.png")


tex_arc()
# one big camera-facing crescent. half-size = [1.3, 0.65] * v.s (default 1); roll = v.rot (+180 when v.flip < 0, a mirror for this
# symmetric shape); it slowly sweeps (rotation_rate) while it expands and fades over 0.22 s. constant count: 1.
SC = "((v.s > 0) ? v.s : 1)"
RL = "(v.rot + ((v.flip < 0) ? 180 : 0))"
SW = "((v.flip < 0) ? 90 : -90)"
write("mb_u_slash_arc", effect("mb_u:slash_arc", "particles_add", "textures/particle/upgrade/slash_arc", {
    **burst(1),
    "minecraft:emitter_shape_point": {},
    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.22},
    "minecraft:particle_initial_spin": {"rotation": RL, "rotation_rate": SW},
    "minecraft:particle_motion_dynamic": {},
    "minecraft:particle_appearance_billboard": {
        "size": [f"{SC} * (0.9 + {T} * 0.55)", f"{SC} * (0.45 + {T} * 0.28)"], "facing_camera_mode": "rotate_xyz",
        "uv": uvblock(256, 128)},
    "minecraft:particle_appearance_tinting": {"color": [
        mix(CR, 0.35), mix(CG, 0.35), mix(CB, 0.35), f"math.clamp((1 - {T}) * 2.2, 0, 1) * math.clamp({T} * 12 + 0.35, 0, 1)"]}}))
# trailing sparkle motes (script spawns it next to the arc): 4 constant, aura atlas mote (uv 0..16)
write("mb_u_slash_arc_mote", effect("mb_u:slash_arc_mote", "particles_add", "textures/particle/upgrade/aura_atlas", {
    **burst(4),
    "minecraft:emitter_shape_box": {"half_dimensions": [0.9, 0.3, 0.9], "direction": "outwards"},
    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.45)"},
    "minecraft:particle_initial_speed": "math.random(0.2, 0.9)",
    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.0},
    "minecraft:particle_appearance_billboard": {
        "size": ["0.05 + v.particle_random_1 * 0.05", "0.05 + v.particle_random_1 * 0.05"], "facing_camera_mode": "rotate_xyz",
        "uv": {"texture_width": 32, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}},
    "minecraft:particle_appearance_tinting": {"color": [mix(CR, 0.5), mix(CG, 0.5), mix(CB, 0.5), f"1.0 - {T}"]}}))
print("ok")

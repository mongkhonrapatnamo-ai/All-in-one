r"""สร้างโปรเจกต์ทดสอบ workspace/_arena_models สำหรับสนามทดลอง (v2 🎮) — โมเดล/อนิเมชันจาก RP

มีครบ: มอบของแพ็ก arena:golem (client_entity + animation controller + render controller ที่สลับรูปตาม property + locator)
· หมวก arena:hat (geometry แบบเก่า 1.8 + แอตแทชเอเบิลหมุนตอนใส่หัว) · ไม้ arena:wand (สคริปต์ playAnimation ผู้เล่น/มอบ
+ setProperty + spawnParticle) · พาร์ติเคิลมีรูป flipbook · arena:broken (แอตแทชเอเบิลพัง → สนามต้องแจ้งปัญหา)

ใช้:  python tests\make_arena_fixture.py   แล้วเปิด /v2/arena/?project=_arena_models
"""
import json, struct, zlib, uuid, pathlib, shutil, time

ROOT = pathlib.Path(__file__).resolve().parents[1] / "workspace" / "_arena_models"
B, R = ROOT / "build" / "BP", ROOT / "build" / "RP"


def png(path, w, h, fill):
    rows = b""
    for y in range(h):
        rows += b"\x00" + b"".join(bytes(fill(x, y)) for x in range(w))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def js(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


if ROOT.exists():
    shutil.rmtree(ROOT)
bp_uuid, rp_uuid = str(uuid.uuid4()), str(uuid.uuid4())
js(ROOT / "project.json", {"name": "_arena_models", "slug": "_arena_models", "mode": "code", "created": time.time(), "updated": time.time(), "files": []})
js(B / "manifest.json", {"format_version": 2, "header": {"name": "_arena_models BP", "description": "Moonveil bunny BP", "uuid": bp_uuid, "version": [1, 0, 0], "min_engine_version": [1, 21, 80]},
                         "modules": [{"type": "data", "uuid": str(uuid.uuid4()), "version": [1, 0, 0]},
                                     {"type": "script", "language": "javascript", "uuid": str(uuid.uuid4()), "version": [1, 0, 0], "entry": "scripts/main.js"}],
                         "dependencies": [{"uuid": rp_uuid, "version": [1, 0, 0]}, {"module_name": "@minecraft/server", "version": "2.0.0"}]})
js(R / "manifest.json", {"format_version": 2, "header": {"name": "_arena_models RP", "description": "Moonveil bunny RP", "uuid": rp_uuid, "version": [1, 0, 0], "min_engine_version": [1, 21, 80]},
                         "modules": [{"type": "resources", "uuid": str(uuid.uuid4()), "version": [1, 0, 0]}]})

# ---------------- BP ----------------
js(B / "entities" / "golem.json", {"format_version": "1.21.0", "minecraft:entity": {
    "description": {"identifier": "arena:golem", "is_spawnable": True, "is_summonable": True,
                    "properties": {"arena:glow": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True}}},
    "components": {"minecraft:health": {"value": 30, "max": 30}, "minecraft:collision_box": {"width": 0.9, "height": 1.6},
                   "minecraft:physics": {}, "minecraft:type_family": {"family": ["golem", "mob"]}}}})
js(B / "items" / "hat.json", {"format_version": "1.21.0", "minecraft:item": {"description": {"identifier": "arena:hat"},
    "components": {"minecraft:icon": "arena_hat", "minecraft:display_name": {"value": "Test Hat"}, "minecraft:wearable": {"slot": "slot.armor.head", "protection": 1}}}})
js(B / "items" / "wand.json", {"format_version": "1.21.0", "minecraft:item": {"description": {"identifier": "arena:wand"},
    "components": {"minecraft:icon": "arena_wand", "minecraft:display_name": {"value": "Anim Wand"}, "minecraft:use_modifiers": {"use_duration": 0.2}}}})
(B / "scripts").mkdir(parents=True, exist_ok=True)
(B / "scripts" / "main.js").write_text("""import { world, system } from "@minecraft/server";

let golem = null;
world.afterEvents.worldLoad.subscribe(() => {
  system.runTimeout(() => {
    const p = world.getAllPlayers()[0];
    if (!p) return;
    golem = p.dimension.spawnEntity("arena:golem", { x: p.location.x + 3, y: p.location.y, z: p.location.z + 4 });
  }, 10);
});

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (itemStack.typeId !== "arena:wand") return;
  source.playAnimation("animation.arena_test.dance");
  if (golem?.isValid) {
    golem.playAnimation("animation.golem.wave", { blendOutTime: 0.3 });
    golem.setProperty("arena:glow", golem.getProperty("arena:glow") ? 0 : 1);
  }
  source.dimension.spawnParticle("arena:spark", { x: source.location.x, y: source.location.y + 1.5, z: source.location.z + 1 });
});
""", encoding="utf-8")

# ---------------- RP: textures ----------------
def golem_tex(glow):
    def f(x, y):
        # หัว (uv 0,0 · 8x8x8): หน้า = ส้มมีตา, ข้าง = เทา, บน = เขียว
        if y < 16 and x < 32:
            if 8 <= x < 16 and 8 <= y < 16:                 # หน้า (north)
                if y in (11, 12) and x in (9, 10, 13, 14): return (255, 255, 255, 255) if not glow else (80, 255, 255, 255)
                return (230, 140, 50, 255)
            if 8 <= x < 16 and y < 8: return (60, 200, 60, 255)    # บน
            if 16 <= x < 24 and y < 8: return (40, 40, 40, 255)     # ล่าง
            if 24 <= x < 32 and 8 <= y: return (90, 60, 140, 255)  # หลัง (south)
            return (150, 150, 150, 255)
        if 16 <= y < 32 and 16 <= x < 40: return (60, 90, 200, 255) if not glow else (60, 220, 255, 255)   # ตัว
        if 16 <= y < 32 and 40 <= x < 56: return (200, 180, 120, 255)                                       # แขน
        if 16 <= y < 32 and x < 16: return (90, 70, 50, 255)                                                # ขา
        if 32 <= y < 40 and x < 8: return (255, 230, 0, 255)                                                # หนวด
        return (0, 0, 0, 0)
    return f
png(R / "textures" / "entity" / "golem.png", 64, 64, golem_tex(False))
png(R / "textures" / "entity" / "golem_glow.png", 64, 64, golem_tex(True))
png(R / "textures" / "models" / "arena_hat.png", 32, 32, lambda x, y: (200, 30, 30, 255) if y < 11 else (30, 30, 30, 255) if y < 21 else (0, 0, 0, 0))
png(R / "textures" / "items" / "arena_hat.png", 16, 16, lambda x, y: (200, 30, 30, 255) if 4 <= y < 12 and 2 <= x < 14 else (0, 0, 0, 0))
png(R / "textures" / "items" / "arena_wand.png", 16, 16, lambda x, y: (255, 220, 60, 255) if abs(x - (15 - y)) <= 1 else (0, 0, 0, 0))
# พาร์ติเคิล: 2 เฟรม (ซ้าย = ดาวเหลือง · ขวา = ดาวฟ้า)
png(R / "textures" / "particle" / "arena_spark.png", 32, 16,
    lambda x, y: ((255, 230, 40, 255) if x < 16 else (60, 200, 255, 255)) if abs((x % 16) - 7.5) + abs(y - 7.5) < 7 else (0, 0, 0, 0))
js(R / "textures" / "item_texture.json", {"resource_pack_name": "arena", "texture_name": "atlas.items",
    "texture_data": {"arena_hat": {"textures": "textures/items/arena_hat"}, "arena_wand": {"textures": "textures/items/arena_wand"}}})
js(R / "texts" / "en_US.lang", {})
(R / "texts" / "en_US.lang").write_text("entity.arena:golem.name=Test Golem\n", encoding="utf-8")

# ---------------- RP: geometry ----------------
js(R / "models" / "entity" / "golem.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
    "description": {"identifier": "geometry.arena_golem", "texture_width": 64, "texture_height": 64},
    "bones": [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "body", "parent": "root", "pivot": [0, 12, 0], "cubes": [{"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]}]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [
            {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]},
            {"origin": [-1, 25, -6], "size": [2, 2, 2], "uv": {"north": {"uv": [0, 32], "uv_size": [2, 2]}, "east": {"uv": [0, 32], "uv_size": [2, 2]},
                                                             "west": {"uv": [0, 32], "uv_size": [2, 2]}, "up": {"uv": [0, 32], "uv_size": [2, 2]}, "down": {"uv": [0, 32], "uv_size": [2, 2]}},
             "pivot": [0, 26, -5], "rotation": [0, 0, 45]}]},
        {"name": "antenna", "parent": "head", "pivot": [0, 32, 0], "rotation": [0, 0, 15], "cubes": [{"origin": [-0.5, 32, -0.5], "size": [1, 6, 1], "uv": [0, 32], "inflate": 0.1}]},
        {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [{"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}]},
        {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0], "mirror": True, "cubes": [{"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}]},
        {"name": "rightLeg", "parent": "root", "pivot": [-2, 12, 0], "cubes": [{"origin": [-4, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}]},
        {"name": "leftLeg", "parent": "root", "pivot": [2, 12, 0], "mirror": True, "cubes": [{"origin": [0, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}]},
    ]}]})
js(R / "models" / "entity" / "hat.geo.json", {"format_version": "1.8.0", "geometry.arena_hat": {"texturewidth": 32, "textureheight": 32, "bones": [
    {"name": "head", "pivot": [0, 24, 0]},
    {"name": "hat", "parent": "head", "pivot": [0, 32, 0], "cubes": [{"origin": [-5, 32, -5], "size": [10, 1, 10], "uv": [0, 0]}, {"origin": [-3, 33, -3], "size": [6, 4, 6], "uv": [0, 11]}]},
]}})

# ---------------- RP: client entity / attachable / controllers ----------------
js(R / "entity" / "golem.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": "arena:golem", "materials": {"default": "entity_alphatest"},
    "textures": {"default": "textures/entity/golem", "glow": "textures/entity/golem_glow"},
    "geometry": {"default": "geometry.arena_golem"},
    "render_controllers": ["controller.render.arena_golem"],
    "animations": {"move": "controller.animation.arena_golem.move", "walk": "animation.golem.walk", "idle": "animation.golem.idle", "look": "animation.golem.look"},
    "particle_effects": {"spark": "arena:spark"},
    "scripts": {"initialize": ["v.spin = 0;"], "pre_animation": ["v.spin = v.spin + q.delta_time * 0;", "v.sway = math.sin(q.life_time * 120) * 6;"], "animate": ["move", "look"], "scale": "1.0"}}}})
js(R / "render_controllers" / "golem.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {"controller.render.arena_golem": {
    "arrays": {"textures": {"Array.skins": ["Texture.default", "Texture.glow"]}},
    "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.skins[q.property('arena:glow')]"],
    "part_visibility": [{"*": True}, {"antenna": "q.property('arena:glow')"}]}}})
js(R / "animation_controllers" / "golem.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": {"controller.animation.arena_golem.move": {
    "initial_state": "default",
    "states": {"default": {"animations": ["idle"], "transitions": [{"walking": "q.is_moving"}], "blend_transition": 0.2},
               "walking": {"animations": [{"walk": "q.modified_move_speed * 1.2"}], "transitions": [{"default": "!q.is_moving"}], "blend_transition": 0.2,
                           "particle_effects": [{"effect": "spark", "locator": "top"}]}}}}})
js(R / "animations" / "golem.animation.json", {"format_version": "1.8.0", "animations": {
    "animation.golem.walk": {"loop": True, "bones": {
        "rightLeg": {"rotation": ["math.cos(q.anim_time * 360) * 40", 0, 0]}, "leftLeg": {"rotation": ["-math.cos(q.anim_time * 360) * 40", 0, 0]},
        "rightArm": {"rotation": ["-math.cos(q.anim_time * 360) * 30", 0, 0]}, "leftArm": {"rotation": ["math.cos(q.anim_time * 360) * 30", 0, 0]}}},
    "animation.golem.idle": {"loop": True, "animation_length": 2, "bones": {
        "body": {"position": {"0.0": [0, 0, 0], "1.0": {"post": [0, -0.6, 0], "lerp_mode": "catmullrom"}, "2.0": [0, 0, 0]}},
        "antenna": {"rotation": [0, 0, "v.sway"]}}},
    "animation.golem.look": {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation", 0, 0]}}},
    "animation.golem.wave": {"loop": False, "animation_length": 1.5, "bones": {
        "rightArm": {"rotation": {"0.0": [0, 0, 0], "0.3": [0, 0, 150], "0.6": [0, 0, 120], "0.9": [0, 0, 150], "1.5": [0, 0, 0]}}},
        "particle_effects": {"0.3": {"effect": "spark", "locator": "top"}}},
}})
js(R / "animations" / "player_dance.animation.json", {"format_version": "1.8.0", "animations": {
    "animation.arena_test.dance": {"loop": False, "animation_length": 2, "bones": {
        "rightArm": {"rotation": {"0.0": [0, 0, 0], "0.5": [0, 0, 160], "1.0": [0, 0, 20], "1.5": [0, 0, 160], "2.0": [0, 0, 0]}},
        "leftArm": {"rotation": {"0.0": [0, 0, 0], "0.5": [0, 0, -160], "1.0": [0, 0, -20], "1.5": [0, 0, -160], "2.0": [0, 0, 0]}},
        "body": {"rotation": {"0.0": [0, 0, 0], "1.0": [0, 360, 0], "2.0": [0, 720, 0]}}}},
    "animation.arena_hat.spin": {"loop": True, "bones": {"hat": {"rotation": [0, "q.anim_time * 90", 0], "position": [0, "math.sin(q.anim_time * 180) * 0.5", 0]}}},
}})
js(R / "attachables" / "hat.attachable.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
    "identifier": "arena:hat", "materials": {"default": "armor", "enchanted": "armor_enchanted"},
    "textures": {"default": "textures/models/arena_hat", "enchanted": "textures/misc/enchanted_item_glint"},
    "geometry": {"default": "geometry.arena_hat"}, "animations": {"spin": "animation.arena_hat.spin"},
    "scripts": {"parent_setup": "variable.helmet_layer_visible = 0.0;", "animate": [{"spin": "c.item_slot == 'head'"}]},
    "render_controllers": ["controller.render.armor"]}}})
# แอตแทชเอเบิลพัง: geometry ไม่มี + อนิเมชันไม่มี → สนามต้องแจ้งปัญหา
js(B / "items" / "broken.json", {"format_version": "1.21.0", "minecraft:item": {"description": {"identifier": "arena:broken"},
    "components": {"minecraft:icon": "arena_wand", "minecraft:display_name": {"value": "Broken"}}}})
js(R / "attachables" / "broken.attachable.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
    "identifier": "arena:broken", "materials": {"default": "entity_alphatest"}, "textures": {"default": "textures/entity/nothing_here"},
    "geometry": {"default": "geometry.does_not_exist"}, "animations": {"hold": "animation.not_in_pack"},
    "scripts": {"animate": ["hold"]}, "render_controllers": ["controller.render.item_default"]}}})
# locator สำหรับพาร์ติเคิล (หัวมอบ)
geo = json.loads((R / "models" / "entity" / "golem.geo.json").read_text(encoding="utf-8"))
geo["minecraft:geometry"][0]["bones"][2]["locators"] = {"top": [0, 34, 0]}
js(R / "models" / "entity" / "golem.geo.json", geo)
js(R / "particles" / "spark.particle.json", {"format_version": "1.10.0", "particle_effect": {
    "description": {"identifier": "arena:spark", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/arena_spark"}},
    "components": {
        "minecraft:emitter_rate_instant": {"num_particles": 12},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "1 + v.particle_random_1"},
        "minecraft:particle_initial_speed": 3,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -4, 0], "linear_drag_coefficient": 1},
        "minecraft:particle_appearance_billboard": {"size": [0.15, 0.15], "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": 32, "texture_height": 16, "flipbook": {"base_UV": [0, 0], "size_UV": [16, 16], "step_UV": [16, 0], "frames_per_second": 4, "max_frame": 2, "loop": True}}},
    }}})
print("ok", ROOT)

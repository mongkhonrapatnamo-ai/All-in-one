# -*- coding: utf-8 -*-
"""schema เขียนเองสำหรับไฟล์ที่ Mojang ไม่มี schema ทางการให้ (ไว้ให้ตัวแก้โค้ดเติมคำ + ขีดเส้นแดง)

อิงรูปแบบที่ใช้ได้จริงในแพ็กของ Project moon + เอกสาร bedrock-samples — ไม่เข้มจนเกินไป (additionalProperties เปิด)
เพราะเกมยอมหลายรูปแบบ ถ้าเข้มเกินจะขีดแดงของที่ใช้ได้จริง
"""
from __future__ import annotations

V3 = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
MOLANG = {"type": ["string", "number"], "description": "Molang เช่น q.anim_time * 30 หรือตัวเลข"}
MOLANG3 = {"type": "array", "items": MOLANG, "minItems": 3, "maxItems": 3}
UUID = {"type": "string", "pattern": "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
        "description": "uuid ห้ามซ้ำกับแพ็กอื่น"}
VER = {"type": "array", "items": {"type": "integer"}, "minItems": 3, "maxItems": 3, "description": "[major, minor, patch]"}
DRAFT = "http://json-schema.org/draft-07/schema#"
FV = {"type": "string", "examples": ["1.10.0", "1.8.0", "1.12.0", "1.20.0"]}


def doc(title: str, root_key: str, inner: dict, fv_examples=None, extra: dict | None = None) -> dict:
    props = {"format_version": {**FV, **({"examples": fv_examples} if fv_examples else {})}, root_key: inner}
    props.update(extra or {})
    return {"$schema": DRAFT, "title": title, "type": "object", "properties": props, "required": ["format_version", root_key]}


MANIFEST = {"$schema": DRAFT, "title": "manifest.json", "type": "object", "required": ["format_version", "header", "modules"], "properties": {
    "format_version": {"enum": [2, 3], "description": "ใช้ 2 (แพ็กทั่วไป)"},
    "header": {"type": "object", "required": ["name", "uuid", "version"], "properties": {
        "name": {"type": "string", "description": "ชื่อแพ็กในเกม เช่น \"Moon Blade BP\""},
        "description": {"type": "string", "description": "เช่น \"Moonveil bunny BP\""},
        "uuid": UUID, "version": VER, "min_engine_version": {**VER, "description": "เวอร์ชันเกมขั้นต่ำ เช่น [1, 21, 80]"},
        "pack_scope": {"enum": ["global", "world", "any"]}, "base_game_version": VER, "lock_template_options": {"type": "boolean"}}},
    "modules": {"type": "array", "items": {"type": "object", "required": ["type", "uuid", "version"], "properties": {
        "type": {"enum": ["data", "resources", "script", "skin_pack", "world_template", "interface"],
                 "description": "BP = data (+ script), RP = resources"},
        "uuid": UUID, "version": VER, "description": {"type": "string"},
        "language": {"enum": ["javascript"]}, "entry": {"type": "string", "description": "เช่น scripts/main.js"}}}},
    "dependencies": {"type": "array", "items": {"type": "object", "properties": {
        "uuid": UUID, "version": {"oneOf": [VER, {"type": "string"}]},
        "module_name": {"enum": ["@minecraft/server", "@minecraft/server-ui", "@minecraft/server-gametest", "@minecraft/server-net",
                                 "@minecraft/server-admin", "@minecraft/debug-utilities"]}}}},
    "capabilities": {"type": "array", "items": {"enum": ["script_eval", "experimental_custom_ui", "chemistry", "raytraced", "pbr"]}},
    "metadata": {"type": "object", "properties": {"authors": {"type": "array", "items": {"type": "string"}}, "license": {"type": "string"},
                                                   "url": {"type": "string"}, "generated_with": {"type": "object"}}},
    "settings": {"type": "array"}}}

ANIM_MAP = {"type": "object", "description": "ชื่อสั้น → animation.xxx / controller.animation.xxx",
            "additionalProperties": {"type": "string"}}
SCRIPTS = {"type": "object", "properties": {
    "pre_animation": {"type": "array", "items": {"type": "string"}},
    "initialize": {"type": "array", "items": {"type": "string"}},
    "animate": {"type": "array", "items": {"oneOf": [{"type": "string"}, {"type": "object", "additionalProperties": MOLANG}]},
                "description": "ชื่อสั้นจาก animations หรือ {\"ชื่อ\": \"เงื่อนไข Molang\"}"},
    "parent_setup": {"type": "string", "description": "เช่น variable.helmet_layer_visible = 0.0;"},
    "scale": MOLANG, "should_update_bones_and_effects_offscreen": {"type": "boolean"}}}
CLIENT_DESC = {"type": "object", "required": ["identifier"], "properties": {
    "identifier": {"type": "string"},
    "materials": {"type": "object", "additionalProperties": {"type": "string"},
                  "description": "default: entity_alphatest · enchanted: entity_alphatest_glint · ชุดเกราะ: armor"},
    "textures": {"type": "object", "additionalProperties": {"type": "string"}, "description": "เช่น textures/entity/xxx"},
    "geometry": {"type": "object", "additionalProperties": {"type": "string"}, "description": "เช่น geometry.xxx"},
    "animations": ANIM_MAP, "scripts": SCRIPTS,
    "render_controllers": {"type": "array", "items": {"oneOf": [{"type": "string"}, {"type": "object", "additionalProperties": MOLANG}]},
                           "description": "controller.render.item_default / controller.render.armor / ของแพ็กเอง"},
    "particle_effects": {"type": "object", "additionalProperties": {"type": "string"}},
    "sound_effects": {"type": "object", "additionalProperties": {"type": "string"}},
    "enable_attachables": {"type": "boolean"}, "hide_armor": {"type": "boolean"},
    "spawn_egg": {"type": "object", "properties": {"base_color": {"type": "string"}, "overlay_color": {"type": "string"},
                                                    "texture": {"type": "string"}, "texture_index": {"type": "integer"}}},
    "item": {"type": "object"}}}

ATTACHABLE = doc("Attachable (ของที่ถือ/ใส่แล้วเห็นบนตัว)", "minecraft:attachable",
                 {"type": "object", "properties": {"description": CLIENT_DESC}, "required": ["description"]}, ["1.10.0", "1.8.0"])
CLIENT_ENTITY = doc("Client entity (หน้าตาเอนทิตี้ใน RP)", "minecraft:client_entity",
                    {"type": "object", "properties": {"description": CLIENT_DESC}, "required": ["description"]}, ["1.10.0", "1.8.0"])

BONE_ANIM = {"type": "object", "properties": {
    "rotation": {"oneOf": [MOLANG3, MOLANG, {"type": "object"}]}, "position": {"oneOf": [MOLANG3, MOLANG, {"type": "object"}]},
    "scale": {"oneOf": [MOLANG3, MOLANG, {"type": "object"}]}, "relative_to": {"type": "object"}}}
ANIMATION = doc("Animation", "animations", {"type": "object", "propertyNames": {"pattern": "^animation\\."},
                "description": "ชื่อต้องขึ้นต้นด้วย animation.", "additionalProperties": {"type": "object", "properties": {
                    "loop": {"oneOf": [{"type": "boolean"}, {"enum": ["hold_on_last_frame"]}]},
                    "animation_length": {"type": "number"}, "anim_time_update": MOLANG, "blend_weight": MOLANG,
                    "override_previous_animation": {"type": "boolean"}, "start_delay": MOLANG, "loop_delay": MOLANG,
                    "bones": {"type": "object", "additionalProperties": BONE_ANIM,
                              "description": "ชื่อ bone ต้องตรงกับในโมเดล (ของผู้เล่น: head body rightArm leftArm rightLeg leftLeg …)"},
                    "sound_effects": {"type": "object"}, "particle_effects": {"type": "object"}, "timeline": {"type": "object"}}}},
                ["1.8.0", "1.10.0"])
STATE = {"type": "object", "properties": {
    "animations": {"type": "array", "items": {"oneOf": [{"type": "string"}, {"type": "object", "additionalProperties": MOLANG}]}},
    "transitions": {"type": "array", "items": {"type": "object", "additionalProperties": MOLANG},
                    "description": "[{\"state_name\": \"เงื่อนไข Molang\"}]"},
    "on_entry": {"type": "array", "items": {"type": "string"}}, "on_exit": {"type": "array", "items": {"type": "string"}},
    "blend_transition": {"type": "number"}, "blend_via_shortest_path": {"type": "boolean"},
    "particle_effects": {"type": "array"}, "sound_effects": {"type": "array"}, "variables": {"type": "object"}}}
ANIM_CONTROLLER = doc("Animation controller", "animation_controllers", {"type": "object", "propertyNames": {"pattern": "^controller\\.animation\\."},
                      "additionalProperties": {"type": "object", "required": ["states"], "properties": {
                          "initial_state": {"type": "string", "default": "default"},
                          "states": {"type": "object", "additionalProperties": STATE}}}}, ["1.10.0"])
RENDER_CONTROLLER = doc("Render controller", "render_controllers", {"type": "object", "propertyNames": {"pattern": "^controller\\.render\\."},
                        "additionalProperties": {"type": "object", "properties": {
                            "arrays": {"type": "object"}, "geometry": {"type": "string", "description": "เช่น Geometry.default"},
                            "materials": {"type": "array", "items": {"type": "object"}},
                            "textures": {"type": "array", "items": {"type": "string"}, "description": "เช่น [\"Texture.default\"]"},
                            "part_visibility": {"type": "array", "items": {"type": "object"}},
                            "color": {"type": "object"}, "overlay_color": {"type": "object"}, "is_hurt_color": {"type": "object"},
                            "on_fire_color": {"type": "object"}, "uv_anim": {"type": "object"}, "light_color_multiplier": MOLANG,
                            "ignore_lighting": {"type": "boolean"}, "filter_lighting": {"type": "boolean"}}}}, ["1.8.0", "1.10.0"])
CUBE = {"type": "object", "properties": {
    "origin": V3, "size": V3, "uv": {"oneOf": [{"type": "array", "items": {"type": "number"}}, {"type": "object"}]},
    "inflate": {"type": "number"}, "mirror": {"type": "boolean"}, "pivot": V3, "rotation": V3, "reset": {"type": "boolean"}}}
GEOMETRY = {"$schema": DRAFT, "title": "Geometry (โมเดล)", "type": "object", "properties": {
    "format_version": {"type": "string", "examples": ["1.12.0", "1.16.0", "1.21.0"]},
    "minecraft:geometry": {"type": "array", "items": {"type": "object", "properties": {
        "description": {"type": "object", "required": ["identifier"], "properties": {
            "identifier": {"type": "string", "pattern": "^geometry\\.", "description": "ต้องขึ้นต้นด้วย geometry."},
            "texture_width": {"type": "number"}, "texture_height": {"type": "number"},
            "visible_bounds_width": {"type": "number"}, "visible_bounds_height": {"type": "number"}, "visible_bounds_offset": V3}},
        "bones": {"type": "array", "items": {"type": "object", "required": ["name"], "properties": {
            "name": {"type": "string"}, "parent": {"type": "string"}, "pivot": V3, "rotation": V3, "mirror": {"type": "boolean"},
            "inflate": {"type": "number"}, "binding": {"type": "string", "description": "เช่น q.item_slot_to_bone_name(c.item_slot)"},
            "cubes": {"type": "array", "items": CUBE}, "locators": {"type": "object"}, "poly_mesh": {"type": "object"},
            "texture_meshes": {"type": "array"}}}}}}}}}
ATLAS = {"$schema": DRAFT, "title": "Texture atlas", "type": "object", "required": ["texture_data"], "properties": {
    "resource_pack_name": {"type": "string"}, "texture_name": {"enum": ["atlas.items", "atlas.terrain"]},
    "padding": {"type": "integer"}, "num_mip_levels": {"type": "integer"},
    "texture_data": {"type": "object", "additionalProperties": {"type": "object", "properties": {
        "textures": {"oneOf": [{"type": "string"}, {"type": "array"}, {"type": "object"}],
                     "description": "path รูปไม่ต้องมี .png เช่น textures/items/mb_sword"}}}}}}
SOUND_DEFS = {"$schema": DRAFT, "title": "sound_definitions.json", "type": "object", "properties": {
    "format_version": {"type": "string", "examples": ["1.20.20", "1.14.0"]},
    "sound_definitions": {"type": "object", "description": "ชื่อเสียง (เช่น mb.skill.boom) → ไฟล์", "additionalProperties": {"type": "object", "properties": {
        "category": {"enum": ["ambient", "block", "bottle", "bucket", "hostile", "music", "neutral", "player", "record", "ui", "weather"]},
        "min_distance": {"type": "number"}, "max_distance": {"type": "number"}, "subtitle": {"type": "string"},
        "sounds": {"type": "array", "items": {"oneOf": [{"type": "string"}, {"type": "object", "properties": {
            "name": {"type": "string", "description": "path ไม่ต้องมี .ogg เช่น sounds/mb/boom"}, "volume": {"type": "number"},
            "pitch": {"type": "number"}, "weight": {"type": "integer"}, "stream": {"type": "boolean"},
            "is3D": {"type": "boolean"}, "load_on_low_memory": {"type": "boolean"}}}]}}}}}}}
ITEM_KEY = {"oneOf": [{"type": "string"}, {"type": "object", "properties": {"item": {"type": "string"}, "data": {"type": "integer"},
                                                                          "count": {"type": "integer"}, "tag": {"type": "string"}}}]}
RECIPE_DESC = {"type": "object", "properties": {"identifier": {"type": "string"}}, "required": ["identifier"]}
TAGS = {"type": "array", "items": {"type": "string"}, "description": "crafting_table / furnace / smithing_table …"}
RECIPE = {"$schema": DRAFT, "title": "Recipe (สูตรคราฟต์)", "type": "object", "properties": {
    "format_version": {"type": "string", "examples": ["1.20.10", "1.12"]},
    "minecraft:recipe_shaped": {"type": "object", "properties": {
        "description": RECIPE_DESC, "tags": TAGS, "pattern": {"type": "array", "items": {"type": "string", "maxLength": 3}, "maxItems": 3,
                                                              "description": "เช่น [\"#\", \"#\", \"|\"]"},
        "key": {"type": "object", "additionalProperties": ITEM_KEY}, "result": {"oneOf": [ITEM_KEY, {"type": "array"}]},
        "unlock": {"type": ["array", "object"]}, "priority": {"type": "integer"}, "assume_symmetry": {"type": "boolean"}}},
    "minecraft:recipe_shapeless": {"type": "object", "properties": {
        "description": RECIPE_DESC, "tags": TAGS, "ingredients": {"type": "array", "items": ITEM_KEY},
        "result": {"oneOf": [ITEM_KEY, {"type": "array"}]}, "unlock": {"type": ["array", "object"]}, "priority": {"type": "integer"}}},
    "minecraft:recipe_furnace": {"type": "object", "properties": {
        "description": RECIPE_DESC, "tags": TAGS, "input": ITEM_KEY, "output": ITEM_KEY}},
    "minecraft:recipe_smithing_transform": {"type": "object"}, "minecraft:recipe_brewing_mix": {"type": "object"}}}
LOOT = {"$schema": DRAFT, "title": "Loot table (ของดรอป)", "type": "object", "properties": {
    "pools": {"type": "array", "items": {"type": "object", "properties": {
        "rolls": {"oneOf": [{"type": "integer"}, {"type": "object", "properties": {"min": {"type": "integer"}, "max": {"type": "integer"}}}]},
        "bonus_rolls": {"type": "number"}, "conditions": {"type": "array"}, "tiers": {"type": "object"},
        "entries": {"type": "array", "items": {"type": "object", "properties": {
            "type": {"enum": ["item", "loot_table", "empty"]}, "name": {"type": "string", "description": "เช่น minecraft:diamond"},
            "weight": {"type": "integer"}, "quality": {"type": "integer"}, "functions": {"type": "array", "items": {"type": "object", "properties": {
                "function": {"enum": ["set_count", "set_data", "enchant_randomly", "enchant_with_levels", "looting_enchant", "set_name",
                                      "set_lore", "furnace_smelt", "set_damage", "random_block_state", "specific_enchants", "explosion_decay"]},
                "count": {}}}}, "conditions": {"type": "array"}}}}}}}}}
BLOCK = doc("Block", "minecraft:block", {"type": "object", "properties": {
    "description": {"type": "object", "required": ["identifier"], "properties": {
        "identifier": {"type": "string"}, "menu_category": {"type": "object", "properties": {
            "category": {"enum": ["construction", "nature", "equipment", "items", "none"]}, "group": {"type": "string"}}},
        "states": {"type": "object"}, "traits": {"type": "object"}}},
    "components": {"type": "object", "properties": {k: {} for k in (
        "minecraft:geometry", "minecraft:material_instances", "minecraft:collision_box", "minecraft:selection_box",
        "minecraft:destructible_by_mining", "minecraft:destructible_by_explosion", "minecraft:friction", "minecraft:light_emission",
        "minecraft:light_dampening", "minecraft:loot", "minecraft:map_color", "minecraft:display_name", "minecraft:flammable",
        "minecraft:transformation", "minecraft:placement_filter", "minecraft:tick", "minecraft:custom_components",
        "minecraft:crafting_table", "minecraft:redstone_conductivity", "minecraft:item_visual")}},
    "permutations": {"type": "array"}, "events": {"type": "object"}}}, ["1.21.80", "1.20.80"])

SCHEMAS = {
    "manifest": MANIFEST, "attachable": ATTACHABLE, "client_entity": CLIENT_ENTITY, "animation": ANIMATION,
    "animation_controller": ANIM_CONTROLLER, "render_controller": RENDER_CONTROLLER, "geometry": GEOMETRY,
    "atlas": ATLAS, "sound_definitions": SOUND_DEFS, "recipe": RECIPE, "loot_table": LOOT, "block": BLOCK,
}

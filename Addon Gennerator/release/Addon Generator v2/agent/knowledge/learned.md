# ความรู้ที่เรียนจาก Project moon (สร้างอัตโนมัติ — อย่าแก้มือ)
แพ็กไม่ซ้ำ: 153 · ไอเทม: 697 · attachable: 1577 · สคริปต์: 171

## คอมโพเนนต์ไอเทมที่ใช้จริง (มากไปน้อย)
minecraft:icon ×695, minecraft:max_stack_size ×695, minecraft:display_name ×657, minecraft:hand_equipped ×555, minecraft:use_modifiers ×514, minecraft:food ×489, minecraft:cooldown ×383, minecraft:wearable ×126, minecraft:allow_off_hand ×117, minecraft:glint ×111, minecraft:can_destroy_in_creative ×105, minecraft:enchantable ×81, minecraft:tags ×80, minecraft:durability ×65, minecraft:damage ×51, minecraft:should_despawn ×44, minecraft:creative_category ×27, minecraft:hover_text_color ×24, mb:skill_doll ×9, minecraft:stacked_by_data ×8, bunny:cosmetic_menu ×8, minecraft:on_hit ×5, minecraft:repairable ×4, minecraft:foil ×3, rl:skill_doll ×2, rl:wardrobe ×2, minecraft:use_animation ×2, minecraft:geometry ×2, minecraft:material_instances ×2, minecraft:render_offsets ×2, mb:menu ×2, item:has_durability ×1, minecraft:stack_by_data ×1, minecraft:entity_placer ×1, minecraft:rarity ×1, minecraft:max_damage ×1, mb:menu_1 ×1

## @minecraft/server ที่ใช้
2.7.0 ×24, 1.14.0 ×8, 1.10.0 ×2, 1.11.0 ×2, 2.0.0 ×1, 2.3.0 ×1, 1.6.0 ×1, 1.13.0 ×1

## event ที่สคริปต์ใช้
system.beforeEvents.startup ×25, world.afterEvents.playerSpawn ×19, world.afterEvents.playerLeave ×17, world.beforeEvents.chatSend ×13, world.afterEvents.itemUse ×11, world.beforeEvents.entityHurt ×9, world.afterEvents.itemUseOn ×8, world.afterEvents.entityHurt ×7, world.afterEvents.itemStartUse ×6, world.afterEvents.entityHitEntity ×6, system.afterEvents.scriptEventReceive ×6, world.afterEvents.entityDie ×5, world.afterEvents.entityHitBlock ×4, world.beforeEvents.playerInteractWithBlock ×3, world.afterEvents.playerButtonInput ×3, world.afterEvents.playerSwingStart ×3, world.beforeEvents.effectAdd ×3, world.afterEvents.itemCompleteUse ×3, world.beforeEvents.itemUse ×2, world.afterEvents.itemStopUse ×2, world.afterEvents.itemReleaseUse ×2, world.afterEvents.projectileHitEntity ×1, world.afterEvents.worldInitialize ×1

## เสียงที่ใช้ในสกิลจริง
armor.equip_leather, beacon.activate, random.break, mob.endermen.portal, mb.skill.ink_strike, note.bass, random.orb, random.explode, use.gravel, use.grass, mb.judgement_music, mb.skill.ink_blast, mob.blaze.shoot, random.glass, ambient.weather.thunder, mb.skill.crow_cry, mob.phantom.swoop, mb.skill.stone_blast, armor.equip_generic, rl.skill.volt, rl.skill.mark, rl.skill.cage, rl.skill.nova, mob.bat.takeoff, mob.player.bow_ding, random.levelup, ambient.cave

## พาร์ติเคิลที่เรียกจากสคริปต์
minecraft:basic_smoke_particle, mb:yanyu_shield, minecraft:snowflake_particle, minecraft:player, minecraft:item, shadow:nova_bolts, shadow:volt_heal, mb:judgement_ring1, mb:judgement_ring2, mb:judgement_ring3, mb:judgement_eye, mb:judgement_smoke_wall, mb:judgement_endrod_ground, mb:judgement_aura2, mb:judgement_rain, mb:ranka_regen, mb:ranka_ulti_burst, mb:ranka_ulti_zone, mb:yanyu_circle, mb:yanyu_heal, mb:yanyu_ult_moon, op:ptc1.9-1, op:ptc1.9-2, op:ptc1.9-3, mb:ravella_heal_ring, mb:ravella_heal, mb:ravella_ulti, grow, minecraft:health, shadow:mark_apply, shadow:mark_expire, shadow:mark_saturn_follow, shadow:cage_ground, shadow:cage_crown, shadow:cage_arc, shadow:nova_ground, shadow:nova_wave, shadow:nova_arcs, shadow:brand_ring, shadow:brand_scan, shadow:brand_motes, mb_shield_aegis, mb:beam_sword, minecraft:explosion_particle, lotus:crit, mb:leaves_particle, mb:star_particle, mb:dark_meter, mb:judgement_impact_burst, mb:judgement_outro_smoke, mb:judgement_hit_mark, mb:judgement_aura1_1, mb:judgement_aura1_2, mb:wave_sword, mb:prison_o1, mb:blink_portal, mb:blink_endrod, minecraft:basic_portal_particle, minecraft:endrod

## เอฟเฟกต์ที่ใช้
slowness ×26, weakness ×8, resistance ×8, blindness ×8, slow_falling ×7, poison ×7, regeneration ×5, absorption ×5, invisibility ×4, strength ×3, speed ×3, jump_boost ×3, nausea ×2, credit ×2, levitation ×2, freezing ×1, glowing ×1

## ไอเทมถือ + แอนิเมชันถือ (ตัวอย่าง)
- mb:demon_spear [hold_main_hand] geo roots=['rightArm', 'body'] anim={"bone": {"scale": 1}, "bone2": {"scale": 0}}
- mb:demon_spear [hold_off_hand] geo roots=['rightArm', 'body'] anim={"bone": {"scale": 0}, "bone2": {"rotation": [180, 0, 79.9998], "scale": 1}}
- mb:mysword [hold_third_person] geo roots=['rightArm'] anim={"bone": {"rotation": [90, -2.5, -90], "position": [-6, 14.98572, 0.65429]}}
- mb:mysword [hold_first_person] geo roots=['rightArm'] anim={"bone": {"rotation": [30, 0, -132.5], "position": [-5.13058, 25.13821, 3.91858]}}
- mb:reigirisu [hold_main_hand] geo roots=['bone'] anim={}
- mb:sylvanis_axe [hold_main_hand] geo roots=['Body', 'LeftArm'] anim={"LeftArm": {"scale": 1}, "Body": {"scale": 0}}
- mb:sylvanis_axe [hold_off_hand] geo roots=['Body', 'LeftArm'] anim={"Body": {"scale": 1}, "LeftArm": {"scale": 0}}
- mb:sylvanis_axe [hold_third_person] geo roots=['Body', 'LeftArm'] anim={"LeftArm": {"rotation": [47.5, 0, 0], "position": [-18.6, 17, 0]}}
- mb:sylvanis_axe [hold_first_person] geo roots=['Body', 'LeftArm'] anim={"LeftArm": {"rotation": [43.0265, -7.7333, -41.3884], "position": [-21.58214, 17.06604, -4.58216]}, "Body": {"position": [0, 0, -8]}}
- mb:sylvanis_axe [hold_first_person_offhand] geo roots=['Body', 'LeftArm'] anim={"LeftArm": {"rotation": [43.0265, -7.7333, -41.3884], "position": [-49.29181, 47.15027, -1.10167], "scale": [1.1, 0, 0]}, "Body": {"position": [0, 0, -8]}}
- mb:yume_shirokane [hold_main_hand] geo roots=['bone2', 'bone'] anim={"bone": {"scale": 1}, "bone2": {"scale": 0}}
- mb:yume_shirokane [hold_off_hand] geo roots=['bone2', 'bone'] anim={"bone": {"scale": 0}, "bone2": {"scale": 1}}

// Function to apply knockback to entities in front of the player
// offsetForward: positive = forward, negative = backward
// offsetRight: positive = right, negative = left
export function knockbackEntityInFront(player, horizontalForce = 1.0, verticalForce = 0, range = 8, width = 4, offsetForward = 0, offsetRight = 0) {
    const playerPos = player.location;
    const viewDirection = player.getViewDirection();
    const dimension = player.dimension;

    // Right vector (2D XZ): right = (-forward.z, forward.x)
    const rightDirection = {
        x: -viewDirection.z,
        z: viewDirection.x
    };

    // Knockback area origin after shifting from the player position
    const originPos = {
        x: playerPos.x + (viewDirection.x * offsetForward) + (rightDirection.x * offsetRight),
        y: playerPos.y,
        z: playerPos.z + (viewDirection.z * offsetForward) + (rightDirection.z * offsetRight)
    };
    
    // Find entities around the player
    const entities = dimension.getEntities({
        location: originPos,
        maxDistance: Math.abs(offsetForward) + Math.abs(offsetRight) + range + width,
        excludeTypes: [
            "item",
            "xp_orb",
            "armor_stand"
        ],
        excludeFamilies: [
            "proj",
            "damage"
        ]
    });
    
    entities.forEach((entity) => {
        if (entity.id === player.id) return;

        const entityPos = entity.location;
        
        // Calculate the vector from the origin to the entity
        const toEntity = {
            x: entityPos.x - originPos.x,
            z: entityPos.z - originPos.z
        };
        
        // Calculate distance
        const distance = Math.sqrt(toEntity.x * toEntity.x + toEntity.z * toEntity.z);
        
        // Calculate dot product with the view direction to check if it is in front
        const dotProduct = toEntity.x * viewDirection.x + toEntity.z * viewDirection.z;
        
        // If the entity is in front of the player (dot product > 0) and within range
        if (dotProduct > 0 && distance < range) {
            // Normalize the direction from the origin to the entity
            const dirX = toEntity.x / distance;
            const dirZ = toEntity.z / distance;
            
            // Apply knockback away from the player
            entity.applyKnockback({
                x: dirX * horizontalForce,
                z: dirZ * horizontalForce
            }, verticalForce);
        }
    });
}

function getArmorDamageMultiplier(entity) {
    const equippable = entity.getComponent("equippable");
    if (!equippable) return 1;

    const armorProtectionPoints = {
        "minecraft:leather_helmet": 1,
        "minecraft:leather_chestplate": 3,
        "minecraft:leather_leggings": 2,
        "minecraft:leather_boots": 1,
        "minecraft:golden_helmet": 2,
        "minecraft:golden_chestplate": 5,
        "minecraft:golden_leggings": 3,
        "minecraft:golden_boots": 1,
        "minecraft:chainmail_helmet": 2,
        "minecraft:chainmail_chestplate": 5,
        "minecraft:chainmail_leggings": 4,
        "minecraft:chainmail_boots": 1,
        "minecraft:copper_helmet": 2,
        "minecraft:copper_chestplate": 5,
        "minecraft:copper_leggings": 4,
        "minecraft:copper_boots": 1,
        "minecraft:iron_helmet": 2,
        "minecraft:iron_chestplate": 6,
        "minecraft:iron_leggings": 5,
        "minecraft:iron_boots": 2,
        "minecraft:diamond_helmet": 3,
        "minecraft:diamond_chestplate": 8,
        "minecraft:diamond_leggings": 6,
        "minecraft:diamond_boots": 3,
        "minecraft:netherite_helmet": 3,
        "minecraft:netherite_chestplate": 8,
        "minecraft:netherite_leggings": 6,
        "minecraft:netherite_boots": 3,
        "minecraft:turtle_helmet": 2
    };

    const armorSlots = ["Head", "Chest", "Legs", "Feet"];
    let totalProtection = 0;
    let totalProtectionEnchantLevel = 0;

    function getProtectionEnchantLevel(item) {
        if (!item?.getComponent) return 0;

        const enchantable = item.getComponent("enchantable") ?? item.getComponent("minecraft:enchantable");
        if (!enchantable?.getEnchantments) return 0;

        const enchantments = enchantable.getEnchantments();
        if (!enchantments) return 0;

        // API style 1: collection.getEnchantment("protection")
        if (typeof enchantments.getEnchantment === "function") {
            const prot = enchantments.getEnchantment("protection") ?? enchantments.getEnchantment("minecraft:protection");
            if (prot?.level) return prot.level;
        }

        // API style 2: iterable enchant list
        if (Symbol.iterator in Object(enchantments)) {
            for (const enchant of enchantments) {
                const typeId = enchant?.type?.id ?? enchant?.typeId ?? enchant?.id;
                if (typeId === "minecraft:protection" || typeId === "protection") {
                    return enchant?.level ?? 0;
                }
            }
        }

        return 0;
    }

    for (const slot of armorSlots) {
        let equipped;
        try {
            equipped = equippable.getEquipment(slot);
        } catch (e) {
            equipped = undefined;
        }

        if (equipped?.typeId) {
            totalProtection += armorProtectionPoints[equipped.typeId] ?? 0;
            totalProtectionEnchantLevel += getProtectionEnchantLevel(equipped);
        }
    }

    // Armor: 1 point = 3% reduction.
    const armorReduction = totalProtection * 0.03;
    // Protection enchant: 1 level = 4% reduction.
    const enchantReduction = totalProtectionEnchantLevel * 0.04;

    // Total reduction is capped at 80%.
    const reduction = Math.min(armorReduction + enchantReduction, 0.8);
    return 1 - reduction;
}

function getResistanceDamageMultiplier(entity) {
    let resistanceEffect;
    try {
        resistanceEffect = entity.getEffect("resistance") ?? entity.getEffect("minecraft:resistance");
    } catch (e) {
        resistanceEffect = undefined;
    }

    if (!resistanceEffect) return 1;

    const amplifier = resistanceEffect.amplifier ?? 0;
    const level = amplifier + 1;

    // Resistance I = 20% reduction, Resistance II = 40%, etc.
    const reduction = Math.min(level * 0.2, 0.8);
    return 1 - reduction;
}

function applyDamageSafe(target, amount, attacker) {
    // Skip non-living entities to avoid runtime errors that stop the loop.
    let health;
    try {
        health = target.getComponent("health") ?? target.getComponent("minecraft:health");
    } catch (e) {
        health = undefined;
    }

    if (!health) return false;

    try {
        target.applyDamage(amount, {
            cause: "override",
            damagingEntity: attacker
        });
        return true;
    } catch (e) {
        // Fallback for API variants that reject this options shape or cause string.
    }

    try {
        target.applyDamage(amount, {
            damagingEntity: attacker
        });
        return true;
    } catch (e) {
        // Final fallback: raw damage only.
    }

    try {
        target.applyDamage(amount);
        return true;
    } catch (e) {
        return false;
    }
}

// Function to apply damage to entities in front of the player with optional offsets
// offsetForward: positive = forward, negative = backward
// offsetRight: positive = right, negative = left
// ignoreArmorProtection: true = damage is not reduced by armor + protection enchant
export function damageEntityInFront(player, damageAmount = 1, range = 8, width = 4, offsetForward = 0, offsetRight = 0, ignoreArmorProtection = false) {
    const playerPos = player.location;
    const viewDirection = player.getViewDirection();
    const dimension = player.dimension;

    // Right vector (2D XZ): right = (-forward.z, forward.x)
    const rightDirection = {
        x: -viewDirection.z,
        z: viewDirection.x
    };

    // Damage area origin after shifting from the player position
    const originPos = {
        x: playerPos.x + (viewDirection.x * offsetForward) + (rightDirection.x * offsetRight),
        y: playerPos.y,
        z: playerPos.z + (viewDirection.z * offsetForward) + (rightDirection.z * offsetRight)
    };

    const entities = dimension.getEntities({
        location: originPos,
        maxDistance: Math.abs(offsetForward) + Math.abs(offsetRight) + range + width,
        excludeTypes: [
            "xp_orb", "item", "armor_stand", "thrown_trident", "arrow",
                "area_effect_cloud", "minecart", "chest_minecart", "command_block_minecart",
                "dragon_fireball", "egg", "snowball", "ender_crystal", "ender_pearl",
                "evocation_fang", "falling_block", "fireball", "fireworks_rocket",
                "fishing_hook", "leash_knot", "lightning_bolt", "lingering_potion",
                    "llama_spit"
        ]
    });

    entities.forEach((entity) => {
        if (entity.id === player.id) return;

        const entityPos = entity.location;
        const toEntity = {
            x: entityPos.x - originPos.x,
            z: entityPos.z - originPos.z
        };

        const distance = Math.sqrt(toEntity.x * toEntity.x + toEntity.z * toEntity.z);
        const dotProduct = toEntity.x * viewDirection.x + toEntity.z * viewDirection.z;
        const sideDot = toEntity.x * rightDirection.x + toEntity.z * rightDirection.z;

        if (dotProduct > 0 && dotProduct < range && Math.abs(sideDot) <= (width / 2)) {
            const armorMultiplier = ignoreArmorProtection ? 1 : getArmorDamageMultiplier(entity);
            const resistanceMultiplier = getResistanceDamageMultiplier(entity);
            const finalDamage = Math.max(1, damageAmount * armorMultiplier * resistanceMultiplier);

            applyDamageSafe(entity, finalDamage, player);
        }
    });
}

// Entity Knockback Presets
// Key:
// h = horizontal force
// v = vertical force
// r = forward range
// w = left-right area width
// x = forward/backward offset of the knockback origin (+ forward, - backward)
// z = right/left offset of the knockback origin (+ right, - left)
export const entityKnockbackPresets = {
    "no:kb_a": { h: 1, v: 0, r: 8, w: 4 },     // Weak
    "no:kb_b": { h: 2, v: 0, r: 8, w: 4 },     // Normal
    "kb:attackmagma": { h: 0, v: 2, r: 4, w: 4, x: -2 },     // attack magma
    "kb:earthm4": { h: 4, v: 1.5, r: 6, w: 4, x: -2 },     // attack earth m4
    "kb:tridm4": { h: 0, v: 2, r: 6, w: 4, x: -2 },     // attack trid m4
    "kb:gretm3": { h: 3.5, v: 0.3, r: 5, w: 4, x: -1 },     // attack gret m3
    "kb:attackplague": { h: 0, v: 2, r: 5, w: 5, x: -2.5 },     // attack plague
    "kb:attackplaguedown": { h: 0, v: -2, r: 5, w: 5, x: -2.5 },     // attack plague down
    "kb:skill4scroll": { h: 0, v: 2, r: 20, w: 20, x: -10, z: 0 },     // Scroll skill 4
    "kb:attacktoothpick": { h: 0, v: 0.8, r: 5, w: 5, x: -2.5, z: 0 },     // hammer attack
    "kb:bluf": { h: 5, v: 0.8, r: 6, w: 2, x: -2, z: 0 },     // bluf attack
    "kb:blufnaik": { h: 0, v: 1.2, r: 6, w: 2, x: -2, z: 0 },     // bluf up
    "kb:attacktoothpick1": { h: 5, v: 0.2, r: 6, w: 6, x: -1, z: 0 },     // hammer attack 1
    "kb:skill4hammer": { h: 4, v: 1, r: 20, w: 20, x: -10, z: 0 },     // skill 4 hammer
    "kb:gravityup": { h: 0, v: 2, r: 5, w: 5, x: -2.5, z: 0 },     // Attack Gravity
    "kb:gravitydown": { h: 0, v: -2, r: 7, w: 7, x: -3.5, z: 0 },     // Attack Gravity
    "kb:basic_puppet": { h: 3, v: 0.4, r: 7, w: 4, x: -1 , z: 0 },     // Puppet basic attack
    "kb:basic_talisman": { h: 3, v: 0.4, r: 7, w: 4, x: -1 , z: 0 },     // Talisman basic attack
    "kb:skill2puppet": { h: 6, v: 0.5, r: 20, w: 20, x: -10 , z: 0 },     // Puppet skill 2
    "kb:skill3hammer": { h: 7, v: 0.5, r: 13, w: 5, x: -3 , z: 0 },    // hammer skill 3
    "kb:skill2bo": { h: 3, v: 0.2, r: 6, w: 5, x: -3 , z: 0 },    // bo staff skill 2
    "kb:skill3bo": { h: 2, v: 0.5, r: 18, w: 9, x: -9 , z: 0 },    // bo staff skill 3
    "kb:skill4bo": { h: -5, v: 2, r: 6, w: 6, x: -3 , z: 0 },    // bo staff skill 4
    "kb:skill5hammer": { h: 0.5, v: 2, r: 40, w: 40, x: -20 , z: 0 },    // hammer skill 5 air knockback
    "kb:armblade_ultimate": { h: 9, v: 0.3, r: 6, w: 6, x: -2 , z: 0 },     // Armblade ultimate
    "no:sweep": { h: 6, v: 0.7, r: 14, w: 6 },    // Armblade skill 4 sweep
};

// Entity Damage Presets
// Key:
// d = base damage
// r = forward range
// w = left-right area width
// x = forward/backward offset of the damage origin (+ forward, - backward)
// z = right/left offset of the damage origin (+ right, - left)
// ap = ignore armor + protection enchant (true/false)
export const entityDamagePresets = {
    "dmg:hammers": { d: 4, r: 3, w: 3, x: -1.5, z: 0 },     // Hammers damage
    "no:dmg_f": { d: 12, r: 8, w: 8, x: -4, z: 0 },     // Burst
    "no:dmg_g": { d: 15, r: 8, w: 4, x: 0, z: 0 },     // High burst
    "no:dmg_h": { d: 20, r: 8, w: 4, x: 0, z: 0 },     // Extreme burst
    "no:dmg_i": { d: 5, r: 12, w: 6, x: 0, z: 0 },     // Wide range
    "no:dmg_j": { d: 10, r: 15, w: 3, x: 0, z: 0 },    // Narrow long range
    "no:dmg_k": { d: 10, r: 10, w: 5, x: -3, z: 3 },   // Example: start 3 blocks behind + 3 blocks right

    //Skill damage

    //bo staff damage presets
    "dmg:skill1bo": { d: 10, r: 10, w: 10, x: -5, z: 0 },     // skill 1 bo staff damage
    "dmg:skill2bo": { d: 1, r: 6, w: 6, x: -3, z: 0 },     // skill 2 bo staff damage
    "dmg:skill3bo": { d: 35, r: 18, w: 9, x: -9, z: 0 },     // skill 3 bo staff damage
    "dmg:skill4bo": { d: 4, r: 6, w: 6, x: -3, z: 0 },     // skill 4 bo staff damage
    "dmg:skill5boa": { d: 30, r: 15, w: 15, x: -7.5, z: 0 },     // skill 5 bo staff damage air
    "dmg:skill5bo": { d: 200, r: 50, w: 12, x: -3, z: 0 },     // skill 5 bo staff damage

    // Scroll damage presets
    "dmg:skill2scroll": { d: 1, r: 10, w: 10, x: -5, z: 0, ap: true },     // skill 2 scroll damage
    "no:skill1scroll": { d: 1, r: 1, w: 1, x: 0, z: 0 },      // Scroll skill 1
    
    // Puppet damage presets
    "dmg:skill2puppet": { d: 100, r: 15, w: 15, x: -7.5, z: 0 },     // skill 2 puppet damage
    "dmg:skill3puppet": { d: 10, r: 10, w: 10, x: -5, z: 0, ap: true },     // skill 3 puppet damage

    // khopesh damage presets
    "dmg:skill1khopesh": { d: 10, r: 10, w: 10, x: -5, z: 0 },     // rapier ultimate damage

    // Armblade damage presets
    "dmg:razor_rush": { d: 10, r: 4, w: 4, x: -2, z: 0 },      // Armblade skill 1
    "dmg:skill2armblade": { d: 8, r: 5, w: 4, x: -2.5, z: 0 },      // Armblade skill 2
    "dmg:skill3armblade": { d: 20, r: 5, w: 4, x: -2.5, z: 0, ap: true },      // Armblade skill 3
    "dmg:razor_rush_true": { d: 5, r: 3, w: 4, x: -1, z: 0, ap: true }, // Armblade skill 1 (ignore armor + protection)
    "no:sweep_dmg": { d: 35, r: 14, w: 6, x: 0, z: 0 },     // Sweep attack damage

    // Rapier damage presets
    "dmg:ultimaterapier": { d: 150, r: 15, w: 10, x: -7.5, z: 0 },     // rapier ultimate damage

    // Talisman damage presets
    "dmg:skill1talisman": { d: 40, r: 7, w: 5, x: -1, z: 0 },     // skill 1 talisman damage
    "dmg:skill4talisman": { d: 4, r: 4, w: 3, x: 0, z: 0 },     // skill 4 talisman damage

    //Hammer damage presets
    "no:toothpick_dmg": { d: 35, r: 9, w: 5, x: -1, z: 0 },     // hammer skill 2 attack damage
    "dmg:skill3hammer": { d: 40, r: 9, w: 5, x: -2, z: 0 },     // Hammer skill 3 attack damage
    "dmg:skill4hammer": { d: 60, r: 20, w: 20, x: -10, z: 0 },     // hammer skill 4 attack damage
    "dmg:skill5hammer1": { d: 30, r: 40, w: 40, x: -20, z: 0 },     // hammer skill 5 1 attack damage
    "dmg:skill5hammer2": { d: 80, r: 40, w: 40, x: -20, z: 0 },     // hammer skill 5 2 attack damage

    //Katana damage presets
    "dmg:skill2katana": { d: 50, r: 6, w: 6, x: -3, z: 0, ap: true },     // katana skill 2 damage
    "dmg:skill3katana": { d: 20, r: 16, w: 10, x: -8, z: 0 },     // katana skill 3 damage
};

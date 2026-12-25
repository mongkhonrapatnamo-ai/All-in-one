import { world, system } from "@minecraft/server";
import { typeIdToFamily, familyDefenseValues } from './def.js';

// CONFIG: set to true to always ignore armor by default
const IGNORE_ARMOR_BY_DEFAULT = false;
// Scoreboard objective name and optional tag to enable armor-pierce per-player
const ARMOR_PIERCE_SCORE = 'armorPierce';
const ARMOR_PIERCE_TAG = 'pierceArmor';

system.afterEvents.scriptEventReceive.subscribe(data => {
    const player = data.sourceEntity;
    const id = data.id;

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
            "minecraft:iron_helmet": 2,
            "minecraft:iron_chestplate": 6,
            "minecraft:iron_leggings": 5,
            "minecraft:iron_boots": 2,
            "minecraft:copper_helmet": 2,
            "minecraft:copper_chestplate": 5,
            "minecraft:copper_leggings": 4,
            "minecraft:copper_boots": 1,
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

        function getProtectionEnchantLevel(item) {
            if (!item?.getComponent) return 0;

            const enchantable = item.getComponent("enchantable") ?? item.getComponent("minecraft:enchantable");
            if (!enchantable?.getEnchantments) return 0;

            const enchantments = enchantable.getEnchantments();
            if (!enchantments) return 0;

            if (typeof enchantments.getEnchantment === "function") {
                const prot = enchantments.getEnchantment("protection") ?? enchantments.getEnchantment("minecraft:protection");
                if (prot?.level) return prot.level;
            }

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

        const armorSlots = ["Head", "Chest", "Legs", "Feet"];
        let totalProtection = 0;
        let totalProtectionEnchantLevel = 0;

        for (const slot of armorSlots) {
            let equipped;
            try {
                equipped = equippable.getEquipment(slot);
            } catch {
                equipped = undefined;
            }

            if (equipped?.typeId) {
                totalProtection += armorProtectionPoints[equipped.typeId] ?? 0;
                totalProtectionEnchantLevel += getProtectionEnchantLevel(equipped);
            }
        }

        const armorReduction = totalProtection * 0.03;
        const enchantReduction = totalProtectionEnchantLevel * 0.04;
        const reduction = Math.min(armorReduction + enchantReduction, 0.8);
        return 1 - reduction;
    }

    function getResistanceDamageMultiplier(entity) {
        let resistanceEffect;
        try {
            resistanceEffect = entity.getEffect("resistance") ?? entity.getEffect("minecraft:resistance");
        } catch {
            resistanceEffect = undefined;
        }

        if (!resistanceEffect) return 1;

        const amplifier = resistanceEffect.amplifier ?? 0;
        const level = amplifier + 1;

        // Resistance I = 20% reduksi, Resistance II = 40%, dst.
        const reduction = Math.min(level * 0.2, 0.8);
        return 1 - reduction;
    }

    function getScoreSafe(objectiveName, entity, fallback = 0) {
        const objective = world.scoreboard.getObjective(objectiveName);
        if (!objective) return fallback;
        try {
            const score = objective.getScore(entity);
            return typeof score === "number" ? score : fallback;
        } catch {
            return fallback;
        }
    }


    if (id === "solo:damage" || id === "solo:pierce") {
        let str = getScoreSafe("str", player);
        let per = getScoreSafe("per", player);
        let dmgbonus = getScoreSafe("dmgbonus", player);
        let critRate = getScoreSafe("critRate", player);
        let critDMG = getScoreSafe("critDMG", player);
        let multiplier = getScoreSafe("multiplier", player);
        let radius2 = getScoreSafe("radius", player);
        let radpos = getScoreSafe("radpos", player);

        function formatAttack(str, per) {
            return (10 + (str * 0.5) + (per * 0.075)).toFixed(1);
        }
        let atk = formatAttack(str, per);
        multiplier += (per * 0.15);

        let calculatedDamage = Math.round(atk * (multiplier / 100));
        let damagebonus = Math.round(calculatedDamage + (calculatedDamage * (dmgbonus / 100)));

        const di = player.getViewDirection();
        let radius = radius2 / 10;
        let poskibidi;
        if (radpos >= 0) {
            poskibidi = radius + 0.1 - (radpos / 10);
        } else {
            poskibidi = radius - 0.1 + (Math.abs(radpos) / 10);
        }
        let targetPosition = {
            x: player.location.x + di.x * poskibidi,
            y: player.location.y + di.y * poskibidi,
            z: player.location.z + di.z * poskibidi
        };
        


        // Determine the correct name property to exclude
        const playername = player.name;
        // Get all tags of the player that start with "team"
        const playerTeamTags = player.getTags().filter(tag => tag.startsWith("team"));

        const targetEntities = player.dimension.getEntities({
            location: targetPosition,
            maxDistance: radius,
            excludeTypes: [
                "xp_orb", "dapy:dmg", "item", "armor_stand", "thrown_trident", "arrow",
                "area_effect_cloud", "minecart", "chest_minecart", "command_block_minecart",
                "dragon_fireball", "egg", "snowball", "ender_crystal", "ender_pearl",
                "evocation_fang", "falling_block", "fireball", "fireworks_rocket",
                "fishing_hook", "leash_knot", "lightning_bolt", "lingering_potion",
                "llama_spit"
            ],
            excludeFamilies: [
                "damage", "atk", "real"
            ],
            excludeTags: [
                "barrage",
                "ultimate",
                ...playerTeamTags
            ],
        });


// Filter out the player entity from targetEntities
const filteredTargets = targetEntities.filter(target => target.id !== player.id);

// Update the damage calculation logic
    const isPierceEvent = (id === "solo:pierce");

    filteredTargets.forEach(target => {
    let isCrit = false;
    let critMultiplier = 1;

    while (critRate > 100) {
        critRate -= 100;
        if (Math.random() * 100 < critRate) {
            critMultiplier *= 2;
            isCrit = true;
        }
    }

    if (!isCrit && Math.random() * 100 < critRate) {
        critMultiplier = 1.45 + (critDMG / 100);
        isCrit = true;
    }

    let targetFamily = typeIdToFamily[target.typeId] || "other";
    let targetDef;
    if (target.typeId === "minecraft:player") {
        // For players, get their "def" score from the scoreboard
        targetDef = getScoreSafe("def", target);
    } else {
        targetDef = familyDefenseValues[targetFamily] || familyDefenseValues["other"];
    }

    let finalDamage = damagebonus * (isCrit ? critMultiplier : 1);
    	// Use the event preset to decide whether to ignore armor
    	const armorMultiplier = isPierceEvent ? 1 : getArmorDamageMultiplier(target);
    const resistanceMultiplier = getResistanceDamageMultiplier(target);
    finalDamage *= armorMultiplier;
    finalDamage *= resistanceMultiplier;
    finalDamage = Math.max(Number(finalDamage.toFixed(1)), 0);

    // Apply damage immediately
    target.applyDamage(finalDamage, {
        cause: "override",
        damagingEntity: player
    });

    // Spawn crit particle if critical hit
    if (isCrit) {
        target.dimension.spawnParticle("lotus:crit", target.location);
    }
});
    }
});

import { world, system } from "@minecraft/server";

const GOLEM_ID   = "darkage:rock_golem";
const BOULDER_ID = "darkage:rock_boulder";
const HEAD_BLOCK   = "minecraft:carved_pumpkin";
const CENTER_BLOCK = "minecraft:amethyst_block";
const ARM_BLOCK    = "minecraft:cobblestone";

// Construction pattern:
//      [Pumpkin]
//   [AmethystBlock]
// [Cobble]   [Cobble]
//      [Cobble]

const PATTERNS = [
    [
        { x:  0, y: -1, z:  0, type: CENTER_BLOCK },
        { x: -1, y: -1, z:  0, type: ARM_BLOCK },
        { x:  1, y: -1, z:  0, type: ARM_BLOCK },
        { x:  0, y: -2, z:  0, type: ARM_BLOCK },
    ],
    [
        { x:  0, y: -1, z:  0, type: CENTER_BLOCK },
        { x:  0, y: -1, z: -1, type: ARM_BLOCK },
        { x:  0, y: -1, z:  1, type: ARM_BLOCK },
        { x:  0, y: -2, z:  0, type: ARM_BLOCK },
    ],
];

const PICKUP_BLACKLIST = new Set([
    "minecraft:air", "minecraft:water", "minecraft:lava",
    "minecraft:flowing_water", "minecraft:flowing_lava",
    "minecraft:obsidian", "minecraft:crying_obsidian",
    "minecraft:ancient_debris", "minecraft:barrier",
    "minecraft:structure_block", "minecraft:command_block",
    "minecraft:chain_command_block", "minecraft:repeating_command_block",
    "minecraft:end_portal_frame", "minecraft:end_portal", "minecraft:nether_portal",
]);

// block typeId → boulder category (matches variant index & event name)
function getBlockCategory(typeId) {
    if (typeId === "minecraft:tnt") return "tnt";
    if (typeId.includes("log") || typeId.includes("wood") ||
        typeId.includes("plank") || typeId.includes("stem") ||
        typeId.includes("hyphae")) return "wood";
    if (typeId.includes("dirt") || typeId.includes("grass") ||
        typeId.includes("sand") || typeId.includes("gravel") ||
        typeId.includes("clay") || typeId.includes("soul_sand") ||
        typeId.includes("mud") || typeId.includes("mycelium") ||
        typeId.includes("podzol")) return "dirt";
    return "stone";
}

const summonerMap = new Map(); // golemId → player name
const tntBoulders = new Set(); // entity IDs ของ boulder ที่มาจาก TNT

function getBlock(dimension, base, offset) {
    try {
        return dimension.getBlock({
            x: base.x + offset.x,
            y: base.y + offset.y,
            z: base.z + offset.z,
        });
    } catch { return null; }
}

function findNearestPickableBlock(dimension, loc) {
    let nearest = null, nearestDist = Infinity;
    for (let dx = -4; dx <= 4; dx++) {
        for (let dy = -3; dy <= 2; dy++) {
            for (let dz = -4; dz <= 4; dz++) {
                const block = dimension.getBlock({
                    x: Math.floor(loc.x) + dx,
                    y: Math.floor(loc.y) + dy,
                    z: Math.floor(loc.z) + dz,
                });
                if (!block || block.isAir || PICKUP_BLACKLIST.has(block.typeId)) continue;
                const dist = dx*dx + dy*dy + dz*dz;
                if (dist < nearestDist) { nearestDist = dist; nearest = block; }
            }
        }
    }
    return nearest;
}

function trySpawnGolem(dimension, pumpkinLoc, player) {
    for (const pattern of PATTERNS) {
        const allMatch = pattern.every(({ x, y, z, type }) => {
            const block = getBlock(dimension, pumpkinLoc, { x, y, z });
            return block && block.typeId === type;
        });
        if (!allMatch) continue;

        dimension.getBlock(pumpkinLoc)?.setType("minecraft:air");
        for (const { x, y, z } of pattern) {
            getBlock(dimension, pumpkinLoc, { x, y, z })?.setType("minecraft:air");
        }

        const golem = dimension.spawnEntity(GOLEM_ID, {
            x: pumpkinLoc.x + 0.5,
            y: pumpkinLoc.y - 2,
            z: pumpkinLoc.z + 0.5,
        });

        golem.triggerEvent("minecraft:from_player");

        // Play wave animation on spawn
        try { golem.runCommand("playanimation @s animation.rock_golem.wave"); } catch {}

        if (player) summonerMap.set(golem.id, player.name);
        return true;
    }
    return false;
}

// Anger mechanic
world.afterEvents.entityHurt.subscribe((event) => {
    const { damageSource, hurtEntity } = event;
    if (hurtEntity.typeId !== GOLEM_ID) return;
    const attacker = damageSource.damagingEntity;
    if (!attacker || attacker.typeId !== "minecraft:player") return;
    const summonerName = summonerMap.get(hurtEntity.id);
    if (!summonerName || attacker.name !== summonerName) {
        try { hurtEntity.triggerEvent("darkage:attacked_by_player"); } catch {}
    }
});

// Boulder spawn: detect block type, set variant, mark TNT
world.afterEvents.entitySpawn.subscribe((event) => {
    const entity = event.entity;
    if (entity.typeId !== BOULDER_ID) return;

    const block = findNearestPickableBlock(entity.dimension, entity.location);
    if (!block) return;

    const category = getBlockCategory(block.typeId);
    block.setType("minecraft:air");

    // เก็บ TNT ด้วย entity ID ทันที — ก่อน timeout เพื่อป้องกัน race condition
    if (category === "tnt") tntBoulders.add(entity.id);

    // Defer 1 tick สำหรับ variant เท่านั้น
    system.runTimeout(() => {
        try { entity.triggerEvent(`darkage:set_${category}`); } catch {}
    }, 1);
});

// TNT boulder: explode on hit (ใช้ entity ID ไม่ใช่ getTags เพราะ entity ถูกลบไปแล้วตอน hit)
world.afterEvents.projectileHitBlock.subscribe((event) => {
    const proj = event.projectile;
    if (proj.typeId !== BOULDER_ID) return;
    if (!tntBoulders.delete(proj.id)) return; // delete คืน true ถ้ามีอยู่
    const loc = event.blockHit.block.location;
    try {
        proj.dimension.createExplosion(
            { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 },
            4,
            { breaksBlocks: true, causesFire: false }
        );
    } catch {}
});

world.afterEvents.projectileHitEntity.subscribe((event) => {
    const proj = event.projectile;
    if (proj.typeId !== BOULDER_ID) return;
    if (!tntBoulders.delete(proj.id)) return;
    const loc = event.hitEntity.location;
    try {
        proj.dimension.createExplosion(
            { x: loc.x, y: loc.y + 0.5, z: loc.z },
            4,
            { breaksBlocks: true, causesFire: false }
        );
    } catch {}
});

world.afterEvents.playerPlaceBlock.subscribe((event) => {
    const block = event.block;
    if (block.typeId === HEAD_BLOCK) {
        trySpawnGolem(event.dimension, block.location, event.player);
    }
});

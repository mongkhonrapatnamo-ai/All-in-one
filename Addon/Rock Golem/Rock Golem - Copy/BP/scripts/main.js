import { world } from "@minecraft/server";

const GOLEM_ID = "darkage:rock_golem";
const HEAD_BLOCK = "minecraft:carved_pumpkin";
const BODY_BLOCK_1 = "minecraft:cobblestone";
const BODY_BLOCK_2 = "minecraft:amethyst_block";

// Pattern (relative to pumpkin position):
//
//   [Pumpkin]   <- y+0  (placed here)
//   [Amethyst Block]   <- y-1  center
// [cobblestone]   [cobblestone]   <- y-1  left & right arm (4 rotations checked)
//   [cobblestone]   <- y-2  lower body
//
// Same T-shape as Iron Golem, using stone instead of iron blocks.

const PATTERNS = [
    // Arms along X axis
    [
        { x:  0, y: -1, z:  0 }, // center body
        { x: -1, y: -1, z:  0 }, // left arm
        { x:  1, y: -1, z:  0 }, // right arm
        { x:  0, y: -2, z:  0 }, // lower body
    ],
    // Arms along Z axis
    [
        { x:  0, y: -1, z:  0 }, // center body
        { x:  0, y: -1, z: -1 }, // front arm
        { x:  0, y: -1, z:  1 }, // back arm
        { x:  0, y: -2, z:  0 }, // lower body
    ],
];

function getBlock(dimension, base, offset) {
    try {
        return dimension.getBlock({
            x: base.x + offset.x,
            y: base.y + offset.y,
            z: base.z + offset.z,
        });
    } catch {
        return null;
    }
}

function trySpawnGolem(dimension, pumpkinLoc) {
    for (const pattern of PATTERNS) {
        const allStone = pattern.every(offset => {
            const block = getBlock(dimension, pumpkinLoc, offset);
            return block && block.typeId === BODY_BLOCK;
        });

        if (allStone) {
            // Remove pumpkin and all stone blocks
            dimension.getBlock(pumpkinLoc)?.setType("minecraft:air");
            for (const offset of pattern) {
                getBlock(dimension, pumpkinLoc, offset)?.setType("minecraft:air");
            }

            // Spawn at lower body position (feet of the golem)
            dimension.spawnEntity(GOLEM_ID, {
                x: pumpkinLoc.x + 0.5,
                y: pumpkinLoc.y - 2,
                z: pumpkinLoc.z + 0.5,
            });

            return true;
        }
    }
    return false;
}

world.afterEvents.playerPlaceBlock.subscribe((event) => {
    const block = event.block;
    if (block.typeId === HEAD_BLOCK) {
        trySpawnGolem(event.dimension, block.location);
    }
});

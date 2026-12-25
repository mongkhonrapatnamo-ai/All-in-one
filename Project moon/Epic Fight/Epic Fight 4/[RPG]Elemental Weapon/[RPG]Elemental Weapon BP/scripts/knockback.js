import { system } from "@minecraft/server";
import { knockbackEntityInFront, damageEntityInFront, entityKnockbackPresets, entityDamagePresets } from "./entity_knockback.js";

// Knockback System
system.afterEvents.scriptEventReceive.subscribe((event) => {
    const player = event.sourceEntity;
    if (!player || player.typeId !== "minecraft:player") return;
    
    const direction = player.getViewDirection();
    
    // Calculate perpendicular directions for left/right
    const rightX = -direction.z;  // Rotate 90° clockwise
    const rightZ = direction.x;
    const leftX = direction.z;    // Rotate 90° counter-clockwise
    const leftZ = -direction.x;

    // Handle entity knockback presets
    if (entityKnockbackPresets[event.id]) {
        const preset = entityKnockbackPresets[event.id];
        knockbackEntityInFront(player, preset.h, preset.v, preset.r, preset.w, preset.x ?? 0, preset.z ?? 0);
        return;
    }

    if (entityDamagePresets[event.id]) {
        const preset = entityDamagePresets[event.id];
        damageEntityInFront(player, preset.d, preset.r, preset.w, preset.x ?? 0, preset.z ?? 0, preset.ap ?? false);
        return;
    }

    const knockbackActions = {
        "rex:maju1": { x: direction.x, z: direction.z, horizontal: 0.7, vertical: 0 },
        "rex:maju1n5": { x: direction.x, z: direction.z, horizontal: 1, vertical: 0 },
        "rex:maju2": { x: direction.x, z: direction.z, horizontal: 1.4, vertical: 0 },
        "rex:maju2n5": { x: direction.x, z: direction.z, horizontal: 2.5, vertical: 0 },
        "rex:maju3": { x: direction.x, z: direction.z, horizontal: 3, vertical: 0 },
        "rex:maju4": { x: direction.x, z: direction.z, horizontal: 4, vertical: 0 },
        "rex:upmaju1": { x: direction.x, z: direction.z, horizontal: 2, vertical: 0.7 },
        "rex:upmaju3": { x: direction.x, z: direction.z, horizontal: 2, vertical: 0.3 },
        "rex:upmaju2": { x: direction.x, z: direction.z, horizontal: 1.5, vertical: 0.3 },
        "rex:upmaju1": { x: direction.x, z: direction.z, horizontal: 0.8, vertical: 0.3 },
        "rex:upmaju5": { x: direction.x, z: direction.z, horizontal: 0.8, vertical: 0.5 },
        "rex:upmajus": { x: direction.x, z: direction.z, horizontal: 3, vertical: 0.2 },
        "rex:maju5": { x: direction.x, z: direction.z, horizontal: 4, vertical: 0 },
        "rex:maju6": { x: direction.x, z: direction.z, horizontal: 6, vertical: 0.2 },
        "rex:maju7": { x: direction.x, z: direction.z, horizontal: 7, vertical: 0 },
        "rex:maju8": { x: direction.x, z: direction.z, horizontal: 8, vertical: 0.2 },
        "rex:maju10": { x: direction.x, z: direction.z, horizontal: 10, vertical: 0 },
        "rex:maju12": { x: direction.x, z: direction.z, horizontal: 12, vertical: 0 },
        "rex:maju13": { x: direction.x, z: direction.z, horizontal: 13, vertical: 0 },
        "rex:maju14": { x: direction.x, z: direction.z, horizontal: 14, vertical: 0 },
        "rex:maju15": { x: direction.x, z: direction.z, horizontal: 15, vertical: 0 },
        "rex:maju23": { x: direction.x, z: direction.z, horizontal: 23, vertical: 0 },
        "rex:mundur14": { x: -direction.x, z: -direction.z, horizontal: 14, vertical: 0 },
        "rex:right5": { x: rightX, z: rightZ, horizontal: 5, vertical: 0 },
        "rex:left5": { x: leftX, z: leftZ, horizontal: 5, vertical: 0 },
        "rex:upmundur2": { x: -direction.x, z: -direction.z, horizontal: -1, vertical: 0.3 },
        "rex:mundur1": { x: -direction.x, z: -direction.z, horizontal: 1, vertical: 0 },
        "rex:mundur2": { x: -direction.x, z: -direction.z, horizontal: 1.5, vertical: 0 },
        "rex:mundur3": { x: -direction.x, z: -direction.z, horizontal: 3, vertical: 0 },
        "rex:mundur4": { x: -direction.x, z: -direction.z, horizontal: 4, vertical: 0 },
        "rex:mundur5": { x: -direction.x, z: -direction.z, horizontal: 4, vertical: 0 },
        "rex:mundur25": { x: -direction.x, z: -direction.z, horizontal: 25, vertical: 0 },
        "rex:mundur15": { x: -direction.x, z: -direction.z, horizontal: 15, vertical: 0 },
        "rex:mundur35": { x: -direction.x, z: -direction.z, horizontal: 35, vertical: 0 },
        "rex:mundur6": { x: -direction.x, z: -direction.z, horizontal: 6, vertical: 0 },
        "rex:mundur8": { x: -direction.x, z: -direction.z, horizontal: 8, vertical: 0 },
        "rex:mundur12": { x: -direction.x, z: -direction.z, horizontal: 12, vertical: 0 },
        "rex:mundur13": { x: -direction.x, z: -direction.z, horizontal: 13, vertical: 0 },
        "rex:upmundur8": { x: -direction.x, z: -direction.z, horizontal: 8, vertical: 0.7 },
        "rex:mundur3": { x: -direction.x, z: -direction.z, horizontal: 3, vertical: 0 },
        "rex:mundur2": { x: -direction.x, z: -direction.z, horizontal: 2, vertical: 0 },
        "rex:upgravity": { x: -direction.x, z: -direction.z, horizontal: -4, vertical: 1.5 },
        "rex:up1": { x: 0, z: 0, horizontal: 0, vertical: 0.5 },
        "rex:upsaitik": { x: 0, z: 0, horizontal: 0, vertical: 0.08 },
        "rex:upn2": { x: 0, z: 0, horizontal: 0, vertical: 0.9 },
        "rex:up2": { x: 0, z: 0, horizontal: 0, vertical: 1 },
        "rex:up2a": { x: 0, z: 0, horizontal: 0, vertical: 1 },
        "rex:up2n5": { x: 0, z: 0, horizontal: 0, vertical: 1.2 },
        "rex:up3": { x: 0, z: 0, horizontal: 0, vertical: 1.4 },
        "rex:up4": { x: 0, z: 0, horizontal: 0, vertical: 1.5 },
        "rex:up5": { x: 0, z: 0, horizontal: 0, vertical: 2 },
        "rex:down1": { x: 0, z: 0, horizontal: 0, vertical: -0.7 },
        "rex:downq1": { x: 0, z: 0, horizontal: 0, vertical: -0.3 },
        "rex:dash": { x: direction.x, z: direction.z, horizontal: 3, vertical: 0.5 },
    };

    const action = knockbackActions[event.id];
    if (action) {
        player.applyKnockback({x: action.x * action.horizontal, z: action.z * action.horizontal}, action.vertical)
    }
});
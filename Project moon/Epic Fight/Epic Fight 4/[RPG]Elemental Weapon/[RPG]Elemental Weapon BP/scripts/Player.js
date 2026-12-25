import { world } from "@minecraft/server";
import { recalculateDamage, showDamage, setAngleAnimation } from "./DummyEvents.js";

world.afterEvents.entityHurt.subscribe((event) => {
    const attacker = event.damageSource.damagingEntity;
    const hurtEntity = event.hurtEntity;
    const damageAmount = event.damage;

    // Show damage text for all hurt entities except the floating number entity itself.
    if (hurtEntity?.typeId && hurtEntity.typeId !== "rex:damage_value") {
        if (attacker?.typeId === "minecraft:player") {
            const itemUsed = attacker.getComponent("equippable")?.getEquipment("Mainhand");
            const newDamageAmount = recalculateDamage(itemUsed, damageAmount);

            if (newDamageAmount >= 0) {
                showDamage(hurtEntity, newDamageAmount);
            }
        } else {
            showDamage(hurtEntity, damageAmount);
        }

        // Hurt direction property exists only on target dummy.
        if (hurtEntity.typeId === "targetdummy:target_dummy") {
            setAngleAnimation(hurtEntity, attacker);
        }
    }
});

world.afterEvents.projectileHitEntity.subscribe((event) => {
    const attacker = event.source;
    const entityHit = event.getEntityHit().entity;
    const projectile = event.projectile;

    if (entityHit?.typeId === "targetdummy:target_dummy" && projectile?.typeId.includes("arrow")) {
        if (attacker?.typeId === "minecraft:player") {
            attacker.playSound("mob.player.bow_ding");
        }
    }
});
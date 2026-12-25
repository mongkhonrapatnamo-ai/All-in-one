import { system } from "@minecraft/server";

function getHealthComponent(entity) {
    try {
        return entity.getComponent("health") ?? entity.getComponent("minecraft:health");
    } catch (e) {
        return undefined;
    }
}

function getHealthCap(health) {
    return health?.effectiveMax ?? health?.defaultValue ?? health?.currentValue ?? 0;
}

export function restoreHealthSafe(target, amount = 1) {
    const healAmount = Number(amount);
    if (!Number.isFinite(healAmount) || healAmount <= 0) return false;

    const health = getHealthComponent(target);
    if (!health) return false;

    const currentHealth = Number.isFinite(health.currentValue) ? health.currentValue : 0;
    const maxHealth = getHealthCap(health);
    const nextHealth = Math.min(maxHealth, currentHealth + healAmount);

    if (nextHealth <= currentHealth) return false;

    try {
        if (typeof health.setCurrentValue === "function") {
            health.setCurrentValue(nextHealth);
            return true;
        }
    } catch (e) {
        // Fallback ke assignment langsung di bawah.
    }

    try {
        health.currentValue = nextHealth;
        return true;
    } catch (e) {
        return false;
    }
}

export const healthRestorePresets = {
    "hp:restore_small": { amount: 3 },
    "hp:restore_medium": { amount: 8 },
    "hp:restore_fullish": { amount: 16 }
};

system.afterEvents.scriptEventReceive.subscribe((event) => {
    const player = event.sourceEntity;
    if (!player || player.typeId !== "minecraft:player") return;

    if (event.id === "hp:restore") {
        const healAmount = Number.parseFloat(event.message?.trim() || "1");
        if (!Number.isNaN(healAmount) && healAmount > 0) {
            restoreHealthSafe(player, healAmount);
        }
        return;
    }

    const preset = healthRestorePresets[event.id];
    if (!preset) return;

    restoreHealthSafe(player, preset.amount ?? 1);
});
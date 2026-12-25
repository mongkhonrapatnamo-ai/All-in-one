import { world, system } from "@minecraft/server";
import { CFG } from "./config";
import { hooks } from "./hooks";
import { safe } from "./common";
import { initFeedback, noteSkillHit, tickHitStop, pruneFeedback, forgetPlayerFeedback } from "./feedback";
import { tickGauge, barText, castGate, onCastStartGauge, onDeathGauge, forgetPlayerGauge, pruneGauge } from "./gauge";
import { onCastStartFeel, tickFeel, forgetPlayerFeel } from "./skillfeel";
import { initDodge, tickDodge, isDodging, resetDodge, forgetPlayerDodge, requestDodge, dodgeCooldownLeft } from "./dodge";
import "./stepin";                                          // (R2-S) step-in on normal swings (self-registering)
import "./slash";                                           // (R2-S) script slash arc on normal swings (self-registering)
import "./buttons";                                         // (R2-P) hotbar slots 6-9 = skill / dodge buttons (self-registering; config_buttons.js)

/**
 * (upgrade 12 Nov) COMBAT FEEL — entry point (imported last by main.js).
 *   config.js    all tunables            logic.js     pure maths (unit-tested by tools/upgrade_test.js)
 *   feedback.js  hit burst + hit-stop    gauge.js     energy gauge + action bar + ultimate gate
 *   skillfeel.js charge / aura / flash   dodge.js     double-tap sneak / hotbar button (R2: momentum dash)
 * Hooks into the old engine (all optional, all wrapped in try/catch on the caller side):
 *   util.hit() -> hooks.skillHit   core.cast() -> hooks.castGate / hooks.castStart   lore.js -> hooks.actionBar
 * Everything here is fail-safe: a broken handler logs once and the game loop goes on.
 */

hooks.skillHit = (caster, entity) => noteSkillHit(caster, entity);
hooks.castGate = (player, id, def, leftTicks) => {
    if (isDodging(player)) return { block: true };              // no cast during the dodge i-frames
    return castGate(player, id, def, leftTicks);
};
hooks.castStart = (player, id, def, info) => {
    safe("castStart gauge", () => onCastStartGauge(player, id, def, info));
    safe("castStart feel", () => onCastStartFeel(player, id, def, info));
};
hooks.actionBar = (player, weapon, banner, status) => barText(player, weapon, banner, status);
hooks.requestDodge = (player) => requestDodge(player);                 // (R2) hotbar dodge button
hooks.dodgeCooldownLeft = (player) => dodgeCooldownLeft(player);

safe("initFeedback", initFeedback);
safe("initDodge", initDodge);

system.runInterval(() => {
    const t = system.currentTick;
    safe("tickHitStop", () => tickHitStop(t));
    let players = [];
    try { players = world.getPlayers(); } catch { return; }
    for (const player of players) {
        let ok = false;
        try { ok = player.isValid; } catch { }
        if (!ok) continue;
        safe("tickDodge", () => tickDodge(player, t));
        safe("tickFeel", () => tickFeel(player, t));
        if (t % CFG.GAUGE.BAR_EVERY === 0) safe("tickGauge", () => tickGauge(player));
    }
    if (t % 200 === 0) safe("prune", () => { pruneFeedback(t); pruneGauge(t); });
}, 1);

world.afterEvents.entityDie.subscribe((e) => safe("entityDie", () => {
    const p = e.deadEntity;
    if (p?.typeId !== "minecraft:player") return;
    resetDodge(p);
    onDeathGauge(p);
}));

world.afterEvents.playerSpawn.subscribe((e) => safe("playerSpawn", () => resetDodge(e.player)));

world.afterEvents.playerLeave.subscribe((e) => safe("playerLeave", () => {
    forgetPlayerFeedback(e.playerId);
    forgetPlayerGauge(e.playerId);
    forgetPlayerFeel(e.playerId);
    forgetPlayerDodge(e.playerId);
}));

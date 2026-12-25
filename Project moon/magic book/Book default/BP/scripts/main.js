import { world, system, EquipmentSlot } from "@minecraft/server";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────
const ITEM_I = "mb:holy_book_i";

const CD_I = [7 * 20, 25 * 20, 55 * 20];

const MANA_COST = [30, 50, 100];
const MANA_MAX  = 200;

const SKILL_NAMES_I = ["Lightning Cross", "Thunder Domain", "Judgment of Heaven"];

// ─────────────────────────────────────────────────────────────────────────────
// PLAYER STATE
// ─────────────────────────────────────────────────────────────────────────────
const playerState = new Map();

function getState(player) {
    if (!playerState.has(player.id)) {
        playerState.set(player.id, {
            skillI:        0,
            cdI:           [0, 0, 0],
            mana:          MANA_MAX,
            thunderStacks: 0,          // 0-6
        });
    }
    return playerState.get(player.id);
}

// ─────────────────────────────────────────────────────────────────────────────
// HELPERS
// ─────────────────────────────────────────────────────────────────────────────
function cdLeft(lastTick, cdTicks) {
    const rem = cdTicks - (system.currentTick - lastTick);
    return rem > 0 ? Math.ceil(rem / 20) : 0;
}

function bar(player, text) {
    try { player.onScreenDisplay.setActionBar(text); } catch (_) {}
}

function err(player, text) {
    bar(player, text);
}

function spawnLightning(dimension, location) {
    try { dimension.spawnEntity("minecraft:lightning_bolt", location); } catch (_) {}
}

function applyDmg(entity, amount) {
    try { entity.applyDamage(amount); } catch (_) {}
}

function applyFx(entity, id, ticks, amplifier, particles = true) {
    try { entity.addEffect(id, ticks, { amplifier, showParticles: particles }); } catch (_) {}
}

function getNearbyTargets(dimension, center, radius, limit = Infinity, excludeId = null) {
    return dimension.getEntities({
        location: center, maxDistance: radius, excludeTypes: ["minecraft:item"],
    }).filter(e => {
        try { return e.isValid() && e.id !== excludeId; } catch (_) { return false; }
    }).slice(0, limit);
}

function getHeldItem(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    } catch (_) { return undefined; }
}

function useMana(player, state, skillIdx) {
    const cost = MANA_COST[skillIdx];
    if (state.mana < cost) {
        err(player, `§cมานาไม่พอ! §e${state.mana}§c/${MANA_MAX} §7(ต้องการ §e${cost}§7)`);
        return false;
    }
    state.mana -= cost;
    return true;
}

// ─────────────────────────────────────────────────────────────────────────────
// HUD
// ─────────────────────────────────────────────────────────────────────────────
function manaBar(mana) {
    const filled = Math.round((mana / MANA_MAX) * 10);
    const b = "§b█".repeat(filled) + "§8█".repeat(10 - filled);
    return `${b} §b${mana}§7/${MANA_MAX}`;
}

function skillSlots(names, idx, cdArr, cdList) {
    return names.map((n, i) => {
        const cd = cdLeft(cdArr[i], cdList[i]);
        if (i === idx) return cd > 0 ? `§c§l[${i+1}]§r` : `§e§l[${i+1}]§r`;
        return `§7[${i+1}]`;
    }).join(" ") + `  §f${names[idx]}`;
}

function buildHudI(state) {
    const cd    = cdLeft(state.cdI[state.skillI], CD_I[state.skillI]);
    const cdTxt = cd > 0 ? ` §c(${cd}s)` : "";
    const slots = skillSlots(SKILL_NAMES_I, state.skillI, state.cdI, CD_I);
    return (
        `§bMP ${manaBar(state.mana)}   ` +
        `§6Stack §e${state.thunderStacks}§6/6   ` +
        `${slots}${cdTxt}`
    );
}

// ─────────────────────────────────────────────────────────────────────────────
// ITEM I — DPS SKILLS
// ─────────────────────────────────────────────────────────────────────────────

function skillLightningCross(player, state) {
    const cd = cdLeft(state.cdI[0], CD_I[0]);
    if (cd > 0) { err(player, `§c⏳ Lightning Cross — ${cd}s`); return; }
    if (!useMana(player, state, 0)) return;
    applyFx(player, "resistance", 20, 255, false);

    const hits = player.getEntitiesFromViewDirection({ maxDistance: 15 })
        .filter(h => h.entity && h.entity.typeId !== "minecraft:item" && h.entity.id !== player.id);

    let strikePos, target = null;
    if (hits.length > 0) {
        target    = hits[0].entity;
        strikePos = target.location;
    } else {
        const vd  = player.getViewDirection();
        const hl  = player.getHeadLocation();
        strikePos = { x: hl.x + vd.x * 15, y: hl.y + vd.y * 15, z: hl.z + vd.z * 15 };
    }

    spawnLightning(player.dimension, strikePos);
    if (target) {
        applyDmg(target, 6);
        applyFx(target, "slowness", 40, 0);
    }

    state.cdI[0]        = system.currentTick;
    state.thunderStacks = Math.min(6, state.thunderStacks + 2);
}

function skillThunderDomain(player, state, targetBlock) {
    const cd = cdLeft(state.cdI[1], CD_I[1]);
    if (cd > 0) { err(player, `§c⏳ Thunder Domain — ${cd}s`); return; }
    if (!useMana(player, state, 1)) return;
    applyFx(player, "resistance", 160, 255, false);

    const dim = player.dimension;
    let center;

    if (targetBlock) {
        const loc = targetBlock.location;
        center = { x: loc.x + 0.5, y: loc.y + 1, z: loc.z + 0.5 };
    } else {
        const hit = player.getBlockFromViewDirection({ maxDistance: 15 });
        if (hit) {
            const loc = hit.block.location;
            center = { x: loc.x + 0.5, y: loc.y + 1, z: loc.z + 0.5 };
        } else {
            const vd = player.getViewDirection();
            const pl = player.location;
            center = { x: pl.x + vd.x * 10, y: pl.y, z: pl.z + vd.z * 10 };
        }
    }

    state.cdI[1]        = system.currentTick;
    state.thunderStacks = Math.min(6, state.thunderStacks + 3);

    const dmgMap  = new Map();
    const MAX_DMG = 20;
    let pulse     = 0;

    const id = system.runInterval(() => {
        pulse++;
        if (pulse > 7) { system.clearRun(id); return; }
        for (const e of getNearbyTargets(dim, center, 5, Infinity, player.id)) {
            const done = dmgMap.get(e.id) ?? 0;
            if (done >= MAX_DMG) continue;
            const dmg = Math.min(4, MAX_DMG - done);
            spawnLightning(dim, e.location);
            applyDmg(e, dmg);
            applyFx(e, "weakness", 60, 0);
            dmgMap.set(e.id, done + dmg);
        }
    }, 20);
}

function skillJudgmentOfHeaven(player, state) {
    if (state.thunderStacks < 6) {
        err(player, `§c⚠ ต้องการ 6 Stacks! (${state.thunderStacks}/6)`);
        return;
    }
    const cd = cdLeft(state.cdI[2], CD_I[2]);
    if (cd > 0) { err(player, `§c⏳ Judgment of Heaven — ${cd}s`); return; }
    if (!useMana(player, state, 2)) return;
    applyFx(player, "resistance", 60, 255, false);

    state.cdI[2]        = system.currentTick;
    state.thunderStacks = 0;

    const dim    = player.dimension;
    const center = { ...player.location };

    applyFx(player, "slowness", 40, 255, false);

    for (let i = 0; i < 5; i++) {
        system.runTimeout(() => {
            for (const e of getNearbyTargets(dim, center, 35, 20, player.id)) {
                spawnLightning(dim, e.location);
                applyDmg(e, 8);
                applyFx(e, "glowing",  200, 0, false);
                applyFx(e, "slowness", 100, 1);
            }
        }, i * 10);
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// DISPATCH
// ─────────────────────────────────────────────────────────────────────────────
function dispatch(player, typeId, targetBlock) {
    if (!player || !typeId) return;
    const state = getState(player);

    if (typeId === ITEM_I) {
        if (player.isSneaking) {
            state.skillI = (state.skillI + 1) % 3;
        } else {
            switch (state.skillI) {
                case 0: skillLightningCross(player, state);             break;
                case 1: skillThunderDomain(player, state, targetBlock); break;
                case 2: skillJudgmentOfHeaven(player, state);           break;
            }
        }
    }
}

world.afterEvents.itemUse.subscribe(ev => {
    dispatch(ev.source, ev.itemStack?.typeId, null);
});

world.afterEvents.itemUseOn.subscribe(ev => {
    dispatch(ev.source, ev.itemStack?.typeId, ev.block);
});

// ─────────────────────────────────────────────────────────────────────────────
// TICK LOOPS
// ─────────────────────────────────────────────────────────────────────────────

// Mana regen — 1 แต้ม / วินาที
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const state = getState(player);
        if (state.mana < MANA_MAX) state.mana = Math.min(MANA_MAX, state.mana + 1);
    }
}, 20);

// HUD — อัปเดตทุก 5 ticks
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const item = getHeldItem(player);
        if (!item) continue;
        const state = getState(player);
        if (item.typeId === ITEM_I) bar(player, buildHudI(state));
    }
}, 5);

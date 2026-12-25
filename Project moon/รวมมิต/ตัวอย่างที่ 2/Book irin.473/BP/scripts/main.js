import { world, system, EquipmentSlot } from "@minecraft/server";
import {
    WINGS_MIN_HOLD,
    wingsIsActive, wingsActivate, wingsDeactivate, wingsReset,
    startWingsTick,
} from "./wings.js";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────
const ITEM_I = "mb:holy_book_i";

const CD_I = [30 * 20, 4.5 * 20, 30 * 20];

const MANA_COST = [30, 60, 40];
const MANA_MAX  = 200;

const SKILL_NAMES_I = ["Everlasting Vitality", "Blessing of Life", "Eternal Oblivion"];

// ─────────────────────────────────────────────────────────────────────────────
// PLAYER STATE
// ─────────────────────────────────────────────────────────────────────────────
const playerState = new Map();

function getState(player) {
    if (!playerState.has(player.id)) {
        playerState.set(player.id, {
            skillI:    0,
            cdI:       [0, 0, 0],
            mana:      MANA_MAX,
            wOpenTick: 0,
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

function err(player, text) { bar(player, text); }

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
    return "§b█".repeat(filled) + "§8█".repeat(10 - filled) + ` §b${mana}§7/${MANA_MAX}`;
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
    return `§bMP ${manaBar(state.mana)}   ${skillSlots(SKILL_NAMES_I, state.skillI, state.cdI, CD_I)}${cdTxt}`;
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILLS
// ─────────────────────────────────────────────────────────────────────────────

// Skill 1 — Everlasting Vitality
function skillLightningCross(player, state) {
    const cd = cdLeft(state.cdI[0], CD_I[0]);
    if (cd > 0) { err(player, `§c⏳ Everlasting Vitality — ${cd}s`); return; }
    if (!useMana(player, state, 0)) return;

    const hits = player.getEntitiesFromViewDirection({ maxDistance: 10 })
        .filter(h => h.entity && h.entity.typeId !== "minecraft:item" && h.entity.id !== player.id);
    const target = hits.length > 0 ? hits[0].entity : player;

    state.cdI[0] = system.currentTick;
    try { player.playSound("random.levelup", { pitch: 1.2, volume: 1.0 }); } catch (_) {}

    const DURATION = 50;
    const dim = player.dimension;
    applyFx(target, "regeneration", DURATION, 3);

    let elapsed = 0;
    const id = system.runInterval(() => {
        elapsed += 5;
        if (elapsed >= DURATION) { system.clearRun(id); return; }
        try {
            if (!target.isValid()) { system.clearRun(id); return; }
            const loc = target.location;
            for (let i = 0; i < 6; i++) {
                const angle = (i / 6) * Math.PI * 2;
                dim.spawnParticle("mb:leaves_particle", {
                    x: loc.x + Math.cos(angle) * 1.5,
                    y: loc.y + 2 + Math.random(),
                    z: loc.z + Math.sin(angle) * 1.5,
                });
            }
        } catch (_) {}
    }, 5);
}

// Skill 2 — Blessing of Life (toggle wings)
function skillThunderDomain(player, state) {
    if (wingsIsActive(player)) {
        const held = system.currentTick - state.wOpenTick;
        if (held < WINGS_MIN_HOLD) {
            err(player, `§c⏳ รอ ${Math.ceil((WINGS_MIN_HOLD - held) / 20)}s ก่อนปิด`);
            return;
        }
        wingsReset(player);
        state.cdI[1] = system.currentTick;
        return;
    }

    const cd = cdLeft(state.cdI[1], CD_I[1]);
    if (cd > 0) { err(player, `§c⏳ Blessing of Life — ${cd}s`); return; }
    if (!useMana(player, state, 1)) return;

    wingsActivate(player);
    state.wOpenTick = system.currentTick;
    try { player.playSound("beacon.activate", { pitch: 1.0, volume: 1.0 }); } catch (_) {}
    try { player.applyKnockback(0, 0, 0, 0.6); } catch (_) {}

    // Particle burst เมื่อเปิดสกิลบิน
    try {
        const loc = player.location;
        const dim = player.dimension;
        for (let i = 0; i < 12; i++) {
            const angle = (i / 12) * Math.PI * 2;
            const r = 1.0;
            dim.spawnParticle("mb:star_particle", {
                x: loc.x + Math.cos(angle) * r,
                y: loc.y + 1.0,
                z: loc.z + Math.sin(angle) * r,
            });
        }
    } catch (_) {}
}

// Skill 3 — Eternal Oblivion
function skillJudgmentOfHeaven(player, state) {
    const cd = cdLeft(state.cdI[2], CD_I[2]);
    if (cd > 0) { err(player, `§c⏳ Eternal Oblivion — ${cd}s`); return; }

    const viewHits = player.getEntitiesFromViewDirection({ maxDistance: 10 })
        .filter(h => h.entity && h.entity.typeId !== "minecraft:item" && h.entity.id !== player.id);
    let target = viewHits.length > 0 ? viewHits[0].entity : null;
    if (!target) {
        const nearby = getNearbyTargets(player.dimension, player.location, 4, 1, player.id);
        target = nearby[0] ?? null;
    }
    if (!target) { err(player, `§c⚠ ไม่มีเป้าหมาย!`); return; }
    if (!useMana(player, state, 2)) return;

    state.cdI[2] = system.currentTick;

    const DURATION = 70;
    const dim = player.dimension;

    let elapsed = 0;
    const id = system.runInterval(() => {
        elapsed += 5;
        if (elapsed >= DURATION) { system.clearRun(id); return; }
        try {
            if (!target.isValid()) { system.clearRun(id); return; }
            target.applyDamage(1, { cause: "entityAttack" });
            const loc = target.location;
            for (let i = 0; i < 5; i++) {
                const angle = (i / 5) * Math.PI * 2;
                dim.spawnParticle("mb:dark_meter", {
                    x: loc.x + Math.cos(angle) * 1.5,
                    y: loc.y + 2 + Math.random(),
                    z: loc.z + Math.sin(angle) * 1.5,
                });
            }
        } catch (_) {}
    }, 5);
}

// ─────────────────────────────────────────────────────────────────────────────
// DISPATCH
// ─────────────────────────────────────────────────────────────────────────────
function dispatch(player, typeId) {
    if (!player || !typeId) return;
    const state = getState(player);
    if (typeId === ITEM_I) {
        if (player.isSneaking) {
            state.skillI = (state.skillI + 1) % 3;
        } else {
            switch (state.skillI) {
                case 0: skillLightningCross(player, state);   break;
                case 1: skillThunderDomain(player, state);    break;
                case 2: skillJudgmentOfHeaven(player, state); break;
            }
        }
    }
}

world.afterEvents.itemUse.subscribe(ev => dispatch(ev.source, ev.itemStack?.typeId));
world.afterEvents.itemUseOn.subscribe(ev => dispatch(ev.source, ev.itemStack?.typeId));

// ─────────────────────────────────────────────────────────────────────────────
// TICK LOOPS
// ─────────────────────────────────────────────────────────────────────────────

// Mana regen
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const state = getState(player);
        if (state.mana < MANA_MAX) state.mana = Math.min(MANA_MAX, state.mana + 1);
    }
}, 20);

// HUD
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const item = getHeldItem(player);
        if (!item) continue;
        const state = getState(player);
        if (item.typeId === ITEM_I) bar(player, buildHudI(state));
    }
}, 5);

// Wings tick (แยกไปอยู่ใน wings.js)
startWingsTick(getState);

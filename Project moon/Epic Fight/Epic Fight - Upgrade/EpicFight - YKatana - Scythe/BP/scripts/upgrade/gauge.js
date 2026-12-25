import { CFG } from "./config";
import { now, heldId, isWeapon, colorVars } from "./common";
import { makeLimiter, gaugeAdd, gaugeDecay, isUltimate, gateDecision, formatGauge, formatCooldown, formatBar } from "./logic";
import { fx, sfx } from "../util";
import { cooldownLeft } from "../core";

/**
 * (upgrade 12 Nov) 2. ENERGY GAUGE 0-100
 *   value lives in memory (per player) and is written to the dynamic property CFG.GAUGE.PROPERTY at most
 *   once per second -> survives relog / world restart without hammering the property store.
 *   gain: feedback.js calls addHit(player, kind) for every landed hit / decay: tickGauge() every 5 ticks.
 *
 * ACTION BAR (no overwrite fights): lore.js stays the only writer while it draws (weapons with skills).
 *   It hands its banner + weapon row to hooks.actionBar -> barText() below returns ONE merged line
 *   "⚡ 45/100 | <weapon> | S1● / S2 3.4 / S3 24.0", and lore.js draws exactly that.
 *   For Epic Fight weapons lore.js skips (lance, ...: no skills) tickGauge() draws the gauge alone — only when
 *   lore.js has not drawn for that player in the last interval, so the two can never alternate.
 *
 * ULTIMATE GATE: castGate() is asked by core.cast() before the cooldown check (see hooks.js).
 */
const G = CFG.GAUGE;
const state = new Map();            // playerId -> { v, lastDeal, dirty, lastSave, ultLock, loreDraw, lastTick }
const skillGain = makeLimiter(G.SKILL_GAIN_EVERY);

function get(player) {
    let st = state.get(player.id);
    if (!st) {
        let v = 0;
        try { v = Number(player.getDynamicProperty(G.PROPERTY)) || 0; } catch { }
        const t = now();
        st = { v: Math.min(G.MAX, Math.max(0, v)), lastDeal: t, dirty: false, lastSave: t, ultLock: -1e9, loreDraw: -1e9, lastTick: t };
        state.set(player.id, st);
    }
    return st;
}

export function gaugeOf(player) { return get(player).v; }
export function isFull(player) { return get(player).v >= G.MAX; }

export function setGauge(player, value) {
    const st = get(player);
    st.v = Math.min(G.MAX, Math.max(0, value));
    st.dirty = true;
}

function onFull(player) {
    try {
        const at = player.location;                              // aura wants the FEET position
        sfx(player.dimension, G.FULL_SOUND.id, at, { volume: Math.min(1, G.FULL_SOUND.volume) });
        fx(player.dimension, G.FULL_PARTICLE, at, colorVars(heldId(player)));
    } catch { }
}

/** a hit landed (kind = light / heavy / crit / skill) */
export function addHit(player, kind) {
    if (!G.ENABLED) return;
    const t = now();
    const st = get(player);
    st.lastDeal = t;
    if (kind === "skill") {
        if (t < st.ultLock) return;                              // the ultimate's own hits do not refill
        if (!skillGain(player.id, t)) return;
    }
    const r = gaugeAdd(st.v, G.GAIN[kind] ?? 0, G.MAX);
    if (r.value !== st.v) { st.v = r.value; st.dirty = true; }
    if (r.becameFull) onFull(player);
}

/** every CFG.GAUGE.BAR_EVERY ticks per player (index.js): decay, save, and the gauge-only bar */
export function tickGauge(player) {
    if (!G.ENABLED) return;
    const t = now();
    const st = get(player);
    const v = gaugeDecay(st.v, t - st.lastDeal, t - st.lastTick, G);
    st.lastTick = t;
    if (v !== st.v) { st.v = v; st.dirty = true; }
    if (st.dirty && t - st.lastSave >= G.SAVE_EVERY) {
        st.dirty = false;
        st.lastSave = t;
        try { player.setDynamicProperty(G.PROPERTY, Math.round(st.v * 10) / 10); } catch { }
    }
    // lore.js is not drawing for this player (weapon without skills) -> gauge alone
    if (t - st.loreDraw > G.BAR_EVERY && (st.v > 0 || G.SHOW_WHEN_EMPTY) && isWeapon(heldId(player))) {
        try { player.onScreenDisplay.setActionBar(formatGauge(st.v, G)); } catch { }
    }
}

/**
 * hooks.actionBar — called by lore.js instead of drawing its own text.
 *   weapon = lore.js WEAPONS entry { color, title, skills: [{ id }], extra: [{ id, label }] }
 *   banner = core.say() text (or undefined) / status = lore.js' own line (used when the gauge is off)
 */
export function barText(player, weapon, banner, status) {
    if (!G.ENABLED) return banner ?? status;
    const st = get(player);
    st.loreDraw = now();
    const gauge = (st.v > 0 || G.SHOW_WHEN_EMPTY) ? formatGauge(st.v, G) : "";
    if (banner !== undefined && banner !== null) return formatBar({ gauge, banner });
    const full = st.v >= G.MAX;
    const parts = [];
    const skills = weapon?.skills ?? [];
    for (let i = 0; i < skills.length; i++) {
        const id = skills[i].id;
        const star = full && G.MODE === "bypass" && isUltimate(id, undefined, G);
        parts.push(formatCooldown(`S${i + 1}`, cooldownLeft(player, id), star));
    }
    for (const s of weapon?.extra ?? []) parts.push(formatCooldown(s.label ?? s.id, cooldownLeft(player, s.id), false));
    return formatBar({ gauge, head: `${weapon?.color ?? ""}${weapon?.title ?? ""}`, parts });
}

/** hooks.castGate — see logic.gateDecision(); `consume` becomes a commit() core.js calls once the cast is certain */
export function castGate(player, id, def, leftTicks) {
    if (!G.ENABLED) return undefined;
    const st = get(player);
    const d = gateDecision({
        mode: G.MODE, ult: isUltimate(id, def, G), full: st.v >= G.MAX, leftTicks,
        value: st.v, max: G.MAX, name: def?.name ?? id, resetCooldown: G.BYPASS_RESETS_COOLDOWN,
    });
    if (d?.consume) d.commit = () => { st.v = 0; st.dirty = true; };
    return d;
}

/** hooks.castStart */
export function onCastStartGauge(player, id, def) {
    if (!G.ENABLED || !isUltimate(id, def, G)) return;
    get(player).ultLock = now() + G.ULT_GAIN_LOCK;
}

export function onDeathGauge(player) {
    if (G.ENABLED && G.RESET_ON_DEATH) {
        setGauge(player, 0);
        try { player.setDynamicProperty(G.PROPERTY, 0); } catch { }
    }
}

export function forgetPlayerGauge(playerId) {
    state.delete(playerId);
    skillGain.forget(playerId);
}

export function pruneGauge(t) { skillGain.prune(t); }

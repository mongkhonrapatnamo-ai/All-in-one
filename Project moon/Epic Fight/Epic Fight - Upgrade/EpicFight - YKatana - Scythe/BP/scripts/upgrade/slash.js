import { world, system } from "@minecraft/server";
import { CFG } from "./config";
import { safe, now, heldId } from "./common";
import { makeLimiter } from "./logic";
import { fx, mv } from "../util";
import { isCasting } from "../core";
import { comboHitOf } from "../combo";
import * as dodgeMod from "./dodge";

/**
 * (R2-S) SLASH ARC — script-only swing trail for normal attacks.
 *
 * On playerSwingStart (source Attack / None, same trigger and exclusions as stepin.js: not Mine, not casting, not dodging,
 * no mbc_* skill tag waiting, weapon must be listed in CFG.SLASH.WEAPONS so the bow is out) a crescent particle
 * (mb_u:slash_arc) is spawned `d` ticks later (about the strike moment of that hit) FORWARD blocks in front of the player at
 * HEIGHT above the feet, along the horizontal view direction read at spawn time. Roll / mirror come from the per-hit
 * pattern, colour from CFG.WEAPON_COLOR, size from CFG.SLASH.SCALE x weapon scale. A few motes (mb_u:slash_arc_mote) are spawned with it.
 * Hit index: combo.js comboHitOf() where combo.js counts the weapon (axe / guitar / shield / spear), otherwise an own swing
 * counter (reset after CHAIN_WINDOW idle ticks, wraps after the last hit of the weapon's list). A null entry = no arc for that hit.
 * Rate limit: one arc per player per EVERY ticks.
 */

const gate = makeLimiter(CFG.SLASH?.EVERY ?? 3);
const chain = new Map();                        // playerId -> { count, tick }

// ---------------------------------------------------------------- pure helpers (unit-tested)

/** own swing counter: 1-based hit index; idle longer than `window` ticks or past `max` = back to 1 */
export function chainNext(prev, t, window, max) {
    if (!prev || t - prev.tick > window || prev.count >= max) return { count: 1, tick: t };
    return { count: prev.count + 1, tick: t };
}

/** -> { d, rot, flip, scale, forward, height } or undefined (no arc) */
export function planArc(weapon, hit, cfg) {
    const w = cfg.WEAPONS?.[weapon];
    if (!w || !w.hits?.length) return undefined;
    const h = w.hits[Math.min(Math.max(hit, 1), w.hits.length) - 1];
    if (!h) return undefined;
    return {
        d: Math.max(0, h.d | 0), rot: h.rot ?? 0, flip: h.flip < 0 ? -1 : 1,
        scale: (w.scale ?? 1) * (cfg.SCALE ?? 1), forward: w.forward ?? cfg.FORWARD, height: w.height ?? cfg.HEIGHT,
    };
}

/** spawn point: `forward` blocks along the horizontal view, `height` above the feet */
export function arcPoint(feet, view, forward, height) {
    const l = Math.hypot(view.x, view.z);
    const x = l > 0.05 ? view.x / l : 0, z = l > 0.05 ? view.z / l : 1;
    return { x: feet.x + x * forward, y: feet.y + height, z: feet.z + z * forward };
}

// ---------------------------------------------------------------- game side

function spawn(player, weapon, plan) {
    const c = CFG.SLASH;
    if (!player.isValid || heldId(player) !== weapon) return;
    if (isCasting(player) || dodgeMod.isDodging?.(player)) return;
    const at = arcPoint(player.location, player.getViewDirection(), plan.forward, plan.height);
    const col = CFG.WEAPON_COLOR[weapon] ?? CFG.DEFAULT_COLOR;
    const vars = mv({ cr: col[0], cg: col[1], cb: col[2], rot: plan.rot, flip: plan.flip, s: plan.scale });
    fx(player.dimension, c.ARC, at, vars);
    if (c.MOTE) fx(player.dimension, c.MOTE, at, mv({ cr: col[0], cg: col[1], cb: col[2] }));
}

/** returns the planned delay in ticks, or -1 when nothing is scheduled */
export function trySlash(player, t = now()) {
    const c = CFG.SLASH;
    if (!c?.ENABLED || !player.isValid) return -1;
    if (!gate.peek(player.id, t)) return -1;
    const weapon = heldId(player);
    const w = c.WEAPONS?.[weapon];
    if (!w) return -1;
    if (isCasting(player) || dodgeMod.isDodging?.(player)) return -1;
    try { if (player.getTags().some((x) => x.startsWith("mbc_"))) return -1; } catch { }

    let hit = safe("slash comboHitOf", () => comboHitOf(player)) ?? 0;
    if (!hit) {
        const ch = chainNext(chain.get(player.id), t, c.CHAIN_WINDOW, w.hits.length);
        chain.set(player.id, ch);
        hit = ch.count;
    }
    const plan = planArc(weapon, hit, c);
    if (!plan) return -1;
    gate(player.id, t);
    if (plan.d <= 0) safe("slash spawn", () => spawn(player, weapon, plan));
    else system.runTimeout(() => safe("slash spawn", () => spawn(player, weapon, plan)), plan.d);
    return plan.d;
}

export function forgetPlayerSlash(playerId) {
    gate.forget(playerId);
    chain.delete(playerId);
}

safe("sub slash swing", () => world.afterEvents.playerSwingStart.subscribe((e) => {
    const src = String(e.swingSource ?? "");
    if (src !== "Attack" && src !== "None" && src !== "") return;
    safe("slash", () => trySlash(e.player));
}));
safe("sub slash leave", () => world.afterEvents.playerLeave.subscribe((e) => forgetPlayerSlash(e.playerId)));

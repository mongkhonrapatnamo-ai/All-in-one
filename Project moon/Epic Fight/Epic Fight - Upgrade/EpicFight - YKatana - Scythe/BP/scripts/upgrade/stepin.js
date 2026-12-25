import { world } from "@minecraft/server";
import { CFG } from "./config";
import { safe, now, heldId, isWeapon } from "./common";
import { makeLimiter } from "./logic";
import { fx, reachUntilBlock } from "../util";
import { isCasting } from "../core";
import * as dodgeMod from "./dodge";

/**
 * (R2-S) STEP-IN — a normal swing with an Epic Fight weapon pushes the body a little toward the nearest enemy in front.
 *
 * Trigger: world.afterEvents.playerSwingStart (the same event combo.js uses; swing source Attack / None only, so mining
 * a block never steps). Self-registering: index.js only has `import "./stepin";`.
 *
 * Conditions (all must hold): CFG.STEPIN.ENABLED, Epic Fight weapon in the main hand (CFG.WEAPON_COLOR) whose
 * WEAPON_MULT > 0, on the ground, not sneaking, not riding / flying / gliding / swimming / climbing, not casting a skill
 * (core.isCasting), not dodging (dodge.isDodging, looked up defensively), no skill tag (mbc_*) waiting, and at most one
 * step per EVERY ticks.
 * Target: living non-player entity (players only with INCLUDE_PLAYERS) within RANGE blocks, inside the CONE_DEG cone around the
 * horizontal view direction, |dy| <= MAX_DY; the nearest wins.
 * Travel: min(ADVANCE x weapon multiplier, distance - MIN_DIST); below MIN_ADVANCE nothing happens (already close).
 * Safety: a wall (feet / head height not free) or a drop deeper than MAX_DROP blocks ahead = no step.
 * Push: player.applyKnockback({x,z}, 0) with strength = travel / BLOCKS_PER_FORCE (capped by MAX_FORCE) — a real
 * momentum push, no teleport (camera stays smooth). THE FORCE-TO-DISTANCE FACTOR IS A GUESS: tune BLOCKS_PER_FORCE in game.
 */

const S = () => CFG.STEPIN;
const gate = makeLimiter(CFG.STEPIN?.EVERY ?? 6);

// ---------------------------------------------------------------- pure helpers (unit-tested)

/** nearest candidate inside the cone -> { entity, dist, dir:{x,z} } (horizontal unit vector to it) or undefined
 *  candidates: [{ id, location:{x,y,z} }] ; view: any vector (only x / z are used) */
export function pickTarget(origin, view, candidates, cfg) {
    const vl = Math.hypot(view.x, view.z);
    if (vl < 0.05) return undefined;                           // looking straight up / down: no heading
    const vx = view.x / vl, vz = view.z / vl;
    const minCos = Math.cos((cfg.CONE_DEG / 2) * Math.PI / 180);
    let best;
    for (const e of candidates) {
        const dx = e.location.x - origin.x, dz = e.location.z - origin.z, dy = e.location.y - origin.y;
        const dist = Math.hypot(dx, dz);
        if (dist < 0.01 || dist > cfg.RANGE || Math.abs(dy) > cfg.MAX_DY) continue;
        const ux = dx / dist, uz = dz / dist;
        if (ux * vx + uz * vz < minCos) continue;
        if (!best || dist < best.dist) best = { entity: e, dist, dir: { x: ux, z: uz } };
    }
    return best;
}

/** wanted forward travel in blocks (0 = none) */
export function stepDistance(dist, cfg, mult = 1) {
    const adv = Math.min(cfg.ADVANCE * mult, dist - cfg.MIN_DIST);
    return adv >= cfg.MIN_ADVANCE ? adv : 0;
}

/** applyKnockback strength for a travel distance */
export function stepForce(adv, cfg) {
    return Math.min(cfg.MAX_FORCE, adv / cfg.BLOCKS_PER_FORCE);
}

function solidAt(dim, p) {
    try {
        const b = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) });
        return !!b && !b.isAir && !b.isLiquid && b.isSolid !== false;
    } catch {
        return false;
    }
}

/** wall or ledge ahead? true = safe to step */
export function terrainOk(dim, origin, dir, adv, cfg) {
    const look = adv + 0.5;
    if (reachUntilBlock(dim, origin, dir, look, cfg.WALL_CHECK) < adv + 0.3) return false;      // wall
    for (const d of [adv * 0.5, adv + 0.3]) {                                                   // ground under the path
        const x = origin.x + dir.x * d, z = origin.z + dir.z * d;
        let ground = false;
        for (let k = 0.5; k <= cfg.MAX_DROP + 0.5 + 1e-6; k += 1) {
            if (solidAt(dim, { x, y: origin.y - k, z })) { ground = true; break; }
        }
        if (!ground) return false;
    }
    return true;
}

// ---------------------------------------------------------------- game side

function lookup(dim, loc, range) {
    try { return dim.getEntities({ location: loc, maxDistance: range }); } catch { return []; }
}

function busy(player) {
    try {
        if (player.isFlying || player.isGliding || player.isInWater || player.isSwimming || player.isClimbing) return true;
        if (player.getComponent("minecraft:riding")) return true;
    } catch { return true; }
    return false;
}

function isLiving(e) {
    try {
        const hp = e.getComponent("minecraft:health");
        return !!hp && hp.currentValue > 0;
    } catch {
        return false;
    }
}

/** returns the applied travel in blocks (0 = nothing happened) */
export function tryStepIn(player, t = now()) {
    const c = S();
    if (!c.ENABLED) return 0;
    if (!player.isValid || !player.isOnGround) return 0;
    if (c.SKIP_SNEAK && player.isSneaking) return 0;
    if (!gate.peek(player.id, t)) return 0;
    const item = heldId(player);
    if (!isWeapon(item)) return 0;
    const mult = c.WEAPON_MULT?.[item] ?? 1;
    if (!(mult > 0)) return 0;
    if (isCasting(player) || busy(player)) return 0;
    if (dodgeMod.isDodging?.(player)) return 0;
    try { if (player.getTags().some((x) => x.startsWith("mbc_"))) return 0; } catch { }

    const dim = player.dimension, origin = player.location;
    const skip = new Set(c.EXCLUDE_TYPES ?? []);
    const cands = lookup(dim, origin, c.RANGE + 0.5).filter((e) =>
        e && e.isValid && e.id !== player.id && !skip.has(e.typeId) &&
        (c.INCLUDE_PLAYERS || e.typeId !== "minecraft:player") && isLiving(e));
    if (!cands.length) return 0;
    const target = pickTarget(origin, player.getViewDirection(), cands, c);
    if (!target) return 0;
    const adv = stepDistance(target.dist, c, mult);
    if (adv <= 0) return 0;
    if (!terrainOk(dim, origin, target.dir, adv, c)) return 0;

    gate(player.id, t);                                         // consume the rate limit only when a step really happens
    const f = stepForce(adv, c);
    try { player.applyKnockback({ x: target.dir.x * f, z: target.dir.z * f }, 0); } catch { return 0; }
    if (c.DUST) fx(dim, c.DUST, origin);
    return adv;
}

export function forgetPlayerStepin(playerId) {
    gate.forget(playerId);
}

safe("sub stepin swing", () => world.afterEvents.playerSwingStart.subscribe((e) => {
    const src = String(e.swingSource ?? "");
    if (src !== "Attack" && src !== "None" && src !== "") return;
    safe("stepin", () => tryStepIn(e.player));
}));
safe("sub stepin leave", () => world.afterEvents.playerLeave.subscribe((e) => forgetPlayerStepin(e.playerId)));

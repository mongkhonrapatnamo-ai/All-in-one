import { world } from "@minecraft/server";
import { CFG } from "./config";
import { safe, now, heldId, isWeapon, colorVars } from "./common";
import { makeLimiter, makeTickCap, chainStep, classifyHit, absorbVelocity, clampSpeed } from "./logic";
import { addHit } from "./gauge";
import { fx, sfx, shake } from "../util";
import { isCasting } from "../core";
import { comboHitOf } from "../combo";

/**
 * (upgrade 12 Nov) 1. HIT FEEDBACK — spark / flash / debris + sound + light shake + hit-stop
 *
 * One entry point: world.afterEvents.entityHurt with a player as damagingEntity (= the hit really landed).
 *   melee  = the player holds an Epic Fight weapon (CFG.WEAPON_COLOR) and hit by clicking
 *            light / heavy (3rd combo hit: combo.js counter, or 3rd landed hit in a row for the weapons
 *            combo.js does not count) / crit (falling)
 *   skill  = damage that went through util.hit() (util.js marks the pair just before applyDamage -> noteSkillHit),
 *            or anything landed while casting / from far away. Same burst, but rate-limited harder.
 *
 * HIT-STOP (robust version, no status effects):
 *   The target's velocity is taken away and kept in a bank for 2-3 ticks, then given back in one impulse.
 *   Every tick of the hold we look at the velocity again: whatever appeared since the last clear (the vanilla
 *   knockback, a pushOut() the skill did right after hit(), a second hit) is ADDED to the bank before clearing,
 *   gravity/drift is ignored. So no knockback is ever lost, whatever order the game and the skills apply it in —
 *   it is only delayed by the pause. Slowness is deliberately NOT used: a short high-level slowness would
 *   replace (or block) the long slowness / stun effects the skills put on the same target.
 */

const skillMark = new Map();                    // "attackerId|targetId" -> tick util.hit() was called
const chain = new Map();                        // attackerId -> { count, tick }  (fallback combo counter)
const meleeGate = makeLimiter(CFG.HIT.MELEE_EVERY);
const skillGate = makeLimiter(CFG.HIT.SKILL_EVERY);
const soundGate = makeLimiter(CFG.HIT.SOUND_EVERY);
const shakeGate = makeLimiter(CFG.HIT.SHAKE_EVERY);
const stopGate = makeLimiter(CFG.HITSTOP.EVERY);
const tickCap = makeTickCap(CFG.HIT.MAX_PER_TICK);
const frozen = new Map();                       // targetId -> { e, until, v }

/** util.hit() calls this right before applyDamage (via hooks.skillHit) */
export function noteSkillHit(caster, entity) {
    if (!caster || !entity) return;
    skillMark.set(`${caster.id}|${entity.id}`, now());
}

function isCrit(p) {
    try {
        return !!p.isFalling && !p.isOnGround && !p.isInWater && !p.isClimbing && !p.isFlying;
    } catch {
        return false;
    }
}

function burstPoint(attacker, target) {
    const t = target.location, a = attacker.location;
    let h = 1.6;
    try { h = Math.max(0.4, target.getHeadLocation().y - t.y + 0.2); } catch { }
    const dx = a.x - t.x, dz = a.z - t.z;
    const l = Math.hypot(dx, dz);
    const off = l > 0.01 ? Math.min(CFG.HIT.TOWARD_ATTACKER, l * 0.5) / l : 0;
    return { x: t.x + dx * off, y: t.y + h * CFG.HIT.BODY_HEIGHT, z: t.z + dz * off };
}

function onHurt(ev) {
    if (!CFG.HIT.ENABLED) return;
    const attacker = ev.damageSource?.damagingEntity;
    const target = ev.hurtEntity;
    if (!attacker || !target || attacker.typeId !== "minecraft:player") return;
    if (!attacker.isValid || !target.isValid || attacker.id === target.id) return;

    const t = now();
    const key = `${attacker.id}|${target.id}`;
    const marked = t - (skillMark.get(key) ?? -1e9) <= 1;
    if (marked) skillMark.delete(key);
    const cause = String(ev.damageSource?.cause ?? "");
    const casting = isCasting(attacker);
    if (!marked && cause !== "entityAttack" && !(casting && cause === "magic")) return;   // arrows, thorns, ...

    const item = heldId(attacker);
    let far = false;
    try {
        const a = attacker.location, b = target.location;
        far = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) > CFG.HIT.MELEE_MAX_DIST;
    } catch { }
    const skill = marked || casting || far;
    if (!skill && !isWeapon(item)) return;                      // bare hand / vanilla sword: untouched

    let comboHit = 0;
    if (!skill) {
        comboHit = safe("comboHitOf", () => comboHitOf(attacker)) ?? 0;
        if (!comboHit) {
            const c = chainStep(chain.get(attacker.id), t, CFG.HIT.CHAIN_WINDOW, CFG.HIT.CHAIN_HEAVY_AT);
            chain.set(attacker.id, c);
            comboHit = c.count;
        }
    }
    const kind = classifyHit({ skill, crit: !skill && isCrit(attacker), comboHit, heavyAt: CFG.HIT.CHAIN_HEAVY_AT });

    addHit(attacker, kind);                                     // gauge (has its own rate limit)

    // ---- visuals / sound: per-target gate + global budget ----
    if (!(skill ? skillGate : meleeGate)(target.id, t)) return;
    if (!tickCap(t)) return;

    const dim = target.dimension;
    const at = burstPoint(attacker, target);
    const vars = colorVars(item);
    const heavy = kind !== "light";
    for (const id of CFG.HIT.PARTICLES) {
        if (CFG.HIT.DEBRIS_ONLY_HEAVY && !heavy && id.endsWith("debris")) continue;
        fx(dim, id, at, vars);
    }
    if (kind === "heavy" || kind === "crit") {                  // (R2-S) ring + slash mark on the big hits (preset "clear")
        for (const id of CFG.HIT.HEAVY_PARTICLES ?? []) fx(dim, id, at, vars);
    }
    const s = CFG.HIT.SOUND[kind];
    if (s && soundGate(attacker.id, t)) {
        const j = CFG.HIT.PITCH_JITTER;
        sfx(dim, s.id, at, { volume: Math.min(1, s.volume), pitch: 1 + (j ? (Math.random() * 2 - 1) * j : 0) });
    }
    const sh = CFG.HIT.SHAKE[kind];
    if (sh && shakeGate(attacker.id, t)) shake(attacker, sh[0], sh[1]);

    startHitStop(target, CFG.HITSTOP.TICKS[kind] ?? 0, t);
}

// ---------------------------------------------------------------- hit-stop

function startHitStop(target, ticks, t) {
    if (!CFG.HITSTOP.ENABLED || ticks <= 0) return;
    if (target.typeId === "minecraft:player" && !CFG.HITSTOP.PLAYERS) return;
    if (frozen.has(target.id)) return;                          // already held: its bank keeps collecting
    if (!stopGate(target.id, t)) return;
    try {
        const hp = target.getComponent("minecraft:health");
        if (!hp || hp.currentValue <= 0) return;                // dying: let the death knockback fly
    } catch { return; }
    let v = { x: 0, y: 0, z: 0 };
    try { v = absorbVelocity(v, target.getVelocity()); target.clearVelocity(); } catch { return; }
    frozen.set(target.id, { e: target, until: t + ticks, v });
}

/** every tick (index.js) */
export function tickHitStop(t) {
    if (!frozen.size) return;
    for (const [id, f] of frozen) {
        const e = f.e;
        let ok = false;
        try { ok = e.isValid; } catch { }
        if (!ok) { frozen.delete(id); continue; }
        try {
            const cur = e.getVelocity();
            if (t < f.until) {
                f.v = absorbVelocity(f.v, cur);
                e.clearVelocity();
                continue;
            }
            // release: bank + whatever it has right now, in one impulse
            const out = clampSpeed({ x: f.v.x + cur.x, y: f.v.y + cur.y, z: f.v.z + cur.z }, CFG.HITSTOP.MAX_RELEASE_SPEED);
            e.clearVelocity();
            try {
                e.applyImpulse(out);
            } catch {
                e.applyKnockback({ x: out.x, z: out.z }, Math.max(0, out.y));     // entities that refuse impulses
            }
        } catch { }
        frozen.delete(id);
    }
}

/** now and then (index.js): forget expired limiter entries */
export function pruneFeedback(t) {
    for (const g of [meleeGate, skillGate, soundGate, shakeGate, stopGate]) g.prune(t);
    for (const [k, tick] of skillMark) if (t - tick > 2) skillMark.delete(k);
    for (const [k, c] of chain) if (t - c.tick > CFG.HIT.CHAIN_WINDOW) chain.delete(k);
}

export function forgetPlayerFeedback(playerId) {
    chain.delete(playerId);
    soundGate.forget(playerId);
    shakeGate.forget(playerId);
    frozen.delete(playerId);
}

export function initFeedback() {
    world.afterEvents.entityHurt.subscribe((ev) => safe("entityHurt", () => onHurt(ev)));
}

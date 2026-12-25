import { world } from "@minecraft/server";
import { CFG } from "./config";
import { safe, heldId, isWeapon, colorVars } from "./common";
import { newTapState, tapStep, moveDir } from "./logic";
import { fx, sfx, reachUntilBlock } from "../util";
import { isCasting } from "../core";

/**
 * (upgrade 12 Nov) 4. DODGE — sprint on the ground, TAP sneak (press + release within 6 ticks)
 *
 * Input is read from the script API every tick (player.isSneaking / isSprinting / isOnGround / isJumping),
 * clicks from world.afterEvents.playerSwingStart and right-click-hold from itemStartUse / itemStopUse —
 * BP/animation_controllers/mb_input.ac.json is NOT touched, the skill inputs keep working exactly as before:
 *   Sneak+Click  a swing during (or just before) the sneak spoils the tap
 *   Sneak+Hold   holding longer than 6 ticks, or using an item, spoils the tap
 *   Sneak+Jump   jumping spoils the tap (and the press must happen on the ground)
 * The dodge starts on the RELEASE, and only if no skill tag (mbc_*) is waiting and nothing is being cast.
 * While the i-frames run core.cast() is blocked through hooks.castGate (index.js), so the dodge's
 * mbs_guard tag and a guarded skill's mbs_guard tag can never overlap / remove each other.
 *
 * Invulnerability = the existing guard: tag mbs_guard -> damage_sensor in BP/entities/core/player.json
 * (no damage, no knockback; void / /kill still work). A tag left behind by a crash/leave is removed by
 * core.js on playerSpawn.
 */
const D = CFG.DODGE;
const GUARD_TAG = "mbs_guard";
const state = new Map();            // playerId -> { tap, last, cooldown, dash, guardUntil, using, clicked }
const clicked = new Set();          // player ids that started a swing since their last tick
const using = new Set();            // player ids holding right-click

function get(player) {
    let st = state.get(player.id);
    if (!st) {
        st = { tap: newTapState(), last: player.location, cooldown: -1e9, dash: undefined, guardUntil: -1 };
        state.set(player.id, st);
    }
    return st;
}

export function isDodging(player) {
    const st = state.get(player.id);
    return !!st && st.guardUntil >= 0;
}

function busy(player) {
    if (isCasting(player)) return true;
    try {
        if (player.isFlying || player.isGliding || player.isInWater || player.isSwimming || player.isClimbing) return true;
        if (player.getComponent("minecraft:riding")) return true;
    } catch { }
    return false;
}

function start(player, st, t, delta) {
    const dim = player.dimension;
    const origin = player.location;
    const dir = moveDir(delta, player.getViewDirection());
    st.cooldown = t + D.COOLDOWN;
    st.guardUntil = t + D.IFRAME;
    try { player.addTag(GUARD_TAG); } catch { }
    const vars = colorVars(heldId(player));
    sfx(dim, D.SOUND.id, origin, { volume: Math.min(1, D.SOUND.volume) });
    fx(dim, D.GHOST_PARTICLE, origin, vars);                    // feet position; the ghost spawns its own dust

    if (D.MODE === "impulse") {
        try { player.applyKnockback({ x: dir.x * D.IMPULSE, z: dir.z * D.IMPULSE }, 0); } catch { }
        st.dash = { dir, step: 0, len: 0, steps: D.DASH_TICKS, vars };
        return;
    }
    // teleport: exact distance, stops in front of solid blocks (feet + head height)
    const reach = reachUntilBlock(dim, origin, dir, D.DISTANCE, [0.6, 1.5]);
    const steps = Math.max(1, D.DASH_TICKS);
    st.dash = { dir, step: 0, len: reach / steps, steps, vars };
}

function stepDash(player, st) {
    const d = st.dash;
    if (!d) return;
    const p = player.location;
    if (d.len > 0) {
        try {
            player.teleport({ x: p.x + d.dir.x * d.len, y: p.y, z: p.z + d.dir.z * d.len }, { keepVelocity: false });
        } catch { d.len = 0; }
    }
    d.step++;
    if (d.step % D.GHOST_EVERY === 0) fx(player.dimension, D.GHOST_PARTICLE, player.location, d.vars);
    if (d.step >= d.steps) st.dash = undefined;
}

function endGuard(player, st) {
    st.guardUntil = -1;
    // casts are blocked during the i-frames, so a casting player here can only mean another system set the
    // guard — leave the tag to core.js in that case
    if (!isCasting(player)) { try { player.removeTag(GUARD_TAG); } catch { } }
}

/** every tick per player (index.js) */
export function tickDodge(player, t) {
    if (!D.ENABLED) return;
    const st = get(player);
    const here = player.location;
    const delta = { x: here.x - st.last.x, y: 0, z: here.z - st.last.z };
    const hasClick = clicked.delete(player.id);

    if (st.dash) stepDash(player, st);
    if (st.guardUntil >= 0 && t >= st.guardUntil) endGuard(player, st);

    const sneaking = !!player.isSneaking;
    const fire = tapStep(st.tap, {
        sneaking,
        sprinting: !!player.isSprinting,
        onGround: !!player.isOnGround,
        jumping: !!player.isJumping,
        clicked: hasClick,
        using: using.has(player.id),
        busy: (sneaking || st.tap.sneaking) ? busy(player) : false,       // only looked at around a tap
    }, t, D);
    // keep the direction of the run: the tick sneak is pressed the player is already slowing down
    if (!sneaking && Math.hypot(delta.x, delta.z) > 0.05) st.runDir = delta;
    st.last = here;

    if (!fire || t < st.cooldown || st.dash || st.guardUntil >= 0) return;
    const item = heldId(player);
    if (D.REQUIRE_WEAPON && !isWeapon(item)) return;
    let pending = false;                                         // a skill input already on its way to core.js
    try { pending = player.getTags().some((x) => x.startsWith("mbc_")); } catch { }
    if (pending) return;
    start(player, st, t, st.runDir ?? delta);
}

export function forgetPlayerDodge(playerId) {
    state.delete(playerId);
    clicked.delete(playerId);
    using.delete(playerId);
}

/** death / respawn: drop the dash; the guard tag is cleared here and (after a relog) by core.js on spawn */
export function resetDodge(player) {
    const st = state.get(player.id);
    if (st && st.guardUntil >= 0 && !isCasting(player)) { try { player.removeTag(GUARD_TAG); } catch { } }
    forgetPlayerDodge(player.id);
}

export function initDodge() {
    if (!D.ENABLED) return;
    const ae = world.afterEvents;
    // each subscription on its own: an event missing in some API version must not disable the rest
    safe("sub playerSwingStart", () => ae.playerSwingStart.subscribe((e) => {
        const src = String(e.swingSource ?? "");
        if (src === "Attack" || src === "Mine" || src === "None" || src === "") clicked.add(e.player.id);
    }));
    safe("sub entityHitEntity", () => ae.entityHitEntity.subscribe((e) => {
        if (e.damagingEntity?.typeId === "minecraft:player") clicked.add(e.damagingEntity.id);
    }));
    safe("sub itemStartUse", () => ae.itemStartUse.subscribe((e) => using.add(e.source.id)));
    safe("sub itemStopUse", () => ae.itemStopUse.subscribe((e) => using.delete(e.source.id)));
    safe("sub itemReleaseUse", () => ae.itemReleaseUse.subscribe((e) => using.delete(e.source.id)));
    safe("sub itemCompleteUse", () => ae.itemCompleteUse.subscribe((e) => using.delete(e.source.id)));
}

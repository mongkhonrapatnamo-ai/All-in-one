import { world } from "@minecraft/server";
import { CFG } from "./config";
import { safe, heldId, isWeapon, colorVars } from "./common";
import {
    newTapState, tapStep, moveDir,
    newDoubleTap, doubleTapSpoil, doubleTapEdge, dodgeDir, strafeSign, newDash, dashStep,
} from "./logic";
import { fovPunch, resetFov, forgetPlayerFov } from "./camera";
import { fx, sfx, mv, reachUntilBlock } from "../util";
import { isCasting } from "../core";

/**
 * (upgrade, R2 26 Nov) DODGE — rewritten so it looks and feels smooth.
 *
 * Round 1 teleported the player 0.7 block x 5 ticks at a constant speed (the camera moved in steps), with no
 * animation, fired up to 6 ticks late (on the sneak RELEASE) and only forwards. Now:
 *   TRIGGER   hooks.requestDodge(player) — the hotbar dodge button (upgrade/buttons.js) — fires at once, and
 *             DOUBLE-TAP sneak fires ON the 2nd press (logic.doubleTapEdge). A single sneak press is never touched, so
 *             Sneak+Click / Sneak+Hold / Sneak+Jump skills work exactly as before. (Round-1 sprint+tap: CFG.DODGE.SPRINT_TAP.)
 *   DIRECTION movement keys / stick relative to the view (player.inputInfo.getMovementVector), no input = forward;
 *             without inputInfo: the direction the player is really moving (or forward).
 *   MOVEMENT  "momentum": ONE strong push and then the game's own ground friction = fast start, soft ease-out, the
 *             client moves the camera itself (no steps), walls stop it by themselves. logic.dashStep() watches the
 *             real progress every tick and adds at most MAX_CORR small corrections when the forecast end point is off;
 *             the push strength per unit of force is learned while playing (ADAPT). No movement at all after WAIT
 *             ticks -> the rest is done the old teleport way (FALLBACK_TELEPORT).
 *   LOOK      body lean clip animation.mb.dodge_<f|b|l|r> (player.playAnimation, additive on top of the run / stand
 *             pose, plain linear keys), FOV punch (camera.js), ghosts + wind lines evenly spaced BY DISTANCE, dust at
 *             the stop, sound mb.u.dodge.
 *   RULES     8 ticks of i-frames = the existing guard tag mbs_guard (damage_sensor in BP/entities/core/player.json),
 *             1.2 s cooldown, no cast during the i-frames (index.js castGate), not while casting / riding / flying /
 *             swimming, not in the air (ALLOW_AIR), not while a skill input (tag mbc_*) is on its way.
 */
const D = CFG.DODGE;
const GUARD_TAG = "mbs_guard";
const state = new Map();            // playerId -> per-player state (see get())
const clicked = new Set();          // player ids that started a swing since their last tick
const using = new Set();            // player ids holding right-click

/** learned speed per unit of force (shared by all players: same game, same physics) */
const scale = { impulse: Number(D.IMPULSE_SCALE) || 1, knockback: Number(D.KNOCKBACK_SCALE) || 1 };
let leftSign = Number(D.STRAFE_LEFT_SIGN) || 1;
let impulseWorks = D.METHOD === "knockback" ? false : undefined;   // undefined = not known yet

function get(player) {
    let st = state.get(player.id);
    if (!st) {
        st = {
            tap: newTapState(), dt: newDoubleTap(), last: player.location, runDir: undefined,
            cooldown: -1e9, dash: undefined, guardUntil: -1,
        };
        state.set(player.id, st);
    }
    return st;
}

export function isDodging(player) {
    const st = state.get(player.id);
    return !!st && (st.guardUntil >= 0 || !!st.dash);
}

/** ticks until the next dodge is allowed (for the button's cooldown number) */
export function dodgeCooldownLeft(player) {
    const st = state.get(player.id);
    if (!st) return 0;
    return Math.max(0, st.cooldown - (st.now ?? 0));
}

function busy(player) {
    if (isCasting(player)) return true;
    try {
        if (player.isFlying || player.isGliding || player.isInWater || player.isSwimming || player.isClimbing) return true;
        if (player.getComponent("minecraft:riding")) return true;
    } catch { }
    return false;
}

function movementInput(player) {
    try {
        const info = player.inputInfo;
        if (!info || typeof info.getMovementVector !== "function") return undefined;
        const v = info.getMovementVector();
        if (!v || !Number.isFinite(v.x) || !Number.isFinite(v.y)) return undefined;
        return v;
    } catch { return undefined; }
}

const flat = (v) => {
    const l = Math.hypot(v.x, v.z) || 1;
    return { x: v.x / l, y: 0, z: v.z / l };
};

/** key f/b/l/r of a world direction relative to the view (for the clip when the stick is unknown) */
function keyOf(dir, view) {
    const f = flat(view);
    const fwd = dir.x * f.x + dir.z * f.z;
    const left = dir.x * f.z - dir.z * f.x;
    if (Math.abs(fwd) >= Math.abs(left)) return fwd >= 0 ? "f" : "b";
    return left > 0 ? "l" : "r";
}

function chooseDir(player, st) {
    let view = { x: 0, y: 0, z: 1 };
    try { view = player.getViewDirection(); } catch { }
    const move = movementInput(player);
    if (move) return { ...dodgeDir(move, view, leftSign), move };
    const run = st.runDir && Math.hypot(st.runDir.x, st.runDir.z) > 0.05 ? st.runDir : undefined;
    const d = flat(moveDir(run ?? { x: 0, y: 0, z: 0 }, view));
    return { ...d, key: run ? keyOf(d, view) : "f", input: !!run };
}

/** the player's own steady speed along the dash (it comes on top of the push and is not corrected) */
function ownSpeed(player, dir) {
    if (!dir.input) return 0;
    const s = D.OWN_SPEED ?? {};
    try {
        if (player.isSneaking) return s.sneak ?? 0;
        if (player.isSprinting) return s.sprint ?? 0;
    } catch { }
    return s.walk ?? 0;
}

// ------------------------------------------------------------------ pushes
function velAlong(player, dir) {
    try {
        const v = player.getVelocity();
        return v.x * dir.x + v.z * dir.z;
    } catch { return 0; }
}

/** give the player `want` blocks/tick along dir, knowing it already has `have`. -> method used or undefined */
function push(player, dir, want, have) {
    if (!(want >= 0)) return undefined;
    if (D.METHOD !== "knockback" && impulseWorks !== false) {
        const dv = (want - have) / scale.impulse;
        try {
            player.applyImpulse({ x: dir.x * dv, y: 0, z: dir.z * dv });
            impulseWorks = true;
            return "impulse";
        } catch {
            impulseWorks = false;                        // players refuse applyImpulse in many versions
        }
    }
    if (D.METHOD === "impulse") return undefined;
    // knockback: the speed after the call ~ carry * old speed + force * scale
    const carry = Math.min(1, Math.max(0, Number(D.KNOCKBACK_CARRY) || 0));
    const f = Math.max(0, (want - carry * have) / scale.knockback);
    try {
        player.applyKnockback({ x: dir.x * f, z: dir.z * f }, 0);
        return "knockback";
    } catch { return undefined; }
}

// ------------------------------------------------------------------ start / step / end
function start(player, st, t, dir) {
    const dim = player.dimension;
    const origin = { ...player.location };
    const heights = Array.isArray(D.WALL_CHECK) ? D.WALL_CHECK : [0.6, 1.5];
    let dist = D.DISTANCE;
    try { dist = reachUntilBlock(dim, origin, dir, D.DISTANCE, heights); } catch { }
    const vars = colorVars(heldId(player));

    st.cooldown = t + D.COOLDOWN;
    st.guardUntil = t + D.IFRAME;
    try { player.addTag(GUARD_TAG); } catch { }

    sfx(dim, D.SOUND.id, origin, { volume: Math.min(1, D.SOUND.volume) });
    fx(dim, D.GHOST_PARTICLE, origin, vars);                    // feet; the ghost puffs its own dust
    if (D.DUST_AT_START) fx(dim, D.DUST_PARTICLE, origin, vars);
    if (D.FOV) safe("dodge fov", () => fovPunch(player));
    const A = D.ANIM ?? {};
    if (A.ENABLED && A[dir.key]) {
        safe("dodge anim", () => player.playAnimation(A[dir.key], {
            blendOutTime: A.BLEND_OUT ?? 0.15, stopExpression: A.STOP, controller: A.CONTROLLER,
        }));
    }

    const c = CFG.WEAPON_COLOR?.[heldId(player)] ?? CFG.DEFAULT_COLOR ?? [1, 1, 1];
    const windVars = mv({ cr: c[0], cg: c[1], cb: c[2], dir_x: dir.x, dir_y: 0, dir_z: dir.z });
    const dash = {
        dir, origin, vars, windVars, t0: t, ghosts: 1, winds: 0, nextGhost: D.GHOST_SPACING, nextWind: 0.3,
        mode: D.MODE === "teleport" ? "teleport" : "momentum", step: 0, dist,
    };
    if (dash.mode === "momentum" && dist > 0.2) {
        dash.ctl = newDash({
            dist, ticks: D.DASH_TICKS, friction: D.FRICTION, ease: D.EASE, vss: ownSpeed(player, dir), lag: 0,
        });
        dash.method = push(player, dir, dash.ctl.v0, velAlong(player, dir));
        if (!dash.method) dash.mode = "teleport";
    } else if (dash.mode === "momentum") {
        dash.mode = "none";                                     // wall right in front: lean + effects only
    }
    if (dash.mode === "teleport") startTeleport(dash, dist, 0);
    st.dash = dash;
}

function startTeleport(dash, remaining, done) {
    const steps = Math.max(1, D.DASH_TICKS - done);
    dash.mode = "teleport";
    dash.tpLen = Math.max(0, remaining) / steps;
    dash.tpLeft = steps;
}

function progress(player, dash) {
    const p = player.location;
    return (p.x - dash.origin.x) * dash.dir.x + (p.z - dash.origin.z) * dash.dir.z;
}

/** ghosts / wind lines evenly spaced by the distance already covered */
function trail(player, dash, g) {
    const dim = player.dimension;
    while (g >= dash.nextGhost && dash.ghosts < D.GHOST_MAX) {
        const at = { x: dash.origin.x + dash.dir.x * dash.nextGhost, y: player.location.y, z: dash.origin.z + dash.dir.z * dash.nextGhost };
        fx(dim, D.GHOST_PARTICLE, at, dash.vars);
        dash.ghosts++;
        dash.nextGhost += D.GHOST_SPACING;
    }
    if (D.WIND_PARTICLE) {
        while (g >= dash.nextWind && dash.winds < D.WIND_MAX) {
            fx(dim, D.WIND_PARTICLE, player.location, dash.windVars);
            dash.winds++;
            dash.nextWind += D.WIND_SPACING;
        }
    }
}

function finishDash(player, st, why) {
    const dash = st.dash;
    st.dash = undefined;
    if (!dash) return;
    safe("dodge dust", () => fx(player.dimension, D.DUST_PARTICLE, player.location, dash.vars));
    // learn how much speed a unit of force really gives (only from a clean run)
    const ctl = dash.ctl;
    if (D.ADAPT && ctl && why === "end" && ctl.ratio > 0.2 && ctl.ratio < 5 && dash.method) {
        const k = dash.method === "impulse" ? "impulse" : "knockback";
        scale[k] = Math.min(5, Math.max(0.2, scale[k] * (0.5 + 0.5 * ctl.ratio)));
    }
}

function stepDash(player, st) {
    const dash = st.dash;
    if (!dash) return;
    dash.step++;
    if (dash.mode === "teleport") {
        if (dash.tpLeft > 0 && dash.tpLen > 0) {
            const p = player.location;
            try {
                player.teleport({ x: p.x + dash.dir.x * dash.tpLen, y: p.y, z: p.z + dash.dir.z * dash.tpLen }, { keepVelocity: false });
            } catch { dash.tpLeft = 0; }
        }
        dash.tpLeft--;
        trail(player, dash, progress(player, dash));
        if (dash.tpLeft <= 0) finishDash(player, st, "teleport");
        return;
    }
    if (dash.mode === "none") {
        if (dash.step >= D.DASH_TICKS) finishDash(player, st, "none");
        return;
    }
    const g = progress(player, dash);
    trail(player, dash, g);
    const out = dashStep(dash.ctl, g, D);
    if (out.push) push(player, dash.dir, out.push.want, out.push.have);
    const done = dash.ctl.done;
    if (done === "nomove" && D.FALLBACK_TELEPORT) {
        if (dash.method === "impulse") impulseWorks = false;   // next time try knockback first
        startTeleport(dash, dash.dist - Math.max(0, g), 0);
        return;
    }
    if (done) finishDash(player, st, done);
}

function endGuard(player, st) {
    st.guardUntil = -1;
    // casts are blocked during the i-frames, so a casting player here can only mean another system set the
    // guard — leave the tag to core.js in that case
    if (!isCasting(player)) { try { player.removeTag(GUARD_TAG); } catch { } }
}

function canStart(player, st, t, needWeapon) {
    if (!D.ENABLED) return false;
    if (t < st.cooldown || st.dash || st.guardUntil >= 0) return false;
    if (busy(player)) return false;
    if (!D.ALLOW_AIR) { try { if (!player.isOnGround) return false; } catch { } }
    if (needWeapon && !isWeapon(heldId(player))) return false;
    try { if (player.getTags().some((x) => x.startsWith("mbc_"))) return false; } catch { }   // a skill input is on its way
    return true;
}

/** hotbar dodge button (buttons.js) -> true when the dodge started */
export function requestDodge(player) {
    let ok = false;
    try { ok = player.isValid; } catch { }
    if (!ok) return false;
    const st = get(player);
    const t = st.now ?? 0;
    if (!canStart(player, st, t, false)) return false;          // the button already checked the weapon slot
    start(player, st, t, chooseDir(player, st));
    return true;
}

/** every tick per player (index.js) */
export function tickDodge(player, t) {
    if (!D.ENABLED) return;
    const st = get(player);
    st.now = t;
    const here = player.location;
    const delta = { x: here.x - st.last.x, y: 0, z: here.z - st.last.z };
    const hasClick = clicked.delete(player.id);

    if (st.dash) stepDash(player, st);
    if (st.guardUntil >= 0 && t >= st.guardUntil) endGuard(player, st);

    const sneaking = !!player.isSneaking;
    const jumping = !!player.isJumping;
    const isUsing = using.has(player.id);

    // learn which side the strafe axis points to, from the real motion (only while not dodging)
    if (!st.dash && Math.hypot(delta.x, delta.z) > 0.05) {
        const move = movementInput(player);
        if (move) {
            let view = { x: 0, y: 0, z: 1 };
            try { view = player.getViewDirection(); } catch { }
            const s = strafeSign(move, view, delta);
            if (s) leftSign = s;
        }
        if (!sneaking) st.runDir = delta;
    }
    st.last = here;

    let fire = false;
    if (D.DOUBLE_TAP) {
        const spoil = hasClick || jumping || isUsing;
        if (spoil) doubleTapSpoil(st.dt, t, hasClick);
        fire = doubleTapEdge(st.dt, sneaking, t, spoil, D);
    }
    if (D.SPRINT_TAP) {
        const tapFire = tapStep(st.tap, {
            sneaking, sprinting: !!player.isSprinting, onGround: !!player.isOnGround, jumping,
            clicked: hasClick, using: isUsing, busy: (sneaking || st.tap.sneaking) ? busy(player) : false,
        }, t, D);
        fire = fire || tapFire;
    }
    if (!fire) return;
    if (!canStart(player, st, t, D.REQUIRE_WEAPON)) return;
    start(player, st, t, chooseDir(player, st));
}

export function forgetPlayerDodge(playerId) {
    state.delete(playerId);
    clicked.delete(playerId);
    using.delete(playerId);
    forgetPlayerFov(playerId);
}

/** death / respawn: drop the dash; the guard tag is cleared here and (after a relog) by core.js on spawn */
export function resetDodge(player) {
    const st = state.get(player.id);
    if (st && st.guardUntil >= 0 && !isCasting(player)) { try { player.removeTag(GUARD_TAG); } catch { } }
    safe("dodge fov reset", () => resetFov(player));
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

/**
 * (upgrade 12 Nov) Pure logic of the combat-feel systems — no @minecraft/server import, no side effects,
 * so tools/upgrade_test.js can unit-test it directly. The game-facing files (feedback / gauge / dodge)
 * only feed it inputs and act on its answers.
 */

// ---------------------------------------------------------------- rate limiting

/** limiter(key, now) -> true at most once per `every` ticks for each key */
export function makeLimiter(every) {
    const next = new Map();
    const ok = (key, now) => {
        if (now < (next.get(key) ?? -1e9)) return false;
        next.set(key, now + every);
        return true;
    };
    /** would ok() pass? (does not consume) */
    ok.peek = (key, now) => now >= (next.get(key) ?? -1e9);
    ok.forget = (key) => next.delete(key);
    /** drop expired entries (call now and then so the map never grows without bound) */
    ok.prune = (now) => { for (const [k, t] of next) if (t <= now) next.delete(k); };
    ok.size = () => next.size;
    return ok;
}

/** cap(now) -> true at most `max` times per tick (global budget) */
export function makeTickCap(max) {
    let tick = -1, used = 0;
    return (now) => {
        if (now !== tick) { tick = now; used = 0; }
        if (used >= max) return false;
        used++;
        return true;
    };
}

// ---------------------------------------------------------------- hit classification

/**
 * Fallback combo counter (weapons combo.js does not count): consecutive landed hits inside `window`.
 * Returns the new { count, tick }; count wraps to 1 after `heavyAt`.
 */
export function chainStep(prev, now, window, heavyAt) {
    if (!prev || now - prev.tick > window || prev.count >= heavyAt) return { count: 1, tick: now };
    return { count: prev.count + 1, tick: now };
}

/** -> "skill" | "crit" | "heavy" | "light" */
export function classifyHit({ skill, crit, comboHit, heavyAt }) {
    if (skill) return "skill";
    if (crit) return "crit";
    if (comboHit >= heavyAt) return "heavy";
    return "light";
}

// ---------------------------------------------------------------- gauge math

/** add `amount`; -> { value, becameFull } (becameFull only on the tick it crosses to max) */
export function gaugeAdd(value, amount, max) {
    const v = Math.min(max, Math.max(0, value + amount));
    return { value: v, becameFull: v >= max && value < max };
}

/**
 * decay over `dt` ticks. idle = ticks since the player last dealt damage (measured at the end of dt).
 * Nothing happens until idle > decayAfter; a full gauge only decays when decayWhenFull.
 */
export function gaugeDecay(value, idle, dt, g) {
    if (value <= 0) return 0;
    if (idle <= g.DECAY_AFTER) return value;
    if (value >= g.MAX && !g.DECAY_WHEN_FULL) return value;
    const ticks = Math.min(dt, idle - g.DECAY_AFTER);
    return Math.max(0, value - (g.DECAY_PER_SECOND / 20) * ticks);
}

/** is this skill the weapon's ultimate? defineSkill(..., { ultimate: true/false }) overrides the id rule */
export function isUltimate(id, def, g) {
    if (def && typeof def.ultimate === "boolean") return def.ultimate;
    return g.ULT_ID.test(id);
}

/**
 * What core.cast() should do with an ultimate.  -> undefined (normal cast) |
 *   { block: true, message } | { bypass: true, resetCooldown, consume: true } | { consume: true }
 */
export function gateDecision({ mode, ult, full, leftTicks, value, max, name, resetCooldown }) {
    if (!ult || mode === "display") return undefined;
    if (mode === "bypass") {
        if (leftTicks > 0 && full) return { bypass: true, resetCooldown: !!resetCooldown, consume: true };
        return undefined;                       // ready anyway (gauge is kept) or not full (normal cooldown message)
    }
    if (mode === "require") {
        if (!full) return { block: true, message: `§7${name} §8- §cgauge ${Math.floor(value)}/${max}` };
        if (leftTicks > 0) return undefined;    // full but on cooldown -> normal cooldown message, gauge kept
        return { consume: true };
    }
    return undefined;
}

// ---------------------------------------------------------------- action bar

export function formatGauge(value, g) {
    if (value >= g.MAX) return `§6§l${g.ICON} MAX§r`;
    return `§e${g.ICON} §f${Math.floor(value)}§7/${g.MAX}`;
}

/** one cooldown entry: ready "S1●" / bypass-ready "S3★" / running "S3 24.0" (always one decimal) */
export function formatCooldown(label, left, star) {
    if (left <= 0) return `§a${label}●`;
    if (star) return `§6${label}★`;
    return `§c${label} ${left.toFixed(1)}`;
}

/**
 * The single action-bar line.  gauge = formatGauge() text or "" / banner = core.say() text or undefined /
 * head = "<colour><weapon title>" / parts = formatCooldown() entries.
 */
export function formatBar({ gauge, banner, head, parts }) {
    const sep = "  §8|  ";
    const out = [];
    if (gauge) out.push(gauge);
    if (banner !== undefined && banner !== null) out.push(banner);
    else {
        if (head) out.push(head);
        if (parts && parts.length) out.push(parts.join(" §8/ "));
    }
    return out.join(sep);
}

// ---------------------------------------------------------------- dodge input

export function newTapState() {
    return { sneaking: false, pressTick: -1e9, armed: false, lastSprint: -1e9, lastClick: -1e9 };
}

/**
 * Feed one tick of input; returns true on the tick a dodge should start.
 *   input = { sneaking, sprinting, onGround, jumping, clicked, using, busy }
 *     clicked = an attack swing started this tick / using = right-click held (q.is_using_item)
 *     busy    = casting a skill, riding, a skill tag is pending, ... (anything that forbids dodging)
 * Rule: sneak pressed while sprinting (or <= SPRINT_GRACE ticks after) on the ground, released within
 * TAP_MAX ticks, with no click / jump / use in between and no click shortly BEFORE the press
 * (the skill input controller accepts "click then sneak" while the arm is still swinging).
 * -> Sneak+Click, Sneak+Hold and Sneak+Jump can never start a dodge, and a dodge never eats them.
 */
export function tapStep(st, input, now, d) {
    let fire = false;
    const spoiled = input.jumping || input.clicked || input.using || input.busy;
    if (input.clicked) st.lastClick = now;
    if (input.sprinting) st.lastSprint = now;

    if (input.sneaking && !st.sneaking) {                      // pressed this tick
        st.pressTick = now;
        st.armed = !spoiled && input.onGround &&
            now - st.lastSprint <= d.SPRINT_GRACE &&
            now - st.lastClick > d.TAP_MAX + 2;
    } else if (input.sneaking) {                               // still held
        if (spoiled || now - st.pressTick > d.TAP_MAX) st.armed = false;
    } else if (st.sneaking) {                                  // released this tick
        fire = st.armed && !spoiled && now - st.pressTick <= d.TAP_MAX;
        st.armed = false;
    }
    st.sneaking = !!input.sneaking;
    return fire;
}

/** horizontal unit vector from a position delta; falls back to `view` when the player barely moved */
export function moveDir(delta, view) {
    const l = Math.hypot(delta.x, delta.z);
    if (l > 0.05) return { x: delta.x / l, y: 0, z: delta.z / l };
    const v = Math.hypot(view.x, view.z) || 1;
    return { x: view.x / v, y: 0, z: view.z / v };
}

// ---------------------------------------------------------------- hit-stop

/**
 * Velocity bookkeeping while a target is held. `stored` = knockback collected so far, `cur` = what the
 * entity has right now (anything applied since the last clear: new knockback, pushOut, plain gravity).
 * Gravity / tiny drift is ignored so only real pushes are given back at release.
 */
export function absorbVelocity(stored, cur) {
    const out = { x: stored.x, y: stored.y, z: stored.z };
    if (Math.hypot(cur.x, cur.z) > 0.03) { out.x += cur.x; out.z += cur.z; }
    if (cur.y > 0.05) out.y += cur.y;
    return out;
}

/** clamp the released speed (several knockbacks can pile up during the hold) */
export function clampSpeed(v, max) {
    const l = Math.hypot(v.x, v.y, v.z);
    if (l <= max || l === 0) return v;
    const s = max / l;
    return { x: v.x * s, y: v.y * s, z: v.z * s };
}

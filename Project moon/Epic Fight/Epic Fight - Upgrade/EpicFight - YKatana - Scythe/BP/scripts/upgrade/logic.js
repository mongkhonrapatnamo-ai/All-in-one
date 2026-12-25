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

// ---------------------------------------------------------------- dodge R2-M: double tap, direction, momentum curve

export function newDoubleTap() {
    return { down: false, first: false, armed: false, pressTick: -1e9, releaseTick: -1e9, lastClick: -1e9 };
}

/** a click / jump / item use while a tap is in progress cancels it (those are the skill inputs) */
export function doubleTapSpoil(st, now, clicked) {
    st.first = false;
    st.armed = false;
    if (clicked) st.lastClick = now;
}

/**
 * Feed one sneak edge (pressed = true / false); returns true when the dodge should start = ON the second press.
 *   1st tap: pressed with no click in the last CLICK_GUARD ticks, released within TAP_MAX ticks
 *   2nd press: at most DOUBLE_TAP_GAP ticks after that release
 * A single press (however long) never fires, so Sneak+Click / Sneak+Hold / Sneak+Jump behave exactly as before.
 * The same edge twice in a row is ignored (the caller may feed button events and a polled state together).
 */
export function doubleTapEdge(st, pressed, now, spoiled, d) {
    pressed = !!pressed;
    if (pressed === st.down) return false;
    st.down = pressed;
    if (pressed) {
        if (st.armed && !spoiled && now - st.releaseTick <= d.DOUBLE_TAP_GAP) {
            st.armed = false;
            st.first = false;
            return true;
        }
        st.armed = false;
        st.pressTick = now;
        st.first = !spoiled && now - st.lastClick > d.CLICK_GUARD;
        return false;
    }
    st.armed = st.first && !spoiled && now - st.pressTick <= d.TAP_MAX;
    st.releaseTick = now;
    st.first = false;
    return false;
}

/**
 * Dodge direction from the movement input (move.y = forward / back, move.x = strafe) relative to the view.
 *   leftSign +1: move.x > 0 means "left" / -1: it means "right" (dodge.js checks this against the real motion).
 * -> { x, y: 0, z, key: "f" | "b" | "l" | "r", input }   no input (or a stick inside the dead zone) = forward
 */
export function dodgeDir(move, view, leftSign = 1) {
    const vl = Math.hypot(view.x, view.z) || 1;
    const fx = view.x / vl, fz = view.z / vl;
    const lx = fz, lz = -fx;                                    // the player's left (facing +z: left = +x)
    const f = Number(move?.y) || 0, s = (Number(move?.x) || 0) * leftSign;
    const m = Math.hypot(f, s);
    if (m < 0.3) return { x: fx, y: 0, z: fz, key: "f", input: false };
    const key = Math.abs(f) >= Math.abs(s) ? (f >= 0 ? "f" : "b") : (s > 0 ? "l" : "r");
    return { x: (fx * f + lx * s) / m, y: 0, z: (fz * f + lz * s) / m, key, input: true };
}

/** which sign of move.x is "left"? -> +1 / -1, or 0 when this sample cannot tell (not strafing / not moving) */
export function strafeSign(move, view, delta) {
    const sx = Number(move?.x) || 0;
    if (Math.abs(sx) < 0.5) return 0;
    const vl = Math.hypot(view.x, view.z);
    if (vl < 0.05) return 0;
    const left = (delta.x * view.z - delta.z * view.x) / vl;    // how far the player really moved to its left
    if (Math.abs(left) < 0.05) return 0;
    return Math.sign(left) * Math.sign(sx);
}

/** future distance / current step: `m` more planned ticks shrinking by `r` each, then plain friction `f` */
export function dashTail(r, f, m) {
    const a = m > 0 ? r * (1 - Math.pow(r, m)) / (1 - r) : 0;
    return a + Math.pow(r, Math.max(0, m)) * f / (1 - f);
}

/** first step (blocks / tick) of a dash that covers `dist`: n planned ticks with ratio r, then friction f */
export function dashV0(dist, r, f, n) {
    return dist / (1 + dashTail(r, f, Math.max(1, n) - 1));
}

/** distance the push alone has covered after j ticks (ease-out) */
export function dashCurve(v0, r, f, n, j) {
    if (j <= 0) return 0;
    const k = Math.min(j, n);
    let s = v0 * (1 - Math.pow(r, k)) / (1 - r);
    if (j > n) s += v0 * Math.pow(r, n - 1) * f * (1 - Math.pow(f, j - n)) / (1 - f);
    return s;
}

/** distance the player's own walking adds in j ticks (steady speed vss, starting with no speed of its own) */
export function ownDrift(vss, f, j) {
    return j <= 0 || !(vss > 0) ? 0 : vss * (j - f * (1 - Math.pow(f, j)) / (1 - f));
}

/**
 * Momentum dash controller (pure). The dash is ONE push of v0 and then the game's own friction; this only watches
 * the measured progress and answers what else to do.
 *   o = { dist, ticks, friction, ease, vss, lag }
 *     ease = step ratio of the planned curve; == friction: nothing but the first push /
 *            > friction: a small top-up push every tick (longer glide)
 *     vss  = the player's own steady walking speed along the dash (its distance comes on top and is not corrected)
 */
export function newDash(o) {
    const f = o.friction;
    const r = Math.min(0.95, Math.max(f, o.ease ?? f));
    const n = Math.max(1, o.ticks);
    const v0 = dashV0(o.dist, r, f, n);
    return {
        dist: o.dist, n, f, r, vss: o.vss ?? 0, v0,
        k: 0, seen: -1, lag: o.lag ?? 0, prev: 0, relStep: 0, rel: 0, still: 0,
        plan: v0, pt: 1, corr: 0, settle: 0, done: null, ratio: null,
    };
}

/**
 * One server tick. g = measured progress along the dash direction (blocks from the start).
 *   c = { SEEN_MIN, WAIT, SHORT_TOL, OVER_TOL, MAX_CORR, MAX_LAG }
 * -> { push: { want, have, kind } | undefined }   want = speed the next step should have, have = speed that is
 *    already there (both along the dash, blocks / tick); d.done = "end" | "blocked" | "nomove" when finished.
 * The measurement may be `lag` ticks old (network): the forecast "where will it stop" does not depend on that, and
 * after a correction nothing else is corrected until its effect can have become visible (settle).
 */
export function dashStep(d, g, c) {
    const out = {};
    if (d.done) return out;
    d.k++;
    const step = g - d.prev;
    d.prev = g;

    // planned glide: keep the step ratio at r although friction takes more (feed-forward, independent of lag)
    if (d.pt < d.n) {
        if (d.r > d.f + 0.005) out.push = { want: d.plan * d.r, have: d.plan * d.f, kind: "topup" };
        d.plan *= d.r;
        d.pt++;
    }

    if (d.seen < 0) {
        if (step > c.SEEN_MIN) {
            d.seen = d.k;
            d.lag = Math.min(c.MAX_LAG, d.k - 1);
            d.ratio = (step - ownDrift(d.vss, d.f, 1)) / d.v0;
        } else {
            if (d.k >= c.WAIT) { d.done = "nomove"; out.push = undefined; }
            return out;
        }
    }
    const j = d.k - d.lag;                                      // client ticks we can see
    const own = ownDrift(d.vss, d.f, j);
    const rel = g - own;
    const relStep = step - (own - ownDrift(d.vss, d.f, j - 1));
    const expected = d.relStep * (j <= d.n ? d.r : d.f);
    d.still = (d.k > d.seen && step < 0.02 && expected > 0.12) ? d.still + 1 : 0;
    if (!d.still) d.relStep = relStep;
    d.rel = rel;
    if (d.still >= 2) { d.done = "blocked"; out.push = undefined; return out; }

    const pred = rel + relStep * dashTail(d.r, d.f, Math.max(0, d.n - j));
    const err = d.dist - pred;                                  // > 0: would stop short
    if (d.k >= d.settle && d.corr < c.MAX_CORR && j <= d.n && !d.still && (err > c.SHORT_TOL || err < -c.OVER_TOL)) {
        let relNow = rel, sNow = relStep, jj = j;               // the client is `lag` ticks further than what we see
        for (let i = 0; i < d.lag; i++) { sNow *= (jj < d.n ? d.r : d.f); relNow += sNow; jj++; }
        const want = Math.max(0, d.dist - relNow) / (1 + dashTail(d.r, d.f, Math.max(0, d.n - jj - 1)));
        out.push = { want, have: sNow * d.f, kind: "fix" };
        d.plan = want;
        d.pt = jj + 1;
        d.corr++;
        d.settle = d.k + d.lag + 2;
    }
    if (j >= d.n + 1 || d.k >= d.n + c.MAX_LAG + 3) {
        d.done = "end";
        // still sliding far past the target (ice, a push that was much stronger than expected): take the speed out
        if (out.push === undefined && pred - d.dist > c.OVER_TOL) out.push = { want: 0, have: relStep * d.f, kind: "brake" };
    }
    return out;
}

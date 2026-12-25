import { system } from "@minecraft/server";
import { CFG } from "./config";

/**
 * (R2-M) CAMERA FEEL — FOV punch.
 *
 *   fovPunch(player, { add, in, hold, out, easeIn, easeOut })      missing fields = CFG.FOV.DODGE
 *     /camera @s fov_set <CFG.FOV.BASE + add> <in> <easeIn>    ... wait in + hold ...    /camera @s fov_clear <out> <easeOut>
 *
 * The absolute-FOV problem: the server cannot read the FOV slider of a client and fov_set takes an absolute value.
 * So the punch goes to CFG.FOV.BASE + add (BASE = the slider value the pack assumes, Bedrock default 60) and
 * fov_clear hands the camera back to the client's own FOV, whatever it is. A player with another slider value still
 * gets a short punch that ends exactly on their own FOV; only its size / direction is off until BASE is set right.
 *
 * Fails silently: if the game does not know `camera ... fov_set` (old version) the first command throws, the module
 * switches itself off for the session and never throws into the caller.
 */
const F = CFG.FOV;
const pending = new Map();          // playerId -> sequence number of the newest punch
let seq = 0;
let broken = false;

const num = (v, d) => (Number.isFinite(Number(v)) ? Number(v) : d);
const sec = (v) => Math.max(0, num(v, 0)).toFixed(2);

function run(player, cmd) {
    try {
        player.runCommand(cmd);
        return true;
    } catch (err) {
        if (!broken) {
            broken = true;
            console.warn(`[EpicFight upgrade] FOV punch off (camera command not available): ${err}`);
        }
        return false;
    }
}

/** is the FOV punch usable right now? */
export function fovAvailable() {
    return !!F?.ENABLED && !broken;
}

/** -> true when the punch was started */
export function fovPunch(player, opts) {
    if (!fovAvailable()) return false;
    const o = { ...(F.DODGE ?? {}), ...(opts ?? {}) };
    const add = num(o.add, 0);
    if (!add) return false;
    const fov = Math.min(num(F.MAX, 110), Math.max(num(F.MIN, 30), num(F.BASE, 60) + add));
    if (!run(player, `camera @s fov_set ${fov.toFixed(1)} ${sec(o.in)} ${o.easeIn ?? "out_cubic"}`)) return false;
    const mine = ++seq;
    pending.set(player.id, mine);
    const wait = Math.max(1, Math.round((num(o.in, 0) + num(o.hold, 0)) * 20));
    system.runTimeout(() => {
        if (pending.get(player.id) !== mine) return;            // a newer punch owns the camera now
        pending.delete(player.id);
        let ok = false;
        try { ok = player.isValid; } catch { }
        if (ok) run(player, `camera @s fov_clear ${sec(o.out)} ${o.easeOut ?? "in_out_sine"}`);
    }, wait);
    return true;
}

/** death / respawn: give the FOV back at once (only if a punch is still open) */
export function resetFov(player) {
    if (!pending.delete(player.id) || broken) return;
    run(player, "camera @s fov_clear");
}

export function forgetPlayerFov(playerId) {
    pending.delete(playerId);
}

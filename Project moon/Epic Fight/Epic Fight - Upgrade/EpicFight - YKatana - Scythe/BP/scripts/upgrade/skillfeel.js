import { system } from "@minecraft/server";
import { CFG } from "./config";
import { heldId, colorVars, command } from "./common";
import { isUltimate } from "./logic";
import { fx, sfx } from "../util";
import { isCasting } from "../core";

/**
 * (upgrade 12 Nov) 3. SKILL FEEL
 *   start of any skill : mb.u.skill_charge (quiet, layers on the skill's own sound)
 *   while casting      : mb_u:skill_aura at the feet every 5 ticks, in the weapon colour
 *   ultimate (skill 3) : + mb.u.ult, full-screen manga flash (title mbu_flash) and a short white camera fade
 * The title times are set to 0/12/4 just for the flash (the vanilla 10-tick fade-in would hide it) and
 * `title @s reset` puts them back 1.5 s later, so titles of other skills / demon_spell keep their timing.
 * Skills with their own camera (def.camera, e.g. dagger 3) get no fade — core.js owns their camera.
 * No defineSkill() skill shows a title of its own (checked 12 Nov: only demon_spell.js uses setTitle, and it is
 * not cast through core.js), so the flash never replaces a skill's text.
 */
const S = CFG.SKILL;
const titleReset = new Map();       // playerId -> tick to run "title @s reset"

/** hooks.castStart */
export function onCastStartFeel(player, id, def) {
    if (!S.ENABLED) return;
    const at = player.location;
    const dim = player.dimension;
    sfx(dim, S.CHARGE_SOUND.id, at, { volume: Math.min(1, S.CHARGE_SOUND.volume) });
    fx(dim, S.AURA_PARTICLE, at, colorVars(heldId(player)));
    if (!isUltimate(id, def, CFG.GAUGE)) return;

    sfx(dim, S.ULT_SOUND.id, at, { volume: Math.min(1, S.ULT_SOUND.volume) });
    if (S.ULT_TITLE) {
        const [a, b, c] = S.ULT_TITLE_TIMES;
        command(player, `title @s times ${a} ${b} ${c}`);
        command(player, `title @s title ${S.ULT_TITLE}`);
        titleReset.set(player.id, system.currentTick + S.ULT_TITLE_RESET);
    }
    const f = S.ULT_FADE;
    if (f && (!def?.camera || S.FADE_WITH_SKILL_CAMERA)) {
        command(player, `camera @s fade time ${f.in} ${f.hold} ${f.out} color ${f.color[0]} ${f.color[1]} ${f.color[2]}`);
    }
}

/** every tick per player (index.js) */
export function tickFeel(player, t) {
    if (!S.ENABLED) return;
    const reset = titleReset.get(player.id);
    if (reset !== undefined && t >= reset) {
        titleReset.delete(player.id);
        command(player, "title @s reset");
    }
    if (t % S.AURA_EVERY === 0 && isCasting(player)) {
        fx(player.dimension, S.AURA_PARTICLE, player.location, colorVars(heldId(player)));
    }
}

export function forgetPlayerFeel(playerId) { titleReset.delete(playerId); }

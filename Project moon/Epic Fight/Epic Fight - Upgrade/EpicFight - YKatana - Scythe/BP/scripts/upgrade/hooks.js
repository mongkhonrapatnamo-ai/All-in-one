/**
 * (upgrade 12 Nov) Hook registry — the ONLY thing the old files (core.js / util.js / lore.js) import from upgrade/.
 * It has no imports itself, so it can never create an import cycle and the old engine keeps working
 * unchanged when nothing is registered (every hook is optional; callers wrap the call in try/catch).
 *
 *   skillHit(caster, entity, amount)             util.hit(): called right BEFORE applyDamage
 *   castGate(player, id, def, leftTicks)         core.cast(): -> undefined | { block, message } | { bypass, resetCooldown, commit }
 *   castStart(player, id, def, info)             core.cast(): the skill really started (info.bypassed)
 *   actionBar(player, weapon, banner, status)    lore.js: -> the text to draw (merged gauge + cooldown line)
 */
export const hooks = {
    skillHit: undefined,
    castGate: undefined,
    castStart: undefined,
    actionBar: undefined,
    requestDodge: undefined,         // (R2) buttons.js -> dodge.js: start a dodge now -> boolean
    dodgeCooldownLeft: undefined,    // (R2) buttons.js -> dodge.js: ticks until the next dodge
};

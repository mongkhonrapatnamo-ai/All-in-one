# Workstream C — combat feel / script systems (12 Nov 2026)

Pack: `EpicFight - YKatana - Scythe\BP` only (RP untouched). Backup of the 5 edited files:
`_backup\C_combat_20261112-1908\EpicFight - YKatana - Scythe\BP\scripts\{main,core,util,combo,lore}.js`

## Files

New — `BP\scripts\upgrade\`
| file | what |
|---|---|
| `config.js` | the single `CFG` object with every tunable |
| `hooks.js` | hook registry (no imports) — the only upgrade file the old scripts import |
| `logic.js` | pure maths: gauge, rate limiters, hit kind, ultimate gate, action-bar text, dodge tap detector, hit-stop velocity bank |
| `common.js` | `safe()`, held item, weapon colour Molang map |
| `feedback.js` | hit burst + sound + shake + hit-stop (`entityHurt` after-event) |
| `gauge.js` | energy gauge, action bar text, ultimate gate |
| `skillfeel.js` | charge sound, casting aura, ultimate flash / fade |
| `dodge.js` | sprint + tap sneak |
| `index.js` | registers the hooks, one 1-tick loop, death / spawn / leave cleanup |

New — `tools\upgrade_test.js` (test harness).

Hooks in existing files (all marked `// (upgrade 12 Nov)`, all optional + try/catch; with no hook registered the old behaviour is unchanged)
- `main.js` — last line: `import "./upgrade/index";`
- `util.js` — imports `hooks`; `hit()` calls `hooks.skillHit(caster, entity, amount)` just before `applyDamage`.
- `core.js` — imports `hooks`; in `cast()`:
  1. `hooks.castGate(player, id, def, leftTicks)` before the cooldown check → `{block, message}` stops the cast, `{bypass}` skips the cooldown refusal;
  2. after `canCast` passed: `gate.commit()` (consumes the gauge); the cooldown is not rewritten for a bypassed cast unless `gate.resetCooldown`;
  3. after `setCamera`: `hooks.castStart(player, id, def, {bypassed})`.
  Skill-pose signalling (`mb:skill`), lock, guard, hold time: not touched.
- `lore.js` — imports `hooks`; the 5-tick status loop passes banner + weapon row to `hooks.actionBar(...)` and draws the returned line (falls back to the old text).
- `combo.js` — one new read-only export at the end, `comboHitOf(player)`; no timing / state change.
- `BP/animation_controllers/mb_input.ac.json`, `BP/entities`: not changed (dodge reads input from the script API, i-frames reuse the existing `mbs_guard` damage_sensor).

## Config defaults (`upgrade/config.js`)
- `WEAPON_COLOR` — 12 `mb:` weapons (axe gold, onimaru cyan, dagger violet, dark spear purple, yume katana blue, guitar white-purple, gothic pale pink, aegis light blue, bow pink, lance / shirokane / reigirisu white). Most weapon particles have their colour baked into the texture, so only bow / gothic / yume katana come from literal tints; the rest are matched to the texture / lore colour. Listing an item here = "Epic Fight weapon".
- `HIT` — particles spark + flash + debris; sounds light / heavy / crit / skill(=hit_heavy x0.7), script volume 1.0 (multiplies the 0.3–0.5 of the definitions, never adds gain); shake heavy 0.05/0.10 s, crit 0.08/0.14 s, skill 0.04/0.08 s, light none, max 1 per 8 ticks per attacker; melee ≤1 burst per target per 2 ticks, skill ≤1 per target per 4 ticks, global 6 bursts per tick, 1 hit sound per attacker per 2 ticks; fallback combo chain: 3rd landed hit within 30 ticks = heavy.
- `HITSTOP` — light 2 ticks, heavy / crit 3, skill 2; ≥8 ticks between hit-stops on one target; players never frozen; release speed capped at 3 blocks/tick.
- `GAUGE` — `MODE: "bypass"`, max 100, gain 6 / 10 / 10 / 3 (skill gain ≤1 per 4 ticks, none for 6 s after an ultimate starts), decay −5/s after 8 s, `DECAY_WHEN_FULL: true`, `RESET_ON_DEATH: true`, `BYPASS_RESETS_COOLDOWN: false`, ultimate = skill id ending in `3` (override per skill with `defineSkill(..., {ultimate: true/false})`), property `mb:u_gauge` saved ≤1×/s, icon `⚡`.
- `SKILL` — charge sound x0.9, aura every 5 ticks at the feet, ultimate: `mb.u.ult`, `title times 0 12 4` → `title mbu_flash` → `title reset` after 30 ticks, white fade 0.05/0.08/0.3 s (skipped when the skill has `def.camera`).
- `DODGE` — enabled, needs an Epic Fight weapon in hand, tap ≤6 ticks, sprint grace 4 ticks, 3.5 blocks in 5 ticks (`MODE: "teleport"`, alt `"impulse"`), i-frames 8 ticks, cooldown 24 ticks, ghost at start + every 2 ticks.

## How it works
**Hit classification.** Everything runs from `world.afterEvents.entityHurt` with a player as damaging entity (so only hits that really landed). `util.hit()` marks attacker|target just before `applyDamage`; a marked hit, a hit while casting, or a hit from >7 blocks = *skill*. Otherwise the player must hold an Epic Fight weapon: falling = *crit*, 3rd combo hit = *heavy* (combo.js counter for axe / guitar / shield / spear, own "3rd landed hit in a row" counter for the other weapons, because combo.js does not count them), else *light*. The combo-3 special damage of axe / guitar / spear / shield goes through `util.hit()`, so it shows as a skill hit (heavy sound).

**Hit-stop.** No status effects. The target's velocity is taken away and banked; each tick of the hold the velocity is read again, anything that appeared since the last clear (vanilla knockback, a `pushOut()` done right after `hit()`, a second hit) is added to the bank, gravity / drift is ignored, then cleared. At the end the bank + current velocity is given back with one `applyImpulse` (fallback `applyKnockback`). So knockback is never lost whatever order the game applies it in — only delayed 2–3 ticks. Slowness was rejected on purpose: a short strong slowness would replace or block the long slow / stun effects the skills put on the same mob. Dying targets and players are skipped.

**Gauge + action bar.** Value in memory per player, written to the dynamic property at most once a second. lore.js stays the only writer for weapons with skills: it asks `hooks.actionBar` and draws the single returned line `⚡ 45/100 | <weapon> | S1● / S2 3.4 / S3 24.0` (banner from `say()` replaces the cooldown part, gauge stays; full gauge = `⚡ MAX`, and in bypass mode the ultimate on cooldown shows `S3★`). For Epic Fight weapons lore.js skips (lance, shirokane, reigirisu) the gauge module draws the gauge alone, only if lore.js has not drawn for that player in the last interval — the two never alternate.

**Bypass.** Ultimate on cooldown + full gauge → casts, gauge → 0, the running cooldown keeps counting. Ultimate already ready → normal cast, gauge kept. Skills 1/2 never bypass. A cast refused by `canCast` does not consume the gauge.

**Dodge.** Detector in `logic.tapStep`: sneak pressed on the ground within 4 ticks of sprinting, released within 6 ticks, no swing / jump / item use in between, no swing in the 8 ticks before the press, not casting / riding / flying / in water. Fires on the release, and not if an `mbc_*` skill tag is waiting. During the 8 i-frame ticks `core.cast()` is blocked through the gate, so the dodge's `mbs_guard` and a guarded skill's `mbs_guard` cannot remove each other.

## Tests
- `node --check` on all 27 BP scripts + the harness: OK.
- `python -X utf8 tools/validate_pack.py "EpicFight - YKatana - Scythe"`: JSON 601 / JS 27 / ids 1182 — 0 problems.
- `node tools/live_sim.js`: all 6 scenarios OK, no stuck pose / repeated sound.
- `node tools/upgrade_test.js`: 32 / 32 passed. It copies BP/scripts to a temp folder, swaps `@minecraft/server` for a mock and loads the real `main.js` (all skills + core + combo + lore + upgrade), then drives ticks by hand. Covers gauge maths, rate limits, tap detection vs Sneak+Click / Hold / Jump, the bypass through the real `core.cast()`, the merged action bar (exactly one write per 5 ticks), hit-stop release, dodge distance / wall / i-frames / cooldown, cleanup.
  The mock only proves the logic; it says nothing about real engine behaviour (event order, velocity of real mobs, how sounds / particles look).

## In-game checklist (nothing of this was run in Minecraft)
Hit feedback
1. Hit a zombie with each weapon: spark + flash + debris on the side facing you, in the weapon's colour; quiet hit sound.
2. Third hit of a combo: heavier sound + tiny shake. Axe / guitar / spear / shield: the combo-3 area damage also bursts on every mob hit (max 6 bursts per tick).
3. Jump and hit while falling: crit sound + shake.
4. Bare hand / vanilla sword / arrows: nothing.
5. Hit-stop: the mob hangs for a blink, then flies back about as far as without the addon. Check axe 3rd hit (slam + pushOut), shield 3 blast, dagger 2 (lift) — mobs must still be launched.
6. Multi-hit skills (katana 3, ykatana 3, guitar 2/3) on 10+ mobs on a phone: no frame drops, sound not machine-gunning.
Gauge / action bar
7. Bar shows `⚡ n/100 | weapon | S1● / S2 x.x / S3 xx.x` in one line, no flicker; check the ⚡ glyph is not a box (else change `GAUGE.ICON`).
8. +6 per hit, +10 on 3rd hit / crit, +3 for skill hits; after 8 s without hitting it drains 5 per second.
9. Reach 100: sound + one aura burst, bar shows `⚡ MAX`. Relog: value kept. Die: back to 0.
10. Ultimate on cooldown with a full gauge (`S3★`): Sneak+Jump casts it, gauge 0, cooldown number keeps running. Without a full gauge: usual "cooldown" message.
11. Lance in hand: gauge alone on the bar. Demon Spell item: its own bar still works.
Skill feel
12. Every skill: quiet charge sound under the skill's own sound, aura at the feet while the pose plays.
13. Ultimates: manga flash visible and gone after ~1 s, white fade punch; dagger 3 (own top-down camera) flashes without the fade and the camera returns normally. After an ultimate, the Demon Spell title still shows with its normal timing.
Dodge
14. Sprint, tap sneak: dash ~3.5 blocks in the run direction, ghosts, sound; a mob hit during the first 0.4 s does no damage / knockback; 1.2 s cooldown.
15. Sneak+Click, Sneak+Hold, Sneak+Jump still cast skills 1 / 2 / 3 every time (also when sprinting first). Shield: holding sneak still blocks.
16. Dodge against a wall, off a ledge, on stairs / slabs; on a phone with the sneak button (toggle or hold).
17. Dodge then immediately cast a guarded skill (shield 1–3): still invulnerable for the whole skill, and vulnerable again afterwards (`/tag @s list` shows no `mbs_guard` when idle).

## Risks / notes
- Event order is assumed, not verified: if `entityHurt` after-events arrive more than 1 tick after `util.hit()`, skill hits would be read as melee (light / heavy sounds, bigger gauge gain).
- Hit-stop relies on `getVelocity` / `clearVelocity` / `applyImpulse` on mobs. If a mob type refuses impulses the fallback is `applyKnockback`; if knockback feels weaker or stronger than before, set `HITSTOP.ENABLED: false` first to compare.
- The camera of the player stutters slightly during the teleport dodge (same as the existing teleport dash); `DODGE.MODE: "impulse"` is smoother but the distance is not exact (`IMPULSE` needs tuning in game).
- Dodge fires on sneak release (up to 6 ticks after the press). On touch controls with a toggle sneak button it needs two quick taps. Sprint + quick sneak tap is also what players do to stop at an edge — the dodge only triggers with an Epic Fight weapon in hand (`REQUIRE_WEAPON`).
- "3rd hit" for katana / dagger / yume katana / gothic is the 3rd landed hit in a row, not the animation's 3rd swing (the server does not know it for those weapons).
- A full gauge decays like any other (`DECAY_WHEN_FULL: true`, as specified); set it to false if a full gauge should wait.
- `title @s reset` 1.5 s after the flash also resets title timing set by anything else in that window.
- `mb.ds.ult` (no sound definition): the only occurrence in BP is inside a comment in `skills/skill_spear.js` line 329 — nothing plays it, so nothing was changed.
- Workstream B's `mb_u:dodge_dust` is not spawned by script (the ghost spawns it itself).

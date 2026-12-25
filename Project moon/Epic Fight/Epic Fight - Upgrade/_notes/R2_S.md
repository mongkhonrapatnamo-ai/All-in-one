# R2-S - visible combat feel (13 Nov 2026)

Backup: `_backup\R2_S_20261112-2002\` (feedback.js, config.js, index.js, sound_definitions.json, upgrade_test.js, trail particles, original upgrade particles). Generator: `_notes\R2_S_build.py` (makes the `_big` hit particles, hit_ring + texture, dodge_wind; round-1 particles untouched).

## Files changed
- BP/scripts/upgrade: `config.js` (PRESET/PRESETS block, HIT/HITSTOP read from preset, new `CFG.STEPIN`), `feedback.js` (heavy/crit extra particles), NEW `stepin.js`, `index.js` (+ `import "./stepin";`)
- RP/particles/upgrade: NEW `mb_u_hit_spark_big`, `mb_u_hit_flash_big`, `mb_u_hit_debris_big`, `mb_u_hit_ring`, `mb_u_dodge_wind`; RP/textures/particle/upgrade/`hit_ring.png`
- RP/sounds/sound_definitions.json: `mb.u.hit_light` 0.45, `hit_heavy` 0.5, `hit_crit` 0.5 (all variants)
- Trail particles (see audit): guitar `mb_gt_wind_trail/streak/gust`, shield `mb_sh_bash_trail/_mote`, spear `mb_spear_thrust_lines`
- tools: NEW `upgrade_test_stepin.js` (13 tests); `upgrade_test.js` made preset-aware (particle id, light shake, shake count)

## Preset (CFG.PRESET = "clear" | "subtle")
| | subtle (round 1) | clear (default) |
|---|---|---|
| spark | 8, 0.2-0.3 s, length 0.16-0.30 | 12, 0.3-0.45 s, length 0.4-0.75, wider |
| flash | 0.12 s, half-size 0.28-0.70 | 0.18 s, 0.55-1.40 |
| debris | 6, 0.4-0.6 s, 0.025-0.05 | 8, 0.6-0.9 s, 0.06-0.11 |
| ring + slash mark | none | `mb_u:hit_ring` 0.22 s on heavy + crit |
| sound (effective) | 0.3 / 0.4 / 0.35 (script x0.67/0.8/0.7) | 0.45 / 0.5 / 0.5 (script x1.0); skill = hit_heavy x0.7 |
| shake light/heavy/crit | none / 0.05 / 0.08 | 0.03 / 0.12 / 0.16 |
| hit-stop light/heavy/crit/skill | 2 / 3 / 3 / 2 | 3 / 5 / 5 / 2 |
All rate limits unchanged.

## Trail audit (normal attacks)
Swing trails through the mb_fx layer exist only for: axe hit 3 and guitar hit 3. Everything else has none.
| weapon / attack | trail | before | after |
|---|---|---|---|
| axe 1, 2 | none | | |
| axe 3 | ground slam `mb:axe_normal_attack` (mb_axe_ground) | quad half-size 4, 1 s | unchanged (already huge) |
| dagger 1-4, katana 1-3 + draw, yume katana 1-3, scythe | none | | |
| spear 1, 2 | none | | |
| spear 3 (script thrust) | `mb:spear_thrust_lines` | 3 x 0.03, 0.18-0.28 s | 3.6 x 0.05, 0.28-0.42 s |
| guitar 1, 2 | none | | |
| guitar 3 | `gt_wind_trail` (tip) | 0.16-0.34, 0.16-0.3 s | 0.28-0.58, 0.26-0.48 s |
| | `gt_wind_streak` | 0.6-1.2 x 0.045, 0.14-0.24 s | 0.9-1.8 x 0.07, 0.2-0.34 s |
| | `gt_wind_gust` | 0.55-1.05 x 0.05, 0.22-0.36 s | 0.85-1.6 x 0.075, 0.3-0.5 s |
| | `gt_wind_arc` | half 3.66, 0.14-0.2 s | unchanged (already huge) |
| shield 3 (bash, script) | `sh_bash_trail` | 0.7-1.3 x 0.04, 0.14-0.24 s | 1.1-2.0 x 0.065, 0.22-0.38 s |
| | `sh_bash_trail_mote` | 0.1-0.22, 0.25-0.45 s | 0.17-0.37, 0.4-0.65 s |
| bow | arrow trails (projectile entity, not a swing) | not touched | |
Colors unchanged. `mb_fx.ac.json` / animations / entity NOT touched.
For the orchestrator: adding a trail to axe 1-2, dagger, katana, yume katana, spear 1-2, guitar 1-2, shield 1-2 needs a new locator in each weapon's `*_loc.geo.json` (RP/models) plus `ATTACK_PARTICLES` rows in `tools/build_fx.py` + player.entity particle map + fx clip regeneration (RP/animations, RP/entity = other workstreams). Not improvised. Possible script-only alternative (not built): spawn a slash-mark particle in front of the player on swing start.

## Step-in (`stepin.js`, CFG.STEPIN)
On `playerSwingStart` (source Attack/None; Mine ignored) with an Epic Fight weapon: nearest living non-player entity within 4.5 blocks, inside a 70 deg cone (+-35) of the horizontal view, |dy| <= 2. Skipped when: sneaking, airborne, riding/flying/gliding/swimming/in water/climbing, casting, dodging (`isDodging`, looked up defensively), `mbc_*` tag pending, weapon multiplier 0 (bow), less than 6 ticks since last step. Travel = min(0.5 x weapon mult, dist - 1.2); below 0.15 = nothing. Wall (feet 0.6 / head 1.5 not free) or drop > 1 block ahead = nothing. Push = `applyKnockback(dir * travel/2.6 (max 0.35), 0)` + `mb_u:dodge_dust` at the feet. Mults: bow 0, dagger 1.1, shield 0.8. Rate limit only consumed when a step happens.
Needs in-game tuning: `BLOCKS_PER_FORCE` (guess 2.6 from util.js notes; target visible travel 0.35-0.6 block), `ADVANCE`, weapon mults, whether the push at swing start looks right vs. the hit moment.

## `mb_u:dodge_wind` (for the dodge workstream)
8 `lookat_direction` streak quads (camera-facing, never edge-on), 0.25 s, additive, `particles_add`. Spawn it at the player's FEET (it adds +1.1 = chest height itself). Variables: `variable.dir_x/dir_y/dir_z` = dodge direction (unset = +z), `cr/cg/cb` (unset = white). Streaks move opposite to dir at speed 7, spread +-1.3 blocks sideways, 0.9-1.6 long, so from a camera behind the player they read as radial speed lines. Call e.g. `fx(dim, "mb_u:dodge_wind", player.location, mv({dir_x,dir_y:0,dir_z,cr,cg,cb}))`. Not wired into dodge.js (not my file).

## Tests
- `node --check` all upgrade JS: OK
- `node tools/upgrade_test_stepin.js`: 13/13 (preset values, cone/nearest, min distance, wall, ledge drop 2 / drop 1 / void, rate limit, sneaking/air/riding/water/skill tag/casting/bare hand/vanilla/bow/Mine/disabled, weapon mult)
- `node tools/upgrade_test.js`: 32/32 (three tests edited to be preset-aware)
- `validate_pack.py`: JSON 606 / JS 28 / 0 problems
- `node tools/live_sim.js` and `HOPS=20 node tools/live_sim.js`: clean

## In-game checklist
1. `/particle mb_u:hit_spark_big ~ ~1 ~`, `hit_flash_big`, `hit_debris_big`, `hit_ring`: visible and sized sensibly; hit a zombie: obviously bigger than before; 3rd hit / falling hit shows the ring + slash.
2. Hit sounds audible but not loud (0.45-0.5); shake on heavy/crit noticeable but short; hit-stop 5 ticks does not feel like lag; mobs still fly back.
3. Swing at a zombie 3 blocks away: body advances ~0.5 block with a dust puff; at 1.3 blocks no step; against a wall / at a cliff edge / sneaking / during a skill: no step; spam-click: at most one step per 0.3 s.
4. Guitar hit 3, shield bash, spear thrust: bigger, longer-lived trails; phone: no frame drops (guitar max 40+70 particles).
5. `/particle mb_u:dodge_wind ~ ~ ~` (dir unset = +z): lines visible from behind.
6. Set `PRESET = "subtle"` in config.js: round-1 look returns.

## Risks
- Step-in distance is a guess (knockback-to-travel factor); an animation-driven client position may fight the push.
- Swing event also fires on a miss: stepping toward a mob with an empty swing is intended.
- Particle sizes in game untested; lookat_direction dodge_wind and the offset Molang expressions are untested in the real engine (same constructs as existing guitar particles).
- Longer guitar streak/gust lifetime makes them travel ~40% farther.
- Hit-stop 5 ticks on light hits (3) is the user's requested value; revert via PRESET if it feels sticky.

## Slash arc (script-only swing trail, follow-up)
Files: `BP/scripts/upgrade/slash.js` (self-registering, `import "./slash";` in index.js), `CFG.SLASH` in config.js, particles `mb_u:slash_arc` + `mb_u:slash_arc_mote` (`RP/particles/upgrade/mb_u_slash_arc*.particle.json`), texture `slash_arc.png` (preview `_notes/R2_S_slash_preview.png`), generator `_notes/R2_S_build.py`, test `tools/upgrade_test_slash.js` (11 tests).
- Particle: one camera-facing additive crescent (rotate_xyz, constant count 1), 0.22 s, half-width 0.9 -> 1.45 blocks x `v.s` (about 1.3 mid-life), expands + fades + slowly sweeps (+-90 deg/s). Vars: `cr/cg/cb` (white if unset), `rot` degrees roll, `flip` (-1 = +180 deg roll = mirror, since the crescent is symmetric), `s` scale (default 1). Motes: 4 small additive dots, 0.3-0.45 s, spawned at the same point.
- Trigger/exclusions same as step-in: swing source Attack/None, Epic Fight weapon listed in `CFG.SLASH.WEAPONS` (bow absent = none), not casting, not dodging, no `mbc_*` tag; re-checked at spawn (weapon unchanged, not casting/dodging). One arc per player per 3 ticks. Spawn `FORWARD` 1.4 in front on the horizontal view read at spawn time, `HEIGHT` 1.2.
- Hit index: `comboHitOf` where combo.js counts the weapon (axe, guitar, shield, spear), else own counter (idle 24 ticks = back to 1, wraps at the weapon's hit count; dagger 4).
- Delay table (ticks after swing start, about 45% of the clip; attack_timing.json lens), rot/flip per hit:
| weapon | hit 1 | hit 2 | hit 3 | hit 4 |
|---|---|---|---|---|
| axe (x1.15) | 7, -25, +1 | 3, 20, -1 | none (ground slam) | |
| guitar | 7, -20, +1 | 3, 25, -1 | none (wind spin) | |
| dagger (x0.8) | 5, -30, +1 | 3, 30, -1 | 3, -60, +1 | 6, 0, -1 |
| katana | 2, -20, +1 | 6, 25, -1 | 5, -70, +1 | |
| dark spear | 5, -35, +1 | 5, 35, -1 | none (thrust lines) | |
| yume katana | 4, -20, +1 | 7, 25, -1 | 5, -65, +1 | |
| yume shirokane / reigirisu | 5, -30, +1 | 5, 30, -1 | 8, 80, +1 | |
| gothic | 3, -25, +1 | 4, 25, -1 | 4, -60, +1 | |
| shield (x0.8) | 4, -10, +1 | 2, 10, -1 | none (bash) | |
| lance (no combo.js entry, own counter) | 5, -35, +1 | 5, 35, -1 | 10, 0, +1 | |
- Results: `node --check` OK, `upgrade_test_slash` 11/11, `upgrade_test` 32/32, `upgrade_test_stepin` 13/13, validate_pack 0 problems, live_sim + HOPS=20 clean.
- In-game: swing each weapon at air: a crescent about 2.6 blocks wide appears in front at chest height near the strike moment, rolls differently per hit, tinted per weapon, visible from behind; no arc on axe/guitar/dagger... see table "none" cells, bow, mining, skills, dodge; spam-click does not stack more than one per 3 ticks. Tune per weapon: `d` (timing; clips were not measured against the real animation, 45% estimate), `scale`, `forward`, `height`. `/particle mb_u:slash_arc ~ ~1.2 ~` shows it unrotated (white, rot 0, s unset = 1).
- Risks: timing estimated, not seen in game; rotation Molang vars in `initial_spin` and `rotation_rate` untested in the real engine (same constructs as dodge_wind/hit_flash otherwise); the arc is world-fixed (does not follow the weapon), a camera-facing sprite not a true swing path; `flip` is a 180 deg roll, not a true mirror.

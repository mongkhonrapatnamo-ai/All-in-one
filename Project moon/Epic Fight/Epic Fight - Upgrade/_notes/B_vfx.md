# Workstream B - VFX (particles + title flash)

Build script: `_notes/B_vfx_build.py` (re-runnable; regenerates textures, particles, preview). Preview: `_notes/B_vfx_preview.png`.
Backup of changed UI files: `_backup/B_vfx_20261112-1200/`.

## Contract (colour input `variable.cr/cg/cb`, 0-1; all three 0/unset => white)
| id | material | lifetime | particles | notes |
|---|---|---|---|---|
| mb_u:hit_spark | particles_add | 0.2-0.3 s | 8 | lookat_direction streaks, speed 5-9, drag + gravity -5 |
| mb_u:hit_flash | particles_add | 0.12 s | 1 | starburst, size 0.28->0.7 (half), random spin, alpha fades |
| mb_u:hit_debris | particles_alpha | 0.4-0.6 s | 6 | tiny squares, gravity -14 |
| mb_u:skill_aura | particles_add | 0.5-0.8 s per mote, emitter 0.3 s | ~7 (max 14) | box 0.6x1.8x0.6 surface, motes + shimmer (atlas), rising |
| mb_u:dodge_ghost | particles_blend | 0.35 s | 1 | lookat_y, size [0.45,0.9] (half) = 0.9x1.8, spawned 0.9 above `~`; creation_event spawns mb_u:dodge_dust |
| mb_u:dodge_dust | particles_blend | 0.35-0.5 s | 6 | feet puff (separate id too) |
Spawn at feet/hit position: ghost/dust/aura offsets assume location = feet. Hit effects spawn exactly at the given point.

## Title flash
`/title @s title mbu_flash` -> `RP/ui/demon_spell_title_scale.json` (still registered in `_ui_defs.json`, unchanged):
* kept: `title` font_scale_factor 1.6.
* added `mbu_flash` image (1000x500 px, `textures/ui/upgrade/mbu_speedlines`, centred, layer 60) inside `hud_title_text/title_frame`, visible only when `#hud_title_text_string = 'mbu_flash'`, own alpha anim 1->0 over 0.6 s (works with default title times; the parent title fade multiplies on top).
* label `title` and `title_background` are hidden when the string is `mbu_flash`; any other title is untouched.
* Tip: script may run `/title @s times 0 20 10` first if it wants a crisp start (fade-in 0).

## Test commands
```
/particle mb_u:hit_spark ~ ~1 ~
/particle mb_u:hit_flash ~ ~1 ~
/particle mb_u:hit_debris ~ ~1 ~
/particle mb_u:skill_aura ~ ~ ~
/particle mb_u:dodge_ghost ~ ~ ~
/particle mb_u:dodge_dust ~ ~ ~
/title @s title mbu_flash
/title @s title Hello      (must look as before, scale 1.6)
```
`/particle` gives no colour variables -> white. Colours only via script MolangVariableMap (cr/cg/cb).

## Risks (untested in game)
* JSON-UI: path-key modifications (`hud_title_text/title_frame`, `.../title_background`) + `insert_back` were written from memory of vanilla ui (hud_screen from vanilla brarchive checked for structure); if the flash does not show, it may be anchored/clipped oddly (title_frame is small, image is 1000x500 centred on it) -> fallback `camera @s fade time 0 0.1 0.5 color 255 255 255`. If the title text still prints, the `#text` visible binding needs a different form.
* Title also lasts ~5 s with default times; image is invisible after 0.6 s so harmless; a new title replaces it.
* dodge_dust via `emitter_lifetime_events` creation_event: if that fails, spawn mb_u:dodge_dust from script.
* Additive materials + tint alpha: fades are via both rgb alpha and colour; if sparks look too thick adjust size in build script.
* lookat_direction (used by existing guitar/spear particles) needed for sparks; streak texture is horizontal.

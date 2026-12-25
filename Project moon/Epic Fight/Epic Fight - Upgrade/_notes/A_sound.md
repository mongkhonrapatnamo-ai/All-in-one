# Workstream A - SOUND (upgrade_sounds.py)

Script: `tools/upgrade_sounds.py` (idempotent; `--target`, `--dry-run`, `--force`; any pack via path arg). Backup of the original definitions: `_backup/A_sound_20261112-1908/`.
Note: the Gyan ffmpeg path was not present on this machine; the script auto-detects ffmpeg (used `E:\AI Project\lora\ffmpeg.exe`, libvorbis OK).

## Loudness policy
effective = integrated LUFS of file + 20*log10(volume). Any event above -20.0 LUFS effective was LOWERED to -20 (30 events). Nothing raised; already-quiet events (< -20) untouched.

| event | file | LUFS | old vol | new vol | pitch variants |
|---|---|---|---|---|---|
| mb.demon_spell | demon_spell/demon_spell | -11.4 | 1.0 | 0.37 | - |
| game.player.attack.nodamage | axe/hand | -10.2 | 0.0 | 0.0 | - |
| mb.axe1 | axe/axe1 | -4.4 | 0.25 | 0.16 | - |
| mb.axe2 | axe/axe2 | -20.2 | 0.25 | 0.25 | - |
| mb.axe3 | axe/axe3 | -19.6 | 0.5 | 0.5 | - |
| mb.dagger1 | dagger/dagger1 | -11.1 | 0.5 | 0.35 | - |
| mb.dagger2 | dagger/dagger2 | -6.2 | 0.5 | 0.2 | 3 |
| mb.dagger3 | dagger/dagger3 | -9.7 | 0.4 | 0.3 | - |
| mb.katana2 | katana/katana2 | -19.3 | 1.0 | 0.92 | 3 |
| mb.katana3 | katana/katana3 | -10.6 | 1.0 | 0.33 | - |
| mb.ds.wave | spear/dark_spear_wave | -7.7 | 1.0 | 0.24 | - |
| mb.ds.slash | spear/dark_spear_slash | -8.9 | 0.8 | 0.27 | - |
| mb.s.slish2 | axe/slish2 | -6.0 | 0.5 | 0.19 | - |
| mb.s.slish3 | axe/slish3 | -15.2 | 0.5 | 0.5 | 3 |
| mb.s.darknslash3 | axe/darknslash3 | -7.0 | 0.5 | 0.22 | - |
| mb.s.hand | axe/hand | -10.2 | 0.5 | 0.32 | - |
| mb.s.darknslash1 | axe/darknslash1 | -5.9 | 0.5 | 0.19 | 3 |
| mb.s.darknslash2 | axe/darknslash2 | -7.7 | 0.5 | 0.24 | 3 |
| mb.s.kat_slish2 | axe/slish2 | -6.0 | 1.0 | 0.19 | - |
| mb.s.kat1 | katana/kat1 | -26.5 | 1.0 | 1.0 | 3 |
| mb.s.kat2_2 | katana/kat2_2 | -12.2 | 0.5 | 0.4 | 3 |
| mb.s.kat3 | katana/kat3 | -27.4 | 1.0 | 1.0 | 3 |
| mb.s.kat0916 | katana/kat0916 | -10.7 | 1.0 | 0.34 | 3 |
| mb.s.katdash | katana/katdash | -23.7 | 1.0 | 1.0 | 3 |
| mb.s.sheathe | katana/sheathe | -26.7 | 1.0 | 1.0 | 3 |
| mb.s.ds_evo1 | spear/ds_evo1 | -11.3 | 1.0 | 0.36 | - |
| mb.s.ds_evo2 | spear/ds_evo2 | -9.7 | 1.0 | 0.3 | - |
| mb.s.ds_leaf | spear/ds_thrust3 | -13.4 | 1.0 | 0.46 | 3 |
| mb.s.ds_s3 | spear/ds_s3_full | -13.8 | 1.0 | 0.48 | - |
| mb.s.yk_s1 | ykatana/yume_katana_s1 | -8.6 | 0.4 | 0.26 | - |
| mb.s.yk_s2 | ykatana/yume_katana_s2 | -7.1 | 0.4 | 0.22 | - |
| mb.s.yk_s3 | ykatana/yume_katana_s3 | -3.6 | 0.4 | 0.15 | - |
| mb.s.yk_kat1 | katana/kat1 | -26.5 | 0.4 | 0.4 | 3 |
| mb.s.yk_kat2_2 | katana/kat2_2 | -12.2 | 0.2 | 0.2 | 3 |
| mb.s.yk_kat3 | katana/kat3 | -27.4 | 0.4 | 0.4 | 3 |
| mb.s.gt_slish2 | axe/slish2 | -6.0 | 0.25 | 0.19 | - |
| mb.s.gt_slish3 | axe/slish3 | -15.2 | 0.25 | 0.25 | 3 |
| mb.s.gt_darknslash3 | axe/darknslash3 | -7.0 | 0.25 | 0.22 | - |
| mb.s.gt_hand | axe/hand | -10.2 | 0.25 | 0.25 | - |
| mb.s.gs_s1 | gothic/gothic_s1 | -18.9 | 0.5 | 0.5 | - |
| mb.s.gs_s2 | gothic/gothic_s2 | -26.7 | 0.5 | 0.5 | - |
| mb.s.gs_s3 | gothic/gothic_s3 | -11.1 | 0.5 | 0.35 | - |
| mb.s.sh_s1 | shield/shield_s1 | -19.9 | 0.5 | 0.5 | - |
| mb.s.sh_s2 | shield/shield_s2 | -26.7 | 0.5 | 0.5 | - |
| mb.s.sh_s3 | shield/shield_s3 | -20.0 | 0.5 | 0.5 | - |
| mb.s.sh_boom | shield/shield_s3_boom | -4.1 | 0.5 | 0.16 | - |
| mb.s.gt_s1 | guitar/guitar_s1 | -11.0 | 0.45 | 0.35 | - |
| mb.s.gt_s2 | guitar/guitar_s2 | -11.2 | 0.45 | 0.36 | - |
| mb.s.gt_s3 | guitar/guitar_s3 | -12.6 | 0.45 | 0.45 | - |

### Pitch variation applied (3 entries 0.94/1.0/1.06)

- mb.dagger2 (dagger/dagger2, audible 0.77s)
- mb.katana2 (katana/katana2, audible 1.17s)
- mb.s.slish3 (axe/slish3, audible 0.80s)
- mb.s.darknslash1 (axe/darknslash1, audible 0.82s)
- mb.s.darknslash2 (axe/darknslash2, audible 0.96s)
- mb.s.kat1 (katana/kat1, audible 0.74s)
- mb.s.kat2_2 (katana/kat2_2, audible 0.97s)
- mb.s.kat3 (katana/kat3, audible 0.92s)
- mb.s.kat0916 (katana/kat0916, audible 1.03s)
- mb.s.katdash (katana/katdash, audible 0.86s)
- mb.s.sheathe (katana/sheathe, audible 0.58s)
- mb.s.ds_leaf (spear/ds_thrust3, audible 0.72s)
- mb.s.yk_kat1 (katana/kat1, audible 0.74s)
- mb.s.yk_kat2_2 (katana/kat2_2, audible 0.97s)
- mb.s.yk_kat3 (katana/kat3, audible 0.92s)
- mb.s.gt_slish3 (axe/slish3, audible 0.80s)

### Skipped for variation

- mb.demon_spell (demon_spell/demon_spell, audible 7.71s): music-timed/skill
- mb.axe1 (axe/axe1, audible 2.13s): long
- mb.axe2 (axe/axe2, audible 2.72s): long
- mb.axe3 (axe/axe3, audible 4.16s): long
- mb.dagger1 (dagger/dagger1, audible 2.64s): long
- mb.dagger3 (dagger/dagger3, audible 5.06s): long
- mb.katana3 (katana/katana3, audible 1.96s): long
- mb.ds.wave (spear/dark_spear_wave, audible 2.02s): long
- mb.ds.slash (spear/dark_spear_slash, audible 2.38s): long
- mb.s.slish2 (axe/slish2, audible 1.45s): long
- mb.s.darknslash3 (axe/darknslash3, audible 1.94s): long
- mb.s.hand (axe/hand, audible 1.77s): long
- mb.s.kat_slish2 (axe/slish2, audible 1.45s): long
- mb.s.ds_evo1 (spear/ds_evo1, audible 1.14s): music-timed/skill
- mb.s.ds_evo2 (spear/ds_evo2, audible 1.63s): music-timed/skill
- mb.s.ds_s3 (spear/ds_s3_full, audible 3.85s): music-timed/skill
- mb.s.yk_s1 (ykatana/yume_katana_s1, audible 2.14s): music-timed/skill
- mb.s.yk_s2 (ykatana/yume_katana_s2, audible 3.11s): music-timed/skill
- mb.s.yk_s3 (ykatana/yume_katana_s3, audible 4.73s): music-timed/skill
- mb.s.gt_slish2 (axe/slish2, audible 1.45s): long
- mb.s.gt_darknslash3 (axe/darknslash3, audible 1.94s): long
- mb.s.gt_hand (axe/hand, audible 1.77s): long
- mb.s.gs_s1 (gothic/gothic_s1, audible 6.65s): music-timed/skill
- mb.s.gs_s2 (gothic/gothic_s2, audible 7.22s): music-timed/skill
- mb.s.gs_s3 (gothic/gothic_s3, audible 6.68s): music-timed/skill
- mb.s.sh_s1 (shield/shield_s1, audible 6.22s): music-timed/skill
- mb.s.sh_s2 (shield/shield_s2, audible 15.77s): music-timed/skill
- mb.s.sh_s3 (shield/shield_s3, audible 15.99s): music-timed/skill
- mb.s.sh_boom (shield/shield_s3_boom, audible 3.02s): music-timed/skill
- mb.s.gt_s1 (guitar/guitar_s1, audible 4.63s): music-timed/skill
- mb.s.gt_s2 (guitar/guitar_s2, audible 6.93s): music-timed/skill
- mb.s.gt_s3 (guitar/guitar_s3, audible 5.94s): music-timed/skill

### New sounds

| id | vol | file | source | dur s |
|---|---|---|---|---|
| mb.u.hit_light (+pitch spread) | 0.3 | mb/upgrade/hit_light_1.ogg | Tecnology/audiomass-output.mp3 | 0.27 |
| mb.u.hit_light (+pitch spread) | 0.3 | mb/upgrade/hit_light_2.ogg | Tecnology/1.mp3 | 0.27 |
| mb.u.hit_light (+pitch spread) | 0.3 | mb/upgrade/hit_light_3.ogg | Tecnology/audiomass-output (1).mp3 | 0.27 |
| mb.u.hit_heavy (+pitch spread) | 0.4 | mb/upgrade/hit_heavy_1.ogg | audiopapkin-sound-design-elements-impact-sfx-ps-139-500887.mp3 | 0.47 |
| mb.u.hit_heavy (+pitch spread) | 0.4 | mb/upgrade/hit_heavy_2.ogg | dragon-studio-dramatic-thud-reverb-478375.mp3 | 0.47 |
| mb.u.hit_heavy (+pitch spread) | 0.4 | mb/upgrade/hit_heavy_3.ogg | dragon-studio-hum-390295.mp3 | 0.47 |
| mb.u.hit_crit (+pitch spread) | 0.35 | mb/upgrade/hit_crit_1.ogg | Glass Break/lordsonny-glass-cinematic-hit-161212.mp3 | 0.47 |
| mb.u.hit_crit (+pitch spread) | 0.35 | mb/upgrade/hit_crit_2.ogg | Glass Break/2.mp3 | 0.47 |
| mb.u.hit_crit (+pitch spread) | 0.35 | mb/upgrade/hit_crit_3.ogg | Glass Break/dragon-studio-glass-breaking-504033.mp3 | 0.47 |
| mb.u.skill_charge | 0.35 | mb/upgrade/skill_charge_1.ogg | freesound_gamestudio-skill-charge-impact-384967.mp3 | 1.17 |
| mb.u.skill_charge | 0.35 | mb/upgrade/skill_charge_2.ogg | yodguard-energy-charge-4-482504.mp3 | 1.17 |
| mb.u.skill_charge | 0.35 | mb/upgrade/skill_charge_3.ogg | Wind/yodguard-warp-magic-2-382390.mp3 | 1.17 |
| mb.u.ult | 0.5 | mb/upgrade/ult_1.ogg | audiopapkin-riser-hit-sfx-031-290205.mp3 | 2.10 |
| mb.u.ult | 0.5 | mb/upgrade/ult_2.ogg | dragon-studio-lightning-spell-impact-393920.mp3 | 2.47 |
| mb.u.dodge (+pitch spread) | 0.3 | mb/upgrade/dodge_1.ogg | เสียงจากงานแอดออน/Weapon - [RPG]Elemental Weapon (bug fix+dash remove)/whooshnat.ogg | 0.39 |
| mb.u.dodge (+pitch spread) | 0.3 | mb/upgrade/dodge_2.ogg | Wind/yodguard-warp-magic-2-382390.mp3 | 0.39 |
| mb.u.dodge (+pitch spread) | 0.3 | mb/upgrade/dodge_3.ogg | Horror/Scary/rescopicsound-cinematic-designed-sci-fi-whoosh-transition-echo-chronos-228291_[cut_1sec].mp3 | 0.39 |
| mb.u.gauge_full | 0.3 | mb/upgrade/gauge_full_1.ogg | เสียงจากงานแอดออน/Particle/Item.ogg | 0.79 |
| mb.u.gauge_full | 0.3 | mb/upgrade/gauge_full_2.ogg | เสียงจากงานแอดออน/Particle/Refresh.ogg | 0.77 |
| mb.u.gauge_full | 0.3 | mb/upgrade/gauge_full_3.ogg | เสียงจากงานแอดออน/Particle/Decision1.ogg | 0.77 |

## Open risks / hand-offs
- Sources for the new sounds were chosen by name + envelope analysis (no listening possible): please audition in-game; swap sources in NEW[] in the script and rerun with --force.
- `mb.ds.ult` is referenced by scripts/BP but has NO definition in sound_definitions.json (pre-existing). Other workstreams may point it to `mb.u.ult` or define it - not done here.
- Pitch 0.94/1.06 makes variants 6% longer/shorter; fine for <1.2 s swings but affects animation sync only negligibly. Skill tracks (guitar/gothic/shield/yk_s*/ds_s3/ds_evo/demon_spell) left alone.
- Some events share files (slish2, kat1...) - their volumes were set per event, so each still lands at the same effective level.
- New hit sounds: other workstreams should play them via sound_effects / playSound with ids mb.u.hit_light, hit_heavy, hit_crit, skill_charge, ult, dodge, gauge_full.

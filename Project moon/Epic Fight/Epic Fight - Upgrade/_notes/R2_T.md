# R2-T - katana "Onimaru Kunitsuna" smooth sample

File changed: RP/animations/katana/1-Nomal-Attack-EpicFight.animation.json (CRLF kept) - clips Normal-Attack-Sword-1/2/3 and Sword-End-1/2/3
(mb.satk_1..3 / mb.satk_end_1..3 in player.entity.json; "Sword-1-2" draw attack in 2-Nomal-Attack file untouched).
Tool: tools/upgrade_katana_sample.py --dry | --apply [--variant full|smooth_only] | --revert (tunables at the top).
Backup: _backup/R2_T_20261112-2005/...; pristine: _samples/katana/original/. Variants: _samples/katana/full (= applied), _samples/katana/smooth_only.
Previews: _samples/katana/preview_<clip>.png (rows: original / full / smooth_only; front then side; body only, katana not drawn). Re-make: python -X utf8 _samples/katana/make_previews.py

| clip | len | original key times | new key time | smooth / linear channels | max overshoot (deg) |
|---|---|---|---|---|---|
| Sword-1 | 0.2 | 0.0 0.1(PHead pos) 0.2 | +0.04 anticipation | 12 / 0 | 6.5 PRightArm1 |
| Sword-End-1 | 1.0 | 0.0 0.3 0.8 0.9 1.0 | +0.06 follow-through | 17 / 1 (PRoot rot) | 7.0 PRightArm1 |
| Sword-2 | 0.8 | 0.0 0.1..0.8 (0.1 steps, per bone) | +0.44 anticipation | 18 / 1 | 8.5 PRightArm1 |
| Sword-End-2 | 1.0 | 0.0 0.3 0.8 0.9 1.0 | +0.06 follow-through | 17 / 1 | 4.2 PRightArm1 |
| Sword-3 | 0.6 | 0.0 0.3 0.4 0.6 | +0.34 anticipation | 11 / 1 | 6.2 PRightLeg1 |
| Sword-End-3 | 1.0 | 0.0 0.2917 0.7917 0.9167 1.0 | +0.06 follow-through | 19 / 1 | 3.3 PLeftArm2 |

Rules: no existing key time/value changed (verified by script), lengths identical, only PBody1/2 + both arms' rot get the extra coil (<=12 deg, 15% of the segment) /
overshoot (<=8 deg, 10%); other bones get a key at the new time sampled on their existing curve. PHead position channel untouched.
Kept linear: PRoot rotation (spin / pre-post keys, yaw continuity for atkcheck). Channels with no visible change (collinear) left as is.
A channel is smoothed only if the spline stays within 9 deg (0.6 units for position) of its key range and elbows/knees do not flip; none were rejected at the current tolerance.
Lowest body point vs original differs <= 0.1 unit (no new ground penetration). Not checked: katana blade vs body (weapon not drawn).
Checks: validate_pack 0 problems; atkcheck / dupanim / bonecheck / live_sim output identical to before.
Revert: python tools/upgrade_katana_sample.py --revert (or copy _samples/katana/original/* back).
Milder option: python tools/upgrade_katana_sample.py --apply --variant smooth_only.
To sync into the Blockbench rig later: for each of the 6 clips set the listed channels to Smooth interpolation (lerp_mode catmullrom on all keys of the channel; see _samples/katana/full for the exact list) and add the new keys (time + per-bone rot/pos values) shown in the diff between original/ and full/.

# R2-M dodge — finished by the orchestrator 26 Nov 2026 (the R2-M agent stopped 3x on usage limits)
Agent work kept: logic.js (newDoubleTap/doubleTapEdge/dodgeDir/strafeSign/newDash/dashStep), camera.js (fovPunch), config DODGE/FOV.
Orchestrator wrote: dodge.js (momentum push + friction via dashStep, corrections, ADAPT scale, teleport fallback on "nomove",
double-tap trigger, requestDodge/dodgeCooldownLeft hooks, playAnimation lean, ghosts/wind by distance, dust at stop),
RP/animations/core/mb_dodge.animation.json (dodge_f/b/l/r, 3 linear keys, additive on PBody1 + arms),
hooks.js/index.js registration, config METHOD "knockback" (players refuse applyImpulse), INPUT "poll".
Tests: tools/upgrade_test.js dodge section replaced (mock gets ground friction 0.546) — 34/34.
NOT done: lean layer (tools/upgrade_lean.py / animation.mb.lean).
Unverified in game: knockback force->speed scale on players (ADAPT learns it), fov_set availability (fails silent),
roll sign of dodge_l/_r, whether playAnimation additive clips stack on top of the controller pose as expected.
Also applied: _notes/R2_P_rp_patch.py --apply (hotbar flicker hold-grace in player.entity.json; backup _backup/R2_P_rp_*).

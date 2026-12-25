# D - animation smoothness (blend_transition)

Tool: tools/upgrade_blend.py [pack_dir] [--dry] [--revert]. Originals: _backup/D_anim_*/ and _backup/upgrade_blend_orig/.
Only blend_transition values changed (44 states); no clips, transitions, Molang edited. blend = fade-in of the owning state.

```

== mb_player_body
state                  before  after   category
stand                  0.2     0.25    idle (also hurt/attack-end out)  *
stand_draw             0.1     0.1     draw/sheathe
stand_drawn            0.2     0.25    idle (also hurt/attack-end out)  *
stand_sheathe          0.1     0.1     draw/sheathe
walk_start             0.15    0.2     locomotion start/stop  *
walk                   0.2     0.25    locomotion loop  *
walk_end               0.15    0.2     locomotion start/stop  *
run_start              0.15    0.2     locomotion start/stop  *
run                    0.2     0.25    locomotion loop  *
run_end                0.15    0.2     locomotion start/stop  *
crouch_in              0.25    0.25    sneak
crouch                 0.25    0.25    sneak
crouch_walk_start      0.2     0.2     sneak start/stop
crouch_walk            0.25    0.25    sneak
crouch_walk_end        0.2     0.2     sneak start/stop
crouch_out             0.25    0.25    sneak
jump                   0.15    0.12    jump/fall  *
swim_start             0.2     0.2     swim
swim                   0.2     0.2     swim
swim_drawn             0.2     0.2     swim
swim_draw              0.15    0.2     swim  *
swim_sheathe           0.15    0.2     swim  *
swim_end               0.2     0.2     swim
bow_draw               0.15    0.15    hold-pose entry
trident_hold           0.15    0.15    hold-pose entry
trident_end            0.15    0.2     hold-pose end  *
xbow_hold              0.15    0.15    hold-pose entry
xbow_end               0.15    0.2     hold-pose end  *
mine                   0.1     0.1     mine
ride_horse             0.2     0.2     ride
sleep                  0.25    0.25    sleep
hurt_1                 0.1     0.06    hurt in  *
hurt_2                 0.1     0.06    hurt in  *
hurt_3                 0.1     0.06    hurt in  *
attack_1               0.1     0.08    attack entry (snappy)  *
attack_1_end           0.1     0.2     attack recovery (End)  *
attack_2               0.1     0.08    attack entry (snappy)  *
attack_2_end           0.1     0.2     attack recovery (End)  *
attack_3               0.1     0.08    attack entry (snappy)  *
attack_3_end           0.1     0.2     attack recovery (End)  *
attack_4               0.1     0.08    attack entry (snappy)  *
attack_4_end           0.1     0.2     attack recovery (End)  *
attack_draw            0.1     0.08    attack entry (snappy)  *
attack_draw_end        0.1     0.2     attack recovery (End)  *
skill                  0.1     0.08    skill entry (snappy)  *

== mb_arm_layer
state                  before  after   category
off                    -       0.2     layer release (fade arms out)  *
hold_bw                0.15    0.15    bow/lance hold
end_bw                 0.2     0.2     hold end
end_bw_shot            0.2     0.2     hold end
hold_ln                0.15    0.15    bow/lance hold
end_ln                 0.1     0.2     hold end  *
hold_ms                -       0.1     shield block (snappy)  *
end_ms                 -       0.2     hold end  *
spyglass               -       0.15    spyglass/eat  *
spyglass_end           -       0.2     hold end  *
eat                    -       0.15    spyglass/eat  *
hold_n_l               -       0.1     shield block (snappy)  *
end_n_l                -       0.2     hold end  *
hold_g_l               -       0.1     shield block (snappy)  *
end_g_l                -       0.2     hold end  *
hold_n_r               -       0.1     shield block (snappy)  *
end_n_r                -       0.2     hold end  *
hold_g_r               -       0.1     shield block (snappy)  *
end_g_r                -       0.2     hold end  *

== mb_leg_layer
state                  before  after   category
off                    -       0.2     sit layer  *
sit                    -       0.2     sit layer  *

44 state(s) changed
```

Verification: validate_pack 0 problems; live_sim and HOPS=20 live_sim clean; sim/rcheck/molangcheck/atkcheck output byte-identical to pre-change (rcheck exits 1 both before and after - pre-existing).

Risks: blend is per destination state, so hurt-out/End-out use the destination's value (stand 0.25, walk/run 0.25); longer End/idle fades may look like sliding if the clip's first key differs much; attack->End 0.2 delays recovery pose slightly; arm layer 'off' now fades 0.2 s (arm clip lingers briefly after release); tools that re-run build_bow/patch_* may rewrite some blend values - rerun upgrade_blend.py after.

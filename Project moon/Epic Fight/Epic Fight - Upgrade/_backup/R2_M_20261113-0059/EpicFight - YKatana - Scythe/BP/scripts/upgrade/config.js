/**
 * (upgrade 12 Nov) COMBAT FEEL — every tunable of BP/scripts/upgrade/* lives in this one object.
 *   feedback.js  hit spark / flash / debris + hit sounds + light shake + hit-stop
 *   gauge.js     energy gauge 0-100 + action bar (merged with lore.js) + ultimate gate (core.js)
 *   skillfeel.js charge sound / aura while casting / ultimate flash
 *   dodge.js     sprint + tap sneak = dodge
 * Times are in TICKS unless the name says "Seconds" (20 ticks = 1 s).
 * SOUND VOLUME: the mb.u.* definitions in RP/sounds/sound_definitions.json already carry the real loudness
 * (0.3-0.5) and their pitch variants; the "volume" here only MULTIPLIES it -> keep it <= 1.0 (never add gain).
 */
/** (R2-S) LOOK OF THE HIT FEEDBACK — ONE switch:
 *   "clear"  (default) big sparks / flash / debris (mb_u:*_big), ring + slash mark on heavy / crit, hit sounds 0.45-0.5,
 *            camera shake light 0.03 / heavy 0.12 / crit 0.16, hit-stop 3 / 5 / 5 ticks
 *   "subtle" the round-1 values (small 0.2 s sparks, hit sounds 0.3-0.4, shake 0.05, hit-stop 2-3)
 *  The sound DEFINITIONS carry 0.45 / 0.5 / 0.5 (RP/sounds/sound_definitions.json); "subtle" lowers the script volume
 *  multiplier to get the old loudness back (0.3 / 0.4 / 0.35). */
const PRESET = "clear";
const PRESETS = {
    clear: {
        PARTICLES: ["mb_u:hit_spark_big", "mb_u:hit_flash_big", "mb_u:hit_debris_big"],
        HEAVY_PARTICLES: ["mb_u:hit_ring"],                      // extra, heavy + crit only
        SOUND: {
            light: { id: "mb.u.hit_light", volume: 1.0 },
            heavy: { id: "mb.u.hit_heavy", volume: 1.0 },
            crit: { id: "mb.u.hit_crit", volume: 1.0 },
            skill: { id: "mb.u.hit_heavy", volume: 0.7 },
        },
        SHAKE: { light: [0.03, 0.06], heavy: [0.12, 0.10], crit: [0.16, 0.14], skill: [0.04, 0.08] },
        STOP: { light: 3, heavy: 5, crit: 5, skill: 2 },
    },
    subtle: {
        PARTICLES: ["mb_u:hit_spark", "mb_u:hit_flash", "mb_u:hit_debris"],
        HEAVY_PARTICLES: [],
        SOUND: {
            light: { id: "mb.u.hit_light", volume: 0.67 },
            heavy: { id: "mb.u.hit_heavy", volume: 0.8 },
            crit: { id: "mb.u.hit_crit", volume: 0.7 },
            skill: { id: "mb.u.hit_heavy", volume: 0.56 },
        },
        SHAKE: { light: null, heavy: [0.05, 0.10], crit: [0.08, 0.14], skill: [0.04, 0.08] },
        STOP: { light: 2, heavy: 3, crit: 3, skill: 2 },
    },
};
const P = PRESETS[PRESET] ?? PRESETS.clear;

export const CFG = {
    PRESET,
    // ------------------------------------------------------------------ weapons
    /** Colour per weapon (0-1) -> Molang variable.cr / cg / cb of the mb_u:* particles.
     *  Taken from each weapon's own particle palette (literal tints where the particle files have them:
     *  bow #FF4FA6, gothic 0.961/0.78/0.922, yume katana 0/0.6/1; the rest are baked into textures ->
     *  matched by eye to the texture / lore colour). Any item listed here counts as an "Epic Fight weapon". */
    WEAPON_COLOR: {
        "mb:axe": [1.0, 0.78, 0.25],                // star axe: gold
        "mb:onimaru_kunitsuna": [0.45, 0.85, 1.0],  // katana: cyan-white slash
        "mb:dagger": [0.62, 0.45, 0.95],            // shadow daggers: violet
        "mb:dark_spear": [0.66, 0.30, 1.0],         // dark spear: purple lightning
        "mb:yume_katana": [0.20, 0.65, 1.0],        // yume katana: moon blue
        "mb:yume_shirokane": [0.85, 0.90, 1.0],
        "mb:reigirisu": [0.85, 0.90, 1.0],
        "mb:guitasyckle": [0.80, 0.60, 1.0],        // guitar scythe: white-purple wind
        "mb:gothic_sword": [0.96, 0.78, 0.92],      // gothic: pale pink
        "mb:aegis_shield": [0.50, 0.85, 1.0],       // aegis: light blue
        "mb:lance": [1.0, 1.0, 1.0],
        "mb:bow": [1.0, 0.31, 0.65],                // sci-fi bow: pink
    },
    DEFAULT_COLOR: [1.0, 1.0, 1.0],

    // ------------------------------------------------------------------ 1. hit feedback
    HIT: {
        ENABLED: true,
        PARTICLES: P.PARTICLES,
        HEAVY_PARTICLES: P.HEAVY_PARTICLES,       // heavy / crit only (the ring + slash mark)
        /** debris only on heavy / crit (fewer particles on phones) */
        DEBRIS_ONLY_HEAVY: false,
        /** where the burst spawns: fraction of the target's height, pulled this many blocks towards the attacker */
        BODY_HEIGHT: 0.6,
        TOWARD_ATTACKER: 0.45,
        SOUND: P.SOUND,
        PITCH_JITTER: 0,                    // extra +- random pitch (0: the sound definitions already vary the pitch)
        /** camera shake [intensity, seconds] — null = none (light hits never shake) */
        SHAKE: P.SHAKE,
        SHAKE_EVERY: 8,                     // per attacker: at most one shake per N ticks
        /** rate limits */
        MELEE_EVERY: 2,                     // per target: melee feedback at most once per N ticks
        SKILL_EVERY: 4,                     // per target: skill-hit feedback at most once per N ticks
        MAX_PER_TICK: 6,                    // global cap of feedback bursts per tick (all players together)
        SOUND_EVERY: 2,                     // per attacker: at most one hit sound per N ticks
        /** a melee hit further away than this is treated as a skill hit (skills that damage without util.hit) */
        MELEE_MAX_DIST: 7,
        /** fallback combo counter for weapons combo.js does not count: Nth landed hit in a row = heavy */
        CHAIN_HEAVY_AT: 3,
        CHAIN_WINDOW: 30,
    },
    HITSTOP: {
        ENABLED: true,
        /** ticks the target hangs in place (0 = none) */
        TICKS: P.STOP,
        /** per target: no new hit-stop for N ticks after one started (multi-hit skills must not pin a mob) */
        EVERY: 8,
        /** players are never frozen by default (their movement is client-side; it only feels like lag) */
        PLAYERS: false,
        /** cap of the knockback speed given back at release (blocks / tick) */
        MAX_RELEASE_SPEED: 3.0,
    },

    // ------------------------------------------------------------------ 2. energy gauge
    GAUGE: {
        ENABLED: true,
        /** "bypass"  full gauge = the ultimate (skill 3) can be cast although it is on cooldown; the gauge is consumed
         *  "require" the ultimate needs a full gauge (and its cooldown); consumed on cast
         *  "display" gauge is shown only */
        MODE: "bypass",
        MAX: 100,
        GAIN: { light: 6, heavy: 10, crit: 10, skill: 3 },
        SKILL_GAIN_EVERY: 4,                // per player: at most one skill-hit gain per N ticks
        /** no skill-hit gain for this long after an ultimate starts (its own hits must not refill the gauge) */
        ULT_GAIN_LOCK: 120,
        DECAY_AFTER: 160,                   // 8 s without dealing damage ...
        DECAY_PER_SECOND: 5,                // ... then -5 / s
        DECAY_WHEN_FULL: false,             // false = a full gauge waits until it is used
        RESET_ON_DEATH: true,
        /** bypass mode: true = the bypassed cast also restarts the cooldown / false = running cooldown is left alone */
        BYPASS_RESETS_COOLDOWN: false,
        /** which skill is the "ultimate": id matches this (axe3, katana3, ...) unless defineSkill sets ultimate: true/false */
        ULT_ID: /3$/,
        PROPERTY: "mb:u_gauge",             // dynamic property on the player
        SAVE_EVERY: 20,                     // write the dynamic property at most once per N ticks
        FULL_SOUND: { id: "mb.u.gauge_full", volume: 1.0 },
        FULL_PARTICLE: "mb_u:skill_aura",
        /** action bar */
        BAR_EVERY: 5,                       // must match the lore.js interval (5)
        ICON: "⚡",                     // ⚡ — change if a device shows a box
        SHOW_WHEN_EMPTY: true,
    },

    // ------------------------------------------------------------------ 3. skill feel
    SKILL: {
        ENABLED: true,
        CHARGE_SOUND: { id: "mb.u.skill_charge", volume: 0.9 },   // x definition 0.35 = ~0.32 (layers on the skill's own sound)
        AURA_PARTICLE: "mb_u:skill_aura",
        AURA_EVERY: 5,
        ULT_SOUND: { id: "mb.u.ult", volume: 0.9 },
        ULT_TITLE: "mbu_flash",             // /title @s title mbu_flash  (RP/ui shows the manga flash)
        /** /title @s times <in> <stay> <out> before the flash (vanilla fade-in would hide it), then /title @s reset
         *  after ULT_TITLE_RESET ticks so other titles (demon_spell ...) keep their own timing */
        ULT_TITLE_TIMES: [0, 12, 4],
        ULT_TITLE_RESET: 30,
        /** /camera @s fade time <in> <hold> <out> color r g b  — null = no fade */
        ULT_FADE: { in: 0.05, hold: 0.08, out: 0.3, color: [255, 255, 255] },
        /** skills that drive the camera themselves (def.camera): skip the fade so the two never fight */
        FADE_WITH_SKILL_CAMERA: false,
    },

    // ------------------------------------------------------------------ 5. step-in (R2-S, stepin.js)
    /** a normal swing with an Epic Fight weapon nudges the body toward the nearest enemy in front (no teleport) */
    STEPIN: {
        ENABLED: true,
        RANGE: 4.5,                         // look for a target this far (blocks)
        CONE_DEG: 70,                       // total cone angle in front of the view direction (35 degrees each side)
        MAX_DY: 2.0,                        // target must be within +-N blocks in height
        MIN_DIST: 1.2,                      // never end closer than this to the target (stops short)
        ADVANCE: 0.5,                       // wanted forward travel (blocks): 0.35-0.6 looks like a step, not a dash
        MIN_ADVANCE: 0.15,                  // wanted travel below this = already close enough -> no push
        EVERY: 6,                           // per player: at most one step-in per N ticks
        /** applyKnockback strength per block of travel. TUNE IN GAME: util.js notes ~2.6 blocks per 1.0 of force on flat
         *  ground, but real travel depends on friction / the swing animation -> if the step is too short raise
         *  the number of blocks per force (BLOCKS_PER_FORCE), too long: lower it */
        BLOCKS_PER_FORCE: 2.6,
        MAX_FORCE: 0.35,                    // hard cap of the push
        WALL_CHECK: [0.6, 1.5],             // heights (above the feet) that must be free ahead (wall test)
        MAX_DROP: 1,                        // skip when the ground ahead is lower than this many blocks
        SKIP_SNEAK: true,
        INCLUDE_PLAYERS: false,             // false = other players are never targets (no pvp pull)
        EXCLUDE_TYPES: ["minecraft:armor_stand", "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:boat",
            "minecraft:minecart", "minecraft:painting", "minecraft:snowball", "minecraft:egg", "minecraft:ender_pearl"],
        /** per-weapon multiplier of ADVANCE (0 = no step-in for that weapon; missing = 1). Guesses, tune in game. */
        WEAPON_MULT: {
            "mb:bow": 0,                    // ranged
            "mb:dagger": 1.1,               // fast duelling
            "mb:aegis_shield": 0.8,
            "mb:lance": 1.0,
        },
        DUST: "mb_u:dodge_dust",            // small foot puff at the start of the step (null = none)
    },

    // ------------------------------------------------------------------ 6. slash arc (R2-S, slash.js)
    /** script-only swing trail: a big crescent (mb_u:slash_arc) + a few motes spawned in front of the player near the strike
     *  moment of each normal hit. Per weapon: hits[i] = { d: delay ticks after the swing starts (~45% of the clip length),
     *  rot: roll degrees, flip: +-1 (-1 = turned 180 deg) } or null = no arc for that hit (it already has a big RP trail).
     *  Weapon not listed (bow ...) = none. Optional per weapon: scale, forward, height. Hit index comes from combo.js
     *  (comboHitOf) for axe / guitar / shield / spear, otherwise from an own swing counter that wraps at hits.length. */
    SLASH: {
        ENABLED: true,
        EVERY: 3,                           // per player: at most one arc per N ticks
        CHAIN_WINDOW: 24,                   // own counter: idle this long (1.2 s) = back to hit 1
        FORWARD: 1.4,                       // blocks in front of the player (horizontal view direction)
        HEIGHT: 1.2,                        // above the feet = chest
        SCALE: 1.0,                         // variable.s (half-width ~1.3 blocks at 1)
        ARC: "mb_u:slash_arc",
        MOTE: "mb_u:slash_arc_mote",        // null = no motes
        WEAPONS: {
            // clip lengths (attack_timing.json): axe .8/.3/.9, guitar .8/.3/.75, dagger .5/.3/.3/.6, katana .2/.8/.6,
            // spear .5/.5/1.1, yume katana .4/.8/.6, gothic .35/.45/.4, shield .4/.25/.85, scythe + reigirisu .5/.5/.75
            "mb:axe": { hits: [{ d: 7, rot: -25, flip: 1 }, { d: 3, rot: 20, flip: -1 }, null], scale: 1.15 },      // 3 = ground slam
            "mb:guitasyckle": { hits: [{ d: 7, rot: -20, flip: 1 }, { d: 3, rot: 25, flip: -1 }, null] },            // 3 = wind spin
            "mb:dagger": { hits: [{ d: 5, rot: -30, flip: 1 }, { d: 3, rot: 30, flip: -1 }, { d: 3, rot: -60, flip: 1 }, { d: 6, rot: 0, flip: -1 }], scale: 0.8 },
            "mb:onimaru_kunitsuna": { hits: [{ d: 2, rot: -20, flip: 1 }, { d: 6, rot: 25, flip: -1 }, { d: 5, rot: -70, flip: 1 }] },
            "mb:dark_spear": { hits: [{ d: 5, rot: -35, flip: 1 }, { d: 5, rot: 35, flip: -1 }, null] },              // 3 = thrust lines
            "mb:yume_katana": { hits: [{ d: 4, rot: -20, flip: 1 }, { d: 7, rot: 25, flip: -1 }, { d: 5, rot: -65, flip: 1 }] },
            "mb:yume_shirokane": { hits: [{ d: 5, rot: -30, flip: 1 }, { d: 5, rot: 30, flip: -1 }, { d: 8, rot: 80, flip: 1 }] },
            "mb:reigirisu": { hits: [{ d: 5, rot: -30, flip: 1 }, { d: 5, rot: 30, flip: -1 }, { d: 8, rot: 80, flip: 1 }] },
            "mb:gothic_sword": { hits: [{ d: 3, rot: -25, flip: 1 }, { d: 4, rot: 25, flip: -1 }, { d: 4, rot: -60, flip: 1 }] },
            "mb:aegis_shield": { hits: [{ d: 4, rot: -10, flip: 1 }, { d: 2, rot: 10, flip: -1 }, null], scale: 0.8 }, // 3 = bash
            "mb:lance": { hits: [{ d: 5, rot: -35, flip: 1 }, { d: 5, rot: 35, flip: -1 }, { d: 10, rot: 0, flip: 1 }] },
        },
    },

    // ------------------------------------------------------------------ 4. dodge
    DODGE: {
        ENABLED: true,
        REQUIRE_WEAPON: true,               // only while holding an Epic Fight weapon
        TAP_MAX: 6,                         // sneak must be released within N ticks
        SPRINT_GRACE: 4,                    // "was sprinting" up to N ticks before the sneak press still counts
        DISTANCE: 3.5,                      // blocks
        DASH_TICKS: 5,                      // 0.25 s
        /** "teleport" = exact distance (same as util.dash) / "impulse" = one knockback push (smoother, distance varies) */
        MODE: "teleport",
        IMPULSE: 1.6,
        IFRAME: 8,                          // 0.4 s invulnerability (tag mbs_guard -> damage_sensor in player.json)
        COOLDOWN: 24,                       // 1.2 s
        SOUND: { id: "mb.u.dodge", volume: 1.0 },
        GHOST_PARTICLE: "mb_u:dodge_ghost",  // spawned at the FEET; it spawns mb_u:dodge_dust itself
        GHOST_EVERY: 2,
    },
};

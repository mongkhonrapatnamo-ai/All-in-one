import { world, system, EquipmentSlot, MolangVariableMap, BlockPermutation } from "@minecraft/server";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────
const ITEM_I = "mb:red_sword";

const PASSIVE_BUFFS = [
    { id: "resistance",   amp: 9  },
    { id: "strength",     amp: 19 },
    { id: "regeneration", amp: 1  },
    { id: "speed",        amp: 2  },
    { id: "jump_boost",   amp: 2  },
    { id: "night_vision", amp: 0  },
];

// ─── Beam config ─────────────────────────────────────────────────────────────
const BEAM_LENGTH   = 500;
const BEAM_VISUAL   = 500;
const BEAM_RADIUS   = 20;
const BEAM_DMG      = 200;
const RING_FORWARD  = 4;
const RING_POINTS   = 14;
const BEAM_STEP     = 1.0;
const BEAM_COOLDOWN = 0;
const CLOUD_Y       = 192;   // ความสูงก้อนเมฆ (สกิล 3)

// ─── Skill names ─────────────────────────────────────────────────────────────
const SKILL_NAMES = [
    "§c§lลำแสงพิขาดดวงตา",
    "§b§lสี่ทิศแห่งความพินาศ",
    "§5§lลำแสงจากเมฆมรณะ",
];

// ─────────────────────────────────────────────────────────────────────────────
// STATE
// ─────────────────────────────────────────────────────────────────────────────
const buffedPlayers = new Set();
const skillCooldown = new Map();
const activeSkill   = new Map(); // playerId → 1|2|3

// ─────────────────────────────────────────────────────────────────────────────
// HELPERS
// ─────────────────────────────────────────────────────────────────────────────
function bar(player, text) {
    try { player.onScreenDisplay.setActionBar(text); } catch (_) {}
}

function getHeldItem(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    } catch (_) { return undefined; }
}

function cross(a, b) {
    return {
        x: a.y * b.z - a.z * b.y,
        y: a.z * b.x - a.x * b.z,
        z: a.x * b.y - a.y * b.x,
    };
}

function normalize(v) {
    const len = Math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
    if (len < 0.0001) return { x: 0, y: 0, z: 1 };
    return { x: v.x / len, y: v.y / len, z: v.z / len };
}

function tryDestroyBlock(dim, x, y, z) {
    try {
        const block = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
        if (!block || !block.isValid()) return;
        const id = block.typeId;
        if (id === "minecraft:air" || id.includes("bedrock") || id.includes("barrier")) return;
        block.setPermutation(BlockPermutation.resolve("minecraft:air"));
    } catch (_) {}
}

function getPerps(dir) {
    const up   = { x: 0, y: 1, z: 0 };
    const ref  = Math.abs(dir.y) < 0.9 ? up : { x: 1, y: 0, z: 0 };
    const p1   = normalize(cross(dir, ref));
    const p2   = normalize(cross(dir, p1));
    return { perp1: p1, perp2: p2 };
}

function spawnRings(dim, eye, dir, ringIds, dists) {
    for (let i = 0; i < ringIds.length; i++) {
        const d = dists[i];
        try {
            dim.spawnParticle(ringIds[i], {
                x: eye.x + dir.x * d,
                y: eye.y + dir.y * d,
                z: eye.z + dir.z * d,
            });
        } catch (_) {}
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// BEAM CORE
// ─────────────────────────────────────────────────────────────────────────────
function fireBeam(player, dim, origin, dir, perp1, perp2) {
    const molang      = new MolangVariableMap();
    const hitEntities = new Set([player.id]);

    // particle — พุ่งออก SLICES_PER_TICK slice/tick
    const SLICES_PER_TICK = 100;
    let pSlice = 0;
    const beamVisId = system.runInterval(() => {
        for (let s = 0; s < SLICES_PER_TICK && pSlice <= BEAM_VISUAL; s++, pSlice++) {
            const d  = pSlice * BEAM_STEP;
            const cx = origin.x + dir.x * d;
            const cy = origin.y + dir.y * d;
            const cz = origin.z + dir.z * d;

            try { dim.spawnParticle("mb:beam_sword", { x: cx, y: cy, z: cz }, molang); } catch (_) {}

            for (let i = 0; i < RING_POINTS; i++) {
                const a   = (i / RING_POINTS) * 2 * Math.PI;
                const cos = Math.cos(a), sin = Math.sin(a);
                try {
                    dim.spawnParticle("mb:beam_sword", {
                        x: cx + (perp1.x * cos + perp2.x * sin) * BEAM_RADIUS,
                        y: cy + (perp1.y * cos + perp2.y * sin) * BEAM_RADIUS,
                        z: cz + (perp1.z * cos + perp2.z * sin) * BEAM_RADIUS,
                    }, molang);
                } catch (_) {}
            }

            if (pSlice % 5 === 0) {
                try {
                    const entities = dim.getEntities({
                        location: { x: cx, y: cy, z: cz },
                        maxDistance: BEAM_RADIUS + 1,
                        excludeTypes: ["minecraft:item"],
                    });
                    for (const e of entities) {
                        if (!e.isValid() || hitEntities.has(e.id)) continue;
                        hitEntities.add(e.id);
                        e.applyDamage(BEAM_DMG, { cause: "entityAttack" });
                    }
                } catch (_) {}
            }
        }
        if (pSlice > BEAM_VISUAL) system.clearRun(beamVisId);
    }, 1);

    // ทำลายบล็อค วงกลม
    const R = Math.round(BEAM_RADIUS);
    const R2sq = R * R;
    let dSlice = 0;
    const destroyId = system.runInterval(() => {
        for (let s = 0; s < 8 && dSlice <= BEAM_LENGTH; s++, dSlice += 0.5) {
            const cx = origin.x + dir.x * dSlice;
            const cy = origin.y + dir.y * dSlice;
            const cz = origin.z + dir.z * dSlice;
            for (let i = -R; i <= R; i++) {
                for (let j = -R; j <= R; j++) {
                    if (i * i + j * j <= R2sq) {
                        tryDestroyBlock(dim,
                            cx + perp1.x*i + perp2.x*j,
                            cy + perp1.y*i + perp2.y*j,
                            cz + perp1.z*i + perp2.z*j
                        );
                    }
                }
            }
        }
        if (dSlice > BEAM_LENGTH) system.clearRun(destroyId);
    }, 1);
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 1 — ลำแสงพิขาดดวงตา (ยิงตรงมองไป)
// ─────────────────────────────────────────────────────────────────────────────
function skillEyeBeam(player) {
    const now = system.currentTick;
    const cd  = skillCooldown.get(player.id) ?? 0;
    if (now < cd) { bar(player, `§c§l⚠ §fCooldown §e${Math.ceil((cd-now)/20)}s`); return; }
    skillCooldown.set(player.id, now + BEAM_COOLDOWN);

    const dim = player.dimension;
    const loc = player.location;
    const eye = { x: loc.x, y: loc.y + 1.0, z: loc.z };
    const dir = player.getViewDirection();
    const { perp1, perp2 } = getPerps(dir);

    bar(player, "§c§l◉ §4§lลำแสงพิขาดดวงตา§c§l...");

    const dists   = [RING_FORWARD, RING_FORWARD+2, RING_FORWARD+5, RING_FORWARD+8];
    const ringIds = ["mb:sword1v","mb:sword2v","mb:sword3v","mb:sword4v"];
    spawnRings(dim, eye, dir, ringIds, dists);

    system.runTimeout(() => {
        fireBeam(player, dim, {
            x: eye.x + dir.x * RING_FORWARD,
            y: eye.y + dir.y * RING_FORWARD,
            z: eye.z + dir.z * RING_FORWARD,
        }, dir, perp1, perp2);
    }, 10);
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 2 — สี่ทิศแห่งความพินาศ (ยิง 4 ทิศ หน้า/หลัง/ซ้าย/ขวา)
// ─────────────────────────────────────────────────────────────────────────────
function skillCrossBeam(player) {
    const now = system.currentTick;
    const cd  = skillCooldown.get(player.id) ?? 0;
    if (now < cd) { bar(player, `§c§l⚠ §fCooldown §e${Math.ceil((cd-now)/20)}s`); return; }
    skillCooldown.set(player.id, now + BEAM_COOLDOWN);

    const dim = player.dimension;
    const loc = player.location;
    const eye = { x: loc.x, y: loc.y + 1.0, z: loc.z };
    const v   = player.getViewDirection();

    // ทิศทางแนวนอน 4 ทิศ จากมุมมองผู้เล่น
    const hLen = Math.sqrt(v.x*v.x + v.z*v.z);
    const fwd  = hLen < 0.001
        ? { x: 0, y: 0, z: 1 }
        : { x: v.x/hLen, y: 0, z: v.z/hLen };

    const dirs = [
        fwd,                                                  // หน้า
        { x: -fwd.x, y: 0, z: -fwd.z },                    // หลัง
        normalize({ x: -fwd.z, y: 0, z:  fwd.x }),          // ซ้าย
        normalize({ x:  fwd.z, y: 0, z: -fwd.x }),          // ขวา
    ];

    bar(player, "§b§l◉ §3§lสี่ทิศแห่งความพินาศ§b§l...");

    const dists   = [RING_FORWARD, RING_FORWARD+2, RING_FORWARD+5, RING_FORWARD+8];
    const ringIds = ["mb:sword1v","mb:sword2v","mb:sword3v","mb:sword4v"];

    for (const dir of dirs) {
        spawnRings(dim, eye, dir, ringIds, dists);
    }

    system.runTimeout(() => {
        for (const dir of dirs) {
            const { perp1, perp2 } = getPerps(dir);
            fireBeam(player, dim, {
                x: eye.x + dir.x * RING_FORWARD,
                y: eye.y + dir.y * RING_FORWARD,
                z: eye.z + dir.z * RING_FORWARD,
            }, dir, perp1, perp2);
        }
    }, 10);
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 3 — ลำแสงจากเมฆมรณะ (ยิงลงจาก Y=192 ตรงตำแหน่งผู้เล่น)
// ─────────────────────────────────────────────────────────────────────────────
function skillCloudBeam(player) {
    const now = system.currentTick;
    const cd  = skillCooldown.get(player.id) ?? 0;
    if (now < cd) { bar(player, `§c§l⚠ §fCooldown §e${Math.ceil((cd-now)/20)}s`); return; }
    skillCooldown.set(player.id, now + BEAM_COOLDOWN);

    const dim = player.dimension;
    const loc = player.location;

    const origin = { x: loc.x, y: CLOUD_Y, z: loc.z };
    const dir    = { x: 0, y: -1, z: 0 };   // ลงตรงๆ
    const perp1  = { x: 1, y: 0, z: 0 };
    const perp2  = { x: 0, y: 0, z: 1 };

    bar(player, "§5§l◉ §d§lลำแสงจากเมฆมรณะ§5§l...");

    // วงแหวนลงมาจากก้อนเมฆ
    const ringIds = ["mb:sword4v","mb:sword3v","mb:sword2v","mb:sword1v"];
    const dists   = [0, 5, 10, 15];
    spawnRings(dim, origin, dir, ringIds, dists);

    system.runTimeout(() => {
        fireBeam(player, dim, origin, dir, perp1, perp2);
    }, 10);
}

// ─────────────────────────────────────────────────────────────────────────────
// EVENTS
// ─────────────────────────────────────────────────────────────────────────────
function handleUse(player) {
    if (player.isSneaking) {
        // เปลี่ยนสกิล
        const cur  = activeSkill.get(player.id) ?? 1;
        const next = cur >= 3 ? 1 : cur + 1;
        activeSkill.set(player.id, next);
        bar(player, `§e§l[Skill ${next}/3] §r${SKILL_NAMES[next-1]}`);
        return;
    }
    const skill = activeSkill.get(player.id) ?? 1;
    if      (skill === 1) skillEyeBeam(player);
    else if (skill === 2) skillCrossBeam(player);
    else if (skill === 3) skillCloudBeam(player);
}

world.afterEvents.itemUse.subscribe(ev => {
    if (ev.itemStack?.typeId !== ITEM_I) return;
    handleUse(ev.source);
});

world.afterEvents.itemUseOn.subscribe(ev => {
    if (ev.itemStack?.typeId !== ITEM_I) return;
    handleUse(ev.source);
});

// ─────────────────────────────────────────────────────────────────────────────
// TICK — HUD + Passive Buffs
// ─────────────────────────────────────────────────────────────────────────────
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const item    = getHeldItem(player);
        const holding = item?.typeId === ITEM_I;

        if (!holding) {
            if (buffedPlayers.has(player.id)) {
                for (const buff of PASSIVE_BUFFS) {
                    try { player.removeEffect(buff.id); } catch (_) {}
                }
                buffedPlayers.delete(player.id);
            }
            continue;
        }

        const now    = system.currentTick;
        const cd     = skillCooldown.get(player.id) ?? 0;
        const cdLeft = Math.max(0, Math.ceil((cd - now) / 20));
        const skill  = activeSkill.get(player.id) ?? 1;
        const sName  = SKILL_NAMES[skill - 1];

        bar(player, cdLeft > 0
            ? `§e[${skill}/3] ${sName}  §8[${cdLeft}s]`
            : `§e[${skill}/3] ${sName}  §7[Use] §8Sneak+Use=Switch`
        );

        for (const buff of PASSIVE_BUFFS) {
            try {
                player.addEffect(buff.id, 999999, { amplifier: buff.amp, showParticles: false });
            } catch (_) {}
        }
        buffedPlayers.add(player.id);
    }
}, 1);

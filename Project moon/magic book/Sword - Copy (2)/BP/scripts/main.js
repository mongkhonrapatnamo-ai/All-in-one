import { world, system, EquipmentSlot, InputButton, ButtonState, MolangVariableMap } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────
const ITEM_I = "mb:red_sword";

const SKILL_NAMES_I = [
    "คลื่นพิฆาตวิญญาณ",
    "กักขังวิญญาณทมิฬ",
    "ก้าวพริบตาโลหิต",
];

// Passive buffs while holding sword (amplifier = level - 1)
const PASSIVE_BUFFS = [
    { id: "speed",        amp: 1  },   // Speed II
    { id: "night_vision", amp: 0  },   // Night Vision I
];

// ─────────────────────────────────────────────────────────────────────────────
// PLAYER STATE
// ─────────────────────────────────────────────────────────────────────────────
const playerState = new Map();
const buffedPlayers = new Set(); // ติดตามว่าใครเคยได้รับ passive buff

// คูลดาวน์สกิล (วินาที)
const SKILL_COOLDOWNS   = [20, 30, 10]; // สกิล 1, 2, 3
const SKILL1_ACTIVE_DUR = 200;          // active window สกิล 1 = 10 วิ (tick)
const SKILL3_ACTIVE_DUR = 400;          // active window สกิล 3 = 20 วิ (tick)
const skillCooldowns    = new Map();    // key: `${player.id}_${skillIndex}` → tick ที่ใช้ล่าสุด
const skill1ActiveMap   = new Map();    // key: player.id → tick ที่ active จะหมด
const skill3ActiveMap   = new Map();    // key: player.id → tick ที่ active จะหมด

function isSkill1Active(player) {
    return system.currentTick < (skill1ActiveMap.get(player.id) ?? 0);
}

function activateSkill1(player) {
    skill1ActiveMap.set(player.id, system.currentTick + SKILL1_ACTIVE_DUR);
    skillCooldowns.set(`${player.id}_0`, system.currentTick + SKILL1_ACTIVE_DUR);
}

function isSkill3Active(player) {
    return system.currentTick < (skill3ActiveMap.get(player.id) ?? 0);
}

function activateSkill3(player) {
    skill3ActiveMap.set(player.id, system.currentTick + SKILL3_ACTIVE_DUR);
    skillCooldowns.set(`${player.id}_2`, system.currentTick + SKILL3_ACTIVE_DUR);
}

function isOnCooldown(player, skillI) {
    const key  = `${player.id}_${skillI}`;
    const last = skillCooldowns.get(key) ?? 0;
    const cd   = SKILL_COOLDOWNS[skillI] * 20;
    const diff = system.currentTick - last;
    if (diff < cd) {
        const remain = ((cd - diff) / 20).toFixed(1);
        bar(player, `§c⏳ คูลดาวน์ ${remain}s`);
        return true;
    }
    return false;
}

function setCooldown(player, skillI) {
    skillCooldowns.set(`${player.id}_${skillI}`, system.currentTick);
}

function getState(player) {
    if (!playerState.has(player.id)) {
        playerState.set(player.id, { skillI: 0 });
    }
    return playerState.get(player.id);
}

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

// ─────────────────────────────────────────────────────────────────────────────
// HUD  — "[1] คลื่นพิฆาตวิญญาณ  [2]  [3]"
// ─────────────────────────────────────────────────────────────────────────────
function buildHud(state, player) {
    return SKILL_NAMES_I.map((name, i) => {
        // สกิล 1 — แสดง active countdown ก่อน ถ้ากำลัง active อยู่
        if (i === 0) {
            const activeUntil = skill1ActiveMap.get(player.id) ?? 0;
            const activeTick  = activeUntil - system.currentTick;
            if (activeTick > 0) {
                const sec = (activeTick / 20).toFixed(1);
                const tag = i === state.skillI
                    ? `§a§l[1] §f§l${name} §a⚡${sec}s`
                    : `§8[1] §a⚡${sec}s`;
                return tag;
            }
        }

        // สกิล 3 — แสดง active countdown
        if (i === 2) {
            const activeUntil = skill3ActiveMap.get(player.id) ?? 0;
            const activeTick  = activeUntil - system.currentTick;
            if (activeTick > 0) {
                const sec = (activeTick / 20).toFixed(1);
                return i === state.skillI
                    ? `§a§l[3] §f§l${name} §a⚡${sec}s`
                    : `§8[3] §a⚡${sec}s`;
            }
        }

        const key  = `${player.id}_${i}`;
        const last = skillCooldowns.get(key) ?? 0;
        const cd   = SKILL_COOLDOWNS[i] * 20;
        const diff = system.currentTick - last;
        const remain = diff < cd ? ((cd - diff) / 20).toFixed(1) : null;

        if (i === state.skillI) {
            return remain
                ? `§c§l[${i + 1}] §f§l${name} §e(${remain}s)`
                : `§c§l[${i + 1}] §f§l${name}`;
        }
        return remain ? `§8[${i + 1}] §7(${remain}s)` : `§8[${i + 1}]`;
    }).join("  ");
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL MENU POPUP
// ─────────────────────────────────────────────────────────────────────────────
function openSkillMenu(player, state) {
    const form = new ActionFormData()
        .title("§l§4⚔ §cเลือกสกิล")
        .body("§8▌ §7Sneak + Use เพื่อเปิดเมนู\n§8▌ §7Use เพื่อใช้สกิลที่เลือก");

    SKILL_NAMES_I.forEach((name, i) => {
        const active = i === state.skillI;
        form.button(active ? `§c§l▶ §f§l${name}` : `§8[${i + 1}] §7${name}`);
    });

    form.show(player).then(result => {
        if (result.canceled || result.selection === undefined) return;
        state.skillI = result.selection;
        bar(player, `§a✔ §f§l${SKILL_NAMES_I[result.selection]}`);
    }).catch(() => {});
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 1 — คลื่นพิฆาตวิญญาณ  ★ ปรับค่าได้ที่นี่ ★
// ─────────────────────────────────────────────────────────────────────────────
const WAVE_DISTANCE   = 20;   // ระยะพุ่งสูงสุด (บล็อค)
const WAVE_HIT_RADIUS = 4;  // รัศมีโดนดาเมจรอบ particle (บล็อค)
const WAVE_DAMAGE     = 10;    // ดาเมจต่อ entity ที่โดน
const WAVE_STEP       = 1.5;  // ระยะเคลื่อนต่อ 2 tick (ความเร็วคลื่น)

const prevAttackState = new Map();

function skillSoulWave(player) {
    const dir    = player.getViewDirection();
    const dim    = player.dimension;
    const loc    = player.location;
    const origin = { x: loc.x, y: loc.y + 1.0, z: loc.z };

    const yaw = player.getRotation().y;
    const molang = new MolangVariableMap();
    molang.setFloat("yaw", yaw);

    const hitEntities = new Set([player.id]);
    let dist = 0;

    const id = system.runInterval(() => {
        dist += WAVE_STEP;
        if (dist > WAVE_DISTANCE) { system.clearRun(id); return; }

        const wx = origin.x + dir.x * dist;
        const wy = origin.y + dir.y * dist;
        const wz = origin.z + dir.z * dist;

        try { dim.spawnParticle("mb:wave_sword", { x: wx, y: wy, z: wz }, molang); } catch (_) {}

        const entities = dim.getEntities({
            location: { x: wx, y: wy, z: wz },
            maxDistance: WAVE_HIT_RADIUS,
            excludeTypes: ["minecraft:item"],
        });
        for (const e of entities) {
            try {
                if (!e.isValid() || hitEntities.has(e.id)) continue;
                hitEntities.add(e.id);
                e.applyDamage(WAVE_DAMAGE, { cause: "entityAttack" });
                try { e.addEffect("weakness", 60, { amplifier: 2, showParticles: true }); } catch (_) {}
                try { e.addEffect("slowness", 60, { amplifier: 1, showParticles: true }); } catch (_) {}
                try { e.addEffect("nausea",   80, { amplifier: 0, showParticles: false }); } catch (_) {}
            } catch (_) {}
        }
    }, 2);
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 2 — กักขังวิญญาณทมิฬ
// วงแหวน + ควัน + orb วนรอบ + ดาเมจต่อเนื่อง 10 วิ
// ─────────────────────────────────────────────────────────────────────────────
function skillSoulPrison(player) {
    const origin = { ...player.location };
    const dim    = player.dimension;

    // วงแหวน 4 วง
    const rings = [
        { id: "mb:sword1", dy: 0.1 },
        { id: "mb:sword2", dy: 0.2 },
        { id: "mb:sword3", dy: 0.3 },
        { id: "mb:sword4", dy: 0.4 }
    ];
    for (const r of rings) {
        try { dim.spawnParticle(r.id, { x: origin.x, y: origin.y + r.dy, z: origin.z }); } catch (_) {}
    }

    // config
    const DURATION      = 200;  // ระยะเวลาทั้งหมด (tick) — 10 วิ
    const DAMAGE_RADIUS = 20;
    const DAMAGE_EACH   = 15;
    const ORBIT_RADIUS  = 16;   // ระยะ orb จากจุดปล่อย
    const ORBIT_COUNT   = 8;
    const ORBIT_SPEED   = 0.18;
    const ORBIT_IDS  = ["mb:prison_o1","mb:prison_o2","mb:prison_o3","mb:prison_o4"];
    const ENDROD_IDS = ["mb:prison_s1","mb:prison_s2","mb:prison_s3","mb:prison_s4"];

    // spawn endrod จากกลางครั้งแรก
    for (const eid of ENDROD_IDS) {
        try { dim.spawnParticle(eid, { x: origin.x, y: origin.y + 0.1, z: origin.z }); } catch (_) {}
    }

    let ticks  = 0;
    let angle  = 0;
    let dmgAcc = 0;
    let endAcc = 0;

    const id = system.runInterval(() => {
        ticks += 4;
        if (ticks > DURATION) { system.clearRun(id); return; }

        // ─ orb วนรอบ ระยะ 16 บล็อค ─
        angle += ORBIT_SPEED;
        for (let i = 0; i < ORBIT_COUNT; i++) {
            const a   = angle + (i * (2 * Math.PI / ORBIT_COUNT));
            const ox  = origin.x + ORBIT_RADIUS * Math.cos(a);
            const oz  = origin.z + ORBIT_RADIUS * Math.sin(a);
            const pid = ORBIT_IDS[i % ORBIT_IDS.length];
            try { dim.spawnParticle(pid, { x: ox, y: origin.y + 0.5, z: oz }); } catch (_) {}
        }

        // ─ endrod พุ่งออกจากกลางทุก 20 tick ─
        endAcc += 4;
        if (endAcc >= 20) {
            endAcc = 0;
            for (const eid of ENDROD_IDS) {
                try { dim.spawnParticle(eid, { x: origin.x, y: origin.y + 0.1, z: origin.z }); } catch (_) {}
            }
        }

        // ─ ดาเมจทุก 20 tick ─
        dmgAcc += 4;
        if (dmgAcc >= 20) {
            dmgAcc = 0;
            try {
                const entities = dim.getEntities({
                    location: origin,
                    maxDistance: DAMAGE_RADIUS,
                    excludeTypes: ["minecraft:item"],
                });
                for (const e of entities) {
                    try {
                        if (!e.isValid() || e.id === player.id) continue;
                        e.applyDamage(DAMAGE_EACH, { cause: "entityAttack" });
                        try { e.addEffect("poison", 80, { amplifier: 0, showParticles: true }); } catch (_) {}
                    } catch (_) {}
                }
            } catch (_) {}
        }
    }, 4);
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL 3 — ก้าวพริบตาโลหิต  (Blink)
// วาปไปข้างหน้าตามทิศมอง ระยะสูงสุด 10 บล็อค ไม่มี particle/fade
// ─────────────────────────────────────────────────────────────────────────────
const BLINK_STEP        = 0.5;
const BLINK_MAX_STEP_UP = 3;
const BLINK_DISTANCE    = 10;

function blockPassable(dim, bx, by, bz) {
    try {
        const blk = dim.getBlock({ x: bx, y: by, z: bz });
        if (!blk) return false;
        if (blk.isAir)    return true;
        if (blk.isLiquid) return true;
        return !(blk.isSolid ?? true);
    } catch (_) { return false; }
}

function findBlinkDest(player) {
    const dir  = player.getViewDirection();
    const hLen = Math.sqrt(dir.x * dir.x + dir.z * dir.z);
    if (hLen < 0.001) return null;

    const loc  = player.location;
    const dim  = player.dimension;
    const nx   = dir.x / hLen;
    const nz   = dir.z / hLen;
    const fy   = Math.floor(loc.y);
    const steps = Math.ceil(BLINK_DISTANCE / BLINK_STEP);

    let safeX = loc.x, safeY = loc.y, safeZ = loc.z, moved = false;

    for (let i = 1; i <= steps; i++) {
        const t  = i * BLINK_STEP;
        const cx = loc.x + nx * t;
        const cz = loc.z + nz * t;
        const bx = Math.floor(cx);
        const bz = Math.floor(cz);

        let su = -1;
        for (let s = 0; s <= BLINK_MAX_STEP_UP; s++) {
            const ty = fy + s;
            if (blockPassable(dim, bx, ty, bz) && blockPassable(dim, bx, ty + 1, bz)) {
                su = s; break;
            }
        }
        if (su === -1) break;

        safeX = cx;
        safeY = loc.y + su;
        safeZ = cz;
        moved = true;
    }

    return moved ? { x: safeX, y: safeY, z: safeZ } : null;
}

function spawnBlinkParticles(dim, loc) {
    // portal scatter 30 จุด
    for (let i = 0; i < 30; i++) {
        const ox = (Math.random() - 0.5) * 1.8;
        const oy = Math.random() * 2.2;
        const oz = (Math.random() - 0.5) * 1.8;
        try { dim.spawnParticle("mb:blink_portal", { x: loc.x + ox, y: loc.y + oy, z: loc.z + oz }); } catch (_) {}
    }
    // endrod ลอยขึ้น 8 จุด
    for (let i = 0; i < 8; i++) {
        const ox = (Math.random() - 0.5) * 1.0;
        const oy = Math.random() * 1.5 + 0.2;
        const oz = (Math.random() - 0.5) * 1.0;
        try { dim.spawnParticle("mb:blink_endrod", { x: loc.x + ox, y: loc.y + oy, z: loc.z + oz }); } catch (_) {}
    }
}

function skillBlink(player) {
    const dest = findBlinkDest(player);
    if (!dest) { bar(player, "§c⚠ ทางถูกกั้น!"); return; }

    const dim    = player.dimension;
    const srcLoc = { x: player.location.x, y: player.location.y, z: player.location.z };

    // particle + เสียงที่จุดเดิม
    spawnBlinkParticles(dim, srcLoc);
    try { dim.playSound("mob.endermen.portal", srcLoc, { volume: 0.8, pitch: 1.3 }); } catch (_) {}

    // วาร์ป
    try { player.teleport(dest, { dimension: dim }); } catch (_) {}

    // particle + เสียงที่จุดปลายทาง (2 tick หลังวาร์ป)
    system.runTimeout(() => {
        spawnBlinkParticles(dim, dest);
        try { dim.playSound("mob.endermen.portal", dest, { volume: 0.8, pitch: 1.3 }); } catch (_) {}
    }, 2);
}

// ─────────────────────────────────────────────────────────────────────────────
// DISPATCH
// ─────────────────────────────────────────────────────────────────────────────
function dispatch(player, typeId) {
    if (!player || typeId !== ITEM_I) return;
    const state = getState(player);
    if (player.isSneaking) {
        openSkillMenu(player, state);
    } else {
        // สกิล 1 — ถ้า active อยู่ให้ยิงคลื่นได้เลย ไม่ต้องเช็ค CD
        if (state.skillI === 0 && isSkill1Active(player)) {
            skillSoulWave(player);
            return;
        }
        // สกิล 3 — ถ้า active อยู่ให้ blink ได้เลย
        if (state.skillI === 2 && isSkill3Active(player)) {
            skillBlink(player);
            return;
        }
        if (isOnCooldown(player, state.skillI)) return;
        switch (state.skillI) {
            case 0:
                activateSkill1(player);
                skillSoulWave(player);
                break;
            case 1: setCooldown(player, 1); skillSoulPrison(player); break;
            case 2:
                activateSkill3(player);
                skillBlink(player);
                break;
        }
    }
}

world.afterEvents.itemUse.subscribe(ev => dispatch(ev.source, ev.itemStack?.typeId));
world.afterEvents.itemUseOn.subscribe(ev => dispatch(ev.source, ev.itemStack?.typeId));

// ตีโดนบน entity
world.afterEvents.entityHitEntity.subscribe(ev => {
    try {
        const player = ev.damagingEntity;
        const target = ev.hitEntity;
        if (!player || player.typeId !== "minecraft:player") return;
        if (getHeldItem(player)?.typeId !== ITEM_I) return;
        const skill = getState(player).skillI;
        // สกิล 1 — ยิงคลื่นเฉพาะตอน active (effects ติดจากคลื่น ไม่ใช่ตีธรรมดา)
        if (skill === 0 && isSkill1Active(player)) {
            skillSoulWave(player);
        }
    } catch (_) {}
});

// ตีโดนบล็อค
world.afterEvents.entityHitBlock.subscribe(ev => {
    try {
        const player = ev.damagingEntity;
        if (!player || player.typeId !== "minecraft:player") return;
        if (getHeldItem(player)?.typeId !== ITEM_I) return;
        if (getState(player).skillI === 0 && isSkill1Active(player)) skillSoulWave(player);
    } catch (_) {}
});

// ─────────────────────────────────────────────────────────────────────────────
// TICK — HUD + Passive Buffs + Air swing detection
// ─────────────────────────────────────────────────────────────────────────────
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const item    = getHeldItem(player);
        const holding = item?.typeId === ITEM_I;

        if (!holding) {
            // ลบ effect เฉพาะคนที่เคยได้รับ buff ไปแล้วเท่านั้น
            if (buffedPlayers.has(player.id)) {
                for (const buff of PASSIVE_BUFFS) {
                    try { player.removeEffect(buff.id); } catch (_) {}
                }
                buffedPlayers.delete(player.id);
            }
            continue;
        }

        const state = getState(player);
        bar(player, buildHud(state, player));

        // บัฟ passive — ต่ออายุทุก tick (effective infinite)
        for (const buff of PASSIVE_BUFFS) {
            try {
                player.addEffect(buff.id, 999999, { amplifier: buff.amp, showParticles: false });
            } catch (_) {}
        }
        buffedPlayers.add(player.id); // บันทึกว่าคนนี้ได้รับ buff แล้ว

        // ตรวจตีอากาศ (rising edge ของปุ่ม Attack)
        try {
            const cur  = player.inputInfo?.getButtonState(InputButton.Attack);
            const prev = prevAttackState.get(player.id);
            const rising = cur === ButtonState.Pressed && prev !== ButtonState.Pressed;
            prevAttackState.set(player.id, cur);
            if (rising && state.skillI === 0) {
                if (isSkill1Active(player)) {
                    skillSoulWave(player); // active อยู่ → ยิงได้เลย
                } else if (!isOnCooldown(player, 0)) {
                    activateSkill1(player); // เปิด active window
                    skillSoulWave(player);
                }
            }
        } catch (_) {}
    }
}, 1);

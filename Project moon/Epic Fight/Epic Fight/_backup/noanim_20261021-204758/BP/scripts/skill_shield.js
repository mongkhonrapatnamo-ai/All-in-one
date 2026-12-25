import { world, system, EquipmentSlot, EntityDamageCause } from "@minecraft/server";
import { defineSkill, stillCasting, isCasting } from "./core";
import { fx, sfx, enemiesAround, shake, stopwatch, waitUntil, wait, detach } from "./util";

/**
 * Aegis Shield (mb:aegis_shield) — โล่ — 8 ต.ค. 2026 (tools/build_weapons5.py / ท่า tools/shield_anims.py)
 * โจทย์: weapons5 + prompt/4/.../เอกสารไม่มีชื่อ.docx + ผู้ใช้: "กางโล่กันได้ ใช้โล่ตีได้" / "โล่อยู่มือขวา ใส่มือซ้าย = เก็บโล่"
 *   ยกโล่ (ย่อค้าง — 19 ต.ค. เดิมกดค้าง ผู้ใช้: "คนในโทรศัพท์จะเล่นยาก"): กันดาเมจหมด 100% ทุกทิศ — tag mbs_block จาก BP mb_input.ac.json (state sh_block)
 *     เดินช้า = ย่ออยู่แล้ว (ไม่ใส่ Slowness ซ้ำ) / ระหว่างร่ายสกิลไม่นับเป็นยกโล่
 *   ตีธรรมดา 10 = กระแทกโล่ 3 ไม้ (ท่า Normal-Attack-Shield-1..3)
 *     (21 ต.ค.) ไม้ 3 = ตีพิเศษพุ่งโล่ (คูลดาวน์ 10 วิ) อยู่ใน BP/scripts/combo.js (bash) / ท่ายกโล่ = ท่าย่อของผู้ใช้ (ไม่ทับคลิป Shield-Block แล้ว)
 *     (21 ต.ค. เย็น) ผู้ใช้: "ตอนบล็อกมันบล็อกแล้วกระเด็นอยู่เลย แล้วก็ยังโดนดาเมจอยู่ด้วย ทำให้เหมือนโล่เลยไม่ได้หรอ"
 *       Resistance V ยังโดนตี (กระเด็น + สะดุ้ง) -> damage_sensor ใน BP/entities/core/player.json: ติด tag mbs_block = ตี/ยิง/ระเบิด ไม่โดนเลย ไม่กระเด็น
 *       (ตก ไฟ จมน้ำ อดอาหาร พิษ ยังโดนตามปกติ แบบโล่จริง) / สกิลโล่ 1-3 guard: true = ระหว่างร่ายไม่โดนอะไรเลย (ยกเว้นตกโลก)
 *   สกิล 1 ปฏิญาณผู้พิทักษ์  Sneak + Click  ยกโล่ วงรอบตัว 10 บล็อก 10 วิ: ตอนกด ผู้เล่นในวง (รวมผู้ใช้) Instant Health III
 *                                         ในวงได้ Regeneration II ตลอด / ออกจากวงหรือสกิลหมด -> Regeneration II ต่ออีก 5 วิ
 *                                         ผู้ใช้ Resistance III ตลอด 10 วิ                                      CD 40
 *   สกิล 2 พลังแห่งความมืด   Sneak + Hold   วงมืด 10 บล็อก 10 วิ: สิ่งมีชีวิตในวง (ยกเว้นผู้ใช้) Blindness III + Weakness II
 *                                         ออกจากวง/สกิลหมด -> ติดต่ออีก 5 วิ / ผู้ใช้ Speed III 10 วิ             CD 30
 *   สกิล 3 ผนึกระเบิด        Sneak + Jump   ชาร์จ 5 วิ แล้วระเบิดรัศมี 15 ลดเลือดทุกคน (ยกเว้นผู้ใช้) 50          CD 60 (docx ไม่ระบุ)
 * ท่าสกิล = Skill-Shield-1..3 (mb:skill 25/26/27) / ท่าของ Claude (IK) แก้ต่อใน shield-model.bbmodel ได้
 * particle (zip ในโจทย์): shadow:vow_* + shadow:vow_bless (คนที่ได้ฮีล) / shadow:gloom_* / shadow:seal_* (ชาร์จ) + seal_blast/cast/scorch/shards (ระเบิด)
 * (19 ต.ค. ดึก) ผู้ใช้: "แก้เสียงของอาวุธพวกนี้ให้หน่อย แล้วก็ปรับให้ลดเสียงครึ่งนึง" -> เสียงสกิล = ไฟล์ของผู้ใช้ทั้งท่า (ดัง 0.5)
 *   เล่นจากท่า (RP mb_fx state fx_skill_N วิ 0 — tools/build_fx.py) — เสียงเกม (sfx) ในสกิลเอาออกแล้ว
 */
const SHIELD = "mb:aegis_shield";
const CFG = {
    block: {
        resistance: 4,      // amplifier 4 = Resistance V = กันหมด 100%
        slowness: null,     // (19 ต.ค.) ย่อ = ยกโล่ เดินช้าอยู่แล้ว -> ไม่ใส่ Slowness (เดิม 1 = Slowness II ตอนกดค้าง)
        refresh: 4,         // tick
    },
    s1: {
        cooldown: 40,
        animLen: 2.0,       // ความยาวคลิป Skill-Shield-1 (ชูโล่ 0.4-1.6)
        at: 0.4,
        radius: 10,
        duration: 10,
        instant: 2,         // Instant Health III
        regen: 1,           // Regeneration II
        after: 5,           // ออกจากวง / หมดสกิล -> regen ต่ออีก 5 วิ
        resistance: 2,      // ผู้ใช้ Resistance III
    },
    s2: {
        cooldown: 30,
        animLen: 1.45,      // ความยาวคลิป Skill-Shield-2 (ทุบโล่ลงพื้น 0.65) — (21 ต.ค.) ท่าใหม่ของผู้ใช้ 2.0 -> 1.45
        at: 0.65,
        radius: 10,
        duration: 10,
        blind: 2,           // Blindness III
        weak: 1,            // Weakness II
        after: 5,
        speed: 2,           // ผู้ใช้ Speed III
    },
    s3: {
        cooldown: 60,
        animLen: 5.5,       // ความยาวคลิป Skill-Shield-3 (ตั้งโล่ชาร์จ 0.4-4.9 / ดันระเบิด 5.05)
        chargeAt: 0.0,
        explodeAt: 5.0,     // "มีเวลาชาร์จก่อนระเบิด 5 วิ"
        radius: 15,         // "ระยะระเบิด 15 บล็อก"
        damage: 50,         // "ลดเลือดทุกคนยกเว้นผู้ใช้ 50 หน่วย"
    },
};
const TK = (s) => Math.max(1, Math.round(s * 20));

function holdingShield(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === SHIELD;
    } catch {
        return false;
    }
}

function addFx(e, id, seconds, amp, particles = false) {
    try { e.addEffect(id, TK(seconds), { amplifier: amp, showParticles: particles }); } catch { }
}

function living(dim, center, radius) {
    let list;
    try { list = dim.getEntities({ location: center, maxDistance: radius }); } catch { return []; }
    return list.filter((e) => e?.isValid && e.typeId !== "minecraft:item" && e.typeId !== "minecraft:xp_orb" &&
        e.typeId !== "minecraft:arrow" && !!e.getComponent("minecraft:health"));
}

/** วงที่ค้างอยู่ duration วิ: ทุก 0.5 วิ เรียก inside(e) กับตัวที่อยู่ในวง / คนที่เคยอยู่แล้วออก + ตอนหมดวง เรียก left(e) ครั้งเดียว */
async function area(player, center, radius, duration, pick, inside, left) {
    const dim = player.dimension;
    const seen = new Map();          // id -> entity (ยังอยู่ในวง)
    const steps = Math.round(duration / 0.5);
    for (let i = 0; i < steps; i++) {
        const now = new Map();
        for (const e of living(dim, center, radius)) {
            if (!pick(e)) continue;
            now.set(e.id, e);
            inside(e, i === 0);
        }
        for (const [id, e] of seen) if (!now.has(id) && e.isValid) left(e);
        seen.clear();
        for (const [id, e] of now) seen.set(id, e);
        await wait(0.5);
    }
    for (const e of seen.values()) if (e.isValid) left(e);
}

defineSkill("shield1", {
    guard: true,        // (21 ต.ค.) ระหว่างร่ายไม่รับดาเมจ / ไม่กระเด็น (core.js mbs_guard)
    name: "ปฏิญาณผู้พิทักษ์",
    variant: 25,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s1;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "shield1")) return;
        const dim = player.dimension;
        const o = player.location;
        for (const id of ["shadow:vow_aegis", "shadow:vow_shield", "shadow:vow_wave", "shadow:vow_ground",
                          "shadow:vow_pillars", "shadow:vow_crosses", "shadow:vow_motes"]) fx(dim, id, o);
        addFx(player, "resistance", c.duration, c.resistance);
        detach(() => area(player, o, c.radius, c.duration, (e) => e.typeId === "minecraft:player",
            (e, first) => {
                if (first) {
                    addFx(e, "instant_health", 0.05, c.instant);
                    fx(dim, "shadow:vow_bless", e.location);
                }
                addFx(e, "regeneration", 1.5, c.regen, true);
            },
            (e) => addFx(e, "regeneration", c.after, c.regen, true)));
    },
});

defineSkill("shield2", {
    guard: true,        // (21 ต.ค.) ระหว่างร่ายไม่รับดาเมจ / ไม่กระเด็น (core.js mbs_guard)
    name: "พลังแห่งความมืด",
    variant: 26,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s2;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "shield2")) return;
        const dim = player.dimension;
        const o = player.location;
        for (const id of ["shadow:gloom_ground", "shadow:gloom_stain", "shadow:gloom_chains", "shadow:gloom_crosses", "shadow:gloom_eyes"]) {
            fx(dim, id, o);
        }
        fx(dim, "shadow:gloom_haste", player.location);
        shake(player, 0.3, 0.3);
        addFx(player, "speed", c.duration, c.speed);
        detach(() => area(player, o, c.radius, c.duration, (e) => e.id !== player.id,
            (e) => { addFx(e, "blindness", 1.5, c.blind); addFx(e, "weakness", 1.5, c.weak); },
            (e) => { addFx(e, "blindness", c.after, c.blind); addFx(e, "weakness", c.after, c.weak); }));
    },
});

defineSkill("shield3", {
    guard: true,        // (21 ต.ค.) ระหว่างร่ายไม่รับดาเมจ / ไม่กระเด็น (core.js mbs_guard)
    name: "ผนึกระเบิด",
    variant: 27,
    cooldown: CFG.s3.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s3;
        const T = stopwatch();
        const dim = player.dimension;
        await waitUntil(T, c.chargeAt);
        for (const id of ["shadow:seal_sigil", "shadow:seal_timer", "shadow:seal_blades", "shadow:seal_intake"]) fx(dim, id, player.location);
        for (let s = 1; s < 5; s++) {                       // นับถอยหลัง
            await waitUntil(T, c.chargeAt + s);
            if (!stillCasting(player, "shield3")) return;
            fx(dim, "shadow:seal_timer", player.location);
        }
        await waitUntil(T, c.explodeAt);
        if (!stillCasting(player, "shield3")) return;
        const o = player.location;
        for (const id of ["shadow:seal_cast", "shadow:seal_blast", "shadow:seal_scorch", "shadow:seal_shards"]) fx(dim, id, o);
        shake(player, 0.6, 0.6);
        for (const e of enemiesAround(dim, o, c.radius, player.id)) {
            if (!e.getComponent("minecraft:health")) continue;
            try { e.applyDamage(c.damage, { cause: EntityDamageCause.magic, damagingEntity: player }); } catch { }
        }
    },
});

// ═════════════ ยกโล่ (tag mbs_block จาก BP/animation_controllers/mb_input.ac.json state sh_block) ═════════════
//   ระหว่างยก (ย่อค้าง): Resistance V (กันหมด) ต่ออายุทุก 4 tick (+ Slowness ถ้าตั้ง CFG.block.slowness) / เลิกยก = ถอดเฉพาะของเรา
const blocking = new Set();
const BLOCK_TICKS = 8;

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        const up = player.hasTag("mbs_block") && holdingShield(player) && player.isSneaking && !isCasting(player);
        if (up) {
            addFx(player, "resistance", BLOCK_TICKS / 20, CFG.block.resistance);
            if (CFG.block.slowness !== null) addFx(player, "slowness", BLOCK_TICKS / 20, CFG.block.slowness);
            blocking.add(player.id);
        } else if (blocking.has(player.id)) {
            blocking.delete(player.id);
            for (const [id, amp] of [["resistance", CFG.block.resistance], ["slowness", CFG.block.slowness]].filter((x) => x[1] !== null)) {
                try {
                    const ef = player.getEffect(id);
                    if (ef && ef.amplifier === amp && ef.duration <= BLOCK_TICKS) player.removeEffect(id);
                } catch { }
            }
            if (!holdingShield(player)) {
                try { player.removeTag("mbs_block"); } catch { }
            }
        }
    }
}, CFG.block.refresh);

/** เสียงโล่ตอนโดนตีระหว่างยก + ดันคนตีถอยนิดหน่อย */
world.afterEvents.entityHitEntity.subscribe((ev) => {
    const target = ev.hitEntity;
    if (!target || !blocking.has(target.id)) return;
    sfx(target.dimension, "item.shield.block", target.location, { volume: 1.0, pitch: 0.9 + Math.random() * 0.2 });
    try {
        const a = ev.damagingEntity;
        const dx = a.location.x - target.location.x, dz = a.location.z - target.location.z;
        const l = Math.hypot(dx, dz) || 1;
        a.applyKnockback({ x: (dx / l) * 0.5, z: (dz / l) * 0.5 }, 0.15);
    } catch { }
});
world.afterEvents.projectileHitEntity.subscribe((ev) => {
    try {
        const target = ev.getEntityHit()?.entity;
        if (target && blocking.has(target.id)) {
            sfx(target.dimension, "item.shield.block", target.location, { volume: 1.0, pitch: 1.1 });
        }
    } catch { }
});
world.afterEvents.playerLeave.subscribe((e) => blocking.delete(e.playerId));
world.afterEvents.playerSpawn.subscribe((e) => {
    try { e.player.removeTag("mbs_block"); } catch { }
});

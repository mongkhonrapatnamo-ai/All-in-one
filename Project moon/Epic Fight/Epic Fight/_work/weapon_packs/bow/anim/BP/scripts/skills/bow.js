import { world, system, EquipmentSlot, EntityDamageCause } from "@minecraft/server";
import { defineSkill, stillCasting, isCasting } from "../core";
import { fx, sfx, enemiesAround, stun, stopwatch, waitUntil, wait, dirVars, detach } from "../util";

/**
 * ธนู (mb:bow) — 18 ต.ค. 2026 (tools/build_bow.py)
 * ผู้ใช้: "จะมีธนูเป็นอันใหม่ ... แยกส่วนกันแล้ว arrow กับ bow อยากให้มันยิงได้จริงด้วย" + รายการสกิล (แปะ)
 * ตอบคำถาม: ลูกธนูปกติ 20 = การยิงปกติ / ไม่ต้องใช้ลูกธนูในกระเป๋า / คลิกซ้ายไม่มีท่าตี
 *
 *   ยิงปกติ   คลิกขวาค้าง (ง้าง) แล้วปล่อย   ลูกธนูปกติ ดาเมจ 20 (ง้างสุด CFG.shot.fullDraw) + แรงพุ่งสีขาวชมพูตอนยิง
 *            ง้างไม่สุด = ดาเมจ/ความเร็วลดตามสัดส่วน / ง้างน้อยกว่า minDraw = ไม่ยิง / ย่ออยู่ก็ง้างยิงได้ (19 ต.ค.)
 *   สกิล 1   Sneak + Click   ธนูระเบิด  ดาเมจ 18 ทุกตัวในรัศมี 6 บล็อกรอบจุดที่โดน + ประกายไฟสีทองชมพู   CD 2
 *   สกิล 2   Sneak + Jump    ธนูสายฟ้า  ดาเมจ 8 + สตั้น 2 วิ แล้วสโลว์ต่อถึง 4 วิ + สายฟ้าสีม่วงชมพูตอนยิง  CD 2
 *            (19 ต.ค. ดึก ผู้ใช้สั่ง — เดิม Sneak + Hold ทับกับย่อง้าง)
 *
 * ลูกธนู = projectile mb:bow_arrow / _blast / _stun (BP/entities — ชนอะไรก็หาย) ดาเมจ/ผลทำที่นี่
 * ท่า: ยิงปกติ = เลเยอร์แขน (Bow-Aim / Bow-Aim-End) / สกิล = Skill-Bow-1 / -2 (mb:skill 28 / 29)
 *   เวลาใน CFG.s1.at / s2.at = วินาทีที่ปล่อยลูกในคลิปสกิล — แก้ท่าแล้วจังหวะเปลี่ยน แก้ตรงนี้ตาม
 */
const ITEM = "mb:bow";
const ARROW = { normal: "mb:bow_arrow", blast: "mb:bow_arrow_blast", stun: "mb:bow_arrow_stun" };
const KIND = Object.fromEntries(Object.entries(ARROW).map(([k, v]) => [v, k]));
const OWN = new Set([...Object.values(ARROW), "mb:thrown_lance", "mb:lance_stuck"]);
const CFG = {
    shot: {
        damage: 20,
        minDraw: 6,      // tick (0.3 วิ) น้อยกว่านี้ไม่ยิง
        fullDraw: 12,    // tick (0.6 วิ = ท่า Bow-Aim ง้างสุด) ง้างถึงนี้ = ดาเมจเต็ม
        speed: 3.2,      // บล็อก/tick ตอนง้างสุด (ธนูของเกม ~3)
    },
    // (21 ต.ค. 19:15) ผู้ใช้ทำท่าสกิลใหม่: "สกิล 1 ยิงวิที่ 0.65 สกิล 2 ยิงตอนวิที่ 1 ของอนิเมชั่น" (Skill-Bow-1 0.9 วิ / Skill-Bow-2 1.25 วิ)
    //   at = วินาทีที่ปล่อยลูกในท่า — สกิล 2 ตรงกับ particle ตอนยิง (tools/patch_bow_fx.py S2_AT) แก้ท่าแล้วแก้ทั้งสองที่
    s1: { cooldown: 2, animLen: 0.9, at: 0.65, damage: 18, radius: 6, speed: 3.0 },
    s2: { cooldown: 2, animLen: 1.25, at: 1.0, damage: 8, stun: 2, slow: 4, slowAmp: 1, speed: 3.4 },
    life: 8,             // วิ — ลูกที่บินนานเกิน (ไม่ชนอะไร) หายเอง
};

const shots = new Map();     // id ลูกธนู -> { owner, kind, power, born }
const drawing = new Map();   // playerId -> { start (tick | -1 = ยกเลิก) }

function mainhand(player) {
    try { return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand); } catch { return undefined; }
}

function muzzle(player, ahead = 0.8) {
    const h = player.getHeadLocation();
    const d = player.getViewDirection();
    return { at: { x: h.x + d.x * ahead, y: h.y + d.y * ahead - 0.15, z: h.z + d.z * ahead }, dir: d };
}

/** ยิงลูกธนู kind ออกจากตัวผู้เล่น ไปทางที่มอง */
function shoot(player, kind, power = 1) {
    const dim = player.dimension;
    const { at, dir } = muzzle(player, 0.6);
    const speed = (kind === "blast" ? CFG.s1.speed : kind === "stun" ? CFG.s2.speed : CFG.shot.speed) * Math.max(0.35, power);
    let proj;
    try {
        proj = dim.spawnEntity(ARROW[kind], at);
        const pc = proj.getComponent("minecraft:projectile");
        pc.owner = player;
        pc.shoot({ x: dir.x * speed, y: dir.y * speed, z: dir.z * speed }, { uncertainty: 0 });
    } catch (err) {
        console.warn(`[EpicFight] ยิงธนูไม่ได้: ${err}`);
        try { proj?.remove(); } catch { }
        return;
    }
    shots.set(proj.id, { owner: player.id, kind, power, born: system.currentTick });
    sfx(dim, "random.bow", at, { volume: 0.6, pitch: 1.0 + 0.25 * power });
    // (19 ต.ค.) particle ตอนยิงของผู้ใช้ (zip สกิล) เล่นจากท่าฝั่ง RP (ผูกกับตัว พุ่งไปข้างหน้า) — tools/patch_bow_fx.py
    //   ยิงปกติ = shadow:bow_s3_launch_* (เลเยอร์แขน end_bw_shot) / สกิล 2 = shadow:bow_s2_launch_* (mb_fx fx_skill_29)
    if (kind === "stun") {
        sfx(dim, "item.trident.thunder", at, { volume: 0.25, pitch: 1.9 });
    } else if (kind === "blast") {
        fx(dim, "mb:bow_shot_flash", muzzle(player, 1.0).at, dirVars(dir));     // สกิล 1 ไม่มีชุดตอนยิงใน zip -> แสงเดิม
    }
}

// ---------------- ยิงปกติ: ง้าง -> ปล่อย ----------------

// (19 ต.ค. ดึก) ผู้ใช้: "เวลาย่อแล้วง้างยิงได้" + สกิล 2 ย้ายไป ย่อ + กระโดด -> กดค้าง = ง้างเสมอ (ย่อก็ได้)
//   (BP mb_input bw_2 = ย่อ + กระโดด / state bw_draw — tools/patch_bow_aim.py)
world.afterEvents.itemStartUse.subscribe((e) => {
    const p = e.source;
    if (e.itemStack?.typeId !== ITEM || p?.typeId !== "minecraft:player") return;
    drawing.set(p.id, { start: isCasting(p) ? -1 : system.currentTick });
});

function released(e) {
    const p = e.source;
    if (!p || p.typeId !== "minecraft:player") return;
    const st = drawing.get(p.id);
    if (!st) return;
    drawing.delete(p.id);
    if (st.start < 0 || isCasting(p) || mainhand(p)?.typeId !== ITEM) return;
    const held = system.currentTick - st.start;
    if (held < CFG.shot.minDraw) return;
    shoot(p, "normal", Math.min(1, held / CFG.shot.fullDraw));
}
world.afterEvents.itemStopUse.subscribe(released);
world.afterEvents.itemReleaseUse.subscribe(released);

// ระหว่างง้าง: ร่ายสกิล = ยกเลิก (ท่าง้างฝั่ง RP ก็หยุด) — สกิลจบแล้วยังกดค้าง = เริ่มง้างใหม่ / ย่อไม่ยกเลิก
system.runInterval(() => {
    for (const [id, st] of drawing) {
        const p = world.getEntity(id);
        if (!p?.isValid || mainhand(p)?.typeId !== ITEM) { drawing.delete(id); continue; }
        const blocked = isCasting(p);
        if (blocked) st.start = -1;
        else if (st.start < 0) st.start = system.currentTick;
    }
}, 1);

// ---------------- โดน ----------------

function shotOf(e) {
    let id, type;
    try { id = e.projectile?.id; type = e.projectile?.typeId; } catch { }
    const info = id !== undefined ? shots.get(id) : undefined;
    if (info) { shots.delete(id); return info; }
    const kind = KIND[type];
    return kind ? { owner: e.source?.id, kind, power: 1 } : undefined;
}

function damage(target, amount, owner) {
    if (!target?.isValid || amount <= 0) return;
    try {
        target.applyDamage(amount, { cause: EntityDamageCause.projectile, damagingEntity: owner });
    } catch {
        try { target.applyDamage(amount, { cause: EntityDamageCause.entityAttack }); } catch { }
    }
}

function blast(dim, at, owner) {
    const c = CFG.s1;
    // (19 ต.ค.) ประกายไฟสีทองชมพู = particle ของผู้ใช้ (zip สกิล ชุด Bows1)
    fx(dim, "shadow:bow_s1_hit_flash", at);
    fx(dim, "shadow:bow_s1_hit_ring", at);
    fx(dim, "shadow:bow_s1_hit_sparks", at);
    sfx(dim, "firework.large_blast", at, { volume: 0.8, pitch: 0.9 });
    sfx(dim, "random.explode", at, { volume: 0.35, pitch: 1.3 });
    for (const t of enemiesAround(dim, at, c.radius, owner?.id)) {
        if (OWN.has(t.typeId)) continue;                  // ลูกธนู / หอกที่บิน-ปักอยู่ ไม่ใช่เป้า
        damage(t, c.damage, owner);
    }
}

function zap(dim, target, owner) {
    const c = CFG.s2;
    damage(target, c.damage, owner);
    if (!target?.isValid) return;
    stun(target, c.stun);
    sfx(dim, "item.trident.thunder", target.location, { volume: 0.3, pitch: 1.6 });
    // สตั้นหมด -> สโลว์ต่อจนครบ c.slow วิ (ระหว่างสตั้นใส่สโลว์เบากว่าไม่ได้ — ผลแรงกว่าบังอยู่)
    detach(async () => {
        for (let i = 0; i < Math.round(c.stun / 0.5); i++) {
            if (!target.isValid) return;
            const l = target.location;
            fx(dim, "mb:bow_stun_hit", { x: l.x, y: l.y + 1.0, z: l.z });
            await wait(0.5);
        }
        if (!target.isValid) return;
        try { target.addEffect("minecraft:slowness", Math.round((c.slow - c.stun) * 20), { amplifier: c.slowAmp, showParticles: false }); } catch { }
    });
}

world.afterEvents.projectileHitEntity.subscribe((e) => {
    const info = shotOf(e);
    if (!info) return;
    const owner = e.source ?? (info.owner ? world.getEntity(info.owner) : undefined);
    const target = e.getEntityHit()?.entity;
    const dim = e.dimension;
    const at = target?.isValid ? { x: target.location.x, y: target.location.y + 0.9, z: target.location.z } : e.location;
    if (info.kind === "blast") {
        blast(dim, at, owner);
    } else if (info.kind === "stun") {
        fx(dim, "mb:bow_stun_hit", at);
        zap(dim, target, owner);
    } else {
        fx(dim, "mb:bow_hit", at);
        sfx(dim, "random.bowhit", at, { volume: 0.6 });
        damage(target, Math.round(CFG.shot.damage * info.power), owner);
    }
});

world.afterEvents.projectileHitBlock.subscribe((e) => {
    const info = shotOf(e);
    if (!info) return;
    const owner = e.source ?? (info.owner ? world.getEntity(info.owner) : undefined);
    const dim = e.dimension;
    if (info.kind === "blast") blast(dim, e.location, owner);
    else if (info.kind === "stun") fx(dim, "mb:bow_stun_hit", e.location);
    else fx(dim, "mb:bow_hit", e.location);
});

// ลูกที่บินนานเกิน (ยิงขึ้นฟ้า / ตกนอกโลก)
system.runInterval(() => {
    const now = system.currentTick;
    for (const [id, s] of shots) {
        if (now - s.born < CFG.life * 20) continue;
        shots.delete(id);
        try { world.getEntity(id)?.remove(); } catch { }
    }
}, 20);

world.afterEvents.playerLeave.subscribe((e) => drawing.delete(e.playerId));

// ---------------- สกิล ----------------

defineSkill("bow1", {
    name: "ธนูระเบิด",
    variant: 28,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const T = stopwatch();
        await waitUntil(T, CFG.s1.at);
        if (!stillCasting(player, "bow1")) return;
        shoot(player, "blast", 1);
    },
});

defineSkill("bow2", {
    name: "ธนูสายฟ้า",
    variant: 29,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const T = stopwatch();
        await waitUntil(T, CFG.s2.at);
        if (!stillCasting(player, "bow2")) return;
        shoot(player, "stun", 1);
    },
});

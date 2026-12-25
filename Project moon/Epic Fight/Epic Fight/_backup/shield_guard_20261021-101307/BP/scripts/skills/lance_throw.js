import { world, system, EquipmentSlot, EntityDamageCause, ItemStack } from "@minecraft/server";
import { sfx } from "../util";

/**
 * หอก Lance (mb:lance) ปาแบบตรีศูล — 18 ต.ค. 2026 (tools/build_lance_throw.py)
 * ผู้ใช้: "spear ที่ไม่ใช่ dark spear ให้มันสามารถปาได้เหมือน trident แล้วก็ใช้อนิเมชั่นของ trident เลย"
 *         + "ปักอยู่ที่ตก เดินไปเก็บ"
 *
 *   คลิกขวาค้าง (ไอเทมมี use_modifiers + food = กดค้างได้) >= CFG.minCharge แล้วปล่อย = ปา
 *     ฝั่ง RP: v.mb_trident นับหอก Lance -> ท่าตรีศูล (Hold-Attack-Lance / -End)
 *   หอกที่บิน = mb:thrown_lance (ชนอะไรก็หาย) -> โดนตัว: ดาเมจ CFG.damage แล้วหอกปักพื้นใต้เป้า / โดนบล็อก: ปักตรงนั้น
 *   หอกที่ปัก = mb:lance_stuck -> เจ้าของเดินเข้าใกล้ CFG.pickup บล็อก = ได้หอกชิ้นเดิมคืน (enchant / ชื่อ / lore ครบ)
 *     (19 ต.ค.) ผู้ใช้: "ระยะเวลาการหายมันเร็วไป ทำให้มันเหมือน trident เลย ปาไปแล้วก็ให้มันปักอยู่ตรงนั้น"
 *       -> ปักค้างจนกว่าจะเดินไปเก็บ (CFG.dropAfter 0 = ไม่หาย) / โหมดสร้างสรรค์ก็ปักค้าง (เดินไปเก็บ = หอกที่ปักหาย ไม่ได้หอกเพิ่ม)
 *   (19 ต.ค.) ผู้ใช้: "hitbox ของหอกที่ปามันเล็กไปหน่อย" -> collision_box 0.25 -> 0.5 (BP/entities/thrown_lance.json)
 *     + ตรวจเองทุก tick ตามแนวที่บินผ่าน: ตัวที่มีเลือดอยู่ห่างแนวบิน (แกนตัวเท้า-หัว) <= CFG.hitRadius = โดน
 *   ⚠ ไอเทมชิ้นเดิมจำไว้ในหน่วยความจำ — ออกเกม/โหลดโลกใหม่ระหว่างหอกปักอยู่ = เก็บคืนได้หอกใหม่ (enchant หาย)
 *   (20 ต.ค. บ่าย) ผู้ใช้: "ทำไมเวลาปาแล้วมันแปลก ๆ ปาแล้วจมดิน แล้วก็มันไม่ตกตามเหมือน trident เวลาโดนพื้นมันจะปัก"
 *     -> หอกที่บินใช้ stick_in_ground แบบตรีศูลของเกม (BP thrown_lance.json): ชนบล็อก = เกมหยุดหอกที่ผิวบล็อกเอง (ไม่หาย)
 *        ปักแล้ว CFG.swapDelay tick -> เปลี่ยนเป็น mb:lance_stuck ตรงตำแหน่งเดิมของเกม ทิศเดิม (ปักค้างไม่หาย / เดินไปเก็บ)
 *        โดนตัว: ดาเมจแล้วหอกเด้งออกจากเป้านิดนึงแล้วตกลงพื้นเอง (ตรีศูลของเกม: ความเร็ว x (-0.01, -0.1, -0.01)) -> ปักพื้นเหมือนกัน
 *        gravity 0.05 -> 0.1 (เท่าตรีศูลของเกม = ตกโค้ง ปลายหอกก้มตามทางบิน)
 *   (21 ต.ค.) ผู้ใช้: "ทำไมผมเดินไปเก็บที่ปาไป แล้วมันมีลูกธนูด้วย" — หอกที่บินเป็น runtime ลูกธนู ถ้าตัวนี้ยังปักค้างอยู่ เกมให้เก็บเป็นลูกธนู
 *     -> ปักแล้วเปลี่ยนเป็นหอกที่ปักค้าง "ทันที" ใน event (เดิมรอ 3 tick) + ถือตัว entity ไว้เอง (ไม่พึ่ง world.getEntity)
 *        + กวาดทุก 4 tick: mb:thrown_lance ที่ไม่มีในรายการ (หลุดการติดตาม / โหลดโลกใหม่) หยุดแล้ว = ปักแทน + ลบ / ยังบิน = รับมาติดตามต่อ
 */
const ITEM = "mb:lance";
const FLY = "mb:thrown_lance";
const STUCK = "mb:lance_stuck";
const CFG = {
    minCharge: 10,      // tick ที่ต้องง้างก่อนปา (0.5 วิ เท่าตรีศูล)
    speed: 2.5,         // บล็อก/tick ตอนปล่อย (ตรีศูลของเกม ~2.5)
    damage: 15,         // ดาเมจตอนโดน (เท่าตีธรรมดาของหอก)
    pickup: 1.8,        // เดินเข้าใกล้กี่บล็อกถึงเก็บได้
    pickupDelay: 10,    // tick หลังปักก่อนเก็บได้ (กันเก็บทันทีตอนปาใส่พื้นใกล้ตัว)
    dropAfter: 0,       // วิ — ไม่มีใครเก็บ = กลายเป็นไอเทมบนพื้น / 0 = ปักค้างไม่หาย (แบบตรีศูล — ผู้ใช้สั่ง 19 ต.ค.)
    flyTimeout: 30,     // วิ — บินนานเกิน (ตกนอกโลก ฯลฯ) = คืนเข้ากระเป๋าเจ้าของ
    hitRadius: 0.8,     // บล็อก — ห่างแนวบินไม่เกินนี้ (วัดถึงแกนกลางตัว) = โดน (ตัวกว้าง ~0.6 -> เผื่อจากขอบตัว ~0.5)
    embed: 0.06,        // บล็อก — (20 ต.ค.) ถอยจุดปักออกจากผิวบล็อก (โมเดลหอกที่ปักปลายเลยจุดนี้ 3 px = จมแค่ปลาย) — ใช้ตอนหาจุดปักเอง
    swapDelay: 0,       // tick — หอกปักพื้นแล้ว (stick_in_ground) รอเท่านี้ก่อนเปลี่ยนเป็นหอกที่ปักค้าง (21 ต.ค. 3 -> 0: ระหว่างรอ เกมให้เก็บเป็นลูกธนูได้)
    bounceBack: 0.75,   // บล็อก — โดนตัวแล้วหอกเด้งออกมาทางคนปา ห่างจากกลางตัวเป้าเท่านี้ แล้วตกลงพื้น
    bounceVel: { back: 0.06, up: 0.08 },   // บล็อก/tick ตอนเด้ง (ถอยกลับทางคนปา / ขึ้นนิดนึง) แล้ว gravity ดึงลงปักพื้นแบบตรีศูล
    stall: 10,          // tick — หอกบินแต่ไม่ขยับเลยนานเท่านี้ (ค้างกลางอากาศ/ติดอะไรสักอย่าง) = ปักตรงพื้นใต้หอก
};
const NO_HIT = [FLY, STUCK, "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:thrown_trident",
    "minecraft:armor_stand", "mb:bow_arrow", "mb:bow_arrow_blast", "mb:bow_arrow_stun"];

const charging = new Map();   // playerId -> tick ที่เริ่มง้าง
const flying = new Map();     // id หอกที่บิน -> { owner, stack, creative, born, last, vel, dim, dropped, still }
const landing = new Map();    // id หอกที่บินที่เพิ่งปักพื้น (stick_in_ground) -> { info, at, dir, dim, due } รอเปลี่ยนเป็นหอกที่ปักค้าง
const stuck = new Map();      // id หอกที่ปัก -> { owner, stack, creative, born }

function isCreative(player) {
    try { return String(player.getGameMode()).toLowerCase() === "creative"; } catch { return false; }
}

function mainhand(player) {
    try { return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand); } catch { return undefined; }
}

world.afterEvents.itemStartUse.subscribe((e) => {
    if (e.itemStack?.typeId !== ITEM || e.source?.typeId !== "minecraft:player") return;
    charging.set(e.source.id, system.currentTick);
});

function released(e) {
    const p = e.source;
    if (!p || p.typeId !== "minecraft:player") return;
    const t0 = charging.get(p.id);
    if (t0 === undefined) return;
    charging.delete(p.id);
    if (system.currentTick - t0 < CFG.minCharge) return;
    if (mainhand(p)?.typeId !== ITEM) return;
    try { throwLance(p); } catch (err) { console.warn(`[EpicFight] ปาหอกไม่ได้: ${err}`); }
}
world.afterEvents.itemStopUse.subscribe(released);
world.afterEvents.itemReleaseUse.subscribe(released);

function throwLance(player) {
    const eq = player.getComponent("minecraft:equippable");
    const stack = eq?.getEquipment(EquipmentSlot.Mainhand);
    if (stack?.typeId !== ITEM) return;
    const dim = player.dimension;
    const head = player.getHeadLocation();
    const d = player.getViewDirection();
    const at = { x: head.x + d.x * 0.7, y: head.y + d.y * 0.7 - 0.1, z: head.z + d.z * 0.7 };
    const proj = dim.spawnEntity(FLY, at);
    const pc = proj.getComponent("minecraft:projectile");
    pc.owner = player;
    pc.shoot({ x: d.x * CFG.speed, y: d.y * CFG.speed, z: d.z * CFG.speed }, { uncertainty: 0 });
    const creative = isCreative(player);
    flying.set(proj.id, { owner: player.id, stack: creative ? undefined : stack.clone(), creative, born: system.currentTick, last: at,
        dim: dim.id, vel: { x: d.x * CFG.speed, y: d.y * CFG.speed, z: d.z * CFG.speed }, ent: proj });
    try { proj.setDynamicProperty("mb:owner", player.id); } catch { }
    if (!creative) eq.setEquipment(EquipmentSlot.Mainhand, undefined);
    sfx(dim, "item.trident.throw", at, { volume: 0.8 });
}

// ---------------- โดน ----------------

/** [id, info] ของหอกที่บินจาก event (ยังไม่ลบออกจากรายการ) */
function flightOf(e) {
    let id;
    try { id = e.projectile?.id; } catch { return [undefined, undefined]; }
    return [id, id !== undefined ? flying.get(id) : undefined];
}

function yawPitch(v) {
    const h = Math.hypot(v.x, v.z);
    const yaw = Math.atan2(-v.x, v.z) * 180 / Math.PI;            // yaw แบบเกม (ทิศ = (-sin, cos))
    const pitch = -Math.atan2(v.y, h || 1e-6) * 180 / Math.PI;     // + = ปลายชี้ลง
    return { yaw, pitch: Math.max(-89, Math.min(89, pitch)) };
}

function plant(dim, loc, dir, info) {
    let ent;
    try { ent = dim.spawnEntity(STUCK, loc); } catch (err) {
        console.warn(`[EpicFight] วางหอกที่ปักไม่ได้: ${err}`);
        giveBack(info);
        return;
    }
    const { yaw, pitch } = yawPitch(dir);
    try { ent.setRotation({ x: 0, y: 0 }); } catch { }
    try { ent.setProperty("mb:yaw", yaw); ent.setProperty("mb:pitch", pitch); } catch { }
    try { ent.setDynamicProperty("mb:owner", info.owner); } catch { }
    stuck.set(ent.id, { ...info, born: system.currentTick });
}

/** จุดบนพื้นใต้ loc (ไม่เจอพื้นใน 40 บล็อก = จุดเดิม) */
function groundBelow(dim, loc) {
    try {
        const hit = dim.getBlockFromRay(loc, { x: 0, y: -1, z: 0 }, { maxDistance: 40, includePassableBlocks: false, includeLiquidBlocks: false });
        if (hit) return { x: loc.x, y: hit.block.location.y + hit.faceLocation.y, z: loc.z };
    } catch { }
    return loc;
}

/** จุดนี้ว่าง (อากาศ / ของเหลว / ทะลุได้) — อ่านบล็อกไม่ได้ = ถือว่าว่าง */
function open(dim, at) {
    try {
        const b = dim.getBlock(at);
        if (!b) return true;
        if (b.isAir || b.isLiquid) return true;
        try { if (b.isSolid === false) return true; } catch { }
        return false;
    } catch { return true; }
}

/** โดนตัว: ดาเมจ แล้วหอกเด้งออกจากเป้าทางคนปานิดนึงแล้วตกลงพื้น (แบบตรีศูลของเกม) — ปักพื้นเองด้วย stick_in_ground
 *  ตรงที่เด้งมีบล็อกขวาง / เสกหอกไม่ได้ = ปักพื้นใต้จุดนั้นทันทีแบบเดิม */
function strike(dim, target, v, info, owner, loc) {
    if (target?.isValid) {
        try {
            target.applyDamage(CFG.damage, { cause: EntityDamageCause.projectile, damagingEntity: owner });
        } catch {
            try { target.applyDamage(CFG.damage, { cause: EntityDamageCause.entityAttack }); } catch { }
        }
    }
    let base = loc, tall = 1.0;
    if (target?.isValid) {
        try { base = target.location; tall = Math.max(0.5, target.getHeadLocation().y - base.y); } catch { }
    }
    const h = Math.hypot(v.x, v.z);
    const ux = h > 1e-4 ? v.x / h : 0, uz = h > 1e-4 ? v.z / h : 0;
    const at = { x: base.x - ux * CFG.bounceBack, y: base.y + Math.min(1.2, tall * 0.6), z: base.z - uz * CFG.bounceBack };
    if (open(dim, at)) {
        let proj;
        try { proj = dim.spawnEntity(FLY, at); } catch { proj = undefined; }
        if (proj) {
            const vel = { x: -ux * CFG.bounceVel.back, y: CFG.bounceVel.up, z: -uz * CFG.bounceVel.back };
            try {
                const pc = proj.getComponent("minecraft:projectile");
                if (owner?.isValid) pc.owner = owner;
                pc.shoot(vel, { uncertainty: 0 });
                flying.set(proj.id, { ...info, born: system.currentTick, last: at, vel, dim: dim.id, dropped: true, still: 0, ent: proj });
                try { if (info.owner) proj.setDynamicProperty("mb:owner", info.owner); } catch { }
                return;
            } catch { try { proj.remove(); } catch { } }
        }
    }
    const g = groundBelow(dim, { x: at.x, y: base.y + 0.5, z: at.z });
    plant(dim, g, { x: ux * 0.35, y: -1, z: uz * 0.35 }, info);
}

world.afterEvents.projectileHitEntity.subscribe((e) => {
    const [id, info] = flightOf(e);
    if (!info || info.dropped) return;           // หอกที่เด้งตกอยู่ = ไม่ทำดาเมจซ้ำ (ปล่อยตกต่อ)
    flying.delete(id);
    const target = e.getEntityHit()?.entity;
    if (target?.id === info.owner) { flying.set(id, info); return; }   // ชนคนปาเอง (ปาขึ้นฟ้าตกใส่หัว ฯลฯ) = ไม่นับ
    const owner = e.source ?? world.getEntity(info.owner);
    try { e.projectile.remove(); } catch { }
    strike(e.dimension, target, e.hitVector ?? info.vel ?? { x: 0, y: -1, z: 0 }, info, owner, e.location);
});

// ---------------- hitbox ใหญ่ขึ้น: ตรวจตามแนวบินเองทุก tick ----------------

/** ระยะใกล้สุดระหว่างส่วนของเส้น a0-a1 กับ b0-b1 */
function segDist(a0, a1, b0, b1) {
    const sub = (p, q) => ({ x: p.x - q.x, y: p.y - q.y, z: p.z - q.z });
    const dot = (p, q) => p.x * q.x + p.y * q.y + p.z * q.z;
    const d1 = sub(a1, a0), d2 = sub(b1, b0), r = sub(a0, b0);
    const a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r);
    let s = 0, t = 0;
    if (a <= 1e-9 && e <= 1e-9) return Math.sqrt(dot(r, r));
    if (a <= 1e-9) {
        t = Math.min(1, Math.max(0, f / e));
    } else {
        const c = dot(d1, r);
        if (e <= 1e-9) {
            s = Math.min(1, Math.max(0, -c / a));
        } else {
            const b = dot(d1, d2), den = a * e - b * b;
            s = den > 1e-9 ? Math.min(1, Math.max(0, (b * f - c * e) / den)) : 0;
            t = (b * s + f) / e;
            if (t < 0) { t = 0; s = Math.min(1, Math.max(0, -c / a)); }
            else if (t > 1) { t = 1; s = Math.min(1, Math.max(0, (b - c) / a)); }
        }
    }
    const p = { x: a0.x + d1.x * s, y: a0.y + d1.y * s, z: a0.z + d1.z * s };
    const q = { x: b0.x + d2.x * t, y: b0.y + d2.y * t, z: b0.z + d2.z * t };
    return Math.sqrt(dot(sub(p, q), sub(p, q)));
}

function hasHealth(ent) {
    try { return !!ent.getComponent("minecraft:health"); } catch { return false; }
}

/** ตัวแรกที่แนวบิน p0 -> p1 ผ่านใกล้กว่า CFG.hitRadius (แกนตัว = เท้าถึงหัว + 0.2) */
function sweep(dim, p0, p1, ownerId) {
    const mid = { x: (p0.x + p1.x) / 2, y: (p0.y + p1.y) / 2, z: (p0.z + p1.z) / 2 };
    const half = Math.hypot(p1.x - p0.x, p1.y - p0.y, p1.z - p0.z) / 2;
    let list = [];
    try { list = dim.getEntities({ location: mid, maxDistance: half + CFG.hitRadius + 2.5, excludeTypes: NO_HIT }); } catch { return undefined; }
    let best, bestK = Infinity;
    for (const ent of list) {
        if (!ent?.isValid || ent.id === ownerId || !hasHealth(ent)) continue;
        let feet, head;
        try { feet = ent.location; head = ent.getHeadLocation(); } catch { continue; }
        const top = { x: feet.x, y: Math.max(head.y, feet.y + 0.3) + 0.2, z: feet.z };
        if (segDist(p0, p1, feet, top) > CFG.hitRadius) continue;
        const k = Math.hypot(feet.x - p0.x, feet.z - p0.z);          // ตัวที่อยู่ใกล้จุดเริ่มแนวบินก่อน
        if (k < bestK) { best = ent; bestK = k; }
    }
    return best;
}

/** (19 ต.ค. ดึก) ผู้ใช้: "spear ที่ปาได้ ทำไมมันหายไปเร็วจัง ทำให้มันไม่หายเลยก็ได้ ต้องเดินไปเก็บ"
 *  หอกที่บินถูกเกมลบตอนชน (remove_on_hit) — ถ้า event ชนอ่านตัวหอกไม่ได้ (ถูกลบไปแล้ว) เดิมจะคืนเข้ากระเป๋า = เหมือนหายไป
 *  -> หอกหายระหว่างบินโดยไม่ผ่าน event = ปักตรงจุดที่ชน (ยิงเส้นจากตำแหน่งล่าสุดไปตามทิศที่บินหาบล็อก) ไม่คืนเข้ากระเป๋าอีก */
function plantLost(info) {
    const dim = (() => { try { return world.getDimension(info.dim); } catch { return undefined; } })();
    const p = info.last;
    if (!dim || !p) { giveBack(info); return; }
    const v = info.vel ?? { x: 0, y: -1, z: 0 };
    const len = Math.hypot(v.x, v.y, v.z) || 1;
    const dir = { x: v.x / len, y: v.y / len, z: v.z / len };
    plant(dim, surfaceAt(dim, info, groundBelow(dim, p), dir), dir, info);
}

system.runInterval(() => {
    landed();
    for (const [id, info] of flying) {
        const ent = info.ent?.isValid ? info.ent : world.getEntity(id);
        if (!ent?.isValid) {                        // หายระหว่างบิน แต่ event ไม่ได้จัดการ -> ปักเอง
            flying.delete(id);
            plantLost(info);
            continue;
        }
        let now;
        try { now = ent.location; } catch { continue; }
        try { info.dim = ent.dimension.id; } catch { }
        let speed = -1;
        try { const vel = ent.getVelocity(); speed = Math.hypot(vel.x, vel.y, vel.z); if (speed > 1e-3) info.vel = vel; } catch { }
        const prev = info.last ?? now;
        info.last = { x: now.x, y: now.y, z: now.z };
        // ไม่ขยับเลยนาน ๆ แต่ไม่มี event ปัก (ค้างบนอะไรสักอย่าง) = ปักพื้นใต้หอก
        const moved = Math.hypot(now.x - prev.x, now.y - prev.y, now.z - prev.z);
        info.still = moved < 1e-3 ? (info.still ?? 0) + 1 : 0;    // (21 ต.ค.) ดูจากตำแหน่ง (ลูกธนูที่ปักอยู่อาจยังรายงานความเร็ว)
        if (info.still >= CFG.stall) {
            flying.delete(id);
            try { ent.remove(); } catch { }
            plantLost(info);
            continue;
        }
        if (info.dropped) continue;                 // หอกที่เด้งตกจากเป้า = ไม่ตรวจโดนซ้ำ
        const target = sweep(ent.dimension, prev, now, info.owner);
        if (!target) continue;
        flying.delete(id);
        let v = { x: now.x - prev.x, y: now.y - prev.y, z: now.z - prev.z };
        try { const vel = ent.getVelocity(); if (Math.hypot(vel.x, vel.y, vel.z) > 1e-3) v = vel; } catch { }
        const dim = ent.dimension;
        try { ent.remove(); } catch { }
        sfx(dim, "item.trident.hit", target.location, { volume: 0.8 });
        strike(dim, target, v, info, world.getEntity(info.owner), now);
    }
}, 1);

/** (20 ต.ค.) ผู้ใช้: "ทำไม spear ปาออกไปแล้วมันจมดินไปลึกจัง" — ตำแหน่งที่ event ให้มาอาจเลยเข้าไปในบล็อกแล้ว
 *  -> หาผิวบล็อกเอง: ยิงเส้นจากตำแหน่ง tick ก่อนชน (info.last) ไปตามทิศที่บิน / ไม่เจอ = ตำแหน่งจาก event
 *  แล้วถอยออกจากผิวตามทิศที่บินมานิดหน่อย (CFG.embed) ให้จมแค่ปลายหอก */
function surfaceAt(dim, info, fallback, dir) {
    const p = info.last;
    let at;
    if (p) {
        try {
            const hit = dim.getBlockFromRay(p, dir, { maxDistance: 8, includePassableBlocks: false, includeLiquidBlocks: false });
            if (hit) {
                const b = hit.block.location, f = hit.faceLocation;
                at = { x: b.x + f.x, y: b.y + f.y, z: b.z + f.z };
            }
        } catch { }
    }
    // เส้นไปเจอบล็อกอื่นไกลจากจุดชนจริง (เช่นชนขอบบล็อก) = ใช้จุดจาก event
    if (at && fallback && Math.hypot(at.x - fallback.x, at.y - fallback.y, at.z - fallback.z) > 2.5) at = undefined;
    at = at ?? fallback;
    return { x: at.x - dir.x * CFG.embed, y: at.y - dir.y * CFG.embed, z: at.z - dir.z * CFG.embed };
}

function unit(v) {
    const l = Math.hypot(v.x, v.y, v.z) || 1;
    return { x: v.x / l, y: v.y / l, z: v.z / l };
}

/** (20 ต.ค. บ่าย) ชนบล็อก = เกมปักหอกที่บินไว้ที่ผิวบล็อกเอง (stick_in_ground แบบตรีศูล) — จำทิศตอนชนไว้
 *  ครบ CFG.swapDelay tick (เครื่องเล่นเห็นหอกหยุดที่ผิวแล้ว) -> landed() เปลี่ยนเป็นหอกที่ปักค้างตรงตำแหน่งเดิมของเกม */
world.afterEvents.projectileHitBlock.subscribe((e) => {
    const [id, info] = flightOf(e);
    if (!info) return;
    flying.delete(id);
    const dir = unit(e.hitVector ?? info.vel ?? { x: 0, y: -1, z: 0 });
    // จุดสำรอง (หอกที่ปักหายไปก่อนเปลี่ยน) = หาผิวบล็อกเองแบบเดิม
    const at = surfaceAt(e.dimension, info, e.location, dir);
    let ent;
    try { ent = e.projectile; } catch { }
    landing.set(id, { info, at, dir, dim: e.dimension, due: system.currentTick + CFG.swapDelay, ent });
    if (CFG.swapDelay <= 0) landed();       // (21 ต.ค.) เปลี่ยนทันที — ไม่เหลือจังหวะให้เกมเก็บเป็นลูกธนู
});

function landed() {
    const now = system.currentTick;
    for (const [id, l] of landing) {
        if (now < l.due) continue;
        landing.delete(id);
        const ent = l.ent?.isValid ? l.ent : world.getEntity(id);
        let at = l.at, dim = l.dim;
        if (ent?.isValid) {
            try {
                const p = ent.location;
                // ตำแหน่งที่เกมปักไว้ (ผิวบล็อก ปลายจมนิดเดียว) — ห่างจุดที่หาเองมาก = เกมพาไปที่อื่น (ตกน้ำ ฯลฯ) ใช้จุดที่หาเอง
                if (Math.hypot(p.x - at.x, p.y - at.y, p.z - at.z) < 1.5) at = { x: p.x, y: p.y, z: p.z };
                dim = ent.dimension;
            } catch { }
            try { ent.remove(); } catch { }
        }
        plant(dim, at, l.dir, l.info);
    }
}

// ---------------- เก็บคืน / หมดเวลา ----------------

function giveBack(info, player) {
    if (!info || info.creative) return true;
    const p = player ?? world.getEntity(info.owner);
    const stack = info.stack ?? new ItemStack(ITEM, 1);
    if (!p?.isValid) return false;
    const inv = p.getComponent("minecraft:inventory")?.container;
    const left = inv?.addItem(stack);
    if (left) { try { p.dimension.spawnItem(left, p.location); } catch { } }
    return true;
}

function dims() {
    return ["overworld", "nether", "the_end"].map((n) => { try { return world.getDimension(n); } catch { return undefined; } }).filter(Boolean);
}

system.runInterval(() => {
    const now = system.currentTick;
    // หอกที่บินนานเกิน (ตกนอกโลก ฯลฯ) = คืนเข้ากระเป๋า — หอกที่หายระหว่างบิน (ชนแล้วเกมลบ) ลูปทุก tick ปักให้แล้ว
    for (const [id, info] of flying) {
        const ent = world.getEntity(id);
        if (!ent?.isValid || now - info.born < CFG.flyTimeout * 20) continue;
        flying.delete(id);
        try { ent.remove(); } catch { }
        giveBack(info);
    }
    // (21 ต.ค.) หอกที่บินที่ไม่มีในรายการ (หลุดการติดตาม / เหลือจากรอบก่อน) — ถ้าค้างอยู่ เกมจะให้เก็บเป็นลูกธนู
    const tracked = new Set([...flying.keys(), ...landing.keys()]);
    for (const dim of dims()) {
        let list = [];
        try { list = dim.getEntities({ type: FLY }); } catch { continue; }
        for (const ent of list) {
            if (!ent?.isValid || tracked.has(ent.id)) continue;
            let owner, vel = { x: 0, y: 0, z: 0 };
            try { owner = ent.getDynamicProperty("mb:owner"); } catch { }
            try { vel = ent.getVelocity(); } catch { }
            const info = { owner, stack: undefined, creative: false, born: now, last: ent.location, dim: dim.id, ent };
            if (Math.hypot(vel.x, vel.y, vel.z) > 0.05) {
                flying.set(ent.id, { ...info, vel, dropped: true, still: 0 });     // ยังบิน -> ติดตามต่อ (ไม่ทำดาเมจซ้ำ)
                continue;
            }
            let rot = { x: 60, y: 0 };
            try { rot = ent.getRotation(); } catch { }
            const at = ent.location;
            try { ent.remove(); } catch { }
            // ทิศ: ลูกธนูของเกม pitch บวก = เชิดขึ้น / yaw แบบลูกธนู (ตรงข้ามของตัว) -> ทิศที่ปลายชี้
            const p = rot.x * Math.PI / 180, y = rot.y * Math.PI / 180;
            plant(dim, at, { x: Math.sin(y) * Math.cos(p), y: Math.sin(p), z: Math.cos(y) * Math.cos(p) }, info);
        }
    }
    // หอกที่ปัก: ทั้งที่จำไว้ + ที่เหลือจากรอบก่อน (โหลดโลกใหม่) ในพื้นที่ที่โหลดอยู่
    for (const dim of dims()) {
        let list = [];
        try { list = dim.getEntities({ type: STUCK }); } catch { continue; }
        for (const ent of list) {
            let info = stuck.get(ent.id);
            if (!info) {
                let owner;
                try { owner = ent.getDynamicProperty("mb:owner"); } catch { }
                info = { owner, stack: undefined, creative: false, born: now };
                stuck.set(ent.id, info);
            }
            const age = now - info.born;
            // (19 ต.ค.) โหมดสร้างสรรค์ก็ปักค้าง (เดิมหายเองใน 3 วิ) — เดินไปเก็บ = หอกที่ปักหาย (giveBack ไม่ให้หอกเพิ่ม)
            if (age >= CFG.pickupDelay) {
                let near = [];
                try { near = dim.getPlayers({ location: ent.location, maxDistance: CFG.pickup }); } catch { }
                const who = near.find((p) => p.id === info.owner) ?? (info.owner ? undefined : near[0]);
                if (who) {
                    if (giveBack(info, who)) {
                        sfx(dim, "random.pop", ent.location, { volume: 0.6, pitch: 1.2 });
                        stuck.delete(ent.id);
                        try { ent.remove(); } catch { }
                    }
                    continue;
                }
            }
            if (CFG.dropAfter > 0 && age > CFG.dropAfter * 20) {
                try { dim.spawnItem(info.stack ?? new ItemStack(ITEM, 1), ent.location); } catch { }
                stuck.delete(ent.id);
                try { ent.remove(); } catch { }
            }
        }
    }
    // (หอกที่ปักอยู่นอกพื้นที่ที่โหลด = ไม่ลบข้อมูลทิ้ง — กลับไปเก็บทีหลังได้ / เกินเวลาแล้วกลายเป็นไอเทมตอนโหลดกลับมา)
}, 4);

world.afterEvents.playerLeave.subscribe((e) => charging.delete(e.playerId));

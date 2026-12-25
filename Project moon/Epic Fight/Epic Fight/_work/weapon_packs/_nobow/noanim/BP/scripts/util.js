import { system, EntityDamageCause, MolangVariableMap } from "@minecraft/server";

/** เวกเตอร์เล็ก ๆ ที่ใช้บ่อย */
export const V = {
    add: (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }),
    sub: (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }),
    mul: (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s }),
    len: (a) => Math.hypot(a.x, a.y, a.z),
    norm(a) {
        const l = Math.hypot(a.x, a.y, a.z) || 1;
        return { x: a.x / l, y: a.y / l, z: a.z / l };
    },
    /** ทิศที่หันอยู่ แต่ตัดแกน Y ทิ้ง (ใช้กับสกิลที่พุ่งไปข้างหน้าแนวราบ) */
    flat(a) {
        const l = Math.hypot(a.x, a.z) || 1;
        return { x: a.x / l, y: 0, z: a.z / l };
    },
};

/**
 * ยิงงานทิ้งไว้เบื้องหลัง — ใช้กับ "ของที่ยังทำงานต่อหลังท่าจบแล้ว"
 * (เช่น รอยดาเมจตามทางพุ่ง / ควันจาง ๆ ตอนท้าย) จะได้ไม่ค้างท่าและไม่ล็อกการเดินต่อ
 */
export function detach(fn) {
    Promise.resolve()
        .then(fn)
        .catch((e) => console.warn(`[EpicFight2] ${e}\n${e?.stack ?? ""}`));
}

/** รอ n วินาที (ใช้กับ async function ของสกิล) */
export function wait(seconds) {
    return system.waitTicks(Math.max(1, Math.round(seconds * 20)));
}

/**
 * นาฬิกาจับเวลาของสกิล (18 ก.ย. — ทุกสกิลอิงเวลาในคลิปอนิเมชั่นของผู้ใช้)
 *   const T = stopwatch();      // เริ่มจับตอนสกิลเริ่ม (= ตอนคลิปเริ่มเล่นฝั่ง client โดยประมาณ)
 *   await waitUntil(T, 0.62);   // รอจนถึงวินาทีที่ 0.62 ของคลิป (ผ่านไปแล้วก็ไม่รอ)
 * ใช้แทนการบวกลบ wait() ต่อกัน เพราะ dash()/ลูปดาเมจ ใช้เวลาไม่แน่นอน จะได้ไม่เพี้ยนสะสม
 */
let nextLead = 0;
/** (No Animation) core.js ตั้งก่อนเรียก def.run แล้วล้างทันที — stopwatch() ตัวแรกของสกิล (const T = stopwatch() บรรทัดแรก) ได้ค่านี้ */
export function setNextLead(seconds) {
    nextLead = seconds;
}

export function stopwatch() {
    // (No Animation) ไม่มีท่าเงื้อ -> นาฬิกาเริ่มที่จังหวะแรกของสกิล (LEAD ใน core.js) = กดแล้วออกผลทันที จังหวะถัดไปห่างเท่าเดิม
    const t0 = system.currentTick, lead = nextLead;
    nextLead = 0;
    return () => (system.currentTick - t0) / 20 + lead;
}

export async function waitUntil(T, seconds) {
    const d = Math.round((seconds - T()) * 20);
    if (d > 0) await system.waitTicks(d);
}

/**
 * "ชะงักชั่วครู่" — หยุดเป้าไว้กับที่ seconds วินาที
 * slowness ระดับสูงมาก = ความเร็วเดินติดลบ -> เกมตัดเป็น 0 (ม็อบและผู้เล่นโดนเหมือนกัน) + ล้างความเร็วที่ค้าง
 * ไม่ล็อกการหันหัว/AI ของม็อบ (ทำไม่ได้จากสคริปต์) แค่ขยับไม่ได้
 */
export function stun(entity, seconds) {
    const ticks = Math.max(1, Math.round(seconds * 20));
    try { entity.addEffect("minecraft:slowness", ticks, { amplifier: 30, showParticles: false }); } catch { }
    try { entity.clearVelocity(); } catch { }
}

/**
 * ดาเมจรัว — ตี targets ทุกตัว hits ครั้ง ห่างกัน every tick (ครั้งแรกทันที) + ชะงักตอนโดนครั้งแรก
 *   burst(player, [...hitSet], { hits: 5, damage: 1, every: 10, stun: 0.6 })
 * ⚠ ช่วงอมตะของเกม: หลังโดนตี ~10 tick ดาเมจที่ "ไม่มากกว่าครั้งก่อน" จะถูกกลืน
 *   -> every ต่ำกว่า 10 = จำนวนครั้งที่โดนจริงลดลง (ตั้ง 10 = ถี่สุดที่นับครบทุกครั้ง 2 ครั้ง/วิ)
 * เรียกผ่าน detach() ได้ถ้าไม่อยากให้ท่าค้างรอจนรัวครบ
 */
export async function burst(caster, targets, opt) {
    const every = Math.max(1, Math.round(opt.every ?? 10));
    for (let i = 0; i < opt.hits; i++) {
        if (!caster.isValid) return;
        for (const e of targets) {
            if (!e || !e.isValid) continue;
            hit(caster, e, opt.damage);
            if (i === 0 && opt.stun > 0) stun(e, opt.stun);
        }
        if (i < opt.hits - 1) await system.waitTicks(every);
    }
}

/** ตำแหน่งที่อยู่ "ข้างหน้า" จุดหนึ่ง ๆ ไปไกล dist บล็อก */
export function ahead(origin, dir, dist, yOffset = 0) {
    return {
        x: origin.x + dir.x * dist,
        y: origin.y + dir.y * dist + yOffset,
        z: origin.z + dir.z * dist,
    };
}

/**
 * particle ของมีดคู่ (shadow:slash_forward / shadow:ascend-2) อ่าน variable.dir_x/y/z
 * เพื่อหันตัวเองไปตามทิศที่พุ่ง — ส่งค่าให้มันตรงนี้
 */
export function mv(vars) {
    try {
        const m = new MolangVariableMap();
        for (const k of Object.keys(vars)) m.setFloat(k, vars[k]);
        return m;
    } catch {
        return undefined;
    }
}

export const dirVars = (dir) => mv({ dir_x: dir.x, dir_y: dir.y, dir_z: dir.z });

/**
 * มุมหันของผู้เล่น — particle คลื่นดาบ (mb:wave_fire_*) เอาไปหมุนทิศตัวเอง
 * ในไฟล์ particle คำนวณเป็น sin(-yaw) / cos(-yaw) = ทิศที่ผู้เล่นหันพอดี
 */
export const yawVars = (player) => mv({ yaw: player.getRotation().y });

/**
 * particle: กันพังตอนอยู่นอก chunk ที่โหลด / มิติเปลี่ยน
 *
 * เดิมกลืน error ทิ้งเงียบ ๆ -> ถ้า id ผิดหรือไฟล์ particle ใช้ไม่ได้ จะไม่มีอะไรบอกเลย
 * ตอนนี้ฟ้องลง content log ครั้งเดียวต่อ id (ไม่งั้นลูปสกิลจะสแปมจนอ่านไม่ไหว)
 */
const fxFailed = new Set();

export function fx(dimension, id, location, molang) {
    try {
        dimension.spawnParticle(id, location, molang);
    } catch (err) {
        if (!fxFailed.has(id)) {
            fxFailed.add(id);
            console.warn(`[EpicFight] ปล่อย particle ${id} ไม่ได้: ${err}`);
        }
    }
}

export function sfx(dimension, id, location, options) {
    try { dimension.playSound(id, location, options); } catch { }
}

/** ศัตรูรอบจุดหนึ่ง (ไม่นับคนใช้สกิล ไม่นับไอเทม/XP) */
export function enemiesAround(dimension, center, radius, casterId) {
    let list;
    try {
        list = dimension.getEntities({ location: center, maxDistance: radius });
    } catch {
        return [];
    }
    return list.filter((e) => {
        if (!e || !e.isValid) return false;
        if (e.id === casterId) return false;
        const t = e.typeId;
        return t !== "minecraft:item" && t !== "minecraft:xp_orb" && t !== "minecraft:arrow";
    });
}

/** ศัตรูในกล่องสี่เหลี่ยม (กว้าง/สูง/ยาว) รอบจุดหนึ่ง — ใช้กับสกิลพุ่งของมีดคู่ */
export function enemiesInBox(dimension, center, half, casterId) {
    let list;
    try {
        // volume ของ getEntities นับจาก location ออกไปทางบวก ไม่ใช่รอบจุดกึ่งกลาง
        // -> ต้องเลื่อนมุมเริ่มไปครึ่งกล่องก่อน
        list = dimension.getEntities({
            location: { x: center.x - half.x, y: center.y - half.y, z: center.z - half.z },
            volume: { x: half.x * 2, y: half.y * 2, z: half.z * 2 },
        });
    } catch {
        return enemiesAround(dimension, center, Math.max(half.x, half.y, half.z), casterId);
    }
    return list.filter((e) => e && e.isValid && e.id !== casterId &&
        e.typeId !== "minecraft:item" && e.typeId !== "minecraft:xp_orb");
}

/** ตีเข้าเป้า — amount เป็น "แต้มดาเมจ" (2 แต้ม = 1 หัวใจ) */
/**
 * ประตูดาเมจต่อเนื่อง — ให้ศัตรูตัวเดิมโดนซ้ำได้เรื่อย ๆ แต่ไม่ถี่เกินจำเป็น
 *
 * ของเดิมใช้ Set จำว่า "ใครโดนแล้ว" แล้วข้ามตลอดกาล = ตัวละครั้งเดียวจบ
 * ผู้ใช้อยากให้โดนต่อเนื่อง (16 ก.ย.) แต่ยิง hit() ทุก tick ก็เปล่าประโยชน์
 * เพราะเอนทิตีในมายคราฟมีช่วงอมตะหลังโดนตีประมาณ 10 tick อยู่แล้ว
 * -> ตั้งประตูที่ 10 tick พอดี = ถี่ที่สุดเท่าที่เกมรับจริง (2 ครั้ง/วินาที)
 *
 *   const canHit = hitGate();
 *   if (canHit(e.id)) hit(player, e, dmg);
 */
export function hitGate(everyTicks = 10) {
    const seen = new Map();
    return (id) => {
        const now = system.currentTick;
        if (now < (seen.get(id) ?? -1e9)) return false;
        seen.set(id, now + everyTicks);
        return true;
    };
}

export function hit(caster, entity, amount) {
    try {
        entity.applyDamage(amount, {
            cause: EntityDamageCause.entityAttack,
            damagingEntity: caster,
        });
    } catch { }
}

export const hearts = (n) => n * 2;

/** ผลักออกเบา ๆ จากจุดศูนย์กลาง */
export function pushOut(entity, center, strength, up = 0.25) {
    try {
        const d = V.flat(V.sub(entity.location, center));
        entity.applyKnockback({ x: d.x * strength, z: d.z * strength }, up);
    } catch {
        // ม็อบบางตัว (เช่น ที่ไม่มี physics) โดนไม่ได้ ข้ามไป
    }
}

/** สั่น: ใช้ /camerashake เพราะ script API ยังไม่มีให้เรียกตรง ๆ */
export function shake(player, intensity, seconds) {
    try {
        player.runCommand(
            `camerashake add @s ${intensity.toFixed(2)} ${seconds.toFixed(2)} positional`
        );
    } catch { }
}

/**
 * บล็อกตรงนั้นพุ่งทะลุได้ไหม
 * นับ "บล็อกที่ไม่ตัน" เป็นทะลุได้ด้วย (หญ้า ดอกไม้ คบไฟ ป้าย พรม ฯลฯ)
 * ไม่งั้นวิ่งไปโดนหญ้าต้นเดียวก็หยุดกลางทาง
 */
function passable(dimension, loc) {
    try {
        const b = dimension.getBlock({ x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) });
        if (!b) return true;
        if (b.isAir || b.isLiquid) return true;
        if (b.isSolid === false) return true;   // เวอร์ชันที่ไม่มี isSolid จะเป็น undefined -> ตกไปข้างล่าง
        return false;
    } catch {
        return false; // นอก chunk ที่โหลด = ไม่พุ่งต่อ
    }
}

/**
 * ระยะที่ไปได้จริงตามแนว dir (แนวราบ) ก่อนชนบล็อกตัน — หญ้า/ดอกไม้/บล็อกไม่ตันทะลุได้ (เกณฑ์เดียวกับ passable)
 *   heights = ความสูงจากเท้าที่ต้องโล่งทุกระดับ (ลำแสงอัลติหอก [1, 2] = ระดับอก-ระดับลำ)
 *   ชนเมื่อไหร่คืนระยะก่อนชน / ไม่ชนเลย = maxDist
 */
export function reachUntilBlock(dimension, origin, dir, maxDist, heights = [1.0], step = 0.25) {
    for (let d = step; d <= maxDist + 1e-6; d += step) {
        const x = origin.x + dir.x * d, z = origin.z + dir.z * d;
        for (const h of heights) {
            if (!passable(dimension, { x, y: origin.y + h, z })) return Math.max(0, d - step);
        }
    }
    return maxDist;
}

/**
 * พุ่งไปข้างหน้าเป็นระยะ dist บล็อกภายใน seconds วินาที
 * ใช้ teleport ทีละก้าวเพราะ applyKnockback คุมระยะให้เป๊ะไม่ได้
 * ชนกำแพงเมื่อไหร่หยุดทันที   onStep(pos, i) ถูกเรียกทุกก้าว (ไว้ปล่อย particle/ดาเมจ)
 */
/**
 * พุ่งไปข้างหน้า — ใช้ "แรงกระแทก" แบบเดียวกับ [RPG]Elemental Weapon
 *
 * แอดออนนั้นไม่ได้เทเลพอร์ตผู้เล่น แต่ summon เอนทิตีล่องหน custom:knockm ที่มี
 * minecraft:behavior.knockback_roar (knockback_strength 2.3) มาดีดผู้เล่นออกไป
 * -> ได้โมเมนตัมจริง ลื่น ชนกำแพงแล้วหยุดเอง กล้องไม่กระตุก
 *   (ดู [RPG]Elemental Weapon BP/entities/knockdash.json + animations/dash animations.json)
 *
 * ของเดิมเราเทเลพอร์ตทีละ tick -> ภาพกระตุกเป็นขั้น ๆ และต้องเช็กบล็อกเองทุกก้าว
 * ตอนนี้ยิงแรงครั้งเดียวแล้วปล่อยให้ฟิสิกส์ของเกมพาไป ระหว่างนั้นค่อยเดินลูปเก็บดาเมจ
 *
 * DASH_POWER: แรง 1 หน่วย ดันไปได้ประมาณ 2.6 บล็อก
 *   -> พุ่ง 6 บล็อกต้องใช้แรง ~2.3 ซึ่งตรงกับ knockback_strength ของ [RPG]Elemental Weapon พอดี
 *   วิ่งไกล/สั้นไปให้ปรับเลขตัวนี้ตัวเดียว
 */
/**
 * แรงที่เติมต่อ "ความเร็วที่ยังขาด 1 บล็อกต่อ tick"
 *
 * 16 ก.ย. เคยยิงแรงครั้งเดียวแล้วคำนวณจากอัตราส่วนคงที่ (dist / 2.6) -> ตั้ง 8 บล็อก
 * แต่พุ่งจริงได้แค่ 2-3 บล็อก เพราะ applyKnockback แปลงแรงเป็นความเร็วคนละสเกลกับที่เดาไว้
 * และแรงเสียดทานของเกมกินไปอีก
 *
 * เลิกเดาอัตราส่วน -> วัดเอาจริงทุก tick แทน
 *   ดูว่าวิ่งไปได้กี่บล็อกแล้ว ถ้ายังไม่ถึงเป้าก็ดูความเร็วปัจจุบัน ขาดเท่าไหร่เติมเท่านั้น
 *   ถึงระยะเมื่อไหร่หยุดเติมทันที -> ได้ระยะตามที่ตั้งไว้จริง ๆ ไม่ว่าสเกลของเกมจะเป็นเท่าไร
 *   ยังเป็นโมเมนตัมจริง (ชนกำแพงแล้วหยุดเอง กล้องไม่กระตุก) เหมือนที่ [RPG]Elemental Weapon ทำ
 */
const DASH_BOOST = 3;

/**
 * (18 ก.ย. ค่ำ) ผู้ใช้: "สกิล 1 ของดาบกับมีดคู่ ให้พุ่งเร็วกว่านี้ เร็วมาก ๆ"
 * แบบแรงกระแทกไปไม่ถึงความเร็วที่ตั้ง (เกมกินแรง/ความเร็วผู้เล่นที่อ่านได้ไม่ตรง) -> ไปได้ช้ากว่าที่คลิปกำหนด
 * ตอนนี้ใช้ "เทเลพอร์ตทีละ tick" = ระยะ/เวลาตรงตามที่สั่งเป๊ะ (พุ่ง 8 บล็อกใน 0.5 วิ = 0.8 บล็อก/tick)
 *   ชนกำแพงหยุด / ก้าวขึ้นบล็อกเดียวได้ / ไม่ดึงลง (ตกเองตามแรงโน้มถ่วงหลังจบ)
 * อยากกลับไปแบบแรงกระแทก (ลื่นแต่ช้ากว่า) เปลี่ยน DASH_MODE เป็น "knockback"
 */
const DASH_MODE = "teleport";

export async function dash(player, dist, seconds, onStep) {
    if (DASH_MODE === "teleport") return dashTeleport(player, dist, seconds, onStep);
    return dashKnockback(player, dist, seconds, onStep);
}

async function dashTeleport(player, dist, seconds, onStep) {
    const dim = player.dimension;
    const dir = V.flat(player.getViewDirection());
    const steps = Math.max(1, Math.round(seconds * 20));
    const stepLen = dist / steps;
    let pos = player.location;
    for (let i = 0; i < steps; i++) {
        if (!player.isValid) return;
        let next = { x: pos.x + dir.x * stepLen, y: pos.y, z: pos.z + dir.z * stepLen };
        const free = (p) => passable(dim, p) && passable(dim, { x: p.x, y: p.y + 1, z: p.z });
        if (!free(next)) {
            const up = { x: next.x, y: next.y + 1, z: next.z };   // ก้าวขึ้นบล็อกเดียว
            if (!free(up)) return;                                 // กำแพงจริง หยุดตรงนี้
            next = up;
        }
        try { player.teleport(next, { keepVelocity: false }); } catch { return; }
        pos = next;
        if (onStep) onStep(pos, i);
        await system.waitTicks(1);
    }
}

async function dashKnockback(player, dist, seconds, onStep) {
    const dir = V.flat(player.getViewDirection());
    const start = player.location;
    const steps = Math.max(1, Math.round(seconds * 20));
    const want = dist / steps;          // ต้องไปให้ได้กี่บล็อกต่อ tick
    //  เผื่อเวลาไว้ 2 เท่า: ถ้าแรงเสียดทานหรือความชันทำให้ไปไม่ทันในเวลาที่ตั้งไว้
    //  ก็ยังดันต่อจนครบระยะ แทนที่จะหยุดกลางทาง (ถึงระยะเมื่อไหร่ออกจากลูปทันที)
    const maxSteps = steps * 2;

    for (let i = 0; i < maxSteps; i++) {
        if (!player.isValid) return;
        const here = player.location;
        const gone = Math.hypot(here.x - start.x, here.z - start.z);
        if (gone >= dist) return;       // ถึงระยะแล้ว เลิกเติมแรง

        let speed = 0;
        try {
            const v = player.getVelocity();
            speed = Math.hypot(v.x, v.z);
        } catch { }
        const need = want - speed;
        if (need > 0) {
            try {
                player.applyKnockback(
                    { x: dir.x * need * DASH_BOOST, z: dir.z * need * DASH_BOOST }, 0);
            } catch { }
        }

        if (onStep) onStep(here, i);
        await system.waitTicks(1);
    }
}

/**
 * วงแตกบนพื้น — ไม่มีเท็กซ์เจอร์ "พื้นแตก" มาให้ เลยใช้ particle ของเกมวาดเป็นวง
 * อยากเปลี่ยนเป็น particle ของตัวเอง แก้ id สองบรรทัดล่างได้เลย
 */
export function groundCrack(dimension, center, radius, points = 24) {
    for (let i = 0; i < points; i++) {
        const a = (Math.PI * 2 * i) / points;
        const p = {
            x: center.x + Math.cos(a) * radius,
            y: center.y + 0.15,
            z: center.z + Math.sin(a) * radius,
        };
        fx(dimension, "minecraft:explosion_particle", p);
        if (i % 3 === 0) fx(dimension, "minecraft:basic_smoke_particle", p);
    }
    // ไม่มีเสียงตรงนี้ — ผู้ใช้สั่งให้ใช้เฉพาะเสียงที่ส่งมาเอง (ดู RP/sounds/)
    // สกิลที่เรียก groundCrack เล่นเสียงของตัวเองอยู่แล้ว
}

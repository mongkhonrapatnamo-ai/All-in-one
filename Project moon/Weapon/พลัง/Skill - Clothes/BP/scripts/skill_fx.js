import { system, EntityDamageCause, EquipmentSlot, MolangVariableMap } from "@minecraft/server";

/**
 * เครื่องมือกลางของระบบสกิล - ดาเมจ / ฮีล / พาทติเคิล / เสียง / หมอก
 *
 * ทุกฟังก์ชันกันพังไว้หมดแล้ว ถ้าเป้าหมายหลุดไปกลางคัน (ตาย, ออกจากเกม, ชังก์หลุด)
 * จะเงียบ ๆ ข้ามไป ไม่โยน error ใส่สกิลที่กำลังทำงานอยู่
 */

/** เอนทิตี้เอฟเฟกต์ของเราเอง (ลำวิ่งที่เป็นโมเดล) - ห้ามนับเป็นเป้า */
const FX_SUFFIX = "_fx";

/** พวกที่ไม่นับเป็นศัตรู ถึงจะอยู่ในวงก็ไม่โดน */
const NOT_A_TARGET = new Set([
    "minecraft:item",
    "minecraft:xp_orb",
    "minecraft:arrow",
    "minecraft:snowball",
    "minecraft:egg",
    "minecraft:fireball",
    "minecraft:small_fireball",
    "minecraft:thrown_trident",
    "minecraft:armor_stand",
    "minecraft:painting",
    "minecraft:item_frame",
    "minecraft:boat",
    "minecraft:chest_boat",
    "minecraft:minecart",
    "minecraft:tnt",
    "minecraft:leash_knot",
    "minecraft:fishing_hook",
    "minecraft:lightning_bolt",
    "minecraft:area_effect_cloud",
    "minecraft:eye_of_ender_signal",
]);

/* ------------------------------------------------------------------ */
/* เวกเตอร์                                                            */
/* ------------------------------------------------------------------ */

export const vec = {
    add: (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }),
    sub: (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }),
    scale: (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s }),
    length: (a) => Math.hypot(a.x, a.y, a.z),
    normalize(a) {
        const len = Math.hypot(a.x, a.y, a.z) || 1;
        return { x: a.x / len, y: a.y / len, z: a.z / len };
    },
    dot: (a, b) => a.x * b.x + a.y * b.y + a.z * b.z,
};

/* ------------------------------------------------------------------ */
/* หาเป้าหมาย                                                          */
/* ------------------------------------------------------------------ */

/** ตัวนี้ยิงได้ไหม */
export function isTargetable(entity, caster, hitPlayers = true) {
    if (!entity?.isValid) return false;
    if (entity.id === caster.id) return false;
    if (NOT_A_TARGET.has(entity.typeId)) return false;
    if (entity.typeId.endsWith(FX_SUFFIX)) return false;   // ลำวิ่งของเราเอง
    if (entity.typeId === "minecraft:player" && !hitPlayers) return false;
    return true;
}

/** ศัตรูทั้งหมดในรัศมีรอบจุดที่กำหนด */
export function enemiesAround(caster, center, radius, hitPlayers = true) {
    try {
        return caster.dimension
            .getEntities({ location: center, maxDistance: radius })
            .filter((e) => isTargetable(e, caster, hitPlayers));
    } catch {
        return [];
    }
}

/** ผู้เล่นทุกคนในรัศมี (นับตัวเองด้วย) - ใช้กับสกิลฮีลทีม */
export function playersAround(caster, center, radius) {
    try {
        return caster.dimension
            .getEntities({ type: "minecraft:player", location: center, maxDistance: radius })
            .filter((e) => e.isValid);
    } catch {
        return [caster];
    }
}

/* ------------------------------------------------------------------ */
/* ยิงตามทิศที่เล็ง                                                     */
/* ------------------------------------------------------------------ */

/** ส่งทิศให้พาทติเคิลอ่าน - ในไฟล์ particle ใช้ variable.dir_x / dir_y / dir_z */
export function directionVars(dir, map) {
    try {
        const vars = map ?? new MolangVariableMap();
        vars.setFloat("dir_x", dir.x);
        vars.setFloat("dir_y", dir.y);
        vars.setFloat("dir_z", dir.z);
        // มุมหันแนวราบ (องศา แบบ yaw ของมายคราฟต์) - ให้ particle ที่วางแบนกับพื้นหันไปทางที่ยิงได้
        vars.setFloat("yaw", (Math.atan2(-dir.x, dir.z) * 180) / Math.PI);
        return vars;
    } catch {
        return undefined;
    }
}

/**
 * ลำที่ลอยอยู่ตรงนี้ โดนตัวนี้ไหม
 * location ของ entity อยู่ที่ "เท้า" เลยต้องเช็คเป็นทรงกระบอกสูงเท่าตัว
 * ไม่งั้นยิงระดับสายตาใส่ซอมบี้ตรง ๆ จะพลาดเพราะวัดจากเท้า
 */
function withinHitBox(position, target, radius, height = 1.9) {
    const foot = target.location;
    if (Math.hypot(position.x - foot.x, position.z - foot.z) > radius) return false;
    const dy = position.y - foot.y;
    return dy >= -radius && dy <= height + radius;
}

/** ของที่ยิงทะลุได้ - หญ้า ดอกไม้ คบไฟ พวกนี้ไม่บัง */
const PASSABLE = /grass|fern|flower|sapling|vine|leaf_litter|seagrass|kelp|coral_fan|torch|button|lever|rail|sign|banner|carpet|snow_layer|web|sugar_cane|bamboo|crop|wheat|carrot|potato|beetroot|nether_wart|mushroom|bush|azalea|moss_carpet|pink_petals|hanging_roots|sculk_vein|lily_pad|pressure_plate|tripwire|string|redstone|amethyst_cluster|bud|dead_bush|double_plant|tallgrass|item_frame|candle|end_rod|chain|ladder|scaffolding/;

/** วาร์ปโมเดลลำวิ่งไปที่จุดใหม่ พร้อมหันหัวไปตามทางที่พุ่ง */
function aimEntity(entity, location, dir) {
    if (!entity?.isValid) return;
    const yaw = (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
    const pitch = (Math.atan2(-dir.y, Math.hypot(dir.x, dir.z)) * 180) / Math.PI;
    try {
        entity.teleport(location, { rotation: { x: pitch, y: yaw } });
    } catch {
        try {
            entity.teleport(location);
        } catch { }
    }
}

/** ตรงนี้ตันจริงไหม - เฉพาะบล็อกแข็ง ๆ เท่านั้นถึงจะหยุดลำ */
function isBlocked(dimension, location) {
    try {
        const block = dimension.getBlock(location);
        if (!block || block.isAir || block.isLiquid) return false;
        if (typeof block.isSolid === "boolean") return block.isSolid;
        return !PASSABLE.test(block.typeId ?? "");
    } catch {
        return false;
    }
}

/**
 * ยิงของออกไปตามทิศที่หันหน้าอยู่จริง ๆ - เงยหน้า ก้มหน้า หันข้าง ก็ไปทางนั้น
 * ลำวิ่ง (trail) จะพุ่งไปทางเดียวกับที่เล็งด้วย ไม่ได้ล็อกทิศไว้กับโลก
 *
 * follow = ลำยึดกับตัวคนร่าย เดินไปทางไหนลำก็เลื่อนตาม (ปกติปิดไว้ ลำลอยค้างที่เดิม)
 * steer  = หันตามสายตาระหว่างที่ลอยอยู่ (0 = ยิงแล้วตรงอย่างเดียว, 1 = ตามทันที)
 * pierce = ทะลุ โดนได้หลายตัว ไม่หยุดที่ตัวแรก
 */
export function shootProjectile(player, options = {}) {
    const {
        speed = 1.2,          // บล็อกต่อ tick
        maxDistance = 16,
        radius = 1.3,
        trail,
        model,                // ถ้าอยากให้มีโมเดลลอยไปกับลำ ใส่ id เอนทิตี้ตรงนี้ (ตอนนี้ไม่มีสกิลไหนใช้)
        grow = 0.12,          // วงพาทติเคิลโตขึ้นเท่าไหร่ต่อระยะ 1 บล็อกที่ลอยไป
        follow = false,
        steer = 0,
        pierce = false,
        hitPlayers = true,
        onHit,
        onEnd,
    } = options;

    if (!player?.isValid) return;

    const dimension = player.dimension;
    let dir = vec.normalize(player.getViewDirection());
    const molang = directionVars(dir);
    const alreadyHit = new Set();
    const substeps = 3;
    const stepLength = speed / substeps;

    /** จุดตั้งต้นของลำ - ค้างไว้ที่ตรงที่ยืนตอนกด (เปิด follow ถึงจะขยับตามตัว) */
    const anchor = player.getHeadLocation();
    const originNow = () => (follow && player.isValid ? player.getHeadLocation() : anchor);

    let travelled = 0.8;  // ออกห่างหน้าตัวเองนิดนึง ไม่ให้ระเบิดใส่หน้า
    let position = vec.add(anchor, vec.scale(dir, travelled));
    let done = false;

    // พ่นวงแรกตั้งแต่ตอนปล่อย จะได้เห็นแม้เป้าอยู่ติดตัว
    if (trail) particle(dimension, trail, position, molang);

    // ตัวโมเดลที่ลอยไปกับลำ - เห็นชัดกว่าพาทติเคิลเยอะ
    let fx;
    if (model) {
        try {
            fx = dimension.spawnEntity(model, position);
            aimEntity(fx, position, dir);
        } catch (err) {
            console.warn(`[Skill] spawn ${model} failed: ${err}`);
        }
    }

    const finish = () => {
        if (done) return;
        done = true;
        system.clearRun(handle);
        try {
            if (fx?.isValid) fx.remove();
        } catch { }
        try {
            onEnd?.(position);
        } catch (err) {
            console.warn(`[Skill] projectile end error: ${err}`);
        }
    };

    const handle = system.runInterval(() => {
        if (!player.isValid) return finish();

        // หันหน้าไปทางไหน ลำที่ลอยอยู่ก็เลี้ยวตาม
        if (steer > 0) {
            const want = vec.normalize(player.getViewDirection());
            dir = vec.normalize({
                x: dir.x + (want.x - dir.x) * steer,
                y: dir.y + (want.y - dir.y) * steer,
                z: dir.z + (want.z - dir.z) * steer,
            });
            directionVars(dir, molang);
        }

        const origin = originNow();   // เดินไปไหน ลำก็ยกไปทั้งเส้น
        for (let i = 0; i < substeps; i++) {
            travelled += stepLength;
            position = vec.add(origin, vec.scale(dir, travelled));

            if (travelled > maxDistance || isBlocked(dimension, position)) return finish();

            // เผื่อระยะค้นหาให้ครอบคลุมความสูงของตัว แล้วค่อยกรองด้วยทรงกระบอกอีกที
            for (const target of dimension.getEntities({ location: position, maxDistance: radius + 2 })) {
                if (!isTargetable(target, player, hitPlayers) || alreadyHit.has(target.id)) continue;
                if (!withinHitBox(position, target, radius)) continue;
                alreadyHit.add(target.id);
                try {
                    onHit?.(target, position);
                } catch (err) {
                    console.warn(`[Skill] projectile hit error: ${err}`);
                }
                if (!pierce) return finish();
            }
        }

        // ลำวิ่งพ่นทีละ tick - ยิ่งไปไกล วงยิ่งขยาย (variable.grow)
        if (trail) {
            try {
                molang?.setFloat("grow", travelled * grow);
            } catch { }
            particle(dimension, trail, position, molang);
        }

        // ลากโมเดลตามไปด้วย หันหัวไปทางที่พุ่งเสมอ
        if (fx) aimEntity(fx, position, dir);
    }, 1);

    return handle;
}

/* ------------------------------------------------------------------ */
/* ดาเมจ / ฮีล / บัฟ                                                   */
/* ------------------------------------------------------------------ */

/** ตีเป้าหมาย - เครดิตการฆ่าเป็นของคนร่าย */
export function hit(target, amount, caster, cause = EntityDamageCause.entityAttack) {
    if (!target?.isValid || amount <= 0) return;
    try {
        target.applyDamage(amount, { cause, damagingEntity: caster?.isValid ? caster : undefined });
    } catch { }
}

/** พิษต่อเนื่อง - ร่ายซ้ำจะต่ออายุ ไม่ซ้อนกันเป็นสองกอง */
const dots = new Map();

export function applyDot(caster, target, damagePerSecond, seconds) {
    if (!target?.isValid) return;
    dots.set(target.id, {
        target,
        caster,
        dps: damagePerSecond,
        expires: system.currentTick + Math.round(seconds * 20),
    });
}

system.runInterval(() => {
    for (const [id, dot] of dots) {
        if (system.currentTick >= dot.expires || !dot.target?.isValid) {
            dots.delete(id);
            continue;
        }
        hit(dot.target, dot.dps, dot.caster, EntityDamageCause.magic);
    }
}, 20);

/** ฟื้นเลือด - ไม่เกินเลือดเต็ม */
export function heal(entity, amount) {
    if (!entity?.isValid || amount <= 0) return 0;
    try {
        const hp = entity.getComponent("minecraft:health");
        if (!hp) return 0;
        const before = hp.currentValue;
        const max = hp.effectiveMax ?? before;
        hp.setCurrentValue(Math.min(max, before + amount));
        return hp.currentValue - before;
    } catch {
        return 0;
    }
}

/** โล่ (absorption) - 1 ระดับ = 4 หน่วยเลือด */
export function shield(entity, amount, seconds) {
    if (!entity?.isValid || amount <= 0) return;
    const amplifier = Math.max(0, Math.min(9, Math.ceil(amount / 4) - 1));
    effect(entity, "absorption", seconds, amplifier);
}

/** ใส่เอฟเฟกต์ - เงียบ ๆ ถ้าเวอร์ชันเกมไม่รู้จักเอฟเฟกต์นั้น */
export function effect(entity, id, seconds, amplifier = 0, showParticles = false) {
    if (!entity?.isValid) return;
    try {
        entity.addEffect(id, Math.max(1, Math.round(seconds * 20)), { amplifier, showParticles });
    } catch { }
}

/** ดูดเข้าหาจุดศูนย์กลาง */
export function pullToward(entity, center, strength) {
    if (!entity?.isValid) return;
    const away = vec.sub(center, entity.location);
    const flat = vec.normalize({ x: away.x, y: 0, z: away.z });
    try {
        if (entity.typeId === "minecraft:player") {
            try {
                entity.applyKnockback({ x: flat.x * strength, z: flat.z * strength }, 0.15);
            } catch {
                entity.applyKnockback(flat.x, flat.z, strength, 0.15);
            }
        } else {
            entity.applyImpulse(vec.scale({ x: flat.x, y: 0.15, z: flat.z }, strength * 0.4));
        }
    } catch { }
}

/* ------------------------------------------------------------------ */
/* ภาพ / เสียง / จอ                                                    */
/* ------------------------------------------------------------------ */

export function particle(dimension, id, location, molang) {
    try {
        dimension.spawnParticle(id, location, molang);
    } catch { }
}

/** พาทติเคิลเรียงเป็นเส้นจาก a ไป b */
export function particleLine(dimension, id, from, to, step = 0.6) {
    const delta = vec.sub(to, from);
    const dist = vec.length(delta);
    const dir = vec.normalize(delta);
    for (let d = 0; d < dist; d += step) {
        particle(dimension, id, vec.add(from, vec.scale(dir, d)));
    }
}

/** พาทติเคิลวางเป็นวงกลมรอบจุด */
export function particleRing(dimension, id, center, radius, points = 16) {
    for (let i = 0; i < points; i++) {
        const angle = (Math.PI * 2 * i) / points;
        particle(dimension, id, {
            x: center.x + Math.cos(angle) * radius,
            y: center.y + 0.2,
            z: center.z + Math.sin(angle) * radius,
        });
    }
}

export function sound(dimension, id, location, options = {}) {
    try {
        dimension.playSound(id, location, options);
    } catch { }
}

export function actionBar(player, text) {
    try {
        player.onScreenDisplay.setActionBar(text);
    } catch { }
}

export function title(player, text, subtitle) {
    try {
        player.onScreenDisplay.setTitle(text, {
            subtitle,
            fadeInDuration: 5,
            stayDuration: 30,
            fadeOutDuration: 10,
        });
    } catch { }
}

/** หมอกทับจอ - tag ใช้ตอน pop ออก */
export function pushFog(player, fogId, tag) {
    if (player?.typeId !== "minecraft:player" || !player.isValid) return;
    try {
        player.runCommand(`fog @s push ${fogId} ${tag}`);
    } catch { }
}

export function popFog(player, tag) {
    if (player?.typeId !== "minecraft:player" || !player.isValid) return;
    try {
        player.runCommand(`fog @s remove ${tag}`);
    } catch { }
}

export function shake(player, intensity, seconds) {
    if (player?.typeId !== "minecraft:player" || !player.isValid) return;
    try {
        player.runCommand(`camerashake add @s ${intensity} ${seconds} positional`);
    } catch { }
}

/* ------------------------------------------------------------------ */
/* จับเวลา                                                             */
/* ------------------------------------------------------------------ */

/** เรียก fn ซ้ำ ๆ ตามจำนวนรอบที่กำหนด แล้วหยุดเอง */
export function repeat(intervalTicks, times, fn) {
    let round = 0;
    const handle = system.runInterval(() => {
        if (round >= times) {
            system.clearRun(handle);
            return;
        }
        const index = round++;
        try {
            fn(index);
        } catch (err) {
            console.warn(`[Skill] repeat error: ${err}`);
        }
    }, intervalTicks);
    return handle;
}

export function delay(ticks, fn) {
    return system.runTimeout(() => {
        try {
            fn();
        } catch (err) {
            console.warn(`[Skill] delay error: ${err}`);
        }
    }, ticks);
}

/* ------------------------------------------------------------------ */
/* ของในมือ                                                            */
/* ------------------------------------------------------------------ */

export function mainHandItem(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    } catch {
        return undefined;
    }
}

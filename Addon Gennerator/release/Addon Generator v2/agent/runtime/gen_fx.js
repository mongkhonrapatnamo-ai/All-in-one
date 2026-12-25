import { system, EntityDamageCause, EquipmentSlot, ItemStack, MolangVariableMap } from "@minecraft/server";

/**
 * เครื่องมือกลางของแอดออนที่ Addon Generator สร้าง (ดาเมจ / ฮีล / พาร์ติเคิล / เสียง / ยิง)
 * แนวเดียวกับ skill_fx.js ในงาน Moonveil bunny — ทุกฟังก์ชันกันพังไว้
 * ถ้าเป้าหมายหลุดกลางคัน (ตาย/ออกเกม/ชังก์หลุด) จะข้ามเงียบ ๆ ไม่โยน error ใส่สกิล
 *
 * เขียนสำหรับ @minecraft/server 2.x  (isValid เป็น property ไม่ใช่ฟังก์ชัน)
 */

const NOT_A_TARGET = new Set([
    "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:snowball", "minecraft:egg",
    "minecraft:fireball", "minecraft:small_fireball", "minecraft:thrown_trident", "minecraft:armor_stand",
    "minecraft:painting", "minecraft:item_frame", "minecraft:boat", "minecraft:chest_boat", "minecraft:minecart",
    "minecraft:tnt", "minecraft:leash_knot", "minecraft:fishing_hook", "minecraft:lightning_bolt",
    "minecraft:area_effect_cloud", "minecraft:eye_of_ender_signal", "minecraft:ender_pearl",
    "minecraft:splash_potion", "minecraft:lingering_potion", "minecraft:wind_charge_projectile",
]);

/** เอนทิตี้ที่สกิลเรียกออกมาเอง (ลูกน้อง) ติด tag นี้ — ไม่นับเป็นศัตรูของคนเรียก */
export const SUMMON_TAG = "gen_summon";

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
    flat(a) {
        const len = Math.hypot(a.x, a.z) || 1;
        return { x: a.x / len, y: 0, z: a.z / len };
    },
    copy: (a) => ({ x: a.x, y: a.y, z: a.z }),
};

export function alive(entity) {
    try {
        return !!entity && entity.isValid === true;
    } catch {
        return false;
    }
}

/* ------------------------------------------------------------------ */
/* หาเป้าหมาย                                                          */
/* ------------------------------------------------------------------ */

export function isTargetable(entity, caster, hitPlayers = true) {
    if (!alive(entity)) return false;
    if (caster && entity.id === caster.id) return false;
    const type = entity.typeId ?? "";
    if (NOT_A_TARGET.has(type)) return false;
    if (type === "minecraft:player" && !hitPlayers) return false;
    try {
        if (entity.hasTag?.(SUMMON_TAG) && caster && entity.hasTag?.(`gen_owner_${caster.id}`)) return false;
    } catch { }
    return true;
}

export function enemiesAround(caster, center, radius, hitPlayers = true, limit = 64) {
    try {
        return caster.dimension
            .getEntities({ location: center, maxDistance: radius })
            .filter((e) => isTargetable(e, caster, hitPlayers))
            .slice(0, limit);
    } catch {
        return [];
    }
}

export function playersAround(caster, center, radius) {
    try {
        return caster.dimension.getEntities({ type: "minecraft:player", location: center, maxDistance: radius }).filter(alive);
    } catch {
        return caster ? [caster] : [];
    }
}

/** ตัวแรกที่เล็งอยู่ในระยะ */
export function lookEntity(player, range = 16, hitPlayers = true) {
    try {
        for (const hit of player.getEntitiesFromViewDirection({ maxDistance: range })) {
            if (isTargetable(hit.entity, player, hitPlayers)) return hit.entity;
        }
    } catch { }
    return undefined;
}

/** จุดที่เล็งอยู่ — โดนเอนทิตี้ก่อน ไม่งั้นบล็อก ไม่งั้นลอยกลางอากาศสุดระยะ */
export function lookPoint(player, range = 16) {
    const target = lookEntity(player, range);
    if (target) return vec.copy(target.location);
    try {
        const hit = player.getBlockFromViewDirection({ maxDistance: range });
        if (hit?.block) {
            const l = hit.block.location;
            return { x: l.x + 0.5, y: l.y + 1, z: l.z + 0.5 };
        }
    } catch { }
    const eyes = player.getHeadLocation();
    return vec.add(eyes, vec.scale(vec.normalize(player.getViewDirection()), range));
}

/* ------------------------------------------------------------------ */
/* ดาเมจ / ฮีล / บัฟ                                                   */
/* ------------------------------------------------------------------ */

export function damageCause(name) {
    return EntityDamageCause?.[name] ?? EntityDamageCause?.entityAttack ?? "entityAttack";
}

export function hit(target, amount, caster, cause = "entityAttack") {
    if (!alive(target) || !(amount > 0)) return;
    try {
        target.applyDamage(amount, { cause: damageCause(cause), damagingEntity: alive(caster) ? caster : undefined });
    } catch {
        try {
            target.applyDamage(amount);
        } catch { }
    }
}

const dots = new Map();

/** ดาเมจต่อเนื่อง — โดนซ้ำจะต่ออายุ ไม่ซ้อนสองกอง */
export function applyDot(caster, target, perSecond, seconds, cause = "magic") {
    if (!alive(target)) return;
    dots.set(target.id, { target, caster, dps: perSecond, cause, expires: system.currentTick + Math.round(seconds * 20) });
}

system.runInterval(() => {
    for (const [id, dot] of dots) {
        if (system.currentTick >= dot.expires || !alive(dot.target)) {
            dots.delete(id);
            continue;
        }
        hit(dot.target, dot.dps, dot.caster, dot.cause);
    }
}, 20);

export function heal(entity, amount) {
    if (!alive(entity) || !(amount > 0)) return 0;
    try {
        const hp = entity.getComponent("minecraft:health");
        if (!hp) return 0;
        const before = hp.currentValue;
        hp.setCurrentValue(Math.min(hp.effectiveMax ?? before, before + amount));
        return hp.currentValue - before;
    } catch {
        return 0;
    }
}

/** เลือดเหลือกี่เปอร์เซ็นต์ (0-100) */
export function hpPercent(entity) {
    try {
        const hp = entity.getComponent("minecraft:health");
        return hp ? (hp.currentValue / (hp.effectiveMax || 20)) * 100 : 100;
    } catch {
        return 100;
    }
}

/** ให้ไอเทม — กระเป๋าเต็มแล้วตกที่เท้า */
export function giveItem(player, id, count = 1) {
    if (!alive(player) || typeof id !== "string" || !id) return;
    const typeId = id.includes(":") ? id : `minecraft:${id}`;
    try {
        const stack = new ItemStack(typeId, Math.max(1, Math.min(64, Math.round(count))));
        const inv = player.getComponent("minecraft:inventory")?.container;
        const left = inv ? inv.addItem(stack) : stack;
        if (left) player.dimension.spawnItem(left, player.location);
    } catch (err) {
        console.warn(`[Gen] give ${typeId} failed: ${err}`);
    }
}

export function effect(entity, id, seconds, level = 1, showParticles = false) {
    if (!alive(entity)) return;
    try {
        entity.addEffect(id, Math.max(1, Math.round(seconds * 20)), {
            amplifier: Math.max(0, Math.min(255, Math.round(level) - 1)),
            showParticles,
        });
    } catch { }
}

/** โล่ (absorption) — 1 ระดับ = 4 หน่วยเลือด */
export function shield(entity, amount, seconds) {
    if (!alive(entity) || !(amount > 0)) return;
    effect(entity, "absorption", seconds, Math.max(1, Math.min(10, Math.ceil(amount / 4))));
}

/** ผลัก — ผู้เล่นใช้ applyKnockback, มอบใช้ applyImpulse */
export function push(entity, dir, strength, up = 0.3) {
    if (!alive(entity)) return;
    const flat = vec.flat(dir);
    try {
        if (entity.typeId === "minecraft:player") {
            try {
                entity.applyKnockback({ x: flat.x * strength, z: flat.z * strength }, up);
            } catch {
                entity.applyKnockback(flat.x, flat.z, strength, up);
            }
        } else {
            entity.applyImpulse({ x: flat.x * strength * 0.5, y: up, z: flat.z * strength * 0.5 });
        }
    } catch { }
}

export function setFire(entity, seconds) {
    if (!alive(entity)) return;
    try {
        entity.setOnFire(Math.max(1, Math.round(seconds)), true);
    } catch { }
}

/* ------------------------------------------------------------------ */
/* ภาพ / เสียง / จอ                                                    */
/* ------------------------------------------------------------------ */

export function directionVars(dir, map) {
    try {
        const vars = map ?? new MolangVariableMap();
        vars.setFloat("dir_x", dir.x);
        vars.setFloat("dir_y", dir.y);
        vars.setFloat("dir_z", dir.z);
        vars.setFloat("yaw", (Math.atan2(-dir.x, dir.z) * 180) / Math.PI);
        return vars;
    } catch {
        return undefined;
    }
}

export function particle(dimension, id, location, molang) {
    try {
        dimension.spawnParticle(id, location, molang);
    } catch { }
}

export function particleLine(dimension, id, from, to, step = 0.6) {
    const delta = vec.sub(to, from);
    const dist = vec.length(delta);
    const dir = vec.normalize(delta);
    for (let d = 0; d < dist && d < 64; d += step) particle(dimension, id, vec.add(from, vec.scale(dir, d)));
}

export function particleRing(dimension, id, center, radius, points = 16) {
    for (let i = 0; i < points; i++) {
        const a = (Math.PI * 2 * i) / points;
        particle(dimension, id, { x: center.x + Math.cos(a) * radius, y: center.y + 0.2, z: center.z + Math.sin(a) * radius });
    }
}

export function particleSphere(dimension, id, center, radius, points = 24) {
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < points; i++) {
        const y = 1 - (i / Math.max(1, points - 1)) * 2;
        const r = Math.sqrt(1 - y * y);
        const t = golden * i;
        particle(dimension, id, { x: center.x + Math.cos(t) * r * radius, y: center.y + y * radius, z: center.z + Math.sin(t) * r * radius });
    }
}

export function particleSpiral(dimension, id, center, radius, height = 2.5, points = 24) {
    for (let i = 0; i < points; i++) {
        const a = (Math.PI * 4 * i) / points;
        particle(dimension, id, { x: center.x + Math.cos(a) * radius, y: center.y + (height * i) / points, z: center.z + Math.sin(a) * radius });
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
        player.onScreenDisplay.setTitle(text, { subtitle, fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
    } catch { }
}

export function command(entity, cmd) {
    if (!alive(entity)) return;
    try {
        entity.runCommand(cmd);
    } catch (err) {
        console.warn(`[Gen] command failed: ${cmd} :: ${err}`);
    }
}

export function shake(player, intensity, seconds) {
    if (player?.typeId !== "minecraft:player") return;
    command(player, `camerashake add @s ${intensity} ${seconds} positional`);
}

export function playAnimation(entity, name, blendOut = 0.2) {
    if (!alive(entity)) return;
    try {
        entity.playAnimation(name, { blendOutTime: blendOut });
    } catch {
        command(entity, `playanimation @s ${name} default ${blendOut}`);
    }
}

/* ------------------------------------------------------------------ */
/* ยิงตามทิศที่เล็ง                                                     */
/* ------------------------------------------------------------------ */

function withinHitBox(position, target, radius, height = 1.9) {
    const foot = target.location;
    if (Math.hypot(position.x - foot.x, position.z - foot.z) > radius) return false;
    const dy = position.y - foot.y;
    return dy >= -radius && dy <= height + radius;
}

const PASSABLE = /grass|fern|flower|sapling|vine|leaf_litter|seagrass|kelp|coral_fan|torch|button|lever|rail|sign|banner|carpet|snow_layer|web|sugar_cane|bamboo|crop|wheat|carrot|potato|beetroot|nether_wart|mushroom|bush|azalea|moss_carpet|pink_petals|hanging_roots|sculk_vein|lily_pad|pressure_plate|tripwire|string|redstone|candle|end_rod|chain|ladder|scaffolding/;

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
 * ยิงของออกไปตามทิศที่หันจริง (เงย/ก้มก็ไปทางนั้น)
 * pierce = ทะลุโดนหลายตัว · steer = เลี้ยวตามสายตาระหว่างลอย (0-1)
 */
export function shootProjectile(player, options = {}) {
    const {
        speed = 1.2, maxDistance = 16, radius = 1.3, trail, pierce = false, steer = 0,
        hitPlayers = true, gravity = 0, onHit, onEnd,
    } = options;
    if (!alive(player)) return;

    const dimension = player.dimension;
    let dir = vec.normalize(player.getViewDirection());
    const molang = directionVars(dir);
    const alreadyHit = new Set();
    const substeps = 3;
    const stepLength = Math.max(0.05, speed) / substeps;
    let position = vec.add(player.getHeadLocation(), vec.scale(dir, 0.8));
    let travelled = 0.8;
    let done = false;
    let handle;

    if (trail) particle(dimension, trail, position, molang);

    const finish = () => {
        if (done) return;
        done = true;
        if (handle !== undefined) system.clearRun(handle);
        try {
            onEnd?.(position);
        } catch (err) {
            console.warn(`[Gen] projectile end error: ${err}`);
        }
    };

    handle = system.runInterval(() => {
        if (!alive(player)) return finish();
        if (steer > 0) {
            const want = vec.normalize(player.getViewDirection());
            dir = vec.normalize(vec.add(dir, vec.scale(vec.sub(want, dir), steer)));
            directionVars(dir, molang);
        }
        for (let i = 0; i < substeps; i++) {
            if (gravity) dir = vec.normalize({ x: dir.x, y: dir.y - gravity / substeps, z: dir.z });
            travelled += stepLength;
            position = vec.add(position, vec.scale(dir, stepLength));
            if (travelled > maxDistance || isBlocked(dimension, position)) return finish();
            let targets = [];
            try {
                targets = dimension.getEntities({ location: position, maxDistance: radius + 2 });
            } catch { }
            for (const target of targets) {
                if (!isTargetable(target, player, hitPlayers) || alreadyHit.has(target.id)) continue;
                if (!withinHitBox(position, target, radius)) continue;
                alreadyHit.add(target.id);
                try {
                    onHit?.(target, vec.copy(position));
                } catch (err) {
                    console.warn(`[Gen] projectile hit error: ${err}`);
                }
                if (!pierce) return finish();
            }
        }
        if (trail) particle(dimension, trail, position, molang);
    }, 1);
    return handle;
}

/** ลำแสงทันที — ทุกตัวที่อยู่ตามแนวสายตา */
export function beamTargets(player, range = 12, radius = 1.2, hitPlayers = true) {
    const eyes = player.getHeadLocation();
    const dir = vec.normalize(player.getViewDirection());
    const found = [];
    for (const e of enemiesAround(player, vec.add(eyes, vec.scale(dir, range / 2)), range / 2 + radius + 1, hitPlayers)) {
        const rel = vec.sub({ x: e.location.x, y: e.location.y + 0.9, z: e.location.z }, eyes);
        const along = rel.x * dir.x + rel.y * dir.y + rel.z * dir.z;
        if (along < 0 || along > range) continue;
        const closest = vec.add(eyes, vec.scale(dir, along));
        const off = vec.length(vec.sub(vec.add(eyes, rel), closest));
        if (off <= radius + 0.6) found.push(e);
    }
    return found;
}

/* ------------------------------------------------------------------ */
/* เคลื่อนที่                                                          */
/* ------------------------------------------------------------------ */

export function dash(player, strength = 2, up = 0.2) {
    if (!alive(player)) return;
    push(player, player.getViewDirection(), strength, up);
}

/** วาร์ปไปข้างหน้า หยุดก่อนชนกำแพง */
export function blink(player, distance = 8) {
    if (!alive(player)) return;
    const dim = player.dimension;
    const dir = vec.normalize(player.getViewDirection());
    let best = player.location;
    for (let d = 1; d <= distance; d += 0.5) {
        const p = vec.add(player.location, vec.scale({ x: dir.x, y: Math.max(dir.y, -0.2), z: dir.z }, d));
        const feet = { x: p.x, y: p.y + 0.1, z: p.z };
        const head = { x: p.x, y: p.y + 1.6, z: p.z };
        if (isBlocked(dim, feet) || isBlocked(dim, head)) break;
        best = p;
    }
    try {
        player.teleport(best, { keepVelocity: false, checkForBlocks: false });
    } catch { }
}

/* ------------------------------------------------------------------ */
/* จับเวลา                                                             */
/* ------------------------------------------------------------------ */

/** ทำซ้ำ times รอบ ทุก intervalTicks — fn คืน false = หยุดทั้งชุดทันที */
export function repeat(intervalTicks, times, fn) {
    let round = 0;
    const handle = system.runInterval(() => {
        if (round >= times) {
            system.clearRun(handle);
            return;
        }
        const index = round++;
        try {
            if (fn(index) === false) system.clearRun(handle);
        } catch (err) {
            console.warn(`[Gen] repeat error: ${err}`);
        }
    }, Math.max(1, intervalTicks));
    return handle;
}

export function delay(ticks, fn) {
    return system.runTimeout(() => {
        try {
            fn();
        } catch (err) {
            console.warn(`[Gen] delay error: ${err}`);
        }
    }, Math.max(1, ticks));
}

export function mainHandItem(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    } catch {
        return undefined;
    }
}

export function equipment(player, slot) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(slot);
    } catch {
        return undefined;
    }
}

const ALL_SLOTS = [EquipmentSlot.Mainhand, EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand];

/** ลดความทนทานของไอเทม typeId ที่ถือ/ใส่อยู่ — ครบแล้วพังหายพร้อมเสียง (ไอเทมที่ไม่มี durability ไม่เป็นไร) */
export function damageItem(player, typeId, amount = 1) {
    const eq = player?.getComponent?.("minecraft:equippable");
    if (!eq) return;
    for (const slot of ALL_SLOTS) {
        let item;
        try {
            item = eq.getEquipment(slot);
        } catch {
            continue;
        }
        if (item?.typeId !== typeId) continue;
        try {
            const dur = item.getComponent("minecraft:durability");
            if (!dur) return;
            const next = dur.damage + Math.max(1, Math.round(amount));
            if (next >= dur.maxDurability) {
                eq.setEquipment(slot, undefined);
                sound(player.dimension, "random.break", player.location);
            } else {
                dur.damage = next;
                eq.setEquipment(slot, item);
            }
        } catch (err) {
            console.warn(`[Gen] durability ${typeId}: ${err}`);
        }
        return;
    }
}

/** ยังถือ (มือหลัก) หรือใส่ไอเทมนี้อยู่ไหม */
export function hasEquipped(player, typeId) {
    return ALL_SLOTS.some((slot) => equipment(player, slot)?.typeId === typeId);
}

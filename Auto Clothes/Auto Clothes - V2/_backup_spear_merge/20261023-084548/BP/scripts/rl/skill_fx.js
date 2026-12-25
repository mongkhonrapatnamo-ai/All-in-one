import { system, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import * as mc from "@minecraft/server";

/**
 * เครื่องมือกลางของระบบสกิล - ดาเมจ / ฮีล / พาทติเคิล / เสียง / หมอก / ล็อกตัว
 *
 * ทุกฟังก์ชันกันพังไว้หมดแล้ว ถ้าเป้าหมายหลุดไปกลางคัน (ตาย, ออกจากเกม, ชังก์หลุด)
 * จะเงียบ ๆ ข้ามไป ไม่โยน error ใส่สกิลที่กำลังทำงานอยู่
 */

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
/* หาเป้าหมาย                                                          */
/* ------------------------------------------------------------------ */

/** ตัวนี้ยิงได้ไหม */
export function isTargetable(entity, caster, hitPlayers = true) {
    if (!entity?.isValid) return false;
    if (entity.id === caster.id) return false;
    if (NOT_A_TARGET.has(entity.typeId)) return false;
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

/** ตัวที่กำลังเล็งอยู่ - ใช้กับสกิลที่เลือกเป้าทีละคน */
export function entityInView(player, maxDistance = 20) {
    try {
        const hits = player.getEntitiesFromViewDirection({ maxDistance });
        for (const hit of hits) {
            const entity = hit.entity;
            if (entity?.isValid && entity.id !== player.id) return entity;
        }
    } catch { }
    return undefined;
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

/** เอาเอฟเฟกต์ออก */
export function clearEffect(entity, id) {
    if (!entity?.isValid) return;
    try {
        entity.removeEffect(id);
    } catch { }
}

/** โล่ยังติดอยู่ไหม - ใช้เช็คว่าตราบนหัวควรอยู่ต่อหรือยัง */
export function hasEffect(entity, id) {
    if (!entity?.isValid) return false;
    try {
        return entity.getEffect(id) !== undefined;
    } catch {
        return false;
    }
}

/* ------------------------------------------------------------------ */
/* ล็อกตัวไม่ให้ขยับ                                                   */
/* ------------------------------------------------------------------ */

/**
 * ล็อกการเคลื่อนที่ของผู้เล่น
 * เวอร์ชันที่ไม่มี inputPermissions จะตกไปใช้ slowness แรง ๆ แทน
 */
export function lockMovement(player, locked) {
    if (player?.typeId !== "minecraft:player" || !player.isValid) return false;
    const categories = mc.InputPermissionCategory;
    if (!categories?.Movement) return false;
    try {
        player.inputPermissions.setPermissionCategory(categories.Movement, !locked);
        try {
            if (categories.Jump) player.inputPermissions.setPermissionCategory(categories.Jump, !locked);
        } catch { }
        return true;
    } catch {
        return false;
    }
}

/** ตรึงม็อบไว้กับที่ - เรียกซ้ำทุก tick ระหว่างที่ยังถูกล็อก */
export function pinEntity(entity, location) {
    if (!entity?.isValid) return;
    try {
        entity.teleport(location, { keepVelocity: false });
    } catch {
        try {
            entity.teleport(location);
        } catch { }
    }
}

/* ------------------------------------------------------------------ */
/* ภาพ / เสียง / จอ                                                    */
/* ------------------------------------------------------------------ */

export function particle(dimension, id, location, molang) {
    try {
        dimension.spawnParticle(id, location, molang);
    } catch { }
}

export function sound(dimension, id, location, options = {}) {
    try {
        dimension.playSound(id, location, options);
    } catch { }
}

export function actionBar(player, text) {
    if (player?.typeId !== "minecraft:player") return;
    try {
        player.onScreenDisplay.setActionBar(text);
    } catch { }
}

export function title(player, text, subtitle) {
    if (player?.typeId !== "minecraft:player") return;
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
            console.warn(`[Ryuzaki] repeat error: ${err}`);
        }
    }, intervalTicks);
    return handle;
}

export function delay(ticks, fn) {
    return system.runTimeout(() => {
        try {
            fn();
        } catch (err) {
            console.warn(`[Ryuzaki] delay error: ${err}`);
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

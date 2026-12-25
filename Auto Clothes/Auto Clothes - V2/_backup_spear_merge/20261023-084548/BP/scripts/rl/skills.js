import { system, world } from "@minecraft/server";

import {
    actionBar,
    clearEffect,
    effect,
    enemiesAround,
    entityInView,
    hasEffect,
    heal,
    lockMovement,
    particle,
    pinEntity,
    playersAround,
    popFog,
    pushFog,
    repeat,
    shake,
    shield,
    sound,
    title,
} from "./skill_fx";

/**
 * ทะเบียนตัวละคร + สกิล - ริวซากิ ลูนาเรีย 「ไฟฟ้าสถิต」
 *
 * ตัวละครมาจากของที่ใส่อยู่ในตู้เสื้อผ้า (หมวด head ใน cosmetics.js)
 * ใส่หัวริวซากิ = ได้สกิลชุดนี้ ถอดหัว สกิลก็หายไปด้วย
 *
 * ตัวเลขทั้งหมด (ฮีล / คูลดาวน์ / ระยะ / เวลา) แก้ได้ตรง ๆ ที่ก้อน RYU ข้างล่างนี้ไฟล์เดียว
 */

/** ใส่อะไร = ตัวละครไหน (ตรงกับค่า rl:model_N และ mark_variant) */
export const KEY_RYUZAKI = 1;

/** ที่เก็บของที่ใส่อยู่ - ต้องตรงกับ prop ของหมวด head ใน cosmetics.js */
export const MODEL_PROP = "rl:head";

const RYU = {
    /* สกิล 1 - ไฟฟ้าสถิตฟื้นร่าง */
    surgeHeal: 100,
    surgeSeconds: 25,
    surgeSpeed: 1,              // ระดับบัฟวิ่งเร็ว (0 = ระดับ 1)
    surgeStrength: 1,           // ระดับบัฟตีแรง
    surgeCooldownAfter: 10,     // คูลดาวน์นับหลังบัฟหมด

    /* สกิล 2 - ตราดาวเสาร์ */
    markHeal: 60,
    markShield: 20,             // หน่วยโล่ (4 หน่วย = absorption 1 ระดับ)
    markSeconds: 20,
    markRange: 20,              // เล็งได้ไกลแค่ไหน
    markCooldown: 15,

    /* สกิล 3 - กรงไฟฟ้า */
    cageRadius: 6,
    cageHealPerSecond: 5,
    cageSeconds: 25,
    cageCooldownAfter: 20,      // คูลดาวน์นับหลังวงหมด

    /* อัลติ - จงสงบ */
    ultiRange: 30,
    ultiStunSeconds: 10,
    ultiBlackoutSeconds: 2,     // จอมืดกี่วินาทีก่อนปล่อย
    ultiCooldown: 90,
};

/**
 * พ่น shadow:volt_heal ทุกกี่ tick
 *
 * ต้องเท่ากับ active_time ของ emitter ใน RP/particles/volt_heal.particle.json (0.3 วิ = 6 tick)
 * พ่นถี่แบบนี้ประกายถึงจะลอยขึ้นต่อเนื่องจนหมดเวลาสกิล ไม่ขาดเป็นช่วง ๆ
 * และเพราะ spawnParticle ปักอยู่กับที่ ต้องพ่นใหม่เรื่อย ๆ ประกายถึงจะเกาะตัวคนไปด้วย
 */
const VOLT_TICKS = 6;

/* ================================================================== */
/* สกิล 1 - ไฟฟ้าสถิตฟื้นร่าง                                          */
/* ================================================================== */

function voltSurge(player) {
    const dim = player.dimension;

    sound(dim, "rl.skill.volt", player.location, { volume: 1.2 });
    particle(dim, "shadow:nova_bolts", player.location);

    heal(player, RYU.surgeHeal);
    effect(player, "speed", RYU.surgeSeconds, RYU.surgeSpeed, true);
    effect(player, "strength", RYU.surgeSeconds, RYU.surgeStrength, true);

    // สายฟ้าเกาะตัวตลอดเวลาที่บัฟอยู่ - พ่นที่ตำแหน่งปัจจุบัน เดินไปไหนก็ตามไป
    repeat(VOLT_TICKS, Math.ceil((RYU.surgeSeconds * 20) / VOLT_TICKS), () => {
        if (!player.isValid) return;
        particle(dim, "shadow:volt_heal", player.location);
    });
}

/* ================================================================== */
/* สกิล 2 - ตราดาวเสาร์                                                */
/* ================================================================== */

function saturnMark(player) {
    const dim = player.dimension;

    // เล็งใส่ใครก็คนนั้น ไม่ได้เล็งใครก็ลงที่ตัวเอง
    const target = entityInView(player, RYU.markRange) ?? player;
    const name = target.id === player.id ? "ตัวเอง" : (target.nameTag || target.typeId.replace("minecraft:", ""));

    sound(dim, "rl.skill.mark", target.location, { volume: 1.1 });
    particle(dim, "shadow:mark_apply", target.location);

    heal(target, RYU.markHeal);
    shield(target, RYU.markShield, RYU.markSeconds);
    actionBar(player, `§e§lมอบตราดาวเสาร์ให้ §f§l${name}`);
    if (target.id !== player.id) actionBar(target, "§e§lได้รับโล่ดาวเสาร์");

    // ตราลอยบนหัว - ตามตัวไปเรื่อย ๆ หายเมื่อโล่หมด
    const rounds = Math.ceil((RYU.markSeconds * 20) / 5);
    let round = 0;
    let where = { ...target.location };

    const handle = system.runInterval(() => {
        const alive = target?.isValid;
        if (alive) where = { ...target.location };

        if (!alive || !hasEffect(target, "absorption") || round++ >= rounds) {
            system.clearRun(handle);
            particle(dim, "shadow:mark_expire", where);
            return;
        }
        particle(dim, "shadow:mark_saturn_follow", where);
    }, 5);
}

/* ================================================================== */
/* สกิล 3 - กรงไฟฟ้า                                                   */
/* ================================================================== */

function voltCage(player) {
    const dim = player.dimension;
    const center = { ...player.location };

    sound(dim, "rl.skill.cage", center, { volume: 1.3 });

    // วงกรงหนึ่งรอบอยู่ได้ 10 วิ - ต่ออายุไปจนครบเวลาสกิล
    const raiseCage = () => {
        particle(dim, "shadow:cage_ground", center);
        particle(dim, "shadow:cage_crown", center);
        particle(dim, "shadow:cage_arc", center);
    };
    raiseCage();
    const refreshes = Math.ceil(RYU.cageSeconds / 10) - 1;
    if (refreshes > 0) repeat(200, refreshes, raiseCage);

    // ฮีลทุกคนที่ยืนอยู่ในวง วินาทีละครั้ง
    repeat(20, RYU.cageSeconds, () => {
        if (!player.isValid) return;
        for (const ally of playersAround(player, center, RYU.cageRadius)) {
            heal(ally, RYU.cageHealPerSecond);
        }
    });

    // ประกายไฟฟ้าเกาะตัวคนในวง - พ่นถี่กว่าจังหวะฮีล จะได้ลอยขึ้นต่อเนื่องจนหมดเวลา
    repeat(VOLT_TICKS, Math.ceil((RYU.cageSeconds * 20) / VOLT_TICKS), () => {
        if (!player.isValid) return;
        for (const ally of playersAround(player, center, RYU.cageRadius)) {
            particle(dim, "shadow:volt_heal", ally.location);
        }
    });
}

/* ================================================================== */
/* อัลติ - จงสงบ                                                       */
/* ================================================================== */

/** ใครโดนล็อกอยู่บ้าง - เผื่อออกจากเกมกลางคันจะได้ปลดคืนให้ */
const stunned = new Map();   // entityId -> { entity, anchor, locked }

function releaseStun(entry) {
    if (!entry) return;
    const { entity, locked } = entry;
    stunned.delete(entity?.id);
    if (!entity?.isValid) return;
    if (locked) lockMovement(entity, false);
    clearEffect(entity, "slowness");
    clearEffect(entity, "weakness");
    clearEffect(entity, "blindness");
    popFog(entity, "rl_stun");
    actionBar(entity, "");
}

function calmNova(player) {
    const dim = player.dimension;
    const center = { ...player.location };

    sound(dim, "rl.skill.nova", center, { volume: 1.6 });
    particle(dim, "shadow:nova_ground", center);
    particle(dim, "shadow:nova_wave", center);
    particle(dim, "shadow:nova_bolts", center);
    particle(dim, "shadow:nova_arcs", center);
    shake(player, 0.45, 1.5);

    const victims = enemiesAround(player, center, RYU.ultiRange);
    if (victims.length === 0) {
        actionBar(player, "§e§lจงสงบ §7ไม่มีใครอยู่ในระยะ");
        return;
    }

    const held = [];
    for (const victim of victims) {
        particle(dim, "shadow:brand_ring", victim.location);
        particle(dim, "shadow:brand_scan", victim.location);
        particle(dim, "shadow:brand_motes", victim.location);

        const entry = {
            entity: victim,
            anchor: { ...victim.location },
            locked: lockMovement(victim, true),
        };
        effect(victim, "slowness", RYU.ultiStunSeconds, 255);
        effect(victim, "weakness", RYU.ultiStunSeconds, 255);
        title(victim, "§e§lจงสงบ", "§e§lสถานะ: ถูกช็อด");

        stunned.set(victim.id, entry);
        held.push(entry);
    }

    actionBar(player, `§e§lจงสงบ §7§lตรึงไว้ ${held.length} ตัว`);

    const stunTicks = RYU.ultiStunSeconds * 20;
    const blackoutAt = stunTicks - RYU.ultiBlackoutSeconds * 20;
    let tick = 0;

    const handle = system.runInterval(() => {
        tick++;

        for (const entry of held) {
            const victim = entry.entity;
            if (!victim?.isValid) continue;
            // ล็อกปุ่มเดินไม่ได้ (ม็อบ หรือเวอร์ชันที่ไม่รองรับ) ก็ตรึงไว้กับที่แทน
            if (!entry.locked) pinEntity(victim, entry.anchor);
            if (tick % 10 === 0) actionBar(victim, "§e§lถูกช็อด");
        }

        if (tick === blackoutAt) {
            for (const entry of held) {
                if (!entry.entity?.isValid) continue;
                effect(entry.entity, "blindness", RYU.ultiBlackoutSeconds + 0.5, 0);
                pushFog(entry.entity, "rl:stun_fog", "rl_stun");
            }
        }

        if (tick >= stunTicks) {
            system.clearRun(handle);
            for (const entry of held) releaseStun(entry);
        }
    }, 1);
}

/* ออกจากเกมกลางคัน / เกิดใหม่ - ปลดล็อกคืนให้ ไม่ให้ค้างเดินไม่ได้ */
world.afterEvents.playerSpawn.subscribe((e) => {
    const entry = stunned.get(e.player?.id);
    if (entry) releaseStun(entry);
    else if (e.player?.isValid) lockMovement(e.player, false);
});

world.afterEvents.playerLeave.subscribe((e) => {
    stunned.delete(e.playerId);
});

/* ================================================================== */
/* ทะเบียน                                                             */
/* ================================================================== */

export const CHARACTERS = [
    {
        id: "ryuzaki",
        key: KEY_RYUZAKI,
        item: "mb:ryuzaki_lunaria",
        name: "ริวซากิ ลูนาเรีย",
        subtitle: "「ไฟฟ้าสถิต」แสงจันทร์ต้องประจุ",
        modelLabel: "หัวริวซากิ ลูนาเรีย",
        color: "§e",
        icon: "textures/items/ryuzaki_lunaria",
        skills: [
            {
                id: "ryu_surge",
                name: "Static Surge",
                thai: "ไฟฟ้าสถิตฟื้นร่าง",
                color: "§e",
                cooldown: RYU.surgeSeconds + RYU.surgeCooldownAfter,
                lore: [
                    `ฟื้น HP ตัวเอง ${RYU.surgeHeal} หน่วย`,
                    `วิ่งเร็ว + ตีแรง นาน ${RYU.surgeSeconds} วิ`,
                    "สายฟ้าวิ่งรอบตัวตลอดเวลาที่บัฟอยู่",
                    `คูลดาวน์ ${RYU.surgeCooldownAfter} วิ หลังบัฟหมด`,
                ],
                cast: voltSurge,
            },
            {
                id: "ryu_mark",
                name: "Saturn Mark",
                thai: "ตราดาวเสาร์",
                color: "§b",
                cooldown: RYU.markCooldown,
                lore: [
                    `ฟื้น HP คนที่เล็งอยู่ ${RYU.markHeal} หน่วย`,
                    `ติดโล่ ${RYU.markShield} หน่วย นาน ${RYU.markSeconds} วิ`,
                    "มีตราดาวเสาร์ลอยบนหัว หายเมื่อโล่หมด",
                    `เล็งได้ไกล ${RYU.markRange} บล็อก ไม่ได้เล็งใครจะลงที่ตัวเอง`,
                ],
                cast: saturnMark,
            },
            {
                id: "ryu_cage",
                name: "Volt Cage",
                thai: "กรงไฟฟ้า",
                color: "§a",
                cooldown: RYU.cageSeconds + RYU.cageCooldownAfter,
                lore: [
                    `ฮีลทุกคนในวงรัศมี ${RYU.cageRadius} บล็อก`,
                    `${RYU.cageHealPerSecond} HP/วิ นาน ${RYU.cageSeconds} วิ (รวม ${RYU.cageHealPerSecond * RYU.cageSeconds})`,
                    "คนในวงมีประกายไฟฟ้า + มีกรงไฟฟ้าล้อมรอบ",
                    `คูลดาวน์ ${RYU.cageCooldownAfter} วิ หลังวงหมด`,
                ],
                cast: voltCage,
            },
            {
                id: "ryu_nova",
                name: "Be Still",
                thai: "จงสงบ (อัลติ)",
                color: "§6",
                cooldown: RYU.ultiCooldown,
                ultimate: true,
                lore: [
                    `ระยะ ${RYU.ultiRange} บล็อก`,
                    `ทุกตัวในระยะขยับไม่ได้ ${RYU.ultiStunSeconds} วิ`,
                    `ก่อนหลุด จอจะมืด ${RYU.ultiBlackoutSeconds} วิ`,
                    "คนโดนมีประกายไฟฟ้า + ขึ้นสถานะ ถูกช็อด",
                ],
                cast: calmNova,
            },
        ],
    },
];

export const CHARACTER_BY_KEY = new Map(CHARACTERS.map((c) => [c.key, c]));
export const CHARACTER_BY_ITEM = new Map(CHARACTERS.map((c) => [c.item, c]));
export const CHARACTER_ITEMS = CHARACTERS.map((c) => c.item);

/** ของที่ใส่อยู่จากตู้เสื้อผ้าของแอดออนนี้ */
export function wornKey(player) {
    try {
        const raw = player.getDynamicProperty(MODEL_PROP);
        return Number.isInteger(raw) ? raw : 0;
    } catch {
        return 0;
    }
}

/**
 * ของที่ใส่อยู่ตามที่ตัวผู้เล่นบอก (mark_variant)
 * เผื่อมีแอดออนตู้เสื้อผ้าตัวอื่นใช้ค่านี้อยู่ - อ่านจากตัวผู้เล่นตรง ๆ ไม่ต้องพึ่งโค้ดแพ็กนั้น
 */
export function modelKey(player) {
    try {
        const value = player.getComponent("minecraft:mark_variant")?.value;
        return Number.isInteger(value) ? value : 0;
    } catch {
        return 0;
    }
}

/** ตัวละครที่ใช้อยู่ตอนนี้ - ดูจากของที่ใส่ ถ้าไม่มีก็ดูจาก mark_variant ที่ตัว */
export function characterOf(player) {
    return CHARACTER_BY_KEY.get(wornKey(player)) ?? CHARACTER_BY_KEY.get(modelKey(player));
}

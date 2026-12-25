import { EntityDamageCause } from "@minecraft/server";

import {
    actionBar,
    applyDot,
    delay,
    effect,
    enemiesAround,
    heal,
    hit,
    particle,
    particleRing,
    playersAround,
    popFog,
    pullToward,
    pushFog,
    repeat,
    shake,
    shield,
    shootProjectile,
    sound,
    title,
} from "./skill_fx";

/**
 * ทะเบียนตัวละคร + สกิล
 *
 * ตัวละครมาจากโมเดลที่ใส่อยู่ในตู้เสื้อผ้า (หมวด model ใน cosmetics.js)
 * ใส่โมเดลไหน ได้สกิลชุดนั้น ถอดโมเดล สกิลก็หายไปด้วย
 * ถ้าเปิดแอดออนตู้เสื้อผ้าตัวอื่นที่ใช้ mark_variant อยู่แล้ว ก็วิ่งตามอันนั้นให้ด้วย
 *
 * ตัวเลขทั้งหมด (ดาเมจ / คูลดาวน์ / ระยะ) แก้ได้ตรง ๆ ในไฟล์นี้ไฟล์เดียว
 */

/** โมเดลไหน = ตัวละครไหน (ตรงกับค่า mb:model_N และ mark_variant) */
export const KEY_RANKA = 1;
export const KEY_YANYU = 2;
export const KEY_RAVELLA = 3;

/** ที่เก็บโมเดลที่ใส่อยู่ - ต้องตรงกับ prop ของหมวด model ใน cosmetics.js */
export const MODEL_PROP = "mb:model";

/* ================================================================== */
/* รันกะ คุโรสึกิ - 「BLACK INK」                                       */
/* ================================================================== */

const RANKA = {
    regenHeal: 30,
    regenSeconds: 3,
    tentacleRange: 16,
    tentacleSpeed: 0.45,   // ลอยช้า ๆ ประมาณ 9 บล็อก/วินาที
    tentacleRadius: 1.8,   // รัศมีที่กวาดโดน - ทะลุไปเรื่อย โดนได้หลายตัว
    tentacleHit: 30,
    tentacleDot: 5,
    tentacleDotSeconds: 5,
    inkRadius: 17,
    inkSeconds: 6,
    inkBurst: 80,
    inkDot: 8,
    inkLinger: 3,
};

/** สกิล 1 - Regenerate: ค่อย ๆ ปิดบาดแผล */
function rankaRegenerate(player) {
    const perTick = RANKA.regenHeal / RANKA.regenSeconds;
    sound(player.dimension, "beacon.activate", player.location, { volume: 0.7, pitch: 1.3 });
    repeat(20, RANKA.regenSeconds, () => {
        if (!player.isValid) return;
        heal(player, perTick);
        particle(player.dimension, "mb:ranka_regen", player.location);
    });
}

/** สกิล 2 - Piercing Tentacle: พ่นหมึกไปตามทิศที่เล็ง เงย/ก้มก็ไปทางนั้น */
function rankaTentacle(player) {
    const dim = player.dimension;
    let hits = 0;

    sound(dim, "mb.skill.ink_strike", player.location, { volume: 1.2 });

    shootProjectile(player, {
        speed: RANKA.tentacleSpeed,
        maxDistance: RANKA.tentacleRange,
        radius: RANKA.tentacleRadius,
        grow: 0.14,
        pierce: true,
        steer: 0.35,        // เลี้ยวตามที่หันหน้าระหว่างลอย (0 = ยิงแล้วตรงอย่างเดียว)
        trail: "mb:ranka_shot",
        onHit: (target, at) => {
            hits++;          // ทะลุต่อไป ตัวถัดไปก็โดนด้วย
            sound(dim, "mb.skill.ink_strike", at, { volume: 0.8, pitch: 1.3 });
            hit(target, RANKA.tentacleHit, player);
            applyDot(player, target, RANKA.tentacleDot, RANKA.tentacleDotSeconds);
            effect(target, "poison", RANKA.tentacleDotSeconds, 0, true);
        },
        onEnd: () => {
            actionBar(player, hits ? `§8§lหนวดเจาะทะลุ §7§lโดน ${hits} ตัว` : "§8§lพ่นหมึกพลาด §7ไม่โดนใคร");
        },
    });
}

/** อัลติ - Abyssal Ink: หมึกดำคลุมพื้นที่ */
function rankaAbyssalInk(player) {
    const dim = player.dimension;
    const center = { ...player.location };
    const fogged = new Map(); // playerId -> player

    sound(dim, "mb.skill.ink_blast", center, { volume: 1.6 });
    particle(dim, "mb:ranka_ulti_burst", center);
    shake(player, 0.35, 1.2);

    // ระเบิดหมึกครั้งแรก
    for (const enemy of enemiesAround(player, center, RANKA.inkRadius)) {
        hit(enemy, RANKA.inkBurst, player, EntityDamageCause.magic);
    }
    for (const p of playersAround(player, center, RANKA.inkRadius)) {
        if (p.id !== player.id) title(p, "§8§l!? มึนเมาน้ำหมึก ?!");
    }

    // วงหมึกอยู่ต่ออีก 6 วิ - เช็คทุกครึ่งวินาที
    const rounds = RANKA.inkSeconds * 2;
    repeat(10, rounds, (round) => {
        particle(dim, "mb:ranka_ulti_zone", center);
        if (round % 2 === 0) particleRing(dim, "minecraft:basic_smoke_particle", center, RANKA.inkRadius, 20);

        const inside = new Set();
        for (const enemy of enemiesAround(player, center, RANKA.inkRadius)) {
            inside.add(enemy.id);
            applyDot(player, enemy, RANKA.inkDot, RANKA.inkLinger); // ต่ออายุเรื่อย ๆ ค้างอีก 3 วิหลังออกจากวง
            effect(enemy, "poison", RANKA.inkLinger, 0, true);
            effect(enemy, "slowness", 1.5, 0);
            effect(enemy, "blindness", 1.5, 0);
            if (enemy.typeId === "minecraft:player" && !fogged.has(enemy.id)) {
                pushFog(enemy, "mb:ink_fog", "mb_ink");
                fogged.set(enemy.id, enemy);
            }
        }

        // ใครออกจากวงแล้ว เอาหมอกออก
        for (const [id, p] of fogged) {
            if (!inside.has(id)) {
                popFog(p, "mb_ink");
                fogged.delete(id);
            }
        }

        if (round === rounds - 1) {
            for (const p of fogged.values()) popFog(p, "mb_ink");
            fogged.clear();
        }
    });
}

/* ================================================================== */
/* 烟玉 เยียนอวี้ - จันทราสีเงิน                                        */
/* ================================================================== */

const YANYU = {
    healTotal: 60,
    shieldAmount: 25,
    healSeconds: 10,
    fangRange: 18,
    fangSpeed: 1.2,        // พุ่งเร็ว ประมาณ 24 บล็อก/วินาที สุดระยะในไม่ถึงวิ
    fangRadius: 1.8,       // รัศมีที่กวาดโดน - ทะลุไปเรื่อย โดนได้หลายตัว
    fangDamage: 40,
    fangBlind: 3,
    fangSlow: 4,
    ultiRadius: 17,
    ultiDamage: 140,
    ultiPullSeconds: 2,
    ultiMoonDelay: 20,     // จันทราขึ้นนำกี่ tick ก่อนอัลติจะทำงาน (20 = 1 วิ)
};

/** สกิล 1 - 「กลืนกินความฝัน」 ฮีลพร้อมโล่ */
function yanyuDevourDream(player) {
    const perTick = YANYU.healTotal / YANYU.healSeconds;
    sound(player.dimension, "beacon.activate", player.location, { volume: 0.8, pitch: 1.6 });
    shield(player, YANYU.shieldAmount, YANYU.healSeconds + 2);
    particle(player.dimension, "mb:yanyu_circle", player.location);   // วงเวทใต้เท้า อยู่ครบ 10 วิ
    repeat(20, YANYU.healSeconds, (round) => {
        if (!player.isValid) return;
        heal(player, perTick);
        particle(player.dimension, "mb:yanyu_heal", player.location);
        if (round % 2 === 0) particle(player.dimension, "mb:yanyu_shield", player.location);
    });
}

/** สกิล 2 - 「เขี้ยวจันทร์เยือกแข็ง」 ยิงเสี้ยวจันทร์ไปตามทิศที่เล็ง */
function yanyuMoonFang(player) {
    const dim = player.dimension;
    let hits = 0;

    sound(dim, "mob.blaze.shoot", player.location, { volume: 1.1, pitch: 1.4 });

    shootProjectile(player, {
        speed: YANYU.fangSpeed,
        maxDistance: YANYU.fangRange,
        radius: YANYU.fangRadius,
        grow: 0.14,
        pierce: true,
        trail: "mb:yanyu_crescent",   // เสี้ยวจันทร์สีเงิน
        onHit: (target, at) => {
            hits++;          // ทะลุต่อไป ตัวถัดไปก็โดนด้วย
            sound(dim, "random.glass", at, { volume: 1.0, pitch: 1.4 });
            hit(target, YANYU.fangDamage, player);
            effect(target, "blindness", YANYU.fangBlind, 0, true);
            effect(target, "slowness", YANYU.fangSlow, 1, true);
        },
        onEnd: () => {
            actionBar(player, hits ? `§b§lเขี้ยวจันทร์ §7§lโดน ${hits} ตัว` : "§b§lเสี้ยวจันทร์พุ่งผ่านไป §7ไม่โดนใคร");
        },
    });
}
 
/** อัลติ - 「จันทราสีเงิน : เทวะจิ้งจอก」 */
function yanyuSilverMoon(player) {
    const dim = player.dimension;
    const center = { ...player.location };

    // จันทราลอยขึ้นก่อน ค้างไว้ 1 วิ ค่อยเปิดฉากอัลติ
    particle(dim, "mb:yanyu_ult_moon", center);
    sound(dim, "beacon.activate", center, { volume: 1.0, pitch: 0.7 });

    delay(YANYU.ultiMoonDelay, () => {
        if (!player.isValid) return;

        sound(dim, "ambient.weather.thunder", center, { volume: 1.4, pitch: 0.7 });
        particle(dim, "op:ptc1.9-1", center);
        particle(dim, "op:ptc1.9-2", center);
        particle(dim, "op:ptc1.9-3", center);
        shake(player, 0.4, 2);

        const watchers = playersAround(player, center, YANYU.ultiRadius + 6);
        for (const p of watchers) {
            pushFog(p, "mb:moon_fog", "mb_moon");
            title(p, "§b§lหมอกแห่งหลงไหล", "§7§lจันทราสีเงิน : เทวะจิ้งจอก");
        }

        // ดูดเข้าหาศูนย์กลาง 2 วิ
        const pullRounds = YANYU.ultiPullSeconds * 4;
        repeat(5, pullRounds, () => {
            particle(dim, "mb:yanyu_shield", center);
            for (const enemy of enemiesAround(player, center, YANYU.ultiRadius)) {
                pullToward(enemy, center, 0.6);
                effect(enemy, "slowness", 1, 1);
            }
        });

        // จันทราแตกเป็นละอองแสง
        delay(YANYU.ultiPullSeconds * 20, () => {
            particleRing(dim, "minecraft:snowflake_particle", center, YANYU.ultiRadius, 28);
            sound(dim, "random.explode", center, { volume: 1.5, pitch: 1.4 });
            for (const enemy of enemiesAround(player, center, YANYU.ultiRadius)) {
                hit(enemy, YANYU.ultiDamage, player, EntityDamageCause.magic);
                particle(dim, "minecraft:snowflake_particle", enemy.location);   // ละอองแสงสีฟ้าตอนจบ
            }
            for (const p of watchers) popFog(p, "mb_moon");
        });
    });
}

/* ================================================================== */
/* ราเวลลา เวียร์ - เสียงร้องกับพื้นแตก                                 */
/* ================================================================== */

const RAVELLA = {
    cryRadius: 7,   // ตามบทล่าสุด (เดิม 20)
    cryPerSecond: 10,
    crySeconds: 20,
    waveRange: 5,
    waveSpeed: 0.4,        // คลื่นแผ่ออกช้า ๆ
    waveRadius: 2.5,
    waveDamage: 35,
    ultiRadius: 17,
    ultiDamage: 100,
    ultiSlowSeconds: 6,
};

/** สกิล 1 - Healing Cry: ฮีลทุกคนในทีม */
function ravellaHealingCry(player) {
    const dim = player.dimension;
    sound(dim, "mb.skill.crow_cry", player.location, { volume: 1.4 });
    particle(dim, "mb:ravella_heal_ring", player.location);   // วงคลื่นเสียงแผ่ออกตอนเริ่มร้อง
    repeat(20, RAVELLA.crySeconds, () => {
        if (!player.isValid) return;
        for (const ally of playersAround(player, player.location, RAVELLA.cryRadius)) {
            heal(ally, RAVELLA.cryPerSecond);
            particle(dim, "mb:ravella_heal", ally.location);
        }
    });
}

/** สกิล 2 - Razor Wave: คลื่นทะลุไปตามทิศที่เล็ง โดนได้หลายตัว */
function ravellaRazorWave(player) {
    const dim = player.dimension;
    let hits = 0;

    sound(dim, "mob.phantom.swoop", player.location, { volume: 1.3, pitch: 0.9 });

    shootProjectile(player, {
        speed: RAVELLA.waveSpeed,
        maxDistance: RAVELLA.waveRange,
        radius: RAVELLA.waveRadius,
        grow: 0.35,
        pierce: true,
        trail: "mb:ravella_wave",     // คลื่นน้ำ - โครงเดียวกับของรันกะ
        onHit: (target) => {
            hits++;          // โดนแล้วเงียบ ๆ ไม่มีพาทติเคิลกระแทก
            hit(target, RAVELLA.waveDamage, player);
        },
        onEnd: () => {
            if (hits === 0) actionBar(player, "§f§lคลื่นเสียงผ่านไป §7ไม่โดนใคร");
        },
    });
}

/** อัลติ - Fractured Ground: พื้นแตกร้าว (ไม่โดนผู้เล่นด้วยกัน) */
function ravellaFracturedGround(player) {
    const dim = player.dimension;
    const center = { ...player.location };

    sound(dim, "mb.skill.stone_blast", center, { volume: 1.6 });
    particle(dim, "mb:ravella_ulti", center);
    shake(player, 0.5, 1.5);

    for (const p of playersAround(player, center, RAVELLA.ultiRadius)) {
        if (p.id !== player.id) {
            title(p, "§7§lคุกเข่าลงซ่ะ");
            shake(p, 0.35, 1.2);
        }
    }

    // ผู้เล่นไม่โดน มีแต่ม็อบ
    for (const enemy of enemiesAround(player, center, RAVELLA.ultiRadius, false)) {
        hit(enemy, RAVELLA.ultiDamage, player, EntityDamageCause.magic);
        effect(enemy, "slowness", RAVELLA.ultiSlowSeconds, 1, true);
        // ไม่พ่นวงซ้ำที่ตัวม็อบแล้ว - เมื่อก่อนโดนกี่ตัวก็ขึ้นวงใหญ่เท่านั้นวง
    }

    repeat(10, 6, (round) => {
        particleRing(dim, "minecraft:basic_smoke_particle", center, 2 + round * 1.5, 24);
    });
}

/** พาสซีฟ - กระโดดสูงขึ้นหน่อย */
function ravellaFlight(player) {
    effect(player, "jump_boost", 3, 1);
}

/* ================================================================== */
/* ทะเบียน                                                             */
/* ================================================================== */

export const CHARACTERS = [
    {
        id: "ranka",
        key: KEY_RANKA,
        item: "mb:ranka",
        name: "รันกะ คุโรสึกิ",
        subtitle: "「BLACK INK」ปลาหมึกเงามรณะ",
        modelLabel: "โมเดลรันกะ - ผมดำ",
        color: "§8",
        icon: "textures/items/doll",
        skills: [
            {
                id: "ranka_regen",
                name: "Regenerate",
                thai: "ฟื้นฟูร่าง",
                color: "§d",
                cooldown: 25,
                lore: [`ฟื้น HP ตัวเอง ${RANKA.regenHeal} หน่วย`, `ค่อย ๆ ฟื้นใน ${RANKA.regenSeconds} วิ`],
                cast: rankaRegenerate,
            },
            {
                id: "ranka_tentacle",
                name: "Piercing Tentacle",
                thai: "หนวดเจาะทะลุ",
                color: "§8",
                cooldown: 12,
                lore: [
                    `ดาเมจทันที ${RANKA.tentacleHit}`,
                    `พิษ ${RANKA.tentacleDot}/วิ นาน ${RANKA.tentacleDotSeconds} วิ`,
                    `ลำหมึกทะลุไปเรื่อย ๆ โดนหลายตัว เลี้ยวตามที่หัน ระยะ ${RANKA.tentacleRange} บล็อก`,
                ],
                cast: rankaTentacle,
            },
            {
                id: "ranka_ink",
                name: "Abyssal Ink",
                thai: "หมึกห้วงเหว (อัลติ)",
                color: "§0",
                cooldown: 60,
                ultimate: true,
                lore: [
                    `ระเบิดหมึกทันที ${RANKA.inkBurst} ดาเมจ`,
                    `วงหมึกรัศมี ${RANKA.inkRadius} บล็อก อยู่ ${RANKA.inkSeconds} วิ`,
                    `ในวง: พิษ ${RANKA.inkDot}/วิ + ช้าลง + มืด`,
                    `พิษค้างอีก ${RANKA.inkLinger} วิหลังออกจากวง`,
                ],
                cast: rankaAbyssalInk,
            },
        ],
    },
    {
        id: "yanyu",
        key: KEY_YANYU,
        item: "mb:yanyu",
        name: "烟玉 เยียนอวี้",
        subtitle: "จันทราสีเงิน",
        modelLabel: "โมเดลเยียนอวี้ - ผมขาว",
        color: "§b",
        icon: "textures/items/doll",
        skills: [
            {
                id: "yanyu_dream",
                name: "Devour Dream",
                thai: "กลืนกินความฝัน",
                color: "§b",
                cooldown: 25,
                lore: [
                    `ฟื้น HP ${YANYU.healTotal} + โล่ ${YANYU.shieldAmount}`,
                    `ทยอยฟื้นใน ${YANYU.healSeconds} วิ`,
                ],
                cast: yanyuDevourDream,
            },
            {
                id: "yanyu_fang",
                name: "Frozen Moon Fang",
                thai: "เขี้ยวจันทร์เยือกแข็ง",
                color: "§f",
                cooldown: 10,
                lore: [
                    `ดาเมจ ${YANYU.fangDamage}`,
                    `ศัตรูหน้ามืด ${YANYU.fangBlind} วิ + ช้าลง ${YANYU.fangSlow} วิ`,
                    `เสี้ยวจันทร์ทะลุไปเรื่อย ๆ โดนหลายตัว พุ่งตรง ระยะ ${YANYU.fangRange} บล็อก`,
                ],
                cast: yanyuMoonFang,
            },
            {
                id: "yanyu_moon",
                name: "Silver Moon",
                thai: "จันทราสีเงิน : เทวะจิ้งจอก (อัลติ)",
                color: "§3",
                cooldown: 90,
                ultimate: true,
                lore: [
                    `วงเวทรัศมี ${YANYU.ultiRadius} บล็อก`,
                    `ดูดศัตรูเข้าหาศูนย์กลาง ${YANYU.ultiPullSeconds} วิ`,
                    `แล้วระเบิด ${YANYU.ultiDamage} ดาเมจ`,
                ],
                cast: yanyuSilverMoon,
            },
        ],
    },
    {
        id: "ravella",
        key: KEY_RAVELLA,
        item: "mb:ravella",
        name: "ราเวลลา เวียร์",
        subtitle: "เสียงร้องแห่งหิน (บินได้)",
        modelLabel: "โมเดลราเวลลา",
        color: "§5",
        icon: "textures/items/doll",
        canFly: true,          // ใส่โมเดลนี้แล้วบินได้ - ดู flight.js
        passive: ravellaFlight,
        skills: [
            {
                id: "ravella_cry",
                name: "Healing Cry",
                thai: "เสียงร้องเยียวยา",
                color: "§a",
                cooldown: 35,
                lore: [
                    `ฮีลผู้เล่นทุกคนในรัศมี ${RAVELLA.cryRadius} บล็อก`,
                    `${RAVELLA.cryPerSecond} HP/วิ นาน ${RAVELLA.crySeconds} วิ (รวม ${RAVELLA.cryPerSecond * RAVELLA.crySeconds})`,
                ],
                cast: ravellaHealingCry,
            },
            {
                id: "ravella_wave",
                name: "Razor Wave",
                thai: "คลื่นใบมีด",
                color: "§f",
                cooldown: 10,
                lore: [`ดาเมจ ${RAVELLA.waveDamage}`, `คลื่นทะลุไปเรื่อย ๆ โดนหลายตัว พุ่งตรง ระยะ ${RAVELLA.waveRange} บล็อก`],
                cast: ravellaRazorWave,
            },
            {
                id: "ravella_ground",
                name: "Fractured Ground",
                thai: "ปฐพีแตกร้าว (อัลติ)",
                color: "§8",
                cooldown: 90,
                ultimate: true,
                lore: [
                    `รัศมี ${RAVELLA.ultiRadius} บล็อก ดาเมจ ${RAVELLA.ultiDamage}`,
                    `ศัตรูเคลื่อนที่ช้าลง ${RAVELLA.ultiSlowSeconds} วิ`,
                    "ไม่ทำดาเมจใส่ผู้เล่นด้วยกัน",
                ],
                cast: ravellaFracturedGround,
            },
        ],
    },
];

export const CHARACTER_BY_KEY = new Map(CHARACTERS.map((c) => [c.key, c]));
export const CHARACTER_BY_ITEM = new Map(CHARACTERS.map((c) => [c.item, c]));
export const CHARACTER_ITEMS = CHARACTERS.map((c) => c.item);

/** โมเดลที่ใส่อยู่จากตู้เสื้อผ้าของแอดออนนี้ */
export function wornKey(player) {
    try {
        const raw = player.getDynamicProperty(MODEL_PROP);
        return Number.isInteger(raw) ? raw : 0;
    } catch {
        return 0;
    }
}

/**
 * โมเดลที่ใส่อยู่ตามที่ตัวผู้เล่นบอก (mark_variant)
 * เผื่อเปิดแอดออนตู้เสื้อผ้าตัวอื่นที่ใช้ค่านี้อยู่ - อ่านจากตัวผู้เล่นตรง ๆ ไม่ต้องพึ่งโค้ดแพ็กนั้น
 */
export function modelKey(player) {
    try {
        const value = player.getComponent("minecraft:mark_variant")?.value;
        return Number.isInteger(value) ? value : 0;
    } catch {
        return 0;
    }
}

/** ตัวละครที่ใช้อยู่ตอนนี้ - ดูจากโมเดลที่ใส่ ถ้าไม่มีก็ดูจาก mark_variant ที่ตัว */
export function characterOf(player) {
    return CHARACTER_BY_KEY.get(wornKey(player)) ?? CHARACTER_BY_KEY.get(modelKey(player));
}

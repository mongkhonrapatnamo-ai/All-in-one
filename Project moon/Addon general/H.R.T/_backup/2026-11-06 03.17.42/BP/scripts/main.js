/**
 * H.R.T — ดาบคู่ H.R.T 10 + ของประดับ (ไวโอลิน, สมุด)
 * ---------------------------------------------------------
 *  - H.R.T 10 (mb:hrt_10): ดาบคู่ ถือมือขวา ดาบอีกเล่มขึ้นที่มือซ้ายเอง
 *      ดาเมจ 20 (ตั้งใน BP/items) / ฟันโดน: เป้าหมายติด Wither I
 *  - H.R.T 11 Violin:
 *      กดย่อค้างไว้ + กดใช้ (คลิกขวา) = เริ่มเล่น: ท่า start -> ท่า loop วนไปเรื่อย ๆ (เดินไปด้วยได้)
 *      กดย่อ (ตอนกำลังเล่น) = หยุด: ท่า end แล้วกลับมาถือไวโอลินปกติ
 *      กดใช้เฉย ๆ (ไม่ย่อ) = สลับแบบการเล่น: แขนปกติ / แขนงอ (แขน Epic Fight)
 *      สคริปต์แค่เปลี่ยนไอเท็มในมือ (playing -> ending -> ไวโอลิน) ท่าทั้งหมดเล่นจาก RP/entity/player.entity.json
 *      ตามไอเท็มที่ถือ คนอื่นในเซิร์ฟเลยเห็นท่าเดียวกัน
 *      เปลี่ยนช่อง/ทิ้งของ/ออกเกม = หยุดเอง ไอเท็มกลับเป็นไวโอลินธรรมดา
 *      ท่าทั้งหมดมาจาก _source/hrt_violin_play.bbmodel และ _source/hrt_violin_play_bend.bbmodel
 *  - H.R.T 11 Book: ของประดับ
 * ---------------------------------------------------------
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/main.js ตอนรัน _tools/build_hrt.py (ตาราง STYLES ด้านล่างสร้างจากในนั้น)
 */

import { world, system, EquipmentSlot, ItemStack } from "@minecraft/server";

const SWORD_ITEM_ID = "mb:hrt_10";

// --- ปรับค่าตรงนี้ได้ตามต้องการ ---
const WITHER_SECONDS = 5;   // ติด Wither นานกี่วินาทีต่อการฟันหนึ่งครั้ง (ฟันซ้ำ = นับเวลาใหม่)
const WITHER_AMPLIFIER = 0; // 0 = Wither I, 1 = Wither II
const SHOW_PARTICLES = false; // true = ให้เห็นควันดำของ Wither รอบตัวเป้าหมาย

world.afterEvents.entityHitEntity.subscribe((event) => {
    const attacker = event.damagingEntity;
    const target = event.hitEntity;
    if (!attacker || attacker.typeId !== "minecraft:player") return;
    if (!target || !target.isValid) return;

    const equippable = attacker.getComponent("minecraft:equippable");
    const mainhand = equippable?.getEquipment(EquipmentSlot.Mainhand);
    if (mainhand?.typeId !== SWORD_ITEM_ID) return;

    try {
        target.addEffect("wither", WITHER_SECONDS * 20, { amplifier: WITHER_AMPLIFIER, showParticles: SHOW_PARTICLES });
    } catch {
        // บางอย่างติดเอฟเฟกต์ไม่ได้ (เช่น armor stand, ไอเทมที่ตกพื้น) — ข้ามไป
    }
});

/* ------------------------------------------------------------------ */
/* ไวโอลิน                                                             */
/* ------------------------------------------------------------------ */

const VIOLIN = "mb:hrt_11_violin";
const STYLE_PROP = "mb:hrt_violin_style";
const USE_COOLDOWN_TICKS = 6; // กดใช้ค้างแล้วเกมยิงซ้ำ: ไม่นับซ้ำภายในกี่ tick (20 tick = 1 วินาที)

// แบบการเล่น: ไอเท็มตอนเล่น / ตอนจบ + ความยาวท่า end (tick) สร้างจากไฟล์ .bbmodel ตอน build
const STYLES = [
    /* STYLES */
    {"key": "normal", "name": "แขนปกติ", "playing": "mb:hrt_11_violin_playing", "ending": "mb:hrt_11_violin_ending", "endTicks": 12},
    {"key": "bend", "name": "แขนงอ (แขน Epic Fight)", "playing": "mb:hrt_11_violin_playing_bend", "ending": "mb:hrt_11_violin_ending_bend", "endTicks": 12},
    /* END STYLES */
];
const PLAYING_IDS = new Set(STYLES.flatMap((s) => [s.playing, s.ending]));

/** id ผู้เล่น -> { style, phase: "play" | "end", tick } */
const sessions = new Map();
const sneakWas = new Map(); // id -> กดย่ออยู่ใน tick ก่อนไหม
const lastUse = new Map(); // id -> tick ที่กดใช้ล่าสุด

function mainhandOf(player) {
    return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
}

/** ไอเท็มใหม่ชนิด typeId ที่เก็บชื่อ/คำอธิบายของอันเดิมไว้ */
function copyAs(old, typeId) {
    const item = new ItemStack(typeId, 1);
    try {
        if (old?.nameTag) item.nameTag = old.nameTag;
        const lore = old?.getLore?.() ?? [];
        if (lore.length) item.setLore(lore);
    } catch { }
    return item;
}

function setMainhand(player, typeId) {
    const equippable = player.getComponent("minecraft:equippable");
    const old = equippable?.getEquipment(EquipmentSlot.Mainhand);
    if (!equippable || !old) return false;
    equippable.setEquipment(EquipmentSlot.Mainhand, copyAs(old, typeId));
    return true;
}

function styleOf(player) {
    let i = 0;
    try {
        const raw = player.getDynamicProperty(STYLE_PROP);
        if (Number.isInteger(raw)) i = raw;
    } catch { }
    return STYLES[i] ?? STYLES[0];
}

function actionBar(player, text) {
    try {
        player.onScreenDisplay.setActionBar(text);
    } catch { }
}

function startPlaying(player) {
    if (sessions.has(player.id)) return;
    const style = styleOf(player);
    if (!setMainhand(player, style.playing)) return;
    sessions.set(player.id, { style, phase: "play", tick: system.currentTick });
    sneakWas.set(player.id, true); // การย่อที่ใช้เริ่มเล่นไม่นับเป็นการหยุด ต้องปล่อยแล้วกดย่อใหม่
    actionBar(player, `§d§l♪ เล่นไวโอลิน (${style.name}) §r§7กดย่อเพื่อหยุด`);
}

function stopPlaying(player) {
    const session = sessions.get(player.id);
    if (!session || session.phase !== "play") return;
    const style = session.style;
    if (!setMainhand(player, style.ending)) return;
    session.phase = "end";
    system.runTimeout(() => {
        if (!player.isValid || sessions.get(player.id) !== session) return;
        sessions.delete(player.id);
        if (mainhandOf(player)?.typeId === style.ending) setMainhand(player, VIOLIN);
    }, style.endTicks);
}

/** กดใช้ไวโอลิน: ย่ออยู่ = เริ่มเล่น, ไม่ได้ย่อ = สลับแบบการเล่น (onBlock: กดใส่บล็อก ใช้แค่เริ่มเล่น) */
function onUse(player, item, onBlock) {
    if (item?.typeId !== VIOLIN || !player?.isValid) return;
    const now = system.currentTick;
    if (now - (lastUse.get(player.id) ?? -1000) < USE_COOLDOWN_TICKS) return;
    lastUse.set(player.id, now);
    try {
        if (player.isSneaking) {
            startPlaying(player);
        } else if (!onBlock) {
            const next = (STYLES.indexOf(styleOf(player)) + 1) % STYLES.length;
            player.setDynamicProperty(STYLE_PROP, next);
            actionBar(player, `§d§lแบบการเล่นไวโอลิน: §f${STYLES[next].name} §r§7(ย่อค้าง + กดใช้ เพื่อเล่น)`);
        }
    } catch (err) {
        console.warn(`[H.R.T] violin use failed: ${err}`);
    }
}

world.afterEvents.itemUse.subscribe((e) => onUse(e.source, e.itemStack, false));
// กดใช้ใส่บล็อก (มองพื้น/กำแพงอยู่) ไม่เข้า itemUse
world.afterEvents.playerInteractWithBlock?.subscribe((e) => {
    if (e.isFirstEvent === false) return;
    onUse(e.player, e.beforeItemStack ?? e.itemStack, true);
});

// กดย่อตอนกำลังเล่น = หยุด
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const sneaking = player.isSneaking;
        const was = sneakWas.get(player.id) ?? false;
        sneakWas.set(player.id, sneaking);
        if (!sneaking || was) continue;
        const session = sessions.get(player.id);
        if (!session || session.phase !== "play") continue;
        try {
            if (PLAYING_IDS.has(mainhandOf(player)?.typeId)) stopPlaying(player);
        } catch (err) {
            console.warn(`[H.R.T] violin stop failed: ${err}`);
        }
    }
}, 1);

// ไวโอลินตอนเล่นที่ไม่ได้อยู่ในมือคนที่กำลังเล่น -> กลับเป็นไวโอลินธรรมดา (เปลี่ยนช่อง, ทิ้งแล้วมีคนเก็บ, ออกแล้วเข้าเกมใหม่)
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        try {
            const session = sessions.get(player.id);
            const container = player.getComponent("minecraft:inventory")?.container;
            if (!container) continue;
            const selected = player.selectedSlotIndex;
            for (let i = 0; i < container.size; i++) {
                const item = container.getItem(i);
                if (!item || !PLAYING_IDS.has(item.typeId)) continue;
                if (i === selected && session) continue;
                container.setItem(i, copyAs(item, VIOLIN));
            }
            const equippable = player.getComponent("minecraft:equippable");
            const offhand = equippable?.getEquipment(EquipmentSlot.Offhand);
            if (offhand && PLAYING_IDS.has(offhand.typeId)) equippable.setEquipment(EquipmentSlot.Offhand, copyAs(offhand, VIOLIN));
            if (session && !PLAYING_IDS.has(mainhandOf(player)?.typeId)) sessions.delete(player.id);
        } catch { }
    }
}, 10);

world.afterEvents.playerLeave.subscribe((e) => {
    sessions.delete(e.playerId);
    sneakWas.delete(e.playerId);
    lastUse.delete(e.playerId);
});

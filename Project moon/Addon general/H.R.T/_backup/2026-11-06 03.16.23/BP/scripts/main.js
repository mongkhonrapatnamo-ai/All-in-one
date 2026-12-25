/**
 * H.R.T — ดาบคู่ H.R.T 10 + ของประดับ (ไวโอลิน, สมุด)
 * ---------------------------------------------------------
 *  - H.R.T 10 (mb:hrt_10): ดาบคู่ ถือมือขวา ดาบอีกเล่มขึ้นที่มือซ้ายเอง
 *      ดาเมจ 20 (ตั้งใน BP/items) / ฟันโดน: เป้าหมายติด Wither I
 *  - H.R.T 11 Violin:
 *      กดใช้ (คลิกขวา) = สลับแบบการเล่น: แขนปกติ / แขนงอ (แขน Epic Fight)
 *      กดย่อ 2 ครั้งเร็ว ๆ = เริ่มเล่น: ท่า start -> ท่า loop วนไปเรื่อย ๆ
 *      กดย่อ 2 ครั้งอีกรอบ = ท่า end แล้วกลับมาถือไวโอลินปกติ
 *      ตอนเล่น ไอเท็มในมือเปลี่ยนเป็นตัวตอนเล่น (playing -> ending) เพื่อให้ไวโอลิน/คันชักไปอยู่ถูกที่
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
const CONTROLLER = "controller.animation.hrt.violin_play";
const DOUBLE_TAP_TICKS = 10; // กดย่อครั้งที่ 2 ภายในกี่ tick (20 tick = 1 วินาที)

// แบบการเล่น: ชื่อท่า + ความยาวท่า start / end (tick) สร้างจากไฟล์ .bbmodel ตอน build
const STYLES = [
    /* STYLES */
    {"key": "normal", "name": "แขนปกติ", "playing": "mb:hrt_11_violin_playing", "ending": "mb:hrt_11_violin_ending", "start": "animation.hrt.violin_start", "loop": "animation.hrt.violin_loop", "end": "animation.hrt.violin_end", "startTicks": 12, "endTicks": 12},
    {"key": "bend", "name": "แขนงอ (แขน Epic Fight)", "playing": "mb:hrt_11_violin_playing_bend", "ending": "mb:hrt_11_violin_ending_bend", "start": "animation.hrt.violin_bend_start", "loop": "animation.hrt.violin_bend_loop", "end": "animation.hrt.violin_bend_end", "startTicks": 12, "endTicks": 12},
    /* END STYLES */
];
const PLAYING_IDS = new Set(STYLES.flatMap((s) => [s.playing, s.ending]));

/** id ผู้เล่น -> { style, phase: "start" | "loop" | "end" } */
const sessions = new Map();
const sneakState = new Map(); // id -> { was, last }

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

function play(player, animation, holding) {
    try {
        player.playAnimation(animation, {
            controller: CONTROLLER,
            blendOutTime: 0.2,
            // หยุดเองเมื่อในมือไม่ใช่ไวโอลินช่วงนี้แล้ว (เปลี่ยนช่อง / ทิ้ง / จบ)
            stopExpression: `!query.is_item_name_any('slot.weapon.mainhand', 0, '${holding}')`,
        });
    } catch (err) {
        console.warn(`[H.R.T] playAnimation ${animation} failed: ${err}`);
    }
}

function startPlaying(player) {
    const style = styleOf(player);
    if (!setMainhand(player, style.playing)) return;
    const session = { style, phase: "start" };
    sessions.set(player.id, session);
    play(player, style.start, style.playing);
    try {
        player.onScreenDisplay.setActionBar(`§d§l♪ เล่นไวโอลิน (${style.name}) §r§7กดย่อ 2 ครั้งเพื่อหยุด`);
    } catch { }
    system.runTimeout(() => {
        if (!player.isValid || sessions.get(player.id) !== session || session.phase !== "start") return;
        if (mainhandOf(player)?.typeId !== style.playing) return;
        session.phase = "loop";
        play(player, style.loop, style.playing);
    }, style.startTicks);
}

function stopPlaying(player) {
    const session = sessions.get(player.id);
    if (!session || session.phase === "end") return;
    const style = session.style;
    if (!setMainhand(player, style.ending)) return;
    session.phase = "end";
    play(player, style.end, style.ending);
    system.runTimeout(() => {
        if (!player.isValid || sessions.get(player.id) !== session) return;
        sessions.delete(player.id);
        if (mainhandOf(player)?.typeId === style.ending) setMainhand(player, VIOLIN);
    }, style.endTicks);
}

// กดใช้ไวโอลิน = สลับแบบการเล่น
world.afterEvents.itemUse.subscribe((e) => {
    if (e.itemStack?.typeId !== VIOLIN) return;
    const player = e.source;
    if (!player?.isValid) return;
    const next = (STYLES.indexOf(styleOf(player)) + 1) % STYLES.length;
    try {
        player.setDynamicProperty(STYLE_PROP, next);
    } catch { }
    try {
        player.onScreenDisplay.setActionBar(`§d§lแบบการเล่นไวโอลิน: §f${STYLES[next].name} §r§7(กดย่อ 2 ครั้งเพื่อเล่น)`);
    } catch { }
});

// จับการกดย่อ 2 ครั้ง
system.runInterval(() => {
    const now = system.currentTick;
    for (const player of world.getAllPlayers()) {
        let st = sneakState.get(player.id);
        if (!st) {
            st = { was: false, last: -1000 };
            sneakState.set(player.id, st);
        }
        const sneaking = player.isSneaking;
        if (sneaking && !st.was) {
            if (now - st.last <= DOUBLE_TAP_TICKS) {
                st.last = -1000;
                const id = mainhandOf(player)?.typeId;
                try {
                    if (id === VIOLIN) startPlaying(player);
                    else if (PLAYING_IDS.has(id)) stopPlaying(player);
                } catch (err) {
                    console.warn(`[H.R.T] violin toggle failed: ${err}`);
                }
            } else {
                st.last = now;
            }
        }
        st.was = sneaking;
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
    sneakState.delete(e.playerId);
});

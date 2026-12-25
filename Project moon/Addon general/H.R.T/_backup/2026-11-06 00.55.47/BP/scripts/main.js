/**
 * H.R.T — ดาบคู่ H.R.T 10 + ของประดับ (ไวโอลิน, สมุด)
 * ---------------------------------------------------------
 *  - H.R.T 10 (mb:hrt_10): ดาบคู่ ถือมือขวา ดาบอีกเล่มขึ้นที่มือซ้ายเอง
 *      ดาเมจ 20 (ตั้งใน BP/items) / ฟันโดน: เป้าหมายติด Wither I
 *  - H.R.T 11 Violin: ถือแล้วกดย่อ 2 ครั้งเร็ว ๆ = เริ่มเล่นไวโอลิน (กดย่อ 2 ครั้งอีกรอบ = หยุด)
 *      ตอนเล่น ไอเท็มในมือเปลี่ยนเป็น mb:hrt_11_violin_playing (ไวโอลินไปอยู่ใต้คาง คันชักอยู่มือขวา)
 *      แล้วเล่นท่า animation.hrt.violin_play ที่ตัวผู้เล่น (ท่ามาจาก _source/hrt_violin_play.bbmodel)
 *      เปลี่ยนช่อง/ทิ้งของ/ออกเกม = หยุดเอง ไอเท็มกลับเป็นไวโอลินธรรมดา
 *  - H.R.T 11 Book: ของประดับ
 * ---------------------------------------------------------
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/main.js ตอนรัน _tools/build_hrt.py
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
/* ไวโอลิน: กดย่อ 2 ครั้งตอนถือ = เล่น / หยุด                           */
/* ------------------------------------------------------------------ */

const VIOLIN = "mb:hrt_11_violin";
const VIOLIN_PLAYING = "mb:hrt_11_violin_playing";
const PLAY_ANIMATION = "animation.hrt.violin_play";
const PLAY_CONTROLLER = "controller.animation.hrt.violin_play";
const DOUBLE_TAP_TICKS = 10; // กดย่อครั้งที่ 2 ภายในกี่ tick (20 tick = 1 วินาที)

const playing = new Set(); // id ของผู้เล่นที่กำลังเล่นอยู่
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

function startPlaying(player) {
    if (!setMainhand(player, VIOLIN_PLAYING)) return;
    playing.add(player.id);
    try {
        player.playAnimation(PLAY_ANIMATION, {
            controller: PLAY_CONTROLLER,
            blendOutTime: 0.25,
            // หยุดเองเมื่อในมือไม่ใช่ไวโอลินตอนเล่นแล้ว (กดหยุด / เปลี่ยนช่อง / ทิ้ง)
            stopExpression: `!query.is_item_name_any('slot.weapon.mainhand', 0, '${VIOLIN_PLAYING}')`,
        });
    } catch (err) {
        console.warn(`[H.R.T] playAnimation failed: ${err}`);
    }
    try {
        player.onScreenDisplay.setActionBar("§d§l♪ เล่นไวโอลิน §r§7(กดย่อ 2 ครั้งเพื่อหยุด)");
    } catch { }
}

function stopPlaying(player) {
    playing.delete(player.id);
    setMainhand(player, VIOLIN);
}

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
                    else if (id === VIOLIN_PLAYING) stopPlaying(player);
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
            const container = player.getComponent("minecraft:inventory")?.container;
            if (!container) continue;
            const selected = player.selectedSlotIndex;
            for (let i = 0; i < container.size; i++) {
                const item = container.getItem(i);
                if (item?.typeId !== VIOLIN_PLAYING) continue;
                if (i === selected && playing.has(player.id)) continue;
                container.setItem(i, copyAs(item, VIOLIN));
            }
            const equippable = player.getComponent("minecraft:equippable");
            const offhand = equippable?.getEquipment(EquipmentSlot.Offhand);
            if (offhand?.typeId === VIOLIN_PLAYING) equippable.setEquipment(EquipmentSlot.Offhand, copyAs(offhand, VIOLIN));
            if (playing.has(player.id) && mainhandOf(player)?.typeId !== VIOLIN_PLAYING) playing.delete(player.id);
        } catch { }
    }
}, 10);

world.afterEvents.playerLeave.subscribe((e) => {
    playing.delete(e.playerId);
    sneakState.delete(e.playerId);
});

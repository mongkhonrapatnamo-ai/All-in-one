/**
 * H.R.T — ดาบคู่ H.R.T 10 + ของประดับ (ไวโอลิน, สมุด)
 * ---------------------------------------------------------
 *  - H.R.T 10 (mb:hrt_10): ดาบคู่ ถือมือขวา ดาบอีกเล่มขึ้นที่มือซ้ายเอง
 *      ดาเมจ 20 (ตั้งใน BP/items/hrt_10.json → minecraft:damage)
 *      ฟันโดน: เป้าหมายติด Wither I
 *  - H.R.T Violin / H.R.T Book: ของประดับ ถือมือขวา (ไม่มีสกิล)
 * ---------------------------------------------------------
 */

import { world, EquipmentSlot } from "@minecraft/server";

const SWORD_ITEM_ID = "mb:hrt_10";

// --- ปรับค่าตรงนี้ได้ตามต้องการ ---
const WITHER_SECONDS = 5;   // ติด Wither นานกี่วินาทีต่อการฟันหนึ่งครั้ง (ฟันซ้ำ = นับเวลาใหม่)
const WITHER_AMPLIFIER = 0; // 0 = Wither I, 1 = Wither II
const SHOW_PARTICLES = false; // true = ให้เห็นควันดำของ Wither รอบตัวเป้าหมาย

world.afterEvents.entityHitEntity.subscribe((event) => {
    const attacker = event.damagingEntity;
    const target = event.hitEntity;
    if (!attacker || attacker.typeId !== "minecraft:player") return;
    if (!target || !target.isValid()) return;

    const equippable = attacker.getComponent("minecraft:equippable");
    const mainhand = equippable?.getEquipment(EquipmentSlot.Mainhand);
    if (mainhand?.typeId !== SWORD_ITEM_ID) return;

    try {
        target.addEffect("wither", WITHER_SECONDS * 20, { amplifier: WITHER_AMPLIFIER, showParticles: SHOW_PARTICLES });
    } catch {
        // บางอย่างติดเอฟเฟกต์ไม่ได้ (เช่น armor stand, ไอเทมที่ตกพื้น) — ข้ามไป
    }
});

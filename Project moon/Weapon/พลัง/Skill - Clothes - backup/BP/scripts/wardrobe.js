import { BIT_CATEGORIES, CATEGORIES, CATEGORY_BY_ID, SKILL_CATEGORY, SKIN_EVENT } from "./cosmetics";
import { syncDolls } from "./skill_item";

/**
 * ตู้เสื้อผ้า - สั่ง event ที่ตัวผู้เล่น แล้วจำค่าไว้ใน dynamic property
 *
 * ไม่แตะกระเป๋า ไม่แตะช่องเกราะ
 * ที่ต้องจำค่าไว้เพราะ component group ไม่ถูกบันทึกข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม
 */
/**
 * หมวดที่มี bit จะแชร์ skin_id ก้อนเดียวกัน เลยต้องรวมค่าแล้วสั่งทีเดียว
 * จะได้ใส่หมวก + ทรงตัว + หน้าอก พร้อมกันได้ ไม่ต้องเลือกอย่างใดอย่างหนึ่ง
 * override คือค่าที่กำลังจะเปลี่ยน (ยังไม่ได้เขียนลง property)
 */
function applySkin(player, overrideId, overrideValue) {
    let mask = 0;
    for (const category of BIT_CATEGORIES) {
        const value = category.id === overrideId ? overrideValue : wardrobe.get(player, category.id);
        if (value !== 0) mask |= category.bit;
    }
    player.triggerEvent(SKIN_EVENT(mask));
    return mask;
}

export const wardrobe = {
    /** ค่าที่เลือกไว้ของหมวดนี้ */
    get(player, categoryId) {
        const category = CATEGORY_BY_ID.get(categoryId);
        if (!category) return 0;
        try {
            const raw = player.getDynamicProperty(category.prop);
            const value = Number.isInteger(raw) ? raw : 0;
            return category.options.some((o) => o.value === value) ? value : 0;
        } catch {
            return 0;
        }
    },

    /** ตัวเลือกที่ใช้อยู่ของหมวดนี้ */
    current(player, category) {
        const value = this.get(player, category.id);
        return category.options.find((o) => o.value === value) ?? category.options[0];
    },

    /** เปลี่ยนของหมวดนี้ - มีผลกับโมเดลผู้เล่นทันที */
    set(player, categoryId, value) {
        const category = CATEGORY_BY_ID.get(categoryId);
        if (!category) return false;

        const option = category.options.find((o) => o.value === value);
        if (!option) return false;

        try {
            if (category.bit) applySkin(player, category.id, value);
            else player.triggerEvent(`${category.eventPrefix}${value}`);
        } catch (err) {
            player.sendMessage(`§4§lเปลี่ยน${category.name}ไม่สำเร็จ: §7§l${err}`);
            // อาการนี้แปลว่ามีแอดออนอื่นเขียนทับ BP/entities/player.json ของเราทิ้ง
            if (String(err).includes("does not exist")) {
                player.sendMessage("§e§lมีแอดออนอื่นทับไฟล์ตัวผู้เล่นอยู่");
                player.sendMessage("§7เข้าหน้าตั้งค่าโลก → Behavior Pack แล้วเลื่อน §fแอดออนสกิลนี้ขึ้นไปบนสุด §7แล้วออกจากโลกเข้าใหม่");
            }
            return false;
        }

        try {
            player.setDynamicProperty(category.prop, value === 0 ? undefined : value);
        } catch { }

        player.dimension.playSound("armor.equip_leather", player.location, { volume: 0.8, pitch: 1.2 });
        player.sendMessage(
            value === 0
                ? `§e§lถอด§8§l${category.name}§e§lแล้ว`
                : `§a§lเปลี่ยนเป็น §8§l${option.name} §a§lแล้ว`
        );

        // โมเดลตัวละครคือตัวกำหนดสกิล - เปลี่ยนโมเดลแล้วตุ๊กตาสกิลต้องตามไปด้วย
        if (category.id === SKILL_CATEGORY) syncDolls(player, true);
        return true;
    },

    /** ถอดทุกหมวด */
    clear(player) {
        let changed = 0;
        let skinTouched = false;
        for (const category of CATEGORIES) {
            if (this.get(player, category.id) === 0) continue;
            try {
                if (category.bit) skinTouched = true;
                else player.triggerEvent(`${category.eventPrefix}0`);
                player.setDynamicProperty(category.prop, undefined);
                changed++;
            } catch { }
        }
        if (skinTouched) {
            try {
                player.triggerEvent(SKIN_EVENT(0));
            } catch { }
        }
        player.sendMessage(changed ? `§4§lถอดออกหมดแล้ว §7§l(${changed} ชิ้น)` : "§4§lตอนนี้ไม่ได้ใส่อะไรอยู่");
        if (changed) syncDolls(player, true);
        return changed;
    },

    /** สั่ง event ซ้ำให้ตรงกับที่บันทึกไว้ - เรียกตอนผู้เล่นเข้าเกม */
    restore(player) {
        let count = 0;
        for (const category of CATEGORIES) {
            const value = this.get(player, category.id);
            if (value === 0) continue;
            if (category.bit) {
                count++;          // หมวดบิตสั่งทีเดียวข้างล่าง
                continue;
            }
            try {
                player.triggerEvent(`${category.eventPrefix}${value}`);
                count++;
            } catch { }
        }
        try {
            applySkin(player);
        } catch { }
        syncDolls(player);
        return count;
    },

    /** สรุปว่าตอนนี้ใส่อะไรอยู่ */
    summary(player) {
        return CATEGORIES
            .filter((c) => this.get(player, c.id) !== 0)
            .map((c) => this.current(player, c).name);
    },
};

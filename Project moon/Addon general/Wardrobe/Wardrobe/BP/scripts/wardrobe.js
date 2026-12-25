import { CATEGORIES, CATEGORY_BY_ID } from "./cosmetics";

/**
 * ตัวจัดการชุด - สั่ง event ที่ตัวผู้เล่น แล้วจำค่าไว้ใน dynamic property
 *
 * ไม่แตะกระเป๋า ไม่แตะช่องอุปกรณ์ ไม่มีไอเท็มเกี่ยวข้องเลย
 * ที่ต้องจำค่าไว้เพราะฝั่ง server อ่าน query.variant ไม่ได้
 * และ component group ไม่ถูกบันทึกข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม
 */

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
            player.triggerEvent(`${category.eventPrefix}${value}`);
        } catch (err) {
            player.sendMessage(`§4§lเปลี่ยน${category.name}ไม่สำเร็จ: §7§l${err}`);
            return false;
        }

        try {
            player.setDynamicProperty(category.prop, value === 0 ? undefined : value);
        } catch { }

        player.dimension.playSound("armor.equip_leather", player.location, { volume: 0.8, pitch: 1.2 });
        player.sendMessage(
            value === 0
                ? `§b§l§eถอด§8§l${category.name}§e§lแล้ว`
                : `§a§lเปลี่ยนเป็น §8§l${option.name} §a§lแล้ว`
        );
        return true;
    },

    /** ถอดทุกหมวด */
    clear(player) {
        let changed = 0;
        for (const category of CATEGORIES) {
            if (this.get(player, category.id) === 0) continue;
            try {
                player.triggerEvent(`${category.eventPrefix}0`);
                player.setDynamicProperty(category.prop, undefined);
                changed++;
            } catch { }
        }
        player.sendMessage(changed ? `§4§lถอดออกหมดแล้ว §7§l(${changed} ชิ้น)` : "§4§lตอนนี้ไม่ได้ใส่อะไรอยู่");
        return changed;
    },

    /** สั่ง event ซ้ำให้ตรงกับที่บันทึกไว้ - เรียกตอนผู้เล่นเข้าเกม */
    restore(player) {
        let count = 0;
        for (const category of CATEGORIES) {
            const value = this.get(player, category.id);
            if (value === 0) continue;
            try {
                player.triggerEvent(`${category.eventPrefix}${value}`);
                count++;
            } catch { }
        }
        return count;
    },

    /** สรุปว่าตอนนี้ใส่อะไรอยู่ */
    summary(player) {
        return CATEGORIES
            .filter((c) => this.get(player, c.id) !== 0)
            .map((c) => this.current(player, c).name);
    },
};

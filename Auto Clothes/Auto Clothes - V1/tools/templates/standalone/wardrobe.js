import { CATEGORIES, CATEGORY_BY_ID, SLOTS } from "./cosmetics";

/**
 * ตัวจัดการชุด (โหมดปกติ: ตู้เสื้อผ้าเป็นแพ็กของตัวเอง ไม่มีท่า Epic Fight)
 * auto-clothes:template standalone 2  — บรรทัดนี้ให้โปรแกรมรู้ว่าไฟล์นี้เป็นของมัน (build อัปเดตให้เอง)
 *
 * สั่ง event ที่ตัวผู้เล่น แล้วจำค่าไว้ใน dynamic property
 * ไม่แตะกระเป๋า ไม่แตะช่องอุปกรณ์ ไม่มีไอเท็มเกี่ยวข้องเลย
 * ที่ต้องจำค่าไว้เพราะฝั่ง server อ่าน query.variant ไม่ได้
 * และ component group ไม่ถูกบันทึกข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม
 *
 * หนึ่ง slot (variant / mark_variant / skin_id) เก็บได้หลายหมวด
 * โดยรวมค่าเป็นเลขเดียวแบบ mixed radix:  รวม = ผลรวมของ (ค่า x stride)
 * ฝั่ง render controller ถอดกลับด้วย math.mod / math.floor
 *
 * (25 ก.ย. 2026)
 *   - ล็อกชุดให้เฉพาะคน: ตัวเลือกที่มี owners = เห็น/ใส่ได้เฉพาะผู้เล่นชื่อนั้น (ชื่อ Xbox)
 *     tag "wd_admin" = เห็นทุกชุด (ไว้ทดสอบ: /tag @s add wd_admin)
 *   - จำชุดด้วยไอดีแทนเลขลำดับ (ลบชุดที่อยู่ก่อนหน้าแล้ว ชุดที่ใส่อยู่ไม่เลื่อนไปเป็นชุดอื่น)
 *     ค่าเก่าที่เป็นเลขยังอ่านได้ แล้วถูกแปลงเป็นไอดีตอนเข้าเกม
 */

const ADMIN_TAG = "wd_admin";

/** ชื่อ Xbox -> คีย์ที่ใช้เทียบ (ต้องตรงกับ owner_key() ในโปรแกรม) */
export function ownerKey(name) {
    return String(name ?? "").replace(/[\s#]+/g, "").toLowerCase();
}

/** ค่ารวมของ slot นั้นจากทุกหมวดที่ใช้ slot ร่วมกัน */
function combinedOf(player, slotId) {
    const slot = SLOTS[slotId];
    if (!slot) return 0;
    let total = 0;
    for (const categoryId of slot.categories) {
        const category = CATEGORY_BY_ID.get(categoryId);
        if (!category) continue;
        total += wardrobe.get(player, categoryId) * category.stride;
    }
    return total;
}

/** สั่ง event ของ slot ให้ตรงกับค่าที่บันทึกไว้ */
function pushSlot(player, slotId) {
    const slot = SLOTS[slotId];
    if (!slot) return false;
    player.triggerEvent(`${slot.event}${combinedOf(player, slotId)}`);
    return true;
}

export const wardrobe = {
    // ---- ล็อกเฉพาะคน ----

    /** ผู้เล่นคนนี้ใช้ชุดนี้ได้ไหม (ไม่ได้ล็อก = ทุกคน) */
    canUse(player, option) {
        const owners = option?.owners;
        if (!owners || owners.length === 0) return true;
        try {
            if (player.hasTag(ADMIN_TAG)) return true;
        } catch { }
        return owners.includes(ownerKey(player.name));
    },

    /** ชุดนี้ล็อกไว้ให้เฉพาะคนไหม */
    isPrivate(option) {
        return Boolean(option?.owners?.length);
    },

    /** ตัวเลือกของหมวดที่ผู้เล่นคนนี้เห็น ("ไม่ใส่" อยู่เสมอ) */
    optionsFor(player, category) {
        return category.options.filter((o) => o.value === 0 || this.canUse(player, o));
    },

    /** หมวดที่ผู้เล่นคนนี้มีของให้เลือก */
    categoriesFor(player) {
        return CATEGORIES.filter((c) => this.optionsFor(player, c).length > 1);
    },

    /**
     * ไอคอนของหมวดในหน้าแรก = รูปของชิ้นที่ใส่อยู่ / ไม่ได้ใส่ = รูปของชิ้นแรกที่คนนี้เห็น
     * (เดิมใช้รูปชิ้นแรกของหมวดเสมอ -> ไม่ตรงกับที่ใส่ และโชว์ของที่ล็อกให้คนอื่น)
     */
    iconFor(player, category) {
        const worn = this.current(player, category);
        if (worn.value !== 0 && worn.icon) return worn.icon;
        return this.optionsFor(player, category).find((o) => o.value !== 0 && o.icon)?.icon ?? category.icon;
    },

    // ---- ค่าที่บันทึกไว้ ----

    /** ค่าดิบที่บันทึกไว้ (ไอดีของชุด หรือเลขลำดับแบบเก่า) */
    saved(player, category) {
        try { return player.getDynamicProperty(category.prop); } catch { return undefined; }
    },

    /** หาชุดจากค่าที่บันทึกไว้: ไอดี (แบบใหม่) หรือเลขลำดับ (แบบเก่า) — ไม่เจอ = undefined */
    optionOf(category, raw) {
        if (typeof raw === "string" && raw !== "") return category.options.find((o) => o.id === raw);
        if (Number.isInteger(raw) && raw !== 0) return category.options.find((o) => o.value === raw);
        return undefined;
    },

    /** ค่าที่เลือกไว้ของหมวดนี้ (0 = ไม่ใส่ / ชุดที่ล็อกให้คนอื่น = ถือว่าไม่ใส่) */
    get(player, categoryId) {
        const category = CATEGORY_BY_ID.get(categoryId);
        if (!category) return 0;
        const option = this.optionOf(category, this.saved(player, category));
        return option && this.canUse(player, option) ? option.value : 0;
    },

    /** ตัวเลือกที่ใช้อยู่ของหมวดนี้ */
    current(player, category) {
        const value = this.get(player, category.id);
        return category.options.find((o) => o.value === value) ?? category.options[0];
    },

    /** บันทึกชุดที่ใส่ด้วยไอดี (ถอด = ลบค่าทิ้ง) */
    save(player, category, option) {
        const key = option && option.value !== 0 ? (option.id || option.value) : undefined;
        player.setDynamicProperty(category.prop, key);
    },

    /** เปลี่ยนของหมวดนี้ - มีผลกับโมเดลผู้เล่นทันที */
    set(player, categoryId, value) {
        const category = CATEGORY_BY_ID.get(categoryId);
        if (!category) return false;

        const option = category.options.find((o) => o.value === value);
        if (!option) return false;
        if (!this.canUse(player, option)) {
            player.sendMessage("§c§lชุดนี้ล็อกไว้ให้เฉพาะเจ้าของ");
            return false;
        }

        const previous = this.saved(player, category);
        try {
            this.save(player, category, option);
        } catch { }

        try {
            pushSlot(player, category.slot);
        } catch (err) {
            try { player.setDynamicProperty(category.prop, previous); } catch { }
            player.sendMessage(`§4§lเปลี่ยน${category.name}ไม่สำเร็จ: §7§l${err}`);
            return false;
        }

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
            if (this.get(player, category.id) !== 0) changed++;
            try { player.setDynamicProperty(category.prop, undefined); } catch { }
        }
        for (const slotId of Object.keys(SLOTS)) {
            try { pushSlot(player, slotId); } catch { }
        }
        player.sendMessage(changed ? `§4§lถอดออกหมดแล้ว §7§l(${changed} ชิ้น)` : "§4§lตอนนี้ไม่ได้ใส่อะไรอยู่");
        return changed;
    },

    /**
     * สั่ง event ซ้ำให้ตรงกับที่บันทึกไว้ - เรียกตอนผู้เล่นเข้าเกม
     * ชุดที่ถูกลบออกจากตู้ / ชุดที่ล็อกให้คนอื่น = ล้างที่บันทึกทิ้ง / ค่าแบบเลขลำดับเก่า = แปลงเป็นไอดี
     * ส่ง slot ที่ผู้เล่นเคยมีค่าบันทึกไว้ (รวมที่เพิ่งถูกล้างเป็น 0) — slot ที่ไม่เคยใช้ไม่ยุ่ง
     * (ผู้เล่นที่ไม่เคยใช้ตู้ไม่โดนสั่ง event เลย เหมือนเดิม กันไปชนแอดออนอื่นที่ใช้ variant ของผู้เล่น)
     */
    restore(player) {
        let count = 0;
        const touched = new Set();
        for (const category of CATEGORIES) {
            const raw = this.saved(player, category);
            const option = this.optionOf(category, raw);
            if (raw !== undefined) touched.add(category.slot);
            try {
                if (raw !== undefined && (!option || !this.canUse(player, option))) {
                    player.setDynamicProperty(category.prop, undefined);
                } else if (option && Number.isInteger(raw) && option.id) {
                    player.setDynamicProperty(category.prop, option.id);
                }
            } catch { }
            if (this.get(player, category.id) !== 0) count++;
        }
        for (const slotId of Object.keys(SLOTS)) {
            if (!touched.has(slotId) && combinedOf(player, slotId) === 0) continue;
            try { pushSlot(player, slotId); } catch { }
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

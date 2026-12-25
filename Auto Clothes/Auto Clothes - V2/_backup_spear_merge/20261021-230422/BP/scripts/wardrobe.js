import { CATEGORIES, CATEGORY_BY_ID, REQUIRED, HIDE_PROP, HIDE_BITS, SLOT_PROPS } from "./cosmetics";

/**
 * ตัวจัดการชุด — โหมดคู่ Epic Fight (แพ็กแยก) / โหมดแอดออนเดียว (ตู้อยู่ในแพ็ก Epic Fight เอง)
 *
 * แพ็กนี้ไม่มี player.json ของตัวเอง: ค่าที่เลือกถูกส่งเป็น entity property ที่ Epic Fight นิยามไว้
 *   mb:wd_skin        = สกินทั้งตัว (0 = สกินผู้เล่น)
 *   mb:wd_1..3        = โมเดลซ้อนหมวด 1..3 (0 = ไม่ใส่)
 *   mb:wd_1m..3m      = โหมดลายของชิ้นนั้น (0 ลายของชิ้น / 1 ตามลายตัว / 2 สกินผู้เล่น)
 *   mb:wd_hide        = ซ่อนส่วนของตัวละคร (บิต 1 หัว / 2 ลำตัว / 4 แขน / 8 ขา) — "โมเดลหัวใส่แทนหัวจริง"
 *                       ค่ามาจากชุดที่ใส่ (ตั้งไว้ในทะเบียนโมเดล / ตรวจเองว่าครอบหัวมิด) หรือจากปุ่มในเมนูของแต่ละหมวด
 * ฝั่ง RP ของ Epic Fight อ่าน q.property(...) ไปเลือก texture/geometry
 *
 * (25 ก.ย. 2026) แก้ "ลบ/ถอดชุดแล้วระบบไม่เอาออกให้"
 *   1) จำชุดที่ใส่ด้วย "ไอดีของชุด" แทนเลขลำดับ — เดิมจำเลขลำดับ พอลบชุดที่อยู่ก่อนหน้าในตู้
 *      ชุดทุกตัวเลื่อนลำดับ ผู้เล่นเลยกลายเป็นใส่ชุดอื่นแทน (ดูเหมือนลบแล้วไม่ออก)
 *      ค่าเก่าที่เป็นเลข อ่านได้เหมือนเดิม แล้วถูกแปลงเป็นไอดีให้ตอนเข้าเกม
 *   2) ตอนเข้าเกม ส่งค่า "ทุกหมวด" ซ้ำ (รวมที่ไม่ได้ใส่) + ล้าง property ของช่องที่ไม่มีหมวดใช้แล้วเป็น 0
 *      เดิมข้ามหมวดที่ไม่ได้ใส่ ถ้าในตัวผู้เล่นยังค้างค่าของชุด/หมวดที่ถูกลบไปแล้ว มันจะค้างอยู่อย่างนั้น
 *      (สกินที่ถูกลบ = ช่องว่างโปร่งใส = ตัวละครล่องหน)
 *
 * (25 ก.ย. 2026) ล็อกชุดให้เฉพาะคน: ตัวเลือกที่มี owners = เห็น/ใส่ได้เฉพาะผู้เล่นชื่อนั้น (ชื่อ Xbox)
 *   ชุดที่ล็อกให้คนอื่น = ถือว่าไม่ได้ใส่ (ตอนเข้าเกมล้างทิ้ง) / tag "wd_admin" = เห็นทุกชุด (ไว้ทดสอบ)
 */

const ADMIN_TAG = "wd_admin";

/** ชื่อ Xbox -> คีย์ที่ใช้เทียบ (ต้องตรงกับ owner_key() ในโปรแกรม) */
export function ownerKey(name) {
    return String(name ?? "").replace(/[\s#]+/g, "").toLowerCase();
}

function setProp(player, prop, value) {
    player.setProperty(prop, value);
}

/** ตั้ง property แบบเงียบ ๆ (ช่องที่ Epic Fight รุ่นเก่าไม่มี ไม่ต้องฟ้อง) */
function trySetProp(player, prop, value) {
    try { player.setProperty(prop, value); return true; } catch { return false; }
}

export const wardrobe = {
    /** Epic Fight (BP) เปิดอยู่ไหม — ถ้า property ไม่มี = ไม่ได้เปิด */
    ready(player) {
        try {
            for (const p of REQUIRED) player.getProperty(p);
            return true;
        } catch {
            return false;
        }
    },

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

    /** ค่าดิบที่บันทึกไว้ (ไอดีของชุด หรือเลขลำดับแบบเก่า) */
    saved(player, category) {
        try { return player.getDynamicProperty(category.save); } catch { return undefined; }
    },

    /** หาชุดจากค่าที่บันทึกไว้: ไอดี (แบบใหม่) หรือเลขลำดับ (แบบเก่า) — ไม่เจอ = undefined */
    optionOf(category, raw) {
        if (typeof raw === "string" && raw !== "") return category.options.find((o) => o.id === raw);
        if (Number.isInteger(raw) && raw !== 0) return category.options.find((o) => o.value === raw);
        return undefined;
    },

    /** ค่าที่เลือกไว้ของหมวดนี้ (เลขลำดับปัจจุบัน 0 = ไม่ใส่ / ชุดที่ล็อกให้คนอื่น = ถือว่าไม่ใส่) */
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
        player.setDynamicProperty(category.save, key);
    },

    /** ส่งค่าของหมวดหนึ่งไปที่ property ของ Epic Fight */
    push(player, category) {
        const option = this.current(player, category);
        setProp(player, category.prop, option.value);
        if (category.modeProp) setProp(player, category.modeProp, option.mode ?? 0);
    },

    /** ล้าง property ของช่องที่ไม่มีหมวดไหนใช้แล้ว (ลบหมวดไป) ให้เป็น 0 — ไม่งั้นชิ้นเก่าค้างในตัว */
    resetUnused(player) {
        const used = new Set();
        for (const c of CATEGORIES) {
            used.add(c.prop);
            if (c.modeProp) used.add(c.modeProp);
        }
        for (const p of SLOT_PROPS ?? []) if (!used.has(p)) trySetProp(player, p, 0);
    },

    // ---- "แทนที่ส่วนของตัว" (ซ่อนหัว/ลำตัว/แขน/ขา ของตัวละคร) ----

    /** คีย์เก็บค่าที่ผู้เล่นกดเองในหมวดนี้ (ไม่ได้กด = ใช้ค่าที่ชุดกำหนดมา) */
    hideKey(category) {
        return `${category.save}#hide`;
    },

    /** บิตที่ใช้อยู่ของหมวดนี้: ค่าที่ผู้เล่นกดเอง ถ้าไม่มีก็ค่าของชุดที่ใส่อยู่ */
    hideOf(player, category) {
        if (!HIDE_PROP) return 0;
        if (this.get(player, category.id) === 0) return 0;      // ไม่ได้ใส่อะไร = ไม่ซ่อน
        try {
            const raw = player.getDynamicProperty(this.hideKey(category));
            if (Number.isInteger(raw)) return raw & 15;
        } catch { }
        return (this.current(player, category).hide ?? 0) & 15;
    },

    /** bits = null -> กลับไปใช้ค่าที่ชุดกำหนดมา */
    setHide(player, category, bits) {
        if (!HIDE_PROP) return false;
        try {
            player.setDynamicProperty(this.hideKey(category), bits === null ? undefined : (bits & 15));
        } catch { }
        this.pushHide(player);
        player.dimension.playSound("random.click", player.location, { volume: 0.6, pitch: 1.1 });
        return true;
    },

    /** รวมบิตของทุกหมวดแล้วส่งไปที่ Epic Fight ทีเดียว */
    pushHide(player) {
        if (!HIDE_PROP) return;
        let bits = 0;
        for (const category of CATEGORIES) bits |= this.hideOf(player, category);
        try { player.setProperty(HIDE_PROP, bits & 15); } catch { }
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
            // เปลี่ยนชิ้น = เลิกใช้ค่า "แทนที่ส่วนของตัว" ที่กดค้างไว้ของชิ้นเก่า (กลับไปใช้ค่าของชิ้นใหม่)
            player.setDynamicProperty(this.hideKey(category), undefined);
        } catch { }
        try {
            this.push(player, category);
            this.pushHide(player);
        } catch (err) {
            try { player.setDynamicProperty(category.save, previous); } catch { }
            player.sendMessage(`§4§lเปลี่ยน${category.name}ไม่สำเร็จ §7(ต้องเปิด Behavior Pack ของ Epic Fight ด้วย): §8${err}`);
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
            try {
                player.setDynamicProperty(category.save, undefined);
                player.setDynamicProperty(this.hideKey(category), undefined);
            } catch { }
            try { this.push(player, category); } catch { }
        }
        this.resetUnused(player);
        try { this.pushHide(player); } catch { }
        player.sendMessage(changed ? `§4§lถอดออกหมดแล้ว §7§l(${changed} ชิ้น)` : "§4§lตอนนี้ไม่ได้ใส่อะไรอยู่");
        return changed;
    },

    /**
     * ส่งค่าซ้ำให้ตรงกับที่บันทึกไว้ - เรียกตอนผู้เล่นเข้าเกม
     * ส่ง "ทุกหมวด" (รวมที่ไม่ได้ใส่ = 0) เพื่อล้างค่าเก่าที่ค้างในตัวผู้เล่น
     * ชุดที่บันทึกไว้แต่ถูกลบออกจากตู้แล้ว / ล็อกให้คนอื่น = ล้างที่บันทึกทิ้ง / ค่าแบบเลขลำดับเก่า = แปลงเป็นไอดี
     */
    restore(player) {
        let count = 0;
        for (const category of CATEGORIES) {
            const raw = this.saved(player, category);
            const option = this.optionOf(category, raw);
            const usable = option && this.canUse(player, option);
            try {
                if (raw !== undefined && !usable) {
                    player.setDynamicProperty(category.save, undefined);          // ถูกลบออกจากตู้ / ไม่ใช่ของคนนี้
                    player.setDynamicProperty(this.hideKey(category), undefined);
                } else if (usable && Number.isInteger(raw) && option.id) {
                    player.setDynamicProperty(category.save, option.id);          // แปลงค่าเก่าเป็นไอดี
                }
            } catch { }
            try { this.push(player, category); if (usable) count++; } catch { }
        }
        this.resetUnused(player);
        try { this.pushHide(player); } catch { }
        return count;
    },

    /** สรุปว่าตอนนี้ใส่อะไรอยู่ */
    summary(player) {
        return CATEGORIES
            .filter((c) => this.get(player, c.id) !== 0)
            .map((c) => this.current(player, c).name);
    },
};

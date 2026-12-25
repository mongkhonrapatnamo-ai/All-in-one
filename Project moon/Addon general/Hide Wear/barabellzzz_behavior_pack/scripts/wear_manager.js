import { EntityComponentTypes, ItemStack, world, system } from "@minecraft/server";

import { COSMETICS, COSMETIC_BY_ID, USED_SLOTS, cosmeticSlotName, isWornVariant } from "./cosmetics";
import { mirrorIndexOf, mirrorPositionText, isReservedIndex, MIRROR_SLOTS } from "./slots";

/**
 * Hide Wear - Cosmetic Wear System
 * -------------------------------------------------------------
 * โมเดลถูก render ผ่าน attachable จึงเกาะกระดูกผู้เล่นจริง ดีเลย์ 0
 * Bedrock แสดง attachable ก็ต่อเมื่อไอเท็มอยู่ใน "ช่องอุปกรณ์" เท่านั้น
 * ช่องเก็บของธรรมดาไม่ render อะไรเลย - คอสเมติกจึงต้องเข้าช่องอุปกรณ์จริง
 *
 * ชิ้นปัจจุบันใช้ "ช่องมือรอง" (offhand) ช่องเกราะทั้ง 4 จึงว่างให้ใส่เกราะจริงได้ครบ
 *
 * เพื่อไม่ให้ผู้เล่นเสียของที่ถืออยู่ในช่องนั้น แอดออนกิน 5 ช่องมุมขวาบนของกระเป๋า
 * (index 13-17 ดู slots.js) เป็น "ช่องจอง" ผูกกับช่องอุปกรณ์แบบ 1:1
 *
 *   สวม  : คอสเมติก -> ช่องอุปกรณ์ , ของเดิมในช่องนั้น -> ช่องจองที่คู่กัน
 *   ถอด  : คอสเมติก -> กระเป๋า     , ของในช่องจอง -> กลับเข้าช่องอุปกรณ์
 *
 * ถ้าช่องจองมีของอื่นวางอยู่ ของนั้นจะถูกสลับไปอยู่ช่องที่คอสเมติกเพิ่งว่างลง
 * (หรือช่องว่างอื่นถ้าช่องต้นทางเป็นช่องจองด้วย) จึงไม่มีทางเกิดไอเท็มทับกัน
 *
 * ตอนสวม ไอเท็มจะถูกสลับเป็น "ตัวที่ใส่อยู่" (wornId) ซึ่งไอคอนโปร่งใส
 * ช่องอุปกรณ์จึงดูเหมือนว่าง เหมือนไอเท็มหายไป แต่โมเดลยังอยู่บนตัวผู้เล่น
 * ตอนถอดถึงสลับกลับเป็นตัวปกติที่มองเห็นได้แล้วคืนลงกระเป๋า
 *
 * ทุกอย่างทำงานเฉพาะตอนสวม/ถอด/เปิดเมนู ไม่มี loop รันเบื้องหลัง
 * มีแค่บันทึกเล็ก ๆ ใน dynamic property ว่าฝากเกราะอะไรไว้ที่ช่องไหน
 * เพื่อให้คืนของถูกชิ้นแม้ผู้เล่นจะลากคอสเมติกออกจากช่องเกราะเอง
 */

const STASH_PROP = "hw:stash";

class WearManager {
    /* ================================================================== */
    /* Public API                                                          */
    /* ================================================================== */

    /** id ของเครื่องประดับที่สวมอยู่ทั้งหมด */
    getWornIds(player) {
        const eq = this.#equippable(player);
        if (!eq) return [];

        const out = [];
        for (const slot of USED_SLOTS) {
            const cosmetic = this.#cosmeticInSlot(eq, slot);
            if (cosmetic && !out.includes(cosmetic.id)) out.push(cosmetic.id);
        }
        return out;
    }

    isWearing(player, typeId) {
        const worn = this.getWornIds(player);
        return typeId ? worn.includes(typeId) : worn.length > 0;
    }

    /** มีไอเท็มนี้อยู่ในกระเป๋าหรือไม่ */
    hasItem(player, typeId) {
        return this.#findSlot(player, typeId) !== -1;
    }

    /** รายการสถานะของทุกชิ้น - ใช้โดยเมนู UI */
    getStatusList(player) {
        this.reconcile(player);

        const worn = this.getWornIds(player);
        return COSMETICS.map((c) => ({
            cosmetic: c,
            worn: worn.includes(c.id),
            owned: this.hasItem(player, c.id),
        }));
    }

    /** สรุปว่าตอนนี้ฝากของอะไรไว้ในช่องจองบ้าง - ใช้โดยเมนู UI */
    getStashSummary(player) {
        const stash = this.#readStash(player);
        return Object.entries(stash).map(([equip, typeId]) => ({
            equip,
            typeId,
            index: mirrorIndexOf(equip),
        }));
    }

    toggle(player, typeId) {
        const target = typeId ?? COSMETICS[0]?.id;
        if (this.isWearing(player, target)) this.unequip(player, target);
        else this.equip(player, target);
    }

    /**
     * สวมใส่ - ย้ายคอสเมติกจากกระเป๋าเข้าช่องอุปกรณ์
     * ของเดิมในช่องอุปกรณ์ถูกพักไว้ในช่องจองที่คู่กัน
     */
    equip(player, typeId) {
        if (!player.isValid) return false;

        const cosmetic = COSMETIC_BY_ID.get(typeId ?? COSMETICS[0]?.id);
        if (!cosmetic) {
            player.sendMessage("§cไม่รู้จักเครื่องประดับชิ้นนี้");
            return false;
        }

        this.reconcile(player);

        if (this.isWearing(player, cosmetic.id)) {
            player.sendMessage(`§e${cosmetic.name} §7ถูกสวมใส่อยู่แล้ว`);
            return false;
        }

        const eq = this.#equippable(player);
        const container = this.#container(player);
        if (!eq || !container) return false;

        const src = this.#findSlot(player, cosmetic.id);
        if (src === -1) {
            player.sendMessage(`§cไม่พบ §f${cosmetic.name} §cในกระเป๋าของคุณ`);
            return false;
        }

        const item = container.getItem(src);
        if (!item) return false;

        const gear = eq.getEquipment(cosmetic.slot);

        /* ช่องอุปกรณ์ว่างอยู่แล้ว - ไม่ต้องยุ่งกับช่องจองเลย */
        if (!gear) {
            if (!this.#putOn(player, eq, cosmetic, item)) return false;
            container.setItem(src, undefined);
            this.#clearStash(player, cosmetic.slot);
            this.#playEquipSound(player);
            player.sendMessage(
                `§aสวมใส่ §f${cosmetic.name} §aแล้ว` +
                (cosmetic.wornId
                    ? `\n§8ไอเท็มจะหายไปจากช่อง${cosmeticSlotName(cosmetic)} แต่โมเดลยังอยู่บนตัว - ถอดด้วยเมนูหรือ /bunny:unwear`
                    : ` §7(ช่อง${cosmeticSlotName(cosmetic)})`)
            );
            return true;
        }

        /* มีของเดิมอยู่ - ต้องหาที่พัก */
        const mirror = mirrorIndexOf(cosmetic.slot);
        if (mirror < 0 || mirror >= container.size) {
            // ช่องอุปกรณ์นี้ไม่มีช่องจองผูกไว้ (เช่น mainhand) - พักในช่องว่างทั่วไป
            const free = this.#freeSlot(container, src);
            if (free === -1) {
                player.sendMessage("§cกระเป๋าเต็ม §7- เคลียร์ช่องว่างก่อนค่อยสวมใส่");
                return false;
            }
            if (!this.#putOn(player, eq, cosmetic, item)) return false;
            container.setItem(src, undefined);
            container.setItem(free, gear);
            this.#clearStash(player, cosmetic.slot);
            this.#playEquipSound(player);
            player.sendMessage(
                `§aสวมใส่ §f${cosmetic.name} §aแล้ว §7(ของเดิมย้ายลงกระเป๋า)`
            );
            return true;
        }

        // ของที่บังช่องจองอยู่ (ถ้าคอสเมติกวางอยู่ในช่องจองพอดี ก็ไม่ต้องย้ายอะไร)
        const occupant = src === mirror ? undefined : container.getItem(mirror);
        let occupantDest = -1;

        if (occupant) {
            // ปกติสลับไปช่องที่คอสเมติกกำลังจะว่างลง
            // แต่ถ้าช่องนั้นเป็นช่องจองอีกช่อง ให้หาช่องว่างนอกเขตจองก่อน
            occupantDest = isReservedIndex(src) ? this.#freeSlot(container, src, true) : src;
            if (occupantDest === -1) occupantDest = src;
        }

        if (!this.#putOn(player, eq, cosmetic, item)) return false;
        container.setItem(src, undefined);
        if (occupant) container.setItem(occupantDest, occupant); // occupantDest ไม่มีทางชนกับ mirror
        container.setItem(mirror, gear);

        this.#setStash(player, cosmetic.slot, gear.typeId);
        this.#playEquipSound(player);

        player.sendMessage(
            `§aสวมใส่ §f${cosmetic.name} §aแล้ว §7(ช่อง${cosmeticSlotName(cosmetic)})\n` +
            `§7ของเดิมพักไว้ที่ §f${mirrorPositionText(cosmetic.slot)}§7 - ถอดเมื่อไหร่เด้งกลับเอง` +
            (cosmetic.wornId ? `\n§8ไอเท็มจะหายไปจากช่องอุปกรณ์ แต่โมเดลยังอยู่บนตัว` : "") +
            (occupant ? `\n§8ไอเท็มที่ขวางช่องจองถูกย้ายให้แล้ว` : "")
        );
        return true;
    }

    /** ถอด - คืนคอสเมติกลงกระเป๋า แล้วดึงของที่ฝากไว้ในช่องจองกลับเข้าช่องอุปกรณ์ */
    unequip(player, typeId, silent = false) {
        if (!player.isValid) return false;

        const eq = this.#equippable(player);
        const container = this.#container(player);
        if (!eq || !container) return false;

        this.reconcile(player);

        const targets = typeId ? [typeId] : this.getWornIds(player);
        if (targets.length === 0) {
            if (!silent) player.sendMessage("§cตอนนี้คุณไม่ได้สวมใส่อะไรอยู่");
            return false;
        }

        let moved = 0;
        let restored = 0;
        for (const id of targets) {
            const cosmetic = COSMETIC_BY_ID.get(id);
            if (!cosmetic) continue;
            if (this.#cosmeticInSlot(eq, cosmetic.slot) !== cosmetic) continue;

            // สลับกลับเป็นตัวที่มองเห็นได้ก่อนคืนลงกระเป๋า
            const worn = this.#visibleStack(cosmetic, eq.getEquipment(cosmetic.slot));
            const mirror = mirrorIndexOf(cosmetic.slot);

            // ดึงของที่ฝากไว้ออกมาก่อน เพื่อให้ช่องจองนับเป็นช่องว่างด้วย
            const stashedId = this.#readStash(player)[cosmetic.slot];
            let gear;
            if (stashedId && mirror >= 0 && mirror < container.size) {
                const candidate = container.getItem(mirror);
                if (candidate?.typeId === stashedId) {
                    gear = candidate;
                    container.setItem(mirror, undefined);
                }
            }

            const dest = this.#freeSlot(container);
            if (dest === -1) {
                if (gear) container.setItem(mirror, gear); // คืนสภาพเดิม
                if (!silent) player.sendMessage("§cกระเป๋าเต็ม ถอดไม่ได้ §7- เคลียร์ช่องว่างก่อน");
                continue;
            }

            eq.setEquipment(cosmetic.slot, gear); // undefined = ปล่อยว่าง
            container.setItem(dest, worn);
            this.#clearStash(player, cosmetic.slot);

            moved++;
            if (gear) restored++;
        }

        if (moved === 0) {
            if (!silent) player.sendMessage("§cตอนนี้คุณไม่ได้สวมใส่อะไรอยู่");
            return false;
        }

        player.dimension.playSound("armor.equip_generic", player.location, { volume: 0.8, pitch: 0.9 });
        if (!silent) {
            player.sendMessage(
                `§eถอดออกแล้ว §7(${moved} ชิ้น)` +
                (restored ? `\n§7คืนของที่ฝากไว้กลับเข้าช่องเดิม §f${restored} §7ชิ้น` : "")
            );
        }
        return true;
    }

    /**
     * ตรวจว่ามีของฝากค้างอยู่ไหม แล้วคืนให้อัตโนมัติ
     * ใช้กรณีผู้เล่นลากคอสเมติกออกจากช่องเกราะเองโดยไม่ผ่านเมนู
     * เรียกตอนสวม / ถอด / เปิดเมนู / ใช้คำสั่ง เท่านั้น - ไม่มี loop เบื้องหลัง
     */
    reconcile(player) {
        if (!player?.isValid) return 0;

        const eq = this.#equippable(player);
        const container = this.#container(player);
        if (!eq || !container) return 0;

        // ตัวที่ไอคอนโปร่งใสหลุดมาอยู่ในกระเป๋า (ผู้เล่นลากออกจากช่องอุปกรณ์เอง)
        // ต้องสลับกลับเป็นตัวที่มองเห็นได้ ไม่งั้นจะกลายเป็นไอเท็มล่องหนหาไม่เจอ
        const revealed = this.#revealStrayWorn(player, container);

        const stash = this.#readStash(player);
        const keys = Object.keys(stash);
        if (keys.length === 0) return revealed;

        let changed = false;
        let returned = 0;

        for (const equipSlot of keys) {
            const current = this.#idInSlot(eq, equipSlot);
            if (current && COSMETIC_BY_ID.has(current)) continue; // ยังสวมคอสเมติกอยู่

            const mirror = mirrorIndexOf(equipSlot);
            if (!current && mirror >= 0 && mirror < container.size) {
                const candidate = container.getItem(mirror);
                if (candidate?.typeId === stash[equipSlot]) {
                    eq.setEquipment(equipSlot, candidate);
                    container.setItem(mirror, undefined);
                    returned++;
                }
            }

            delete stash[equipSlot];
            changed = true;
        }

        if (changed) this.#writeStash(player, stash);
        if (returned > 0) {
            player.sendMessage(`§7คืนของที่ฝากไว้กลับเข้าช่องอุปกรณ์แล้ว §f${returned} §7ชิ้น`);
        }
        return returned + revealed;
    }

    /** สลับ "ตัวที่ใส่อยู่" (ไอคอนโปร่งใส) ที่หลุดมาอยู่ในกระเป๋า กลับเป็นตัวปกติ */
    #revealStrayWorn(player, container) {
        let fixed = 0;
        for (let i = 0; i < container.size; i++) {
            let item;
            try {
                item = container.getItem(i);
            } catch {
                continue;
            }
            if (!item || !isWornVariant(item.typeId)) continue;

            const cosmetic = COSMETIC_BY_ID.get(item.typeId);
            if (!cosmetic) continue;

            container.setItem(i, this.#visibleStack(cosmetic, undefined));
            fixed++;
        }

        if (fixed > 0) {
            player.sendMessage(`§7เจอเครื่องประดับที่ถอดค้างไว้ในกระเป๋า คืนสภาพให้แล้ว §f${fixed} §7ชิ้น`);
        }
        return fixed;
    }

    /** debug */
    debug(player) {
        const eq = this.#equippable(player);
        const container = this.#container(player);
        const stash = this.#readStash(player);

        const cosmeticLines = COSMETICS.map((c) => {
            const inSlot = eq ? this.#idInSlot(eq, c.slot) : undefined;
            return `§7  ${c.name} §8[${c.slot}]§7: §f${inSlot ?? "§8ว่าง"}`;
        }).join("\n");

        const mirrorLines = MIRROR_SLOTS.map((m) => {
            let held;
            try {
                held = container?.getItem(m.index)?.typeId;
            } catch { }
            const flag = stash[m.equip] ? " §a(ฝากไว้)" : "";
            return `§7  #${m.index} ${m.label}§7: §f${held ?? "§8ว่าง"}${flag}`;
        }).join("\n");

        player.sendMessage(
            `§7[HideWear] สถานะช่องอุปกรณ์\n` +
            cosmeticLines + "\n" +
            `§7ช่องจอง (มุมขวาบนของกระเป๋า)\n` +
            mirrorLines + "\n" +
            `§7สวมใส่อยู่: §f${this.getWornIds(player).join(", ") || "-"}`
        );
    }

    /* ================================================================== */
    /* Helpers                                                             */
    /* ================================================================== */

    #equippable(player) {
        return player.getComponent(EntityComponentTypes.Equippable);
    }

    #container(player) {
        return player.getComponent(EntityComponentTypes.Inventory)?.container;
    }

    #idInSlot(equippable, slot) {
        try {
            return equippable.getEquipment(slot)?.typeId;
        } catch {
            return undefined;
        }
    }

    /** เครื่องประดับที่อยู่ในช่องอุปกรณ์นี้ - รับได้ทั้งตัวปกติและตัวที่ไอคอนโปร่งใส */
    #cosmeticInSlot(equippable, slot) {
        const id = this.#idInSlot(equippable, slot);
        return id ? COSMETIC_BY_ID.get(id) : undefined;
    }

    /** ตัวที่ใช้ตอนสวม (ไอคอนโปร่งใส) */
    #wornStack(cosmetic, original) {
        if (!cosmetic.wornId) return original;
        try {
            return new ItemStack(cosmetic.wornId, 1);
        } catch (err) {
            console.warn(`[HideWear] สร้าง ${cosmetic.wornId} ไม่ได้: ${err}`);
            return original;
        }
    }

    /** ตัวที่ใช้ตอนอยู่ในกระเป๋า (มองเห็นได้) */
    #visibleStack(cosmetic, original) {
        if (original?.typeId === cosmetic.id) return original;
        try {
            return new ItemStack(cosmetic.id, 1);
        } catch (err) {
            console.warn(`[HideWear] สร้าง ${cosmetic.id} ไม่ได้: ${err}`);
            return original;
        }
    }

    /**
     * ใส่คอสเมติกลงช่องอุปกรณ์ - ต้องเรียกก่อนแตะ container เสมอ
     * ถ้าเกมปฏิเสธ (minecraft:wearable ไม่ตรงกับช่องใน cosmetics.js) จะยกเลิกทั้งชุด
     * โดยยังไม่มีการย้ายของใด ๆ เกิดขึ้น
     */
    #putOn(player, equippable, cosmetic, item) {
        if (equippable.setEquipment(cosmetic.slot, this.#wornStack(cosmetic, item)) === false) {
            player.sendMessage(
                `§cใส่ §f${cosmetic.name} §cไม่ได้ §7- minecraft:wearable ในไฟล์ item ไม่ตรงกับช่อง ${cosmetic.slot}`
            );
            return false;
        }
        return true;
    }

    #playEquipSound(player) {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: 0.8, pitch: 1.2 });
    }

    /** หาไอเท็มในกระเป๋า - เริ่มจากช่องที่ถืออยู่ */
    #findSlot(player, typeId) {
        const container = this.#container(player);
        if (!container) return -1;

        const idAt = (i) => {
            try {
                return container.getItem(i)?.typeId;
            } catch {
                return undefined;
            }
        };

        try {
            if (idAt(player.selectedSlotIndex) === typeId) return player.selectedSlotIndex;
        } catch { }

        for (let i = 0; i < container.size; i++) {
            if (idAt(i) === typeId) return i;
        }
        return -1;
    }

    /**
     * หาช่องว่าง - เลี่ยงช่องจองไว้ก่อนเสมอ
     * @param skip        index ที่ห้ามใช้ (เช่นช่องต้นทางที่กำลังจะถูกเขียนทับ)
     * @param strictFree  true = ยอมคืน -1 ถ้าไม่มีช่องว่างนอกเขตจอง
     */
    #freeSlot(container, skip = -1, strictFree = false) {
        const empty = (i) => {
            try {
                return !container.getItem(i);
            } catch {
                return false;
            }
        };

        for (let i = 0; i < container.size; i++) {
            if (i === skip || isReservedIndex(i)) continue;
            if (empty(i)) return i;
        }
        if (strictFree) return -1;

        for (let i = 0; i < container.size; i++) {
            if (i === skip) continue;
            if (empty(i)) return i;
        }
        return -1;
    }

    /* ------- บันทึกว่าฝากอะไรไว้ที่ช่องจองไหน (dynamic property) ------- */

    #readStash(player) {
        try {
            const raw = player.getDynamicProperty(STASH_PROP);
            if (typeof raw !== "string" || raw.length === 0) return {};
            const parsed = JSON.parse(raw);
            return parsed && typeof parsed === "object" ? parsed : {};
        } catch {
            return {};
        }
    }

    #writeStash(player, stash) {
        try {
            const keys = Object.keys(stash);
            player.setDynamicProperty(STASH_PROP, keys.length ? JSON.stringify(stash) : undefined);
        } catch (err) {
            console.warn(`[HideWear] เขียน stash ไม่สำเร็จ: ${err}`);
        }
    }

    #setStash(player, equipSlot, typeId) {
        const stash = this.#readStash(player);
        stash[equipSlot] = typeId;
        this.#writeStash(player, stash);
    }

    #clearStash(player, equipSlot) {
        const stash = this.#readStash(player);
        if (stash[equipSlot] === undefined) return;
        delete stash[equipSlot];
        this.#writeStash(player, stash);
    }
}

export const wearManager = new WearManager();

/* ------------------------------------------------------------------ */
/* กดใช้ไอเท็มคอสเมติก -> ให้สคริปต์เป็นคนใส่ ไม่ปล่อยให้ vanilla ใส่เอง   */
/* (vanilla จะเด้งเกราะเดิมไปช่องไหนก็ได้ ระบบช่องจองจะเพี้ยน)            */
/* ------------------------------------------------------------------ */
world.beforeEvents.itemUse.subscribe((e) => {
    const id = e.itemStack?.typeId;
    if (!id || !COSMETIC_BY_ID.has(id)) return;

    e.cancel = true;
    const player = e.source;
    system.run(() => wearManager.equip(player, id));
});

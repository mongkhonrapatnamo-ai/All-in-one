import { EntityComponentTypes, ItemStack, world, system } from "@minecraft/server";

import {
    COSMETICS, COSMETIC_BY_ID, USED_SLOTS,
    cosmeticSlotName, isWornVariant, skinIndexOfWornId,
} from "./cosmetics";
import { mirrorIndexOf, mirrorPositionText, isReservedIndex, MIRROR_SLOTS } from "./slots";

/**
 * Clothes - Cosmetic Wear System (attachable)
 * -------------------------------------------------------------
 * ผู้เล่นไม่ต้องมีไอเท็มอะไรเลย เปิดเมนูแล้วกดใส่ได้ทันที
 * สคริปต์สร้างไอเท็ม "ตัวที่ใส่อยู่" (ไอคอนโปร่งใส) ใส่ลงช่องอุปกรณ์ให้เอง
 * ถอดก็แค่เคลียร์ช่องนั้น ไม่มีไอเท็มคืนลงกระเป๋า ไม่มีอะไรให้ทำหาย
 *
 * ที่ต้องมีไอเท็มในช่องอุปกรณ์ เพราะ Bedrock แสดง attachable เฉพาะตอนอยู่ในช่องอุปกรณ์
 * แต่ไอคอนโปร่งใส ช่องเลยดูว่างสนิท
 *
 *   ชุด      -> ช่องเกราะอก
 *   ทรงผม    -> ช่องหมวก
 *   ที่คาดผม -> ช่องมือรอง   (โมเดลขึ้นที่หัวอยู่ดี เพราะผูกกับกระดูก head)
 *   -> ช่องกางเกงกับรองเท้าเหลือไว้ใส่เกราะจริง
 *
 * เกราะจริงที่ถูกดันออกถูกพักไว้ใน "ช่องจอง" มุมขวาบนของกระเป๋า (ดู slots.js)
 * แล้วเด้งกลับเข้าช่องเดิมอัตโนมัติตอนถอด
 *
 * ทำงานเฉพาะตอนสวม/ถอด/เปลี่ยนสกิน/เปิดเมนู ไม่มี loop รันเบื้องหลัง
 */

const STASH_PROP = "hw:stash";
const SKIN_PROP = "hw:skin";

class WearManager {
    /* ================================================================== */
    /* Public API                                                          */
    /* ================================================================== */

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

    /** ลำดับสกินที่ผู้เล่นเลือกไว้ของชิ้นนี้ */
    getSkinIndex(player, cosmetic) {
        const raw = this.#readJson(player, SKIN_PROP)[cosmetic.id];
        const index = Number.isInteger(raw) ? raw : 0;
        return index >= 0 && index < cosmetic.skins.length ? index : 0;
    }

    /** เลือกสกิน - ใส่อยู่แล้วสลับทันที ยังไม่ได้ใส่ก็สวมให้เลย */
    setSkin(player, typeId, index) {
        const cosmetic = COSMETIC_BY_ID.get(typeId);
        if (!cosmetic) return false;
        if (!Number.isInteger(index) || index < 0 || index >= cosmetic.skins.length) return false;

        const skins = this.#readJson(player, SKIN_PROP);
        skins[cosmetic.id] = index;
        this.#writeJson(player, SKIN_PROP, skins);

        const skin = cosmetic.skins[index];
        const eq = this.#equippable(player);

        if (eq && this.#cosmeticInSlot(eq, cosmetic.slot) === cosmetic) {
            const stack = this.#makeStack(skin.wornId);
            if (stack && eq.setEquipment(cosmetic.slot, stack) !== false) {
                player.sendMessage(`§aเปลี่ยนเป็น §f${skin.name} §aแล้ว`);
                return true;
            }
        }

        if (this.equip(player, cosmetic.id)) return true;

        player.sendMessage(`§7ตั้งสกินเป็น §f${skin.name} §7แล้ว §8(มีผลตอนสวมครั้งถัดไป)`);
        return true;
    }

    /** รายการสถานะของทุกชิ้น - ใช้โดยเมนู UI */
    getStatusList(player) {
        this.reconcile(player);

        const worn = this.getWornIds(player);
        return COSMETICS.map((c) => ({
            cosmetic: c,
            worn: worn.includes(c.id),
            skinIndex: this.getSkinIndex(player, c),
        }));
    }

    getStashSummary(player) {
        const stash = this.#readJson(player, STASH_PROP);
        return Object.entries(stash).map(([equip, rec]) => {
            const { id, index } = this.#stashRecord(equip, rec);
            return { equip, typeId: id, index };
        });
    }

    toggle(player, typeId) {
        const target = typeId ?? COSMETICS[0]?.id;
        if (this.isWearing(player, target)) this.unequip(player, target);
        else this.equip(player, target);
    }

    /** สวมใส่ - ไม่ต้องมีไอเท็มในกระเป๋า */
    equip(player, typeId) {
        if (!player.isValid) return false;

        const cosmetic = COSMETIC_BY_ID.get(typeId ?? COSMETICS[0]?.id);
        if (!cosmetic) {
            player.sendMessage("§cไม่รู้จักเครื่องแต่งกายชิ้นนี้");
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

        const gear = eq.getEquipment(cosmetic.slot);

        /* ช่องอุปกรณ์ว่างอยู่แล้ว - ไม่ต้องยุ่งกับช่องจอง */
        if (!gear) {
            if (!this.#putOn(player, eq, cosmetic)) return false;
            this.#clearStash(player, cosmetic.slot);
            this.#playEquipSound(player);
            player.sendMessage(
                `§aสวมใส่ §f${cosmetic.name} §aแล้ว §8(ช่อง${cosmeticSlotName(cosmetic)}ดูว่างแต่โมเดลอยู่บนตัว)`
            );
            return true;
        }

        /* มีของเดิมอยู่ - ต้องหาที่พักก่อน */
        const dest = this.#stashSlot(container, cosmetic.slot);
        if (dest === -1) {
            player.sendMessage(
                `§cกระเป๋าเต็ม §7- ไม่มีที่พัก${cosmeticSlotName(cosmetic)}ที่ใส่อยู่ เคลียร์ช่องว่างสักช่องก่อน`
            );
            return false;
        }

        if (!this.#putOn(player, eq, cosmetic)) return false;
        container.setItem(dest, gear);
        this.#setStash(player, cosmetic.slot, gear.typeId, dest);
        this.#playEquipSound(player);

        const mirror = mirrorIndexOf(cosmetic.slot);
        player.sendMessage(
            `§aสวมใส่ §f${cosmetic.name} §aแล้ว §7(ช่อง${cosmeticSlotName(cosmetic)})\n` +
            `§7ของเดิมพักไว้ที่ §f${dest === mirror ? mirrorPositionText(cosmetic.slot) : `ช่องที่ ${dest} ในกระเป๋า`}§7 - ถอดเมื่อไหร่เด้งกลับเอง`
        );
        return true;
    }

    /** ถอด - เคลียร์ช่องอุปกรณ์ แล้วดึงของที่ฝากไว้กลับเข้าช่องเดิม */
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

            // จำสกินที่ใส่อยู่ไว้ ผู้เล่นจะได้ใส่ซ้ำได้ลุคเดิม
            const usedSkin = skinIndexOfWornId(cosmetic, this.#idInSlot(eq, cosmetic.slot));
            if (usedSkin >= 0) {
                const skins = this.#readJson(player, SKIN_PROP);
                if (skins[cosmetic.id] !== usedSkin) {
                    skins[cosmetic.id] = usedSkin;
                    this.#writeJson(player, SKIN_PROP, skins);
                }
            }

            const gear = this.#takeStashed(player, container, cosmetic.slot);
            eq.setEquipment(cosmetic.slot, gear); // undefined = ปล่อยว่าง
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

    /** ตรวจของค้างแล้วคืนให้ - เรียกตอนสวม/ถอด/เปิดเมนู ไม่มี loop */
    reconcile(player) {
        if (!player?.isValid) return 0;

        const eq = this.#equippable(player);
        const container = this.#container(player);
        if (!eq || !container) return 0;

        const cleaned = this.#clearStrayWorn(player, container);

        const stash = this.#readJson(player, STASH_PROP);
        const keys = Object.keys(stash);
        if (keys.length === 0) return cleaned;

        let changed = false;
        let returned = 0;

        for (const equipSlot of keys) {
            const current = this.#idInSlot(eq, equipSlot);
            if (current && COSMETIC_BY_ID.has(current)) continue; // ยังสวมอยู่

            if (!current) {
                const gear = this.#takeStashed(player, container, equipSlot);
                if (gear) {
                    eq.setEquipment(equipSlot, gear);
                    returned++;
                }
            }

            delete stash[equipSlot];
            changed = true;
        }

        if (changed) this.#writeJson(player, STASH_PROP, stash);
        if (returned > 0) {
            player.sendMessage(`§7คืนของที่ฝากไว้กลับเข้าช่องอุปกรณ์แล้ว §f${returned} §7ชิ้น`);
        }
        return returned + cleaned;
    }

    debug(player) {
        const eq = this.#equippable(player);
        const container = this.#container(player);
        const stash = this.#readJson(player, STASH_PROP);

        const lines = COSMETICS.map((c) => {
            const inSlot = eq ? this.#idInSlot(eq, c.slot) : undefined;
            const skin = c.skins[this.getSkinIndex(player, c)];
            return `§7  ${c.name} §8[${c.slot}]§7: §f${inSlot ?? "§8ว่าง"} §8(${skin?.name})`;
        }).join("\n");

        const mirrorLines = MIRROR_SLOTS.map((m) => {
            let held;
            try {
                held = container?.getItem(m.index)?.typeId;
            } catch { }
            return `§7  #${m.index} ${m.label}§7: §f${held ?? "§8ว่าง"}${stash[m.equip] ? " §a(ฝากไว้)" : ""}`;
        }).join("\n");

        player.sendMessage(
            `§7[Clothes] ช่องอุปกรณ์\n` + lines + "\n" +
            `§7ช่องจอง (มุมขวาบนของกระเป๋า)\n` + mirrorLines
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

    #cosmeticInSlot(equippable, slot) {
        const id = this.#idInSlot(equippable, slot);
        return id ? COSMETIC_BY_ID.get(id) : undefined;
    }

    #makeStack(typeId) {
        try {
            return new ItemStack(typeId, 1);
        } catch (err) {
            console.warn(`[Clothes] สร้าง ${typeId} ไม่ได้: ${err}`);
            return undefined;
        }
    }

    /** ใส่ตัวสกินที่เลือกไว้ - ต้องเรียกก่อนแตะ container เสมอ */
    #putOn(player, equippable, cosmetic) {
        const skin = cosmetic.skins[this.getSkinIndex(player, cosmetic)];
        const stack = skin ? this.#makeStack(skin.wornId) : undefined;
        if (!stack) {
            player.sendMessage(`§cไม่พบไอเท็มสกินของ §f${cosmetic.name}`);
            return false;
        }
        if (equippable.setEquipment(cosmetic.slot, stack) === false) {
            player.sendMessage(
                `§cใส่ §f${cosmetic.name} §cไม่ได้ §7- minecraft:wearable ไม่ตรงกับช่อง ${cosmetic.slot}`
            );
            return false;
        }
        return true;
    }

    #playEquipSound(player) {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: 0.8, pitch: 1.2 });
    }

    /**
     * เลือกช่องพักของเดิม - เอาช่องจองที่คู่กันก่อน
     * ถ้าช่องจองมีของขวาง ย้ายของนั้นไปช่องว่างอื่นให้ ถ้าย้ายไม่ได้ก็ใช้ช่องว่างธรรมดา
     */
    #stashSlot(container, equipSlot) {
        const mirror = mirrorIndexOf(equipSlot);
        if (mirror >= 0 && mirror < container.size) {
            let occupant;
            try {
                occupant = container.getItem(mirror);
            } catch { }

            if (!occupant) return mirror;

            const move = this.#freeSlot(container, mirror, true);
            if (move !== -1) {
                container.setItem(move, occupant);
                container.setItem(mirror, undefined);
                return mirror;
            }
        }
        return this.#freeSlot(container);
    }

    /** ดึงของที่ฝากไว้ออกมา (พร้อมเคลียร์ช่องที่พัก) */
    #takeStashed(player, container, equipSlot) {
        const rec = this.#readJson(player, STASH_PROP)[equipSlot];
        if (rec === undefined) return undefined;

        const { id, index } = this.#stashRecord(equipSlot, rec);
        if (id === undefined || index < 0 || index >= container.size) return undefined;

        let candidate;
        try {
            candidate = container.getItem(index);
        } catch {
            return undefined;
        }
        if (candidate?.typeId !== id) return undefined; // ผู้เล่นย้ายไปเองแล้ว - ไม่ยุ่ง

        container.setItem(index, undefined);
        return candidate;
    }

    /** รองรับบันทึกทั้งแบบเก่า (typeId ล้วน) และแบบใหม่ ({id, i}) */
    #stashRecord(equipSlot, rec) {
        if (typeof rec === "string") return { id: rec, index: mirrorIndexOf(equipSlot) };
        if (rec && typeof rec === "object") return { id: rec.id, index: Number.isInteger(rec.i) ? rec.i : -1 };
        return { id: undefined, index: -1 };
    }

    /** หาช่องว่าง - เลี่ยงช่องจองไว้ก่อนเสมอ */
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

    /**
     * ตัวไอคอนโปร่งใสหลุดมาอยู่ในกระเป๋า (ผู้เล่นลากออกจากช่องอุปกรณ์เอง)
     * ระบบนี้ไม่มีไอเท็มให้ถือ ตัวพวกนี้จึงไม่ควรอยู่ในกระเป๋า -> เก็บทิ้ง
     * ไม่งั้นจะกลายเป็นไอเท็มล่องหนที่ผู้เล่นมองไม่เห็นและกินช่อง
     */
    #clearStrayWorn(player, container) {
        let fixed = 0;
        for (let i = 0; i < container.size; i++) {
            let item;
            try {
                item = container.getItem(i);
            } catch {
                continue;
            }
            if (!item || !isWornVariant(item.typeId)) continue;
            container.setItem(i, undefined);
            fixed++;
        }

        if (fixed > 0) {
            player.sendMessage(`§7เก็บเครื่องแต่งกายที่ถอดค้างไว้ในกระเป๋าแล้ว §f${fixed} §7ชิ้น`);
        }
        return fixed;
    }

    /* ------- บันทึกลง dynamic property ------- */

    #readJson(player, prop) {
        try {
            const raw = player.getDynamicProperty(prop);
            if (typeof raw !== "string" || raw.length === 0) return {};
            const parsed = JSON.parse(raw);
            return parsed && typeof parsed === "object" ? parsed : {};
        } catch {
            return {};
        }
    }

    #writeJson(player, prop, obj) {
        try {
            const keys = Object.keys(obj);
            player.setDynamicProperty(prop, keys.length ? JSON.stringify(obj) : undefined);
        } catch (err) {
            console.warn(`[Clothes] เขียน ${prop} ไม่สำเร็จ: ${err}`);
        }
    }

    #setStash(player, equipSlot, typeId, index) {
        const stash = this.#readJson(player, STASH_PROP);
        stash[equipSlot] = { id: typeId, i: index };
        this.#writeJson(player, STASH_PROP, stash);
    }

    #clearStash(player, equipSlot) {
        const stash = this.#readJson(player, STASH_PROP);
        if (stash[equipSlot] === undefined) return;
        delete stash[equipSlot];
        this.#writeJson(player, STASH_PROP, stash);
    }
}

export const wearManager = new WearManager();

/* กดใช้ไอเท็มตัวล่องหน (เผลอไปถือ) -> ไม่ต้องทำอะไร กันไม่ให้ vanilla เอาไปใส่เอง */
world.beforeEvents.itemUse.subscribe((e) => {
    if (isWornVariant(e.itemStack?.typeId)) e.cancel = true;
});

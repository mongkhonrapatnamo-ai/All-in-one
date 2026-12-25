import { EquipmentSlot } from "@minecraft/server";

import { slotLabel } from "./slots";

/**
 * ทะเบียนเครื่องประดับทั้งหมดของแอดออน
 *
 * โมเดลถูก render ด้วย attachable (เกาะกระดูกผู้เล่นจริง ดีเลย์ 0)
 * ซึ่ง Bedrock จะแสดงก็ต่อเมื่อไอเท็มอยู่ในช่องอุปกรณ์เท่านั้น
 * เครื่องประดับแต่ละชิ้นจึงต้องระบุช่องที่ใช้ ให้ตรงกับ minecraft:wearable ในไฟล์ item
 *
 * แต่ละชิ้นมี "ไอเท็ม 2 ตัว" ที่ใช้โมเดล/เท็กซ์เจอร์เดียวกัน
 *   id      = ตัวที่ถืออยู่ในกระเป๋า  ไอคอนปกติ มองเห็น หยิบ/วางได้
 *   wornId  = ตัวที่ใส่อยู่จริง      ไอคอนโปร่งใส -> ช่องอุปกรณ์ดูเหมือนว่าง แต่โมเดลยังอยู่บนตัว
 *
 * สคริปต์สลับสองตัวนี้ให้เองตอนสวม/ถอด ผู้เล่นจะรู้สึกว่า "ใส่แล้วไอเท็มหายไป"
 * ตั้ง wornId เป็น undefined ได้ถ้าอยากให้ชิ้นนั้นโชว์ไอคอนในช่องอุปกรณ์ตามปกติ
 *
 * ของเดิมที่อยู่ในช่องอุปกรณ์นั้นจะถูกพักไว้ใน "ช่องจอง" (ดู slots.js)
 * แล้วเด้งกลับเข้าช่องเดิมอัตโนมัติตอนถอด
 *
 * เพิ่มชิ้นใหม่: เพิ่ม object ที่นี่ + สร้าง item json ทั้งสองตัว + attachable ทั้งสองตัว + texture
 */
export const COSMETICS = [
    {
        id: "bunny:barabellzzz",
        wornId: "bunny:barabellzzz_worn", // ไอคอนโปร่งใส ใช้ตอนสวมอยู่
        slot: EquipmentSlot.Offhand, // ตรงกับ "slot.weapon.offhand" ใน item json ทั้งสองตัว
        name: "Barabellzzz",
        desc: "เครื่องประดับหัว - หูกระต่าย",
        icon: "textures/items/pamobile/bunny_barabellzzz",
    },
];

/** ค้นเครื่องประดับจาก typeId - รับได้ทั้งตัวในกระเป๋าและตัวที่ใส่อยู่ */
export const COSMETIC_BY_ID = new Map();
for (const c of COSMETICS) {
    COSMETIC_BY_ID.set(c.id, c);
    if (c.wornId) COSMETIC_BY_ID.set(c.wornId, c);
}

/** typeId ทั้งหมดที่ถือว่า "กำลังใส่อยู่" เมื่อเจอในช่องอุปกรณ์ */
export const WORN_IDS = new Set(COSMETICS.map((c) => c.wornId ?? c.id));

/** ช่องอุปกรณ์ทั้งหมดที่เครื่องประดับใช้ (ไม่ซ้ำ) */
export const USED_SLOTS = [...new Set(COSMETICS.map((c) => c.slot))];

/** ชื่อไทยของช่องที่เครื่องประดับชิ้นนี้ใช้ */
export function cosmeticSlotName(cosmetic) {
    return slotLabel(cosmetic.slot);
}

/** typeId นี้เป็น "ตัวที่ใส่อยู่" (ไอคอนโปร่งใส) หรือไม่ */
export function isWornVariant(typeId) {
    return typeId !== undefined && WORN_IDS.has(typeId) && !COSMETICS.some((c) => c.id === typeId);
}

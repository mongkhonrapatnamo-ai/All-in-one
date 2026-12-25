import { EquipmentSlot } from "@minecraft/server";

import { slotLabel } from "./slots";

/**
 * ทะเบียนเครื่องแต่งกาย
 * -------------------------------------------------------------
 * โมเดลถูก render ด้วย attachable ซึ่ง Bedrock แสดงก็ต่อเมื่อไอเท็มอยู่ในช่องอุปกรณ์
 * ทุกสกินมีไอเท็มของตัวเอง 1 ตัว (wornId) ไอคอนโปร่งใส -> ช่องดูว่างแต่โมเดลอยู่บนตัว
 *
 * ผู้เล่นไม่ต้องมีไอเท็มอะไรเลย เปิดเมนูแล้วกดใส่ สคริปต์สร้างตัวนั้นให้เอง
 *
 * ต้องตรงกับไฟล์ที่ tools/gen_clothes.py สร้าง (items/ + attachables/)
 */
export const COSMETICS = [
    {
        id: "bunny:clothes",
        slot: EquipmentSlot.Chest, // ตรงกับ "slot.armor.chest" ใน item json
        name: "ชุด (Outfit)",
        icon: "textures/items/clothe",
        skins: [
            { name: "ชุดเมด (Maid Dress)", wornId: "bunny:clothes_w1" },
            { name: "ชุดเล่นผู้ชาย (Men's Casual)", wornId: "bunny:clothes_w2" },
            { name: "ชุดคุณนายตื่นสายสีขาว (White Lounge Dress)", wornId: "bunny:clothes_w3" },
            { name: "ชุดคุณนายตื่นสายสีดำ (Black Lounge Dress)", wornId: "bunny:clothes_w4" },
            { name: "ชุดอาบน้ำหญิง (Women's Bathrobe)", wornId: "bunny:clothes_w5" },
            { name: "ชุดว่ายน้ำหญิง (Women's Swimsuit)", wornId: "bunny:clothes_w6" },
            { name: "ชุดอาบน้ำชาย (Men's Bathrobe)", wornId: "bunny:clothes_w7" },
        ],
    },
    {
        id: "bunny:head",
        slot: EquipmentSlot.Head, // "slot.armor.head"
        name: "ทรงผม (Hairstyle)",
        icon: "textures/items/head",
        skins: [
            { name: "โรซาเรีย (Rosaria)", wornId: "bunny:head_w1" },
            { name: "โรซาลีน (Rosaline)", wornId: "bunny:head_w2" },
            { name: "ดันเต ริชชี่ (Dante Ricci)", wornId: "bunny:head_w3" },
        ],
    },
    {
        id: "bunny:headband",
        slot: EquipmentSlot.Offhand, // "slot.weapon.offhand" - โมเดลขึ้นที่หัวอยู่ดี เพราะผูกกระดูก head
        name: "ที่คาดผม (Headband)",
        icon: "textures/items/headband",
        skins: [
            { name: "ที่คาดผมเมด (Maid Headband)", wornId: "bunny:headband_w1" },
        ],
    },
];

/** ค้นจาก typeId - รับได้ทุกสกิน */
export const COSMETIC_BY_ID = new Map();
for (const c of COSMETICS) {
    COSMETIC_BY_ID.set(c.id, c);
    for (const s of c.skins) COSMETIC_BY_ID.set(s.wornId, c);
}

/** typeId ทั้งหมดที่ถือว่า "กำลังใส่อยู่" เมื่อเจอในช่องอุปกรณ์ */
export const WORN_IDS = new Set();
for (const c of COSMETICS) for (const s of c.skins) WORN_IDS.add(s.wornId);

/** ช่องอุปกรณ์ทั้งหมดที่ใช้ (ไม่ซ้ำ) */
export const USED_SLOTS = [...new Set(COSMETICS.map((c) => c.slot))];

/** ชื่อไทยของช่องที่ชิ้นนี้ใช้ */
export function cosmeticSlotName(cosmetic) {
    return slotLabel(cosmetic.slot);
}

export function isWornVariant(typeId) {
    return typeId !== undefined && WORN_IDS.has(typeId);
}

/** ลำดับสกินของ wornId นี้ (-1 = ไม่ใช่) */
export function skinIndexOfWornId(cosmetic, typeId) {
    return cosmetic.skins.findIndex((s) => s.wornId === typeId);
}

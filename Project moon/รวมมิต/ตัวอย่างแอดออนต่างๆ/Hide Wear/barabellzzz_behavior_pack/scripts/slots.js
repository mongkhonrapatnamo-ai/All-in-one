import { EquipmentSlot } from "@minecraft/server";

/**
 * ผังช่องจอง (mirror slots)
 * -------------------------------------------------------------
 * container ของผู้เล่นมี 36 ช่อง
 *   0-8   = แถบไอเท็มด่วน (hotbar)
 *   9-17  = แถวบนสุดของกระเป๋า  → 17 คือช่องขวาสุด
 *   18-26 = แถวกลาง
 *   27-35 = แถวล่าง
 *
 * แอดออนกินมุมขวาบน แถวบนสุด นับจากขวาไปซ้าย 5 ช่อง = 17, 16, 15, 14, 13
 * แต่ละช่องผูกกับช่องอุปกรณ์จริงแบบ 1:1 เพื่อ "พักของ" ที่ถูกคอสเมติกดันออกมา
 *
 *      13        14        15       16        17
 *   มือรอง   รองเท้า   กางเกง   เกราะอก   หมวก
 *
 * ถ้าเลย์เอาต์ในเกมไม่ตรง (แถวบน/ล่างสลับกัน) แก้ที่ index ในตารางนี้ที่เดียวจบ
 */
export const MIRROR_SLOTS = [
    { equip: EquipmentSlot.Head, index: 17, label: "หมวก", pos: 1 },
    { equip: EquipmentSlot.Chest, index: 16, label: "เกราะอก", pos: 2 },
    { equip: EquipmentSlot.Legs, index: 15, label: "กางเกง", pos: 3 },
    { equip: EquipmentSlot.Feet, index: 14, label: "รองเท้า", pos: 4 },
    { equip: EquipmentSlot.Offhand, index: 13, label: "มือรอง", pos: 5 },
];

const BY_EQUIP = new Map(MIRROR_SLOTS.map((m) => [m.equip, m]));
const BY_INDEX = new Map(MIRROR_SLOTS.map((m) => [m.index, m]));

/** index ของช่องจองที่คู่กับช่องอุปกรณ์นี้ (-1 = ไม่มีช่องจอง เช่น mainhand) */
export function mirrorIndexOf(equipSlot) {
    return BY_EQUIP.get(equipSlot)?.index ?? -1;
}

/** ชื่อไทยของช่องอุปกรณ์ */
export function slotLabel(equipSlot) {
    return BY_EQUIP.get(equipSlot)?.label ?? String(equipSlot);
}

/** ช่องนี้เป็นช่องจองหรือไม่ */
export function isReservedIndex(index) {
    return BY_INDEX.has(index);
}

/** คำอธิบายตำแหน่งช่องจอง ใช้ในข้อความแจ้งผู้เล่น */
export function mirrorPositionText(equipSlot) {
    const m = BY_EQUIP.get(equipSlot);
    if (!m) return "";
    return `ช่องจองที่ ${m.pos} นับจากขวา (แถวบนของกระเป๋า)`;
}

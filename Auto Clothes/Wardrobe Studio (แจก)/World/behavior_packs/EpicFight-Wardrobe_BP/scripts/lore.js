import { world, system, EquipmentSlot } from "@minecraft/server";
import { cooldownLeft, cooldownOf, takeBanner } from "./core";

/**
 * คำอธิบายสกิล + สถานะคูลดาวน์
 *
 *  1. เขียนวิธีใช้ลงใน "lore" ของไอเทม (แบบเดียวกับ [RPG]Elemental Weapon)
 *     -> ชี้ไอเทมในกระเป๋าก็เห็นว่ากดยังไง คูลดาวน์เท่าไร
 *  2. ตอนถืออาวุธอยู่ โชว์คูลดาวน์ที่เหลือของทั้ง 3 สกิลบนแถบล่าง
 *     ●  = พร้อมใช้      ตัวเลข = เหลืออีกกี่วินาที
 *
 * อยากแก้ชื่อสกิล/คำอธิบาย แก้ที่ตาราง WEAPONS ก้อนเดียวจบ
 * (ตัวเลขคูลดาวน์ดึงมาจาก CFG ของไฟล์สกิลเองอัตโนมัติ ไม่ต้องแก้สองที่)
 */

const WEAPONS = new Map([
    ["mb:axe", {
        color: "§6",
        title: "ขวานดารา",
        skills: [
            { id: "axe1", name: "ขวานดาวผ่า", how: "Sneak + Click", note: "ฟันลงพื้น 8 บล็อก โดนกลาง 32 ดาเมจ" },
            { id: "axe2", name: "วงล้อดารา", how: "Sneak + Hold", note: "หมุนกวาดรอบตัว 8 บล็อก เดินได้" },
            { id: "axe3", name: "ดาวถล่มพิภพ", how: "Sneak + Jump", note: "ฟาดลงพื้นทันที รัศมี 12 บล็อก" },
        ],
    }],
    ["mb:onimaru_kunitsuna", {
        color: "§b",
        title: "Onimaru Kunitsuna",
        skills: [
            { id: "katana1", name: "พุ่งฟัน", how: "Sneak + Click", note: "พุ่งไปข้างหน้า 8 บล็อก แล้วปิดท่ารัว 5 ครั้ง" },
            { id: "katana2", name: "คลื่นดาบ", how: "Sneak + Hold", note: "ปล่อยคลื่นสองลูก ไกล 18 บล็อก" },
            { id: "katana3", name: "กวาดเขต", how: "Sneak + Jump", note: "กวาดกล่อง 8x8x8 ข้างหน้า แล้วปิดท่ารัว 5 ครั้ง" },
        ],
    }],
    ["mb:dagger", {
        color: "§8",
        title: "มีดคู่เงา",
        skills: [
            { id: "dagger1", name: "พุ่งเงา", how: "Sneak + Click", note: "พุ่ง 8 บล็อก ทิ้งรอยดาเมจ 2 วิ" },
            { id: "dagger2", name: "ยกเป้าขึ้นฟ้า", how: "Sneak + Hold", note: "ล็อกเป้า 4 บล็อก หายตัวลอยขึ้น 5 แล้วดีดคนละทาง" },
            { id: "dagger3", name: "อัลติ — ระบำเงา", how: "Sneak + Jump", note: "กวาดเป็นหมู่ 12 บล็อก ขยับไม่ได้" },
        ],
    }],
    ["mb:dark_spear", {
        color: "§5",
        title: "Dark Spear",
        skills: [
            { id: "spear1", name: "คลื่นอเวจี", how: "Sneak + Click", note: "คลื่นม่วงดำ 3 ลูก ไกล 22 บล็อก กว้าง 9 ดาเมจ 20" },
            { id: "spear2", name: "ตาข่ายเงาดาบ", how: "Sneak + Hold", note: "รอยดาบรอบตัว 20 บล็อก ดาเมจ 10 x 5 รอบ" },
            { id: "spear3", name: "อัลติ — อสนีอเวจี", how: "Sneak + Jump", note: "สายฟ้าผ่าลงตัว ดาเมจรอบตัว 15 x 2 + สโล แล้วยิงสายฟ้าไกล 30 บล็อก (ชนบล็อกหยุด) ดาเมจ 100" },
        ],
    }],
    ["mb:yume_katana", {
        color: "§d",
        title: "Yume Katana",
        skills: [
            { id: "ykatana1", name: "ปราณจันทรา ท่า 7", how: "Sneak + Click", note: "ฟันไปข้างหน้า 5 แฉก กว้าง 15 ยาว 15 ดาเมจ 25" },
            { id: "ykatana2", name: "ปราณจันทรา ท่า 14", how: "Sneak + Hold", note: "ฟันรอบตัว ระยะ 20 ดาเมจ 40" },
            { id: "ykatana3", name: "อัลติ — จันทร์ร่วง", how: "Sneak + Jump", note: "ฟันรอบตัว 10 ครั้ง x 10 ระยะ 30 แล้วได้บัพเบอร์เซิร์ก / หลังใช้มึนหัว 5 วิ" },
        ],
    }],
]);

// ---------------- 1. เขียน lore ลงไอเทม ----------------

function loreFor(weapon) {
    const lines = [];
    for (const s of weapon.skills) {
        if (lines.length) lines.push("");
        const cd = cooldownOf(s.id);
        lines.push(`${weapon.color}${s.name}`);
        lines.push(`§7 ${s.how}  §8|  §7CD ${cd}s`);
        if (s.note) lines.push(`§8 ${s.note}`);
    }
    return lines;
}

function applyLore(item) {
    if (!item?.setLore) return false;
    const weapon = WEAPONS.get(item.typeId);
    if (!weapon) return false;
    const want = loreFor(weapon);
    let current = [];
    try { current = item.getLore() ?? []; } catch { }
    if (current.length === want.length && current.every((l, i) => l === want[i])) return false;
    try { item.setLore(want); } catch { return false; }
    return true;
}

// ไม่ต้องถี่ — lore เปลี่ยนก็ต่อเมื่อเราแก้ตารางนี้เอง
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        const inv = player.getComponent("inventory")?.container;
        if (inv) {
            for (let i = 0; i < inv.size; i++) {
                const item = inv.getItem(i);
                if (applyLore(item)) inv.setItem(i, item);
            }
        }
        const eq = player.getComponent("equippable");
        if (!eq) continue;
        for (const slot of [EquipmentSlot.Mainhand, EquipmentSlot.Offhand]) {
            let item;
            try { item = eq.getEquipment(slot); } catch { continue; }
            if (applyLore(item)) {
                try { eq.setEquipment(slot, item); } catch { }
            }
        }
    }
}, 40);

// ---------------- 2. สถานะคูลดาวน์บนแถบล่าง ----------------

function statusLine(player, weapon) {
    const parts = [];
    for (let i = 0; i < weapon.skills.length; i++) {
        const s = weapon.skills[i];
        const left = cooldownLeft(player, s.id);
        parts.push(left <= 0
            ? `§a${i + 1}●`
            : `§c${i + 1} ${left < 10 ? left.toFixed(1) : Math.ceil(left)}s`);
    }
    return `${weapon.color}${weapon.title}  §8|  ${parts.join("  §8/  ")}`;
}

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let held;
        try {
            held = player.getComponent("equippable")?.getEquipment(EquipmentSlot.Mainhand);
        } catch { continue; }
        const weapon = held && WEAPONS.get(held.typeId);
        if (!weapon) continue;
        // มีข้อความสด ๆ จากการร่ายสกิลอยู่ก็ให้ตัวนั้นชนะไปก่อน
        const text = takeBanner(player) ?? statusLine(player, weapon);
        try { player.onScreenDisplay.setActionBar(text); } catch { }
    }
}, 5);

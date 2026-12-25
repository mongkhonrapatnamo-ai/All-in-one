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
    ["mb:gothic_sword", {
        color: "§d",
        title: "Gothic Sword",
        intro: ["§fถือไว้ §7ได้ Speed I ตลอด"],   // (21 ต.ค. 23:20) บัพตอนถือ (skill_gothic.js HOLD)
        skills: [
            { id: "gothic1", name: "พรแห่งรัตติกาล", how: "Sneak + Click", note: "ฟื้นเลือด 5 หัวใจ + Regeneration II 10 วิ ล้างพิษ/เหี่ยวเฉา/บัพลบ" },
            { id: "gothic2", name: "คลื่นพลังรอบตัว", how: "Sneak + Hold", note: "ดาเมจ 50 รอบตัว + Slowness I 10 วิ / ผู้ใช้ Strength I 10 วิ" },
            { id: "gothic3", name: "พันธะแห่งวงเวท", how: "Sneak + Jump", note: "วงพลังใหญ่ 13 วิ ตีทุก 1.3 วิ ครั้งละ 20 (10 ครั้ง) / ผู้ใช้ Resistance I + Regen I 13 วิ" },   // (23 ต.ค.) 6 -> 13 วิ / (21 ต.ค. 23:00) เดิม 5 ครั้ง ห่าง 2 วิ / บัพ 10 วิ
        ],
    }],
    // (18 ต.ค.) ธนู (bow.js) — (23 ต.ค.) เปลี่ยนเป็นโมเดล sci-fi ชื่อ Sci-Fi Bow (เดิม Pink Bow)
    // (18 ต.ค.) หอก Lance ไม่มีสกิล — ปาได้แบบตรีศูล (lance_throw.js)
]);

// ---------------- 1. เขียน lore ลงไอเทม ----------------

function loreFor(weapon) {
    const lines = [...(weapon.intro ?? [])];   // (18 ต.ค.) บรรทัดอธิบายก่อนสกิล (ธนู / หอกปา)
    for (const s of weapon.skills) {
        if (lines.length) lines.push("");
        const cd = cooldownOf(s.id);
        lines.push(`${weapon.color}${s.name}`);
        lines.push(`§7 ${s.how}  §8|  §7CD ${cd}s`);
        if (s.note) lines.push(`§8 ${s.note}`);
    }
    for (const s of weapon.extra ?? []) {     // (21 ต.ค.) ตีพิเศษ (ไม่ใช่สกิล — คูลดาวน์ตั้งในตาราง)
        if (lines.length) lines.push("");
        lines.push(`${weapon.color}${s.name}`);
        lines.push(`§7 ${s.how}  §8|  §7CD ${s.cd}s`);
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
    for (const s of weapon.extra ?? []) {     // (21 ต.ค.) ตีพิเศษ
        const left = cooldownLeft(player, s.id);
        parts.push(left <= 0 ? `§a${s.label}●` : `§c${s.label} ${left < 10 ? left.toFixed(1) : Math.ceil(left)}s`);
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
        if (!weapon || !weapon.skills.length) continue;
        // มีข้อความสด ๆ จากการร่ายสกิลอยู่ก็ให้ตัวนั้นชนะไปก่อน
        const text = takeBanner(player) ?? statusLine(player, weapon);
        try { player.onScreenDisplay.setActionBar(text); } catch { }
    }
}, 5);

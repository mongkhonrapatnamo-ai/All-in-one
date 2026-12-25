import { world, system, EquipmentSlot } from "@minecraft/server";
import { cooldownLeft, cooldownOf, takeBanner } from "./core";
import { hooks } from "./upgrade/hooks";   // (upgrade 12 Nov) optional hook: energy gauge merged into this action bar (upgrade/gauge.js)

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
            { id: "axe2", name: "วงล้อดารา", how: "Sneak + Hold", note: "หมุนกวาดรอบตัว 8 บล็อก ดาเมจ 10 x 5 เดินได้" },
            { id: "axe3", name: "ดาวถล่มพิภพ", how: "Sneak + Jump", note: "ฟาดลงพื้นทันที รัศมี 12 บล็อก" },
        ],
    }],
    ["mb:onimaru_kunitsuna", {
        color: "§b",
        title: "Onimaru Kunitsuna",
        skills: [
            { id: "katana1", name: "พุ่งฟัน", how: "Sneak + Click", note: "พุ่งไปข้างหน้า 8 บล็อก แล้วปิดท่ารัว 5 ครั้ง" },
            { id: "katana2", name: "คลื่นดาบ", how: "Sneak + Hold", note: "ปล่อยคลื่นสองลูก ไกล 18 บล็อก" },
            { id: "katana3", name: "กวาดเขต", how: "Sneak + Jump", note: "ฟันกล่อง 8x8x8 ข้างหน้า 4 ครั้ง ครั้งละ 15 แล้วปิดท่ารัว 5 ครั้ง" },
        ],
    }],
    ["mb:dagger", {
        color: "§8",
        title: "มีดคู่เงา",
        skills: [
            { id: "dagger1", name: "พุ่งเงา", how: "Sneak + Click", note: "พุ่ง 8 บล็อก ทิ้งรอยดาเมจ 2 วิ" },
            { id: "dagger2", name: "ยกเป้าขึ้นฟ้า", how: "Sneak + Hold", note: "ล็อกเป้า 4 บล็อก ลอยขึ้น 5 แล้วดีดคนละทาง / ไม่โดนดาเมจระหว่างใช้" },
            { id: "dagger3", name: "อัลติ — ระบำเงา", how: "Sneak + Jump", note: "กวาดเป็นหมู่ 12 บล็อก ขยับไม่ได้ / ไม่โดนดาเมจระหว่างใช้" },
        ],
    }],
    ["mb:dark_spear", {
        color: "§5",
        title: "Dark Spear",
        skills: [
            { id: "spear1", name: "คลื่นอเวจี", how: "Sneak + Click", note: "คลื่นม่วงดำ 3 ลูก ไกล 22 บล็อก กว้าง 9 ดาเมจ 40" },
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
    ["mb:guitasyckle", {
        color: "§5",
        title: "Guitasyckle",
        skills: [
            { id: "guitar1", name: "ริฟฟ์วงโค้ง", how: "Sneak + Click", note: "ฟาดเป็นวงโค้งข้างหน้า ดาเมจ 35" },
            { id: "guitar2", name: "เบสกระแทก", how: "Sneak + Hold", note: "ตัวโน้ตเบสกระแทกพื้นรอบตัว 5 วิ ตัวโน้ตละ 25" },
            { id: "guitar3", name: "คลื่นเสียง", how: "Sneak + Jump", note: "เหวี่ยงเคียวเป็นวงกว้าง ปล่อยคลื่นเสียง 4 วิ คลื่นละ 25" },
        ],
    }],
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
    ["mb:bow", {
        color: "§d",
        title: "Sci-Fi Bow",
        intro: ["§fยิงปกติ §7คลิกขวาค้างง้าง แล้วปล่อย (ย่อง้างได้ เดินได้)", "§8 ลูกธนูปกติ ดาเมจ 20 (ง้างสุด 0.6 วิ) + แรงพุ่งสีขาวชมพู", ""],
        skills: [
            { id: "bow1", name: "ธนูระเบิด", how: "Sneak + Click", note: "ดาเมจ 18 ทุกตัวรอบจุดที่โดน 6 บล็อก + ประกายไฟสีทองชมพู" },
            { id: "bow2", name: "ธนูสายฟ้า", how: "Sneak + Jump", note: "ดาเมจ 8 + สตั้น 2 วิ สโลว์ถึง 4 วิ + สายฟ้าสีม่วงชมพู" },
        ],
    }],
    // (18 ต.ค.) หอก Lance ไม่มีสกิล — ปาได้แบบตรีศูล (lance_throw.js)
    ["mb:lance", {
        color: "§f",
        title: "Spear",
        intro: ["§fปาหอก §7คลิกขวาค้าง 0.5 วิ แล้วปล่อย", "§8 ปาแบบตรีศูล ดาเมจ 15 / ปักที่ตก เดินไปเก็บคืน"],
        skills: [],
    }],
    ["mb:aegis_shield", {
        color: "§b",
        title: "Aegis Shield",
        intro: ["§fยกโล่ §7ย่อตัว (Sneak)", "§8 กันดาเมจหมด 100% ทุกทิศ", ""],   // (19 ต.ค.) เดิมกดค้าง / (21 ต.ค.) ท่ายกโล่ = ท่าย่อของผู้ใช้
        // (21 ต.ค.) ตีครั้งที่ 3 = ตีพิเศษ (combo.js bash) — คูลดาวน์เก็บแบบสกิล (mb:cd_shield_bash) โชว์ในแถบล่างต่อท้ายสกิล
        extra: [{ id: "shield_bash", name: "ตีพิเศษ: พุ่งโล่", how: "ตีครั้งที่ 3", cd: 10, label: "ตีพิเศษ",
                  note: "พุ่ง 3 บล็อก กระแทกทุกตัวในทาง (กล่อง 2x2) ดาเมจ 15 + สตั้น 1 วิ" }],
        skills: [
            { id: "shield1", name: "ปฏิญาณผู้พิทักษ์", how: "Sneak + Click", note: "ยกโล่ วงฮีล 10 บล็อก 10 วิ: Instant Health III + Regen II / ผู้ใช้ Resistance III" },
            { id: "shield2", name: "พลังแห่งความมืด", how: "Sneak + Hold", note: "วงมืด 10 บล็อก 10 วิ: ศัตรูติด Blindness III + Weakness II / ผู้ใช้ Speed III" },
            { id: "shield3", name: "ผนึกระเบิด", how: "Sneak + Jump", note: "ชาร์จพลัง ศัตรูรอบตัวโดนดูดเข้า + ช้าลง แล้วระเบิด รัศมี 15 ลดเลือดทุกคน (ยกเว้นผู้ใช้) 50 + กระเด็น + ช้าลง 4 วิ / ไม่โดนดาเมจระหว่างใช้" },   // (21 ต.ค.) เดิม "ชาร์จ 5 วิ" (ท่าใหม่ระเบิดวิ 2.15)
        ],
    }],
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
        // (upgrade 12 Nov) one writer, one line: the gauge module returns "gauge | banner-or-cooldowns"; no hook = old text
        const banner = takeBanner(player);
        let text;
        try { text = hooks.actionBar ? hooks.actionBar(player, weapon, banner, statusLine(player, weapon)) : undefined; } catch { text = undefined; }
        text = text ?? banner ?? statusLine(player, weapon);
        try { player.onScreenDisplay.setActionBar(text); } catch { }
    }
}, 5);

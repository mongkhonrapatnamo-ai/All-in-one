import { world, system, EquipmentSlot } from "@minecraft/server";

/* ============ ถืออาวุธ Epic Fight มือขวา -> มือซ้ายต้องว่าง ============ */
// ของที่อยู่ในมือซ้ายจะถูกคืนเข้ากระเป๋าให้ (กระเป๋าเต็มถึงจะทิ้งลงพื้น)
// (ย้ายมาจาก spear_skill.js ตอนถอดหอก mb:spear ออก 17 ก.ย. — โค้ดเดิมเป๊ะ เหลือแค่คาตานะ)
const NO_OFFHAND = new Set(["mb:onimaru_kunitsuna", "mb:yume_katana"]);   // (4 ต.ค.) คาตานะ Yume = แบบคาตานะ
// (18 ก.ย.) อาวุธ Epic Fight ใส่มือซ้ายแล้วไปอยู่ "หลัง" ไม่ได้อยู่ในมือซ้ายจริง -> ปล่อยไว้ได้
const BACK_OK = new Set(["mb:onimaru_kunitsuna", "mb:axe", "mb:dagger", "mb:dark_spear", "mb:yume_katana", "mb:yume_shirokane", "mb:reigirisu", "mb:guitasyckle", "mb:gothic_sword", "mb:aegis_shield", "mb:lance", "mb:bow"]);   // (8 ต.ค.) ชุดใหม่ใส่มือซ้าย = เก็บ

system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        if (!player?.isValid) continue;

        let equippable, main, off;
        try {
            equippable = player.getComponent("minecraft:equippable");
            main = equippable?.getEquipment(EquipmentSlot.Mainhand);
            off = equippable?.getEquipment(EquipmentSlot.Offhand);
        } catch { continue; }
        if (!off || !main || !NO_OFFHAND.has(main.typeId)) continue;
        if (BACK_OK.has(off.typeId)) continue;

        try {
            const container = player.getComponent("minecraft:inventory")?.container;
            if (container && container.emptySlotsCount > 0) container.addItem(off);
            else player.dimension.spawnItem(off, player.location);
            equippable.setEquipment(EquipmentSlot.Offhand, undefined);
        } catch { }
    }
}, 5);

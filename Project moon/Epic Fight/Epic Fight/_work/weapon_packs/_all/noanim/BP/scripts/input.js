import { world, system } from "@minecraft/server";

/**
 * ปุ่มสกิล — จับจากสคริปต์ล้วน (แพ็กนี้ไม่มี BP/entities/player.json ให้ใช้คู่ตู้เสื้อผ้า Clothes ได้)
 *   สกิล 1  ย่อ + ตี (ตีลมก็ได้)  -> world.afterEvents.playerSwingStart (swingSource "Attack")
 *                                  (เกมเก่าที่ไม่มี event นี้ -> ตีโดนตัว/บล็อกเท่านั้น: entityHitEntity / entityHitBlock)
 *   สกิล 2  ย่อ + คลิกขวาค้าง      -> world.afterEvents.itemStartUse  (ไอเทมมี food + use_modifiers)
 *   สกิล 3  ย่อ + กระโดด          -> player.isSneaking + player.isJumping (จังหวะเริ่มกระโดด)
 * ทุกทางลงท้ายด้วย tag mbc_<อาวุธ><เลข> แล้ว core.js เก็บไปร่าย (กดซ้อนในเฟรมเดียวกัน = tag เดียว)
 *   อาวุธที่เป็น { ปุ่ม: สกิล } (ธนู) = ปุ่มนั้นได้สกิลที่ระบุ / ปุ่มที่ไม่มี = ไม่ทำอะไร (ธนู ย่อ+คลิกขวาค้าง = ง้างยิง)
 * สร้างโดย tools/build_noanim.py
 */
const WEAPON = {"mb:axe": "axe", "mb:dagger": "dagger", "mb:onimaru_kunitsuna": "katana", "mb:dark_spear": "spear", "mb:yume_katana": "ykatana", "mb:gothic_sword": "gothic", "mb:guitasyckle": "guitar", "mb:aegis_shield": "shield", "mb:bow": {"1": "bow1", "3": "bow2"}};

function heldWeapon(player) {
    try {
        const item = player.getComponent("equippable")?.getEquipment("Mainhand");
        return item ? WEAPON[item.typeId] : undefined;
    } catch {
        return undefined;
    }
}

function fire(player, weapon, n) {
    const id = typeof weapon === "string" ? `${weapon}${n}` : weapon[n];
    if (!id) return;
    try { player.addTag(`mbc_${id}`); } catch { }
}

// ---- สกิล 3: ย่อ + กระโดด ----
const wasJumping = new Map();
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let jumping = false;
        try { jumping = !!player.isJumping; } catch { }
        const before = wasJumping.get(player.id) ?? false;
        wasJumping.set(player.id, jumping);
        if (!jumping || before || !player.isSneaking) continue;
        const w = heldWeapon(player);
        if (w) fire(player, w, 3);
    }
}, 1);
world.afterEvents.playerLeave.subscribe((e) => wasJumping.delete(e.playerId));

// ---- สกิล 2: ย่อ + คลิกขวาค้าง ----
world.afterEvents.itemStartUse.subscribe((e) => {
    const player = e.source;
    if (player?.typeId !== "minecraft:player" || !player.isSneaking) return;
    const w = WEAPON[e.itemStack?.typeId];
    if (w) fire(player, w, 2);
});

// ---- สกิล 1: ย่อ + ตี ----
const swing = world.afterEvents.playerSwingStart;
if (swing) {
    swing.subscribe((e) => {
        if (String(e.swingSource) !== "Attack" || !e.player?.isSneaking) return;
        const w = heldWeapon(e.player);
        if (w) fire(e.player, w, 1);
    });
} else {
    const onHit = (e) => {
        const player = e.damagingEntity;
        if (player?.typeId !== "minecraft:player" || !player.isSneaking) return;
        const w = heldWeapon(player);
        if (w) fire(player, w, 1);
    };
    world.afterEvents.entityHitEntity.subscribe(onHit);
    world.afterEvents.entityHitBlock.subscribe(onHit);
}

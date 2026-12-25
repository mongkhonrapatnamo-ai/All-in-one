// ตัวอย่างการเรียก @minecraft/server 2.x ที่ถูกต้อง — ให้ AI เดาโค้ดต่อ (แบบ Copilot) เห็นรูปแบบจริง ไม่แต่ง API เอง
// (อ่านจาก index.d.ts 2.7.0 + รูปแบบที่ใช้ได้จริงใน gen_fx.js / แพ็กของ Moonveil Bunny)
import { world, system, EntityDamageCause, EquipmentSlot, ItemStack, MolangVariableMap } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";

world.afterEvents.itemUse.subscribe((ev) => {
    const player = ev.source;
    if (ev.itemStack?.typeId !== "mb:example") return;
    const dim = player.dimension;
    const dir = player.getViewDirection();
    const eyes = player.getHeadLocation();
    const front = { x: player.location.x + dir.x * 2, y: player.location.y + 1, z: player.location.z + dir.z * 2 };
    dim.playSound("mob.blaze.shoot", player.location, { volume: 1, pitch: 1.2 });
    dim.spawnParticle("minecraft:basic_flame_particle", eyes);
    dim.spawnEntity("minecraft:wolf", front);
    dim.createExplosion(front, 2, { breaksBlocks: false, source: player });
    for (const e of dim.getEntities({ location: player.location, maxDistance: 5, excludeTypes: ["minecraft:item"] })) {
        if (e.id === player.id) continue;
        e.applyDamage(6, { cause: EntityDamageCause.magic, damagingEntity: player });
        e.applyImpulse({ x: dir.x * 0.8, y: 0.4, z: dir.z * 0.8 });
    }
    const hit = player.getEntitiesFromViewDirection({ maxDistance: 16 })[0]?.entity;
    hit?.addEffect("slowness", 60, { amplifier: 2, showParticles: true });
    player.addEffect("speed", 100, { amplifier: 1 });
    player.applyKnockback({ x: dir.x * 2, z: dir.z * 2 }, 0.4);
    player.teleport(front, { keepVelocity: false });
    player.onScreenDisplay.setActionBar("§eสกิลพร้อม");
    player.onScreenDisplay.setTitle("§cBOOM", { subtitle: "", fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
    player.sendMessage("§aใช้สกิลแล้ว");
    player.runCommand("playanimation @s animation.player.wave");
    const hp = player.getComponent("minecraft:health");
    hp?.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + 4));
    const held = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack("minecraft:apple", 1));
    player.setDynamicProperty("mb:mana", 100);
    system.runTimeout(() => { if (player.isValid) player.sendMessage("1 วิผ่านไป"); }, 20);
});

world.afterEvents.entityHitEntity.subscribe((ev) => {
    const attacker = ev.damagingEntity, target = ev.hitEntity;
    if (attacker?.typeId !== "minecraft:player") return;
    target.setOnFire(4, true);
});

world.afterEvents.entityHurt.subscribe((ev) => {
    const victim = ev.hurtEntity, source = ev.damageSource.damagingEntity;
    if (victim.typeId === "minecraft:player" && source) source.applyDamage(ev.damage * 0.3);
}, { entityTypes: ["minecraft:player"] });

system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        if (player.isSneaking) player.addEffect("night_vision", 220, { showParticles: false });
    }
}, 20);

system.beforeEvents.startup.subscribe((init) => {
    // ลงทะเบียน custom command / custom component ตรงนี้ (2.x)
});

async function showMenu(player) {
    const form = new ActionFormData().title("เมนู").body("เลือก").button("ฮีล").button("วาร์ป");
    const res = await form.show(player);
    if (res.canceled) return;
    if (res.selection === 0) player.addEffect("instant_health", 1);
}

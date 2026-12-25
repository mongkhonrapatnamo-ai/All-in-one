import { world, system, EntityDamageCause } from "@minecraft/server";

/**
 * ===== Deep Wound =====
 * ไอเทม: mb:deep_wound
 * ทุกการตีธรรมดา (melee) จะให้พลัง Deep Wound กับศัตรู
 * ดาเมจ: เสียเลือด 5 HP/วินาที นาน 4 วินาที (รวม 20 HP)
 * คูลดาวน์: 8 วินาที (ต่อผู้เล่น 1 คน)
 */

const WEAPON_ID = "mb:deep_wound";

const COOLDOWN_TICKS = 8 * 20;      // 8 วินาที
const TICK_INTERVAL = 20;           // ดาเมจทุก 1 วินาที (20 ticks)
const TICK_COUNT = 4;               // ทำงาน 4 ครั้ง = 4 วินาที
const DAMAGE_PER_TICK = 5;          // 5 HP ต่อครั้ง

// คูลดาวน์ต่อผู้เล่น: playerId -> tick ที่คูลดาวน์จะหมด
const cooldowns = new Map();

// กันไม่ให้เลือดไหลซ้อนกันในเป้าหมายเดียวกัน: targetId -> true ระหว่างที่เลือดไหลอยู่
const bleeding = new Set();

world.afterEvents.entityHitEntity.subscribe((event) => {
    const { damagingEntity: attacker, hitEntity: target } = event;

    if (!attacker || attacker.typeId !== "minecraft:player") return;
    if (!target || !target.isValid()) return;

    const equippable = attacker.getComponent("minecraft:equippable");
    const mainhand = equippable?.getEquipment("Mainhand");
    if (!mainhand || mainhand.typeId !== WEAPON_ID) return;

    const currentTick = system.currentTick;
    const readyAt = cooldowns.get(attacker.id) ?? 0;
    if (currentTick < readyAt) return; // ยังติดคูลดาวน์อยู่

    // ตั้งคูลดาวน์
    cooldowns.set(attacker.id, currentTick + COOLDOWN_TICKS);

    applyDeepWound(target);
});

function applyDeepWound(target) {
    if (!target.isValid()) return;
    if (bleeding.has(target.id)) return; // เลือดกำลังไหลอยู่แล้ว ไม่ซ้อนสแต็ก

    bleeding.add(target.id);

    let ticksLeft = TICK_COUNT;

    const intervalId = system.runInterval(() => {
        ticksLeft--;

        if (!target.isValid()) {
            bleeding.delete(target.id);
            system.clearRun(intervalId);
            return;
        }

        try {
            target.applyDamage(DAMAGE_PER_TICK, {
                cause: EntityDamageCause.magic,
            });
        } catch {
            // เป้าหมายอาจตายหรือถูกลบไปแล้ว
        }

        if (ticksLeft <= 0 || !target.isValid()) {
            bleeding.delete(target.id);
            system.clearRun(intervalId);
        }
    }, TICK_INTERVAL);
}

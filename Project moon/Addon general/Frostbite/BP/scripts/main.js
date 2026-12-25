import { world } from "@minecraft/server";

world.afterEvents.entityHurt.subscribe((event) => {
    const attacker = event.damageSource.damagingEntity; // ผู้โจมตี
    const target = event.hurtEntity; // ศัตรูที่โดนโจมตี

    // 1. ตรวจสอบว่าผู้โจมตีคือ "ผู้เล่น"
    if (attacker && attacker.typeId === "minecraft:player") {
        
        // 2. ตรวจสอบช่องเก็บของเพื่อหา "เพชร"
        const inventory = attacker.getComponent("minecraft:inventory");
        
        if (inventory && inventory.container) {
            const container = inventory.container;
            let hasFrostbite = false;

            for (let i = 0; i < container.size; i++) {
                const item = container.getItem(i);
                if (item && item.typeId === "mb:frostbite") {
                    hasFrostbite = true;
                    break; 
                }
            }

            // 3. เงื่อนไข: ถ้ามีเพชรในตัว และศัตรูโดนตี
            if (hasFrostbite && target) {
                // คำนวณเวลา 6 วินาที (6 วินาที x 20 Ticks = 120 Ticks)
                const durationInTicks = 120; 

                // [ยัดเอฟเฟกต์ที่ 1]: สั่งแช่แข็งจอฟ้า+เลือดฟ้าแบบหิมะผง (Freezing)
                target.addEffect("freezing", durationInTicks, {
                    amplifier: 0
                });

                // [ยัดเอฟเฟกต์ที่ 2]: ลดความเร็ว (Slowness) เลเวล 4 เพื่อให้ศัตรูเดินอืดขยับแทบไม่ได้สมกับที่โดนแช่แข็ง
                target.addEffect("slowness", durationInTicks, {
                    amplifier: 4
                });
            }
        }
    }
});
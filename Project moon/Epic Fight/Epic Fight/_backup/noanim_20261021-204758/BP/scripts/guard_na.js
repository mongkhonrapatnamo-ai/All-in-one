import { world, system } from "@minecraft/server";

/**
 * (No Animation) ยกโล่ + กันดาเมจระหว่างสกิล — สร้างโดย tools/build_noanim.py
 *   แพ็กนี้ไม่มี BP/entities/player.json (ใช้คู่ตู้เสื้อผ้า Clothes) -> ไม่มี BP animation controller / damage_sensor ของตัวผู้เล่น
 *   ยกโล่: ถือโล่ Aegis + ย่อ = tag mbs_block (แพ็ก Epic Fight ติดจาก BP mb_input.ac.json) -> skill_shield.js ให้ Resistance V
 *   สกิล guard: true (โล่ 1-3) core.js ติด tag mbs_guard ระหว่างร่าย -> Resistance V ตลอดที่ติด
 *     (แพ็ก Epic Fight ใช้ damage_sensor = ไม่โดนเลยและไม่กระเด็น / แพ็กนี้ไม่เสียเลือดแต่ยังกระเด็น)
 */
const SHIELD = "mb:aegis_shield";
const GUARD_TICKS = 8;
const guarded = new Set();

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let held;
        try { held = player.getComponent("equippable")?.getEquipment("Mainhand")?.typeId; } catch { }
        const block = held === SHIELD && player.isSneaking;
        if (block !== player.hasTag("mbs_block")) {
            try { block ? player.addTag("mbs_block") : player.removeTag("mbs_block"); } catch { }
        }
        if (player.hasTag("mbs_guard")) {
            try { player.addEffect("resistance", GUARD_TICKS, { amplifier: 4, showParticles: false }); } catch { }
            guarded.add(player.id);
        } else if (guarded.delete(player.id)) {
            try {
                const ef = player.getEffect("resistance");
                if (ef && ef.amplifier === 4 && ef.duration <= GUARD_TICKS) player.removeEffect("resistance");
            } catch { }
        }
    }
}, 2);
world.afterEvents.playerLeave.subscribe((e) => guarded.delete(e.playerId));

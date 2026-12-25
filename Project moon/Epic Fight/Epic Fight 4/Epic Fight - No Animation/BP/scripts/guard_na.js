import { world, system } from "@minecraft/server";

/**
 * (No Animation) ยกโล่ + กันดาเมจระหว่างสกิล — สร้างโดย tools/build_noanim.py
 *   แพ็กนี้ไม่มี BP/entities/player.json (ใช้คู่ตู้เสื้อผ้า Clothes) -> ไม่มี BP animation controller / damage_sensor ของตัวผู้เล่น
 *   ยกโล่: ถือโล่ Aegis + ย่อ = tag mbs_block (แพ็ก Epic Fight ติดจาก BP mb_input.ac.json) -> skill_shield.js ให้ Resistance V
 *   สกิล guard: true (โล่ 1-3) core.js ติด tag mbs_guard ระหว่างร่าย -> Resistance V ตลอดที่ติด
 *     (แพ็ก Epic Fight ใช้ damage_sensor = ไม่โดนเลยและไม่กระเด็น / แพ็กนี้ไม่เสียเลือดแต่ยังกระเด็น)
 *   (24 ต.ค.) ผู้ใช้: "โล่ ทำให้มันกางกันได้เหมือนโล่ แล้วก็อนิเมชั่นการกันด้วย" (ย่อ = กาง แบบโล่ของเกม Bedrock)
 *     ท่ากัน: แขนขวาท่ากันโล่ของเกม (animation.player.shield_block_main_hand) เล่นด้วย playAnimation (ไม่มี player.entity.json)
 *             + โล่หันหน้าออก (attachable: na_shield_block) — มุมมองที่ 3
 *     กันแบบโล่: world.beforeEvents.entityHurt (ถ้าเกมมี) ยกเลิกดาเมจ = ไม่เสียเลือด ไม่กระเด็น ไม่สะดุ้ง (สาเหตุชุดเดียวกับ damage_sensor แพ็ก Epic Fight)
 *             ไม่มี event นี้ = เหลือ Resistance V แบบเดิม
 */
const SHIELD = "mb:aegis_shield";
const GUARD_TICKS = 8;
const guarded = new Set();
const BLOCK_ANIM = "animation.mb.na_shield_block";
const BLOCK_STOP = "!q.is_sneaking || !q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:aegis_shield')";
// ยกโล่ = กันแบบนี้ (entity_attack / projectile / ระเบิด / sonic_boom / mace / thorns / ram — แบบ player.json แพ็ก Epic Fight)
const BLOCKED = new Set(["entityAttack", "projectile", "entityExplosion", "blockExplosion", "sonicBoom", "maceSmash", "thorns", "ramAttack"]);

try {
    world.beforeEvents.entityHurt.subscribe((ev) => {
        const p = ev.hurtEntity;
        if (p?.typeId !== "minecraft:player") return;
        const cause = String(ev.damageSource?.cause ?? "");
        if ((p.hasTag("mbs_guard") && cause !== "void") || (p.hasTag("mbs_block") && BLOCKED.has(cause))) ev.cancel = true;
    });
} catch { }

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let held;
        try { held = player.getComponent("equippable")?.getEquipment("Mainhand")?.typeId; } catch { }
        const block = held === SHIELD && player.isSneaking;
        if (block !== player.hasTag("mbs_block")) {
            try { block ? player.addTag("mbs_block") : player.removeTag("mbs_block"); } catch { }
            if (block && !player.hasTag("mbs_guard")) {
                try { player.playAnimation(BLOCK_ANIM, { controller: "mb_na_shield", blendOutTime: 0.15, stopExpression: BLOCK_STOP }); } catch { }
            }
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

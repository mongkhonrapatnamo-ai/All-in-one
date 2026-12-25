import { world, system } from "@minecraft/server";

/**
 * ท่าตี 3 ไม้ของเคียว Yume Shirokane (ท่าจากแอดออนต้นฉบับ m_mamoji_attack) — สร้างโดย tools/build_noanim.py
 *   แพ็กนี้ไม่มี player.entity.json (ใช้คู่ Clothes) -> เล่นท่าบนตัวผู้เล่นด้วย player.playAnimation() แทน animation controller
 *   กติกาเดียวกับ controller.animation.m_mamoji.attack ต้นฉบับ:
 *     ตี (ไม่ย่อ — ย่อ+ตี = สกิล) -> ไม้ 1 -> 2 -> 3 -> 1 ... / ห่างเกิน 1.5 วิ = เริ่มไม้ 1 ใหม่
 *     ระหว่างท่ากดซ้ำไม่ตัดท่า / กดก่อนท่าจบไม่เกิน 0.3 วิ = จำไว้ ออกไม้ถัดไปทันทีที่ท่าจบ
 *   ท่าแขน/ลำตัว ทับท่าตีของเกม (ต้นฉบับปิด attack.rotations) / ขา-เอว-ราก บวกเพิ่มบนท่าเดิน (แบบต้นฉบับ)
 *   มุมมองที่ 1 ไม่เล่น (ท่าตัวคน) — คนอื่นยังเห็น
 */
const ITEM = "mb:yume_shirokane";
const STEPS = [0.2083, 0.25, 0.5];          // ความยาวแต่ละไม้ (วินาที) = เวลาออกจาก state ในต้นฉบับ
const RESET_TICKS = 30;           // 1.5 วิ
const BUFFER_TICKS = 6;           // 0.3 วิ
const STOP = "q.any_animation_finished || variable.is_first_person || !q.is_item_name_any('slot.weapon.mainhand', 0, '" + ITEM + "')";
const state = new Map();          // playerId -> { combo, busyUntil, queued }

function holding(player) {
    try { return player.getComponent("equippable")?.getEquipment("Mainhand")?.typeId === ITEM; } catch { return false; }
}

function strike(player) {
    const now = system.currentTick;
    const s = state.get(player.id) ?? { combo: 0, busyUntil: -1000, queued: false };
    state.set(player.id, s);
    if (now < s.busyUntil) {
        if (s.busyUntil - now <= BUFFER_TICKS) s.queued = true;
        return;
    }
    const n = (s.combo === 0 || now - s.busyUntil > RESET_TICKS) ? 1 : s.combo + 1;
    s.combo = n === STEPS.length ? 0 : n;
    const ticks = Math.max(1, Math.round(STEPS[n - 1] * 20));
    s.busyUntil = now + ticks;
    s.queued = false;
    for (const [part, controller] of [["arms", "mb_na_scythe_arms"], ["legs", "mb_na_scythe_legs"]]) {
        try {
            player.playAnimation(`animation.mb.na_scythe_attack_${n}_${part}`, { controller, blendOutTime: 0.1, stopExpression: STOP });
        } catch { }
    }
    system.runTimeout(() => {
        if (!player.isValid || !s.queued || !holding(player)) return;
        s.queued = false;
        strike(player);
    }, ticks);
}

world.afterEvents.playerSwingStart?.subscribe((e) => {
    const player = e.player;
    if (String(e.swingSource) !== "Attack" || !player || player.isSneaking || !holding(player)) return;
    strike(player);
});
world.afterEvents.playerLeave.subscribe((e) => state.delete(e.playerId));

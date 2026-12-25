import { world, system, EquipmentSlot } from "@minecraft/server";
import { V, ahead, enemiesAround, hit, pushOut } from "./util";
import { isCasting } from "./core";

/**
 * ตัวนับคอมโบฝั่ง server (18 ก.ย. ค่ำ) — ไว้ให้ "ไม้ที่ 3 ของขวาน" ทำดาเมจเป็นหมู่ + กระเด็นตอนฟาดถึงพื้น
 *
 * ฝั่ง RP รู้ว่ากำลังตีไม้ไหน (state attack_1..3) แต่ส่งมาบอก server ไม่ได้
 * -> นับซ้ำที่นี่ด้วยกติกาเดียวกับ mb_player_body.ac.json:
 *   - คลิก = สัญญาณจาก controller.animation.mb_swing (BP/animation_controllers/mb_input.ac.json) ติด tag mbs_swing
 *   - ไม้ถัดไปเริ่มได้ตั้งแต่ครึ่งคลิปของไม้ปัจจุบัน (v.mb_combo_cut = 0.5) คลิกก่อนหน้านั้น = รอถึงครึ่งคลิป
 *   - หลังไม้จบ ยังต่อได้ภายใน (ท่าเก็บท่าของไม้นั้น + window) — เกินนั้น = เริ่มไม้ 1 ใหม่
 *   - ใช้สกิล / เปลี่ยนไอเทม = นับใหม่
 *   - (23 ก.ย.) โดนตี "ไม่" นับใหม่แล้ว: ฝั่ง RP ท่าตี (ลำดับ 2) ไม่ถูกท่าโดนตี (ลำดับ 3) ขัด
 *     และท่าเก็บท่า (End) เล่นจนจบเสมอ (v.mb_end_skip_move = 0) -> หน้าต่างต่อคอมโบตรงกันทั้งสองฝั่ง
 * ⚠ เป็นการนับ "ซ้ำ" ไม่ใช่สัญญาณจริง — ถ้าเน็ตหน่วงมาก อาจเหลื่อมกับท่าได้ 1 ไม้
 *
 * ปุ่มปรับอยู่ใน COMBO ข้างล่าง — ความยาวคลิปต้องตรงกับที่ `python tools/build_player.py` พิมพ์ออกมา
 * (ตัวนั้นอ่านจากไฟล์อนิเมชั่นจริง) / cut, window ต้องตรงกับ KNOBS mb_combo_cut, mb_combo_window ในไฟล์เดียวกัน
 */
const COMBO = {
    "mb:axe": {
        len: [0.8, 0.3, 0.9],       // ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Axe-1..3)
        lenE: [0.4, 0.3, 0.2917],   // ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Axe-End-1..3)
        cut: 0.5,                   // v.mb_combo_cut
        window: 0.3,                // v.mb_combo_window = ต่อคอมโบได้อีกกี่วิหลังท่าเก็บท่าจบ
        // ---- ไม้ 3 ฟาดถึงพื้น ----
        slam: {
            hit: 3,
            at: 0.85,           // วินาทีในคลิปไม้ 3 ที่ฟาดถึงพื้น (particle อยู่ 0.875, คลิปยาว 0.9)
            damage: 5,          // "โดนดาเมจสัก 5"
            knock: 0.45,        // "กระเด็นเล็กน้อย" (แรงแนวราบ)
            knockUp: 0.25,
            ahead: 1.5,         // จุดศูนย์กลางอยู่หน้าตัวกี่บล็อก (= locator mb_axe_ground)
            radius: 2.5,
        },
    },
};

const state = new Map();   // playerId -> { item, hit, start (tick), len, slamTick }

function reset(id) { state.delete(id); }

function onSwing(player, cfg, now) {
    const st = state.get(player.id);
    let hit = 1, start = now;
    if (st && st.item === cfg) {
        const half = st.start + Math.round(st.len * cfg.cut * 20);
        const end = st.start + Math.round(st.len * 20);
        const deadline = end + Math.round((cfg.lenE[st.hit - 1] + cfg.window) * 20);
        if (now <= deadline) {
            hit = st.hit >= cfg.len.length ? 1 : st.hit + 1;
            start = Math.max(now, half);   // คลิกก่อนครึ่งคลิป = ไม้ถัดไปเริ่มที่ครึ่งคลิปพอดี
        }
    }
    const next = { item: cfg, hit, start, len: cfg.len[hit - 1], slamTick: -1 };
    if (cfg.slam && hit === cfg.slam.hit) next.slamTick = start + Math.round(cfg.slam.at * 20);
    state.set(player.id, next);
}

function slam(player, cfg) {
    const s = cfg.slam;
    const dim = player.dimension;
    const dir = V.flat(player.getViewDirection());
    const center = ahead(player.location, dir, s.ahead, 0.5);
    for (const e of enemiesAround(dim, center, s.radius, player.id)) {
        hit(player, e, s.damage);
        pushOut(e, player.location, s.knock, s.knockUp);
    }
}

system.runInterval(() => {
    const now = system.currentTick;
    for (const player of world.getPlayers()) {
        let swung = false;
        if (player.hasTag("mbs_swing")) {
            try { player.removeTag("mbs_swing"); } catch { }
            swung = true;
        }
        let typeId = "";
        try { typeId = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? ""; } catch { }
        const cfg = COMBO[typeId];
        const st = state.get(player.id);
        if (!cfg || (st && st.item !== cfg) || isCasting(player)) {
            if (st) reset(player.id);
            continue;
        }
        if (swung) onSwing(player, cfg, now);
        const cur = state.get(player.id);
        if (cur && cur.slamTick >= 0 && now >= cur.slamTick) {
            cur.slamTick = -1;
            slam(player, cfg);
        }
        // เลยหน้าต่างต่อคอมโบไปแล้ว -> ลืมคอมโบ (คลิกครั้งถัดไปนับเป็นไม้ 1)
        if (cur && now > cur.start + Math.round((cur.len + cfg.lenE[cur.hit - 1] + cfg.window) * 20)) reset(player.id);
    }
}, 1);

world.afterEvents.playerLeave.subscribe((e) => reset(e.playerId));

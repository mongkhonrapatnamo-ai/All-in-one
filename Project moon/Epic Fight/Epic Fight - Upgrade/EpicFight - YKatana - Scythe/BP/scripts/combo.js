import { world, system, EquipmentSlot } from "@minecraft/server";
import { V, ahead, enemiesAround, enemiesInBox, hit, pushOut, fx, mv, sfx, stun, dash, detach } from "./util";
import { isCasting } from "./core";

/**
 * ตัวนับคอมโบฝั่ง server (18 ก.ย. ค่ำ) — ไว้ให้ "ไม้ที่ 3 ของขวาน" ทำดาเมจเป็นหมู่ + กระเด็นตอนฟาดถึงพื้น
 *   (2 ต.ค.) + ไม้ที่ 3 ของหอก Dark Spear = แทงพุ่ง: เส้นยาวล้อมรอบแขน + ดาเมจกล่องหน้าตัว
 *   (21 ต.ค.) + ไม้ที่ 3 ของเคียวกีต้า = หมุนตัวฟันรอบตัว (spin): ดาเมจทุกตัวในวงรอบตัว — เดิมฟาดพื้นแบบขวาน (slam) ผู้ใช้สั่งเอาออก
 *   (21 ต.ค.) + ไม้ที่ 3 ของโล่ Aegis = ตีพิเศษ (bash) คูลดาวน์ 10 วิ: พุ่งไปข้างหน้า 3 บล็อก กล่องดาเมจ 2x2 หน้าตัว โดนหลายตัว + สตั้น
 *
 * ฝั่ง RP รู้ว่ากำลังตีไม้ไหน (state attack_1..3) แต่ส่งมาบอก server ไม่ได้
 * -> นับซ้ำที่นี่ด้วยกติกาเดียวกับ mb_player_body.ac.json:
 *   - คลิก = สัญญาณจาก controller.animation.mb_swing (BP/animation_controllers/mb_input.ac.json) ติด tag mbs_swing
 *   - ไม้ถัดไปเริ่มได้ตั้งแต่ skip ของไม้ปัจจุบัน (attack_timing.json) คลิกก่อนหน้านั้น = รอถึงจุด skip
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
        skip: [0.4, 0.15, 0.45],        // กดตีซ้ำตัดเข้าไม้ถัดไปได้ตั้งแต่วินาทีที่เท่าไรของไม้ 1/2/3 (attack_timing.json)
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
    // (8 ต.ค.) กีตาร์ Guitasyckle = ชุดท่าขวาน — ตัวเลขชุดบนจาก attack_timing.json แถว "กีตาร์"
    //   (21 ต.ค.) ผู้ใช้ทำไม้ 3 ใหม่ = หมุนตัวฟันรอบตัว (คลิป 0.4) "เอาแบบที่มันเป็นทุบเหมือนขวานในกีต้าออก ให้เอาเป็นการทำดาเมจแบบรอบ ๆ"
    "mb:guitasyckle": {
        len: [0.8, 0.3, 0.75],       // ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Guitar-1..3)
        lenE: [0.4, 0.3, 0.31],   // ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Guitar-End-1..3)
        skip: [0.4, 0.15, 0.75],        // กดตีซ้ำตัดเข้าไม้ถัดไปได้ตั้งแต่วินาทีที่เท่าไรของไม้ 1/2/3 (attack_timing.json)
        window: 0.3,                // v.mb_combo_window = ต่อคอมโบได้อีกกี่วิหลังท่าเก็บท่าจบ
        // ---- ไม้ 3 หมุนตัวฟันรอบตัว (ลมตามเคียวฝั่ง RP: tools/build_guitar_fx.py + build_fx.py) ----
        spin: {
            hit: 3,
            at: 0.45,           // วินาทีในคลิปไม้ 3 (21 ต.ค. เช้า ท่าช้าลง: หมุน 0.05-0.75 / ครบรอบแรก ~0.44) — ดาเมจครั้งเดียว ทุกตัวรอบตัว
            damage: 20,         // เท่าตีธรรมดาของกีตาร์ (ตัวที่คลิกโดนไปแล้วไม่โดนซ้ำ — ช่วงอมตะหลังโดนตี 0.5 วิของเกม)
            radius: 3.2,        // ใบเคียววนรัศมี 2.3-2.7 บล็อก (วัดจากท่า) + เผื่อตัว
            height: 2.5,        // สูงจากเท้า -1.5..2.5
            knock: 0.35,        // ผลักออกจากตัวนิดหน่อย
            knockUp: 0.15,
        },
    },
    // (21 ต.ค.) โล่ Aegis — ตัวเลขชุดบนจาก attack_timing.json แถว "โล่" (apply_attack_timing.py เขียนให้)
    //   ผู้ใช้: "การตีครั้งที่ 3 จะเป็นการตีพิเศษ ... คูลดาวน์ 10 วิ จะเป็นการพุ่งไปข้างหน้า 3 บล็อก แล้วก็ทำดาเมจ ติดสตั้นแป๊บนึง
    //          ... โดนหลายเป้าหมาย ระยะ hitbox 2 * 2 แล้วก็มีเอฟเฟค particle พุ่ง แล้วก็เสียงพุ่งเร็ว ๆ แล้วก็ถ้าโดนก็จะมีเสียงกระแทกด้วย"
    //   ท่า Normal-Attack-Shield-3 ของผู้ใช้ (0.8): ง้าง 0-0.25 / ค้างท่าพุ่ง 0.25-0.6 / กระแทกสุด 0.8 -> พุ่งช่วง 0.25-0.6
    //   (21 ต.ค. เช้า) ผู้ใช้: "การตีของโล่ก็จะมีตีแค่ 1 กับ 2 ส่วนสามจะเป็นตีพิเศษ ก็ถ้าติดคูลดาวน์ก็จะเล่นแค่ 1 กับ 2"
    //     -> ติดคูลดาวน์ = คอมโบ 1 -> 2 -> 1 (ไม่มีไม้ 3) / พร้อม = 1 -> 2 -> 3 พิเศษ
    //     ฝั่ง RP รู้จาก property ผู้เล่น mb:bash_cd (bool, client_sync — BP/entities/core/player.json) ที่ลูปนี้ตั้งตามคูลดาวน์
    //   แถบล่างโชว์ "ตีพิเศษ" (lore.js) / particle tools/build_shield_fx.py
    "mb:aegis_shield": {
        len: [0.4, 0.25, 0.85],       // ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Shield-1..3)
        lenE: [0.3, 0.25, 0.4],   // ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Shield-End-1..3)
        skip: [0.2, 0.13, 0.8],        // กดตีซ้ำตัดเข้าไม้ถัดไปได้ตั้งแต่วินาทีที่เท่าไรของไม้ 1/2/3 (attack_timing.json)
        window: 0.3,                // v.mb_combo_window = ต่อคอมโบได้อีกกี่วิหลังท่าเก็บท่าจบ
        // ---- ไม้ 3 ตีพิเศษ: พุ่ง ----
        bash: {
            hit: 3,
            id: "shield_bash",  // คูลดาวน์เก็บใน dynamic property mb:cd_shield_bash (แบบเดียวกับสกิลใน core.js)
            cooldown: 10,       // วินาที
            at: 0.25,           // เริ่มพุ่ง (วินาทีในคลิปไม้ 3)
            dashTo: 0.6,        // พุ่งถึงที่ (ค้างท่าพุ่งในคลิปถึง 0.6)
            dist: 3,            // บล็อก
            damage: 15,         // ตีธรรมดาของโล่ 10 -> ตีพิเศษ 15 (ตัวละครั้ง)
            stun: 1.0,          // วิ — "ติดสตั้นแป๊บนึง"
            box: { x: 1, y: 1, z: 1 },   // ครึ่งกล่อง -> กล่อง 2x2 (สูง 2) หน้าตัว
            ahead: 1.0,         // กลางกล่องอยู่หน้าตัวกี่บล็อก (กล่องคลุม 0-2 บล็อกข้างหน้า)
            sfxDash: ["mb.s.katdash", 0.45, 1.15],     // เสียงพุ่งเร็ว ๆ (ไฟล์ของผู้ใช้ชุดคาตานะ) [id, ดัง, pitch]
            sfxHit: [["mb.s.hand", 0.8, 0.9], ["item.shield.block", 0.45, 0.8]],  // เสียงกระแทก (ครั้งแรกที่โดน)
        },
    },
    // (2 ต.ค.) Dark Spear — ตัวเลขชุดบน (len/lenE/skip) มาจาก attack_timing.json แถว "หอก" (apply_attack_timing.py เขียนให้)
    "mb:dark_spear": {
        len: [0.5, 0.5, 1.1],       // ความยาวคลิปตีไม้ 1/2/3 (Normal-Attack-Spear-1..3)
        lenE: [0.2, 0.3, 0.4],      // ท่าเก็บท่าไม้ 1/2/3 (Normal-Attack-Spear-End-1..3)
        skip: [0.25, 0.25, 0.4],        // กดตีซ้ำตัดเข้าไม้ถัดไปได้ตั้งแต่วินาทีที่เท่าไรของไม้ 1/2/3 (attack_timing.json)
        window: 0.3,                // v.mb_combo_window
        // ---- ไม้ 3 แทงพุ่ง (ผู้ใช้: "ระยะไปข้างหน้า 3 บล็อค รอบๆ ด้านละ 1 บล็อค ดาเมจ 10") ----
        //   เอฟเฟกต์: เส้นยาวลาย bolt_beam ล้อมรอบแขน/ด้ามหอก พุ่งไปข้างหน้า (mb:spear_thrust_lines ยาว 3 กว้าง 0.5)
        //   (2 ต.ค.) เดิมเป็นวงแหวนลม — ผู้ใช้สั่งเปลี่ยนเป็นเส้น "ให้ particle ยาว 3 กว้างแค่ 0.5 เพื่อให้มันเป็นเส้นยาวๆ"
        thrust: {
            hit: 3,
            linesAt: 0.85,      // คลิป Normal-Attack-Spear-3: 0.8 ง้าง -> 0.9 แทงสุด (ค้างถึง 1.1) — เส้นออกกลางจังหวะพุ่ง
            linesY: 1.33,       // ความสูงด้ามหอกตอนแทง (21 px) = แกนกลางของวงเส้น
            at: 0.9,            // แทงสุด = ดาเมจ
            damage: 10,
            reach: 3,
            halfWidth: 1,
        },
    },
};

const state = new Map();   // playerId -> { item, hit, start (tick), len, slamTick }

// (21 ต.ค. เย็น) ผู้ใช้: "ตอนตีครั้งที่ 3 มันจะเล่นอนิเมชั่นของตีครั้งที่ 3 แต่ระบบตีพิเศษไม่ทำงาน ต้องตีอีกรอบถึงจะใช้ได้"
//   สาเหตุ: tag mbs_swing (BP mb_input.ac.json) จับ "attack_time จาก 0 -> มากกว่า 0" ทีละ tick ฝั่ง server — คลิกรัว (โล่ไม้ 2 ต่อได้ที่ 0.13 วิ)
//   ท่าเหวี่ยงเริ่มใหม่โดยไม่กลับ 0 ให้ server เห็น -> server นับขาดไป 1 ไม้ (ฝั่ง RP จับทุกเฟรม = เห็นครบ) -> พิเศษไปออกไม้ถัดไป
//   -> ใช้ event ของเกม world.afterEvents.playerSwingStart (@minecraft/server 2.5+) ได้ทุกครั้งที่เหวี่ยง / ไม่มี event = ใช้ tag แบบเดิม
//      นับเฉพาะเหวี่ยงตี (Attack / Mine / None — เหมือนฝั่ง RP ที่นับทุกครั้งที่ attack_time ขึ้น) ไม่นับใช้ไอเทม/วางบล็อก/โยนของ
const swingNow = new Set();
let swingEvent = false;
try {
    world.afterEvents.playerSwingStart.subscribe((e) => {
        const src = String(e.swingSource ?? "");
        if (src === "Attack" || src === "Mine" || src === "None" || src === "") swingNow.add(e.player.id);
    });
    swingEvent = true;
} catch { swingEvent = false; }

function reset(id) { state.delete(id); }

function onSwing(player, cfg, now) {
    const st = state.get(player.id);
    // (23 ต.ค. 23:00) คลิกรัว: ไม้ถัดไปจองไว้แล้ว (ยังไม่ถึงจุด skip ของไม้ปัจจุบัน) = คลิกนี้รวมเป็นไม้เดียวกัน แบบฝั่ง RP
    //   (ท่าตีเปลี่ยนไม้ครั้งเดียวที่จุด skip ไม่ว่าจะคลิกกี่ครั้ง) — เดิมนับทุกคลิก: server ล้ำหน้าท่า ไม้ 3 พิเศษ + เสียงออกระหว่างท่าไม้ 2
    if (st && st.item === cfg && now < st.start) return;
    let hit = 1, start = now;
    if (st && st.item === cfg) {
        const half = st.start + Math.round(cfg.skip[st.hit - 1] * 20);
        const end = st.start + Math.round(st.len * 20);
        const deadline = end + Math.round((cfg.lenE[st.hit - 1] + cfg.window) * 20);
        if (now <= deadline) {
            hit = st.hit >= cfg.len.length ? 1 : st.hit + 1;
            // (21 ต.ค.) โล่: ไม้ 3 = ตีพิเศษเท่านั้น — ติดคูลดาวน์ = วนกลับไม้ 1 (ฝั่ง RP ทำแบบเดียวกันจาก mb:bash_cd)
            if (cfg.bash && hit === cfg.bash.hit && !bashReady(player, cfg.bash, now)) hit = 1;
            start = Math.max(now, half);   // คลิกก่อนจุด skip = ไม้ถัดไปเริ่มที่จุด skip พอดี
        }
    }
    const next = { item: cfg, hit, start, len: cfg.len[hit - 1], slamTick: -1, linesTick: -1, thrustTick: -1, spinTick: -1, bashTick: -1 };
    if (cfg.bash && hit === cfg.bash.hit) next.bashTick = start + Math.round(cfg.bash.at * 20);   // ไม้ 3 มาได้ = พร้อมแล้ว (เช็กข้างบน)
    if (cfg.slam && hit === cfg.slam.hit) next.slamTick = start + Math.round(cfg.slam.at * 20);
    if (cfg.spin && hit === cfg.spin.hit) next.spinTick = start + Math.round(cfg.spin.at * 20);
    if (cfg.thrust && hit === cfg.thrust.hit) {
        next.linesTick = start + Math.round(cfg.thrust.linesAt * 20);
        next.thrustTick = start + Math.round(cfg.thrust.at * 20);
    }
    state.set(player.id, next);
}

/** เส้นยาวล้อมรอบแขน/ด้ามหอก พุ่งไปทางที่แทง (ตำแหน่งรอบแกน + ระยะไปข้างหน้า อยู่ในไฟล์ particle) */
function thrustLines(player, cfg) {
    const s = cfg.thrust;
    const dir = V.flat(player.getViewDirection());
    const o = player.location;
    fx(player.dimension, "mb:spear_thrust_lines", { x: o.x, y: o.y + s.linesY, z: o.z }, mv({ dir_x: dir.x, dir_y: 0, dir_z: dir.z }));
}

/** ดาเมจแทง: กล่องหน้าตัว ยาว reach กว้างข้างละ halfWidth (สูงจากเท้า -1..2.5) */
function thrust(player, cfg) {
    const s = cfg.thrust;
    const dir = V.flat(player.getViewDirection());
    const o = player.location;
    for (const e of enemiesAround(player.dimension, o, s.reach + 2, player.id)) {
        const rx = e.location.x - o.x, rz = e.location.z - o.z, dy = e.location.y - o.y;
        const f = rx * dir.x + rz * dir.z;
        const side = rx * dir.z - rz * dir.x;
        if (f < -0.3 || f > s.reach || Math.abs(side) > s.halfWidth || dy < -1 || dy > 2.5) continue;
        hit(player, e, s.damage);
    }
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

/** (21 ต.ค.) ตีพิเศษพร้อมใช้ไหม (คูลดาวน์ใน dynamic property แบบเดียวกับ core.js — lore.js โชว์ด้วย cooldownLeft) */
function bashReady(player, b, now) {
    let until = 0;
    try { until = player.getDynamicProperty(`mb:cd_${b.id}`) ?? 0; } catch { }
    return now >= until;
}

/** (21 ต.ค.) โล่ไม้ 3 ตีพิเศษ: พุ่งไปข้างหน้า กล่อง 2x2 หน้าตัวโดนทุกตัวที่ผ่าน (ตัวละครั้ง) + สตั้น / เสียงพุ่ง + เสียงกระแทกตอนโดน */
function bash(player, cfg) {
    const b = cfg.bash;
    const dim = player.dimension;
    const dir = V.flat(player.getViewDirection());
    const dv = mv({ dir_x: dir.x, dir_z: dir.z });
    const o = player.location;
    try { player.setDynamicProperty(`mb:cd_${b.id}`, system.currentTick + Math.round(b.cooldown * 20)); } catch { }
    sfx(dim, b.sfxDash[0], o, { volume: b.sfxDash[1], pitch: b.sfxDash[2] });
    fx(dim, "mb:sh_bash_wave", { x: o.x + dir.x * 0.8, y: o.y + 1.0, z: o.z + dir.z * 0.8 }, dv);
    const done = new Set();
    detach(() => dash(player, b.dist, b.dashTo - b.at, (pos) => {
        fx(dim, "mb:sh_bash_trail", { x: pos.x, y: pos.y + 0.9, z: pos.z }, dv);
        fx(dim, "mb:sh_bash_trail_mote", { x: pos.x, y: pos.y + 0.9, z: pos.z });
        const c = { x: pos.x + dir.x * b.ahead, y: pos.y + 1.0, z: pos.z + dir.z * b.ahead };
        for (const e of enemiesInBox(dim, c, b.box, player.id)) {
            if (done.has(e.id)) continue;
            let hp;
            try { hp = e.getComponent("minecraft:health"); } catch { }
            if (!hp) continue;                       // ไม่มีเลือด (หอกที่ปัก / ลูกธนู ฯลฯ) ข้าม
            done.add(e.id);
            hit(player, e, b.damage);
            stun(e, b.stun);
            let at = e.location;
            try { at = { x: at.x, y: at.y + 1.0, z: at.z }; } catch { }
            fx(dim, "mb:sh_bash_hit", at, dv);
            fx(dim, "mb:sh_bash_hit_flash", at);
            if (done.size === 1) for (const [id, vol, pitch] of b.sfxHit) sfx(dim, id, at, { volume: vol, pitch });
        }
    }));
}

/** (21 ต.ค.) หมุนตัวฟันรอบตัว: ทุกตัวในวงรอบผู้เล่น (ไม่ดูทิศ) + ผลักออก */
function spin(player, cfg) {
    const s = cfg.spin;
    const o = player.location;
    for (const e of enemiesAround(player.dimension, o, s.radius, player.id)) {
        const dy = e.location.y - o.y;
        if (dy < -1.5 || dy > s.height) continue;
        hit(player, e, s.damage);
        pushOut(e, o, s.knock, s.knockUp);
    }
}

/** (21 ต.ค.) property mb:bash_cd = ตีพิเศษโล่ยังติดคูลดาวน์ (ฝั่ง RP ตัดไม้ 3 ออกจากคอมโบ) — ตั้งเฉพาะตอนเปลี่ยน */
const bashCdSent = new Map();
const BASH = COMBO["mb:aegis_shield"].bash;
function syncBashCd(player, now) {
    const cd = !bashReady(player, BASH, now);
    if (bashCdSent.get(player.id) === cd) return;
    try { player.setProperty("mb:bash_cd", cd); bashCdSent.set(player.id, cd); } catch { }
}

system.runInterval(() => {
    const now = system.currentTick;
    for (const player of world.getPlayers()) {
        syncBashCd(player, now);
        let swung = false;
        if (player.hasTag("mbs_swing")) {
            try { player.removeTag("mbs_swing"); } catch { }
            swung = !swingEvent;                     // มี event แล้ว = tag ไว้ล้างทิ้งเฉย ๆ (ไม่นับซ้ำ)
        }
        if (swingNow.delete(player.id)) swung = true;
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
        if (cur && cur.bashTick >= 0 && now >= cur.bashTick) {
            cur.bashTick = -1;
            bash(player, cfg);
        }
        if (cur && cur.spinTick >= 0 && now >= cur.spinTick) {
            cur.spinTick = -1;
            spin(player, cfg);
        }
        if (cur && cur.linesTick >= 0 && now >= cur.linesTick) {
            cur.linesTick = -1;
            thrustLines(player, cfg);
        }
        if (cur && cur.thrustTick >= 0 && now >= cur.thrustTick) {
            cur.thrustTick = -1;
            thrust(player, cfg);
        }
        // เลยหน้าต่างต่อคอมโบไปแล้ว -> ลืมคอมโบ (คลิกครั้งถัดไปนับเป็นไม้ 1)
        if (cur && now > cur.start + Math.round((cur.len + cfg.lenE[cur.hit - 1] + cfg.window) * 20)) reset(player.id);
    }
}, 1);

world.afterEvents.playerLeave.subscribe((e) => { reset(e.playerId); bashCdSent.delete(e.playerId); });

// (upgrade 12 Nov) read-only peek for the hit feedback (upgrade/feedback.js): which combo hit a landed click belongs to
//   (0 = this weapon is not counted here). Changes nothing: if the click of this tick has not been counted yet by the
//   loop above, it answers what onSwing() is about to decide, with the same rules.
export function comboHitOf(player, now = system.currentTick) {
    const st = state.get(player.id);
    const pending = swingNow.has(player.id);
    if (!st) {
        if (!pending) return 0;
        let typeId = "";
        try { typeId = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? ""; } catch { }
        return COMBO[typeId] ? 1 : 0;
    }
    if (!pending || now < st.start) return st.hit;
    const cfg = st.item;
    const deadline = st.start + Math.round((st.len + cfg.lenE[st.hit - 1] + cfg.window) * 20);
    if (now > deadline) return 1;
    let hit = st.hit >= cfg.len.length ? 1 : st.hit + 1;
    if (cfg.bash && hit === cfg.bash.hit && !bashReady(player, cfg.bash, now)) hit = 1;
    return hit;
}

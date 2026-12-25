import { world, system, InputPermissionCategory } from "@minecraft/server";
import { SKILL_LEN } from "./skill_len";
import { hooks } from "./upgrade/hooks";   // (upgrade 12 Nov) optional hooks: gauge gate + skill-start feel (upgrade/index.js)

/**
 * เครื่องยนต์กลางของสกิลทั้งหมด
 *
 * สายสัญญาณ (Epic Fight 3 = "มีแค่สกิล ไม่มีอนิเมชั่น")
 *   ปุ่ม -> สกิล:  BP/animation_controllers/mb_input.ac.json ติด tag "mbc_<id>"
 *      -> ที่นี่เก็บ tag ไปเรียกสกิล   (สคริปต์อ่านปุ่ม "ตี" เองไม่ได้ เลยต้องยืมมือ
 *         animation controller ของเกม แบบเดียวกับ [RPG]Elemental Weapon)
 *
 *   สกิล -> ท่า: setSkillPose() ตั้ง entity property mb:skill = เลขท่า (1-3 ขวาน / 4-6 มีดคู่ / 0 = จบ)
 *      -> RP/entity/player.entity.json อ่าน q.property('mb:skill') ใส่ v.mb_skill
 *      -> state "skill" ใน controller.animation.mb_player_body เล่นคลิป Skill-Axe-N / Skill-Dagger-N
 *
 * อยากทดสอบสกิลเดี่ยว ๆ โดยไม่ต้องกดปุ่มคอมโบ:  /tag @s add mbc_axe1
 */

/** ทะเบียนสกิล: id -> นิยาม */
const SKILLS = new Map();

/**
 * คอมโบ "สองปุ่มไล่กัน" — ไม่ต้องกดพร้อมกันเป๊ะ
 *
 * ขวานสกิล 1 คือ "ตี + กระโดด" ซึ่งเดิมให้ animation controller เช็ก
 * q.is_jumping && variable.attack_time พร้อมกันในแท็บเดียว แต่ q.is_jumping เป็นจริง
 * แค่ไม่กี่ tick ตอนถีบตัวขึ้น ส่วน attack_time เป็นจริงตอนแขนเหวี่ยง
 * สองอย่างนี้ทับกันยากมาก -> กดยังไงสกิลก็ไม่ออก (ผู้ใช้รายงาน 16 ก.ย.)
 *
 * ตอนนี้ animation controller ติด tag แยกกันคนละปุ่ม แล้วมารวมที่นี่
 * ถ้าทั้งสองปุ่มถูกกดห่างกันไม่เกิน comboWindow tick ก็นับว่าใช้สกิล กดก่อนหลังสลับกันก็ได้
 */
const comboSeen = new Map(); // "playerId|tag" -> tick ที่เห็นล่าสุด

/** ใครกำลังร่ายอยู่ (กันกดซ้อน) */
const casting = new Map(); // playerId -> { id, endTick }

/**
 * @param {string} id       ชื่อสกิล เช่น "axe1"  (tag ที่ควบคู่กันคือ mbc_axe1)
 * @param {object} def
 *   variant  เลขท่าที่ส่งให้ฝั่ง RP เล่นอนิเมชั่น (0 = ไม่เล่นท่า)
 *   cooldown คูลดาวน์ (วินาที)
 *   lock     true = ขยับไม่ได้ระหว่างร่าย
 *   lockCamera true = หันกล้องไม่ได้ด้วย
 *   name     ชื่อที่โชว์บนแถบล่าง
 *   run      async (player) => {}   เนื้อสกิล
 *   camera   ท้ายคำสั่ง /camera (เช่น "set minecraft:free pos ~ ~15 ~ facing @s")
 *            ตั้งตอนเริ่มร่าย แล้วสั่ง camera clear ให้เองตอนจบ/ตาย/ออกเกม
 *   stopSound  id เสียงที่ต้องตัดตอนสกิลจบ (สกิลที่วนเสียงยาว ๆ ระหว่างร่าย)
 *            ไฟล์เสียงมักยาวไม่พอดีกับสกิล ถ้าไม่ตัดจะลากเลยไปหลังสกิลจบ
 *   combo    ["axe_click", "axe_jump"]  = ต้องได้ tag mbc_* ทั้งสองตัวไล่กัน
 *   comboWindow  ห่างกันได้ไม่เกินกี่ tick (ไม่ใส่ = 12 tick = 0.6 วิ)
 *   canCast  (player) => ctx | undefined   เช็กก่อนร่าย (เช่นหาเป้า) — คืน undefined = ไม่ร่าย
 *            ไม่กินคูลดาวน์ ไม่ตั้งท่า ไม่ล็อก ค่าที่คืนส่งต่อเป็น run(player, ctx)
 *            (23 ก.ย.) ท่าสกิลฝั่ง RP "ห้าม skip เล่นจนจบคลิป" แล้ว -> สกิลที่ยกเลิกต้องไม่ตั้ง mb:skill เลย
 *            ไม่งั้นท่าสกิลจะเล่นเต็มคลิปทั้งที่สกิลไม่ได้ออก
 */
export function defineSkill(id, def) {
    SKILLS.set(id, Object.assign(
        { variant: 0, cooldown: 0, lock: true, lockCamera: false, comboWindow: 12 }, def));
}

/**
 * ยกเลิกคูลดาวน์ที่เพิ่งตั้งไป — ใช้ตอนสกิล "ไม่ได้ทำงานจริง"
 * (เช่นมีดคู่สกิล 2 ที่ต้องมีเป้าหมายถึงจะทำงาน ไม่เจอเป้าก็ไม่ควรกินคูลดาวน์)
 */
export function clearCooldown(player, id) {
    try { player.setDynamicProperty(cooldownKey(id), undefined); } catch { }
}

/**
 * บอกฝั่ง client ว่ากำลังเล่นท่าสกิลไหน
 *
 * สคริปต์อยู่ฝั่ง server สั่งอนิเมชั่นให้ client เห็นตรง ๆ ไม่ได้
 * minecraft:variant เป็นช่องที่ sync ถึง client -> ใช้เป็นสายสัญญาณ
 *   triggerEvent('mb:skill_N') -> component group ตั้ง variant = N
 *   ฝั่ง RP: player.entity.json อ่าน q.variant ใส่ v.mb_skill
 *            -> controller.animation.mb_player_skill เลือกคลิปตามเลขนั้น
 *            -> attachable ก็อ่าน q.variant เล่นคลิปอาวุธซ้อนไปด้วย
 * เลข: 1-3 ขวาน / 4-6 มีดคู่ / 7-9 ดาบยาว / 0 = ไม่ได้ใช้สกิล
 */
function setSkillPose(player, n) {
    // EpicFight (แพ็กนี้): minecraft:variant ถูกตู้เสื้อผ้าใช้อยู่ (bunny:clothe_N) เลยส่งผ่าน
    // entity property "mb:skill" (client_sync) แทน — ฝั่ง RP อ่านด้วย q.property('mb:skill')
    // นิยาม property อยู่ใน BP/entities/player.json (description.properties)
    try { player.setProperty("mb:skill", n); } catch (err) { console.warn(`[EpicFight] setProperty mb:skill ไม่ได้: ${err}`); }
}

/**
 * มุมกล้องระหว่างร่ายสกิล — ใช้คำสั่ง /camera ของเกม
 *
 * รูปแบบที่เกมรับ (จาก metadata/command_modules/mojang-commands.json ของ bedrock-samples)
 *   camera <ใคร> set <preset> [ease <วินาที> <แบบ>] [pos <x y z>] [facing <เป้า> | rot <x> <y>]
 *   camera <ใคร> clear
 * preset ที่ใช้ได้: minecraft:free / first_person / third_person / third_person_front / follow_orbit
 *
 * ต้องคู่กับ clear เสมอ ไม่งั้นผู้เล่นค้างอยู่ในกล้องลอย ขยับไม่ได้
 * -> เลยให้ core.js เป็นคนสั่งทั้งเปิดและปิด (เหมือน lock) finish() ถูกเรียกทุกทางออก
 *    ทั้งจบปกติ ตายกลางคัน ออกจากเกม และตัวกันค้าง 30 วิ
 */
function setCamera(player, args) {
    try {
        player.runCommand(`camera @s ${args}`);
    } catch (err) {
        console.warn(`[EpicFight] ตั้งกล้องไม่ได้: ${err}`);
    }
}

function clearCamera(player) {
    try { player.runCommand("camera @s clear"); } catch { }
}

/** ตัดเสียงที่ยังเล่นค้างอยู่ (/stopsound <player> [sound] — ตรวจจาก mojang-commands.json) */
function stopSound(player, id) {
    try { player.runCommand(`stopsound @s ${id}`); } catch { }
}

function setLock(player, on, camera) {
    const ip = player.inputPermissions;
    // InputPermissionCategory มาตั้งแต่ @minecraft/server 1.10 / 2.x — กันไว้เผื่อเวอร์ชันเก่า
    if (!ip || !InputPermissionCategory) return;
    try { ip.setPermissionCategory(InputPermissionCategory.Movement, !on); } catch { }
    if (camera) {
        try { ip.setPermissionCategory(InputPermissionCategory.Camera, !on); } catch { }
    }
}

function cooldownKey(id) { return `mb:cd_${id}`; }

function remainingTicks(player, id) {
    let until = 0;
    try { until = player.getDynamicProperty(cooldownKey(id)) ?? 0; } catch { }
    return Math.max(0, until - system.currentTick);
}

/**
 * ข้อความชั่วคราวบนแถบล่าง
 * ไม่เขียนลงจอตรง ๆ เพราะ lore.js วาดสถานะคูลดาวน์ทุก 5 tick จะตีกันกระพริบ
 * -> ฝากไว้ตรงนี้ แล้ว lore.js เอาไปโชว์แทนสถานะจนกว่าจะหมดเวลา
 */
const banner = new Map(); // playerId -> { text, untilTick }

export function say(player, text, seconds = 1.5) {
    banner.set(player.id, { text, untilTick: system.currentTick + Math.round(seconds * 20) });
}

/** lore.js เรียกมาถามว่ามีข้อความค้างอยู่ไหม */
export function takeBanner(player) {
    const b = banner.get(player.id);
    if (!b) return undefined;
    if (system.currentTick > b.untilTick) {
        banner.delete(player.id);
        return undefined;
    }
    return b.text;
}

/** จบสกิล: คืนท่ายืน ปลดล็อกการเดิน */
// (21 ต.ค. เย็น) ผู้ใช้ (โล่): "ตอนใช้สกิล มันจะอยู่เฉย ๆ ใช่ไหม ก็ทำให้ไม่โดนดาเมจด้วย"
//   defineSkill(..., { guard: true }) = ระหว่างร่าย (จนท่าจบ) ติด tag mbs_guard -> damage_sensor ใน BP/entities/core/player.json
//   ไม่รับดาเมจทุกแบบ (ยกเว้นตกโลก / /kill) และไม่กระเด็น — ตอนนี้ใช้กับสกิลโล่ 1-3 (skill_shield.js) / อยากให้ทุกอาวุธ: GUARD_ALL = true
const GUARD_TAG = "mbs_guard";
const GUARD_ALL = false;
function setGuard(player, on) {
    try { on ? player.addTag(GUARD_TAG) : player.removeTag(GUARD_TAG); } catch { }
}

function finish(player, def) {
    const st = casting.get(player.id);
    if (def.guard || GUARD_ALL) setGuard(player, false);
    setSkillPose(player, 0);
    if (def.stopSound) stopSound(player, def.stopSound);
    if (def.camera) clearCamera(player);
    if (st?.lock ?? def.lock) setLock(player, false, def.lockCamera);
    casting.delete(player.id);
}

/**
 * (20 ต.ค.) ผู้ใช้: "ให้ทุก ๆ สกิลของอาวุธทั้งหมด ต้องให้เล่นอนิเมชั่นให้จบก่อนถึงจะใช้สกิลต่อไปได้
 *   ส่วนสกิล 1 2 3 ให้เล่นอนิเมชั่นให้จบก่อนถึงจะขยับได้"
 * -> สกิลที่มีท่า (variant) ค้างสถานะร่ายจนครบความยาวท่า SKILL_LEN (= v.mb_len ฝั่ง RP — tools/build_skill_len.py):
 *    ระหว่างนี้กดสกิลอื่นไม่ได้ (casting) + ล็อกเดินทุกสกิล (รวมขวานสกิล 1-2 ที่เดิมตั้ง lock: false ให้เดินได้)
 *    เนื้อสกิลที่ทำงานต่อหลังท่าจบ (detach) ยังทำต่อตามเดิม
 */
function animTicks(def) {
    return def.variant ? Math.round((SKILL_LEN[def.variant] ?? 0) * 20) : 0;
}

async function cast(player, id, def) {
    if (casting.has(player.id)) return;

    const left = remainingTicks(player, id);
    // (upgrade 12 Nov) energy gauge / dodge gate (upgrade/gauge.js): may block the cast ("require" mode, dodging)
    //   or let an ultimate through although it is on cooldown ("bypass" mode, gauge full). No hook = old behaviour.
    let gate;
    try { gate = hooks.castGate ? hooks.castGate(player, id, def, left) : undefined; } catch { gate = undefined; }
    if (gate?.block) {
        if (gate.message) say(player, gate.message);
        return;
    }
    const bypassed = left > 0 && !!gate?.bypass;
    if (left > 0 && !bypassed) {
        say(player, `§7${def.name ?? id} §8- §ccooldown ${(left / 20).toFixed(1)}s`);
        return;
    }

    let ctx;
    if (def.canCast) {
        try { ctx = def.canCast(player); } catch (err) {
            console.warn(`[EpicFight] canCast ${id} พัง: ${err}`);
            ctx = undefined;
        }
        if (ctx === undefined || ctx === null || ctx === false) return;
    }

    // (upgrade 12 Nov) the cast is certain now (canCast passed) -> the gate consumes the gauge.
    //   A bypassed cast leaves the running cooldown alone unless the gate asks for a restart.
    try { gate?.commit?.(); } catch { }
    if (!bypassed || gate?.resetCooldown) {
        try { player.setDynamicProperty(cooldownKey(id), system.currentTick + Math.round(def.cooldown * 20)); } catch { }
    }

    const start = system.currentTick;
    const hold = animTicks(def);
    const lock = def.lock || hold > 0;
    casting.set(player.id, { id, endTick: start + 20 * 30, lock });
    if (def.name) say(player, `§e${def.name}`);
    if (def.variant) setSkillPose(player, def.variant);
    if (lock) setLock(player, true, def.lockCamera);
    if (def.guard || GUARD_ALL) setGuard(player, true);
    if (def.camera) setCamera(player, def.camera);
    // (upgrade 12 Nov) skill-start feel: charge sound / aura / ultimate flash (upgrade/skillfeel.js)
    try { hooks.castStart?.(player, id, def, { bypassed }); } catch { }

    try {
        await def.run(player, ctx);
    } catch (err) {
        console.warn(`[EpicFight2] สกิล ${id} พัง: ${err}\n${err?.stack ?? ""}`);
    }
    // ท่ายังไม่จบ -> ค้างสถานะร่าย (ล็อกเดิน / กดสกิลอื่นไม่ได้) จนครบความยาวท่า
    const rest = start + hold - system.currentTick;
    if (rest > 0 && player.isValid && casting.get(player.id)?.id === id) {
        try { await system.waitTicks(rest); } catch { }
    }
    if (casting.get(player.id)?.id !== id) return;          // ตาย / ออกเกม / ตัวกันค้างจัดการไปแล้ว
    if (player.isValid) finish(player, def);
    else casting.delete(player.id);
}

// tag กันดาเมจค้าง (ออกเกม/เกมปิดระหว่างร่าย) -> ล้างตอนเกิด
world.afterEvents.playerSpawn.subscribe((e) => {
    if (!casting.has(e.player.id)) setGuard(e.player, false);
});

// ---------------- ลูปเก็บ tag ที่ animation controller ติดไว้ ----------------
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        // ---- คอมโบสองปุ่ม ----
        for (const [id, def] of SKILLS) {
            if (!def.combo) continue;
            let touched = false;
            for (const part of def.combo) {
                const tag = `mbc_${part}`;
                if (!player.hasTag(tag)) continue;
                try { player.removeTag(tag); } catch { }
                comboSeen.set(`${player.id}|${tag}`, system.currentTick);
                touched = true;
            }
            if (!touched) continue;
            const ready = def.combo.every((part) =>
                system.currentTick - (comboSeen.get(`${player.id}|mbc_${part}`) ?? -1e9) <= def.comboWindow);
            if (!ready) continue;
            for (const part of def.combo) comboSeen.delete(`${player.id}|mbc_${part}`);
            cast(player, id, def).catch((e) =>
                console.warn(`[EpicFight2] combo ${id}: ${e}\n${e?.stack ?? ""}`));
        }

        // ---- tag ตรง ๆ (ทดสอบเองด้วย /tag @s add mbc_axe1 ก็ยังได้) ----
        for (const [id, def] of SKILLS) {
            const tag = `mbc_${id}`;
            if (!player.hasTag(tag)) continue;
            try { player.removeTag(tag); } catch { }
            cast(player, id, def).catch((e) =>
                console.warn(`[EpicFight2] cast ${id}: ${e}\n${e?.stack ?? ""}`));
        }
    }
}, 1);

// ---------------- กันค้าง: ตายหรือออกจากเกมกลางคัน ----------------
world.afterEvents.entityDie.subscribe((e) => {
    const p = e.deadEntity;
    if (p?.typeId !== "minecraft:player") return;
    const st = casting.get(p.id);
    if (!st) return;
    const def = SKILLS.get(st.id);
    if (def) finish(p, def);
});

world.afterEvents.playerLeave.subscribe((e) => {
    casting.delete(e.playerId);
    banner.delete(e.playerId);
    for (const key of [...comboSeen.keys()]) {
        if (key.startsWith(`${e.playerId}|`)) comboSeen.delete(key);
    }
});

// เผื่อสกิลไหนค้างเกิน 30 วิ (เช่นโดนขัดจนโค้ดไม่เดินต่อ) — ปลดล็อกให้เดินได้
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        const st = casting.get(player.id);
        if (st && system.currentTick > st.endTick) {
            const def = SKILLS.get(st.id);
            if (def) finish(player, def);
        }
    }
}, 20);

/** ให้ไฟล์สกิลเช็กได้ว่าผู้เล่นยังร่ายอยู่ไหม (โดนขัดแล้วจะได้หยุด) */
export function stillCasting(player, id) {
    return player.isValid && casting.get(player.id)?.id === id;
}

/** กำลังร่ายสกิลอะไรอยู่ไหม (combo.js ใช้: สกิลตัดคอมโบตี) */
export function isCasting(player) {
    return casting.has(player.id);
}

/** คูลดาวน์ที่เหลือของสกิลหนึ่ง (วินาที, 0 = พร้อมใช้) — ใช้โชว์สถานะบนแถบล่าง */
export function cooldownLeft(player, id) {
    return remainingTicks(player, id) / 20;
}

/** คูลดาวน์ที่ตั้งไว้ของสกิลหนึ่ง (วินาที) */
export function cooldownOf(id) {
    return SKILLS.get(id)?.cooldown ?? 0;
}

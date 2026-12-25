// ตัวทดลองเล่น: โหลดสคริปต์ของแพ็ก แล้วกดใช้ทุกไอเทม / ทุกสกิล / ทุกปุ่มเมนู / ตี / สวมใส่
// ใช้:  node --import ./loader.mjs run.mjs <BP> [RP]
// ผล:  JSON บรรทัดสุดท้ายของ stdout  {ok, errors, warnings, items:{...}, skills:{...}}
import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

import { __mock, ItemStack, EquipmentSlot, system, world } from "@minecraft/server";

const [bpDir, rpDir] = process.argv.slice(2);
const { overworld, Player, Entity, advance, REPORT } = __mock();
const UI = globalThis.__GEN_UI ?? (globalThis.__GEN_UI = { next: 0, queue: [], budget: 6, shown: [] });

// สกิลแบบ "สุ่ม" ให้ติดทุกครั้งตอนทดสอบ (จะได้ตรวจโค้ดข้างในได้ครบ ไม่ขึ้นกับดวง)
Math.random = () => 0.01;

process.on("uncaughtException", (e) => REPORT.errors.push(`uncaught: ${e?.stack ?? e}`));
process.on("unhandledRejection", (e) => REPORT.errors.push(`unhandled promise: ${e?.stack ?? e}`));

const logs = [];
for (const lvl of ["log", "warn", "error", "info"]) {
    const orig = console[lvl].bind(console);
    console[lvl] = (...a) => {
        const s = a.map(String).join(" ");
        logs.push(`[${lvl}] ${s}`);
        if (lvl === "error" || /error|failed|ไม่รู้จัก|ไม่สำเร็จ/i.test(s)) REPORT.warnings.push(`console.${lvl}: ${s}`);
    };
    void orig;
}

function jsonc(file) {
    const t = readFileSync(file, "utf8").replace(/^﻿/, "");
    try {
        return JSON.parse(t);
    } catch {
        return JSON.parse(t.replace(/("(?:[^"\\]|\\.)*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, s) => s ?? "").replace(/,(\s*[}\]])/g, "$1"));
    }
}
function walk(dir, ext) {
    const out = [];
    if (!dir || !existsSync(dir)) return out;
    for (const f of readdirSync(dir)) {
        const p = path.join(dir, f);
        if (statSync(p).isDirectory()) out.push(...walk(p, ext));
        else if (f.endsWith(ext)) out.push(p);
    }
    return out;
}

// ---------- ของที่แพ็กประกาศไว้ (ใช้เช็คว่าสกิลเรียกของที่มีจริงไหม) ----------
const HERE = path.dirname(fileURLToPath(import.meta.url));
const actions = (() => {
    try {
        return jsonc(path.join(HERE, "..", "..", "runtime", "actions.json"));
    } catch {
        return { vanilla_particles: [], vanilla_sounds: [] };
    }
})();
const vanilla = (() => {
    try {
        return jsonc(path.join(HERE, "..", "..", "knowledge", "vanilla.json"));
    } catch {
        return {};
    }
})();
const known = {
    particles: new Set([...(actions.vanilla_particles ?? []), ...(vanilla.particles ?? [])]),
    sounds: new Set([...(actions.vanilla_sounds ?? []), ...(vanilla.sounds ?? [])]),
    animations: new Set(vanilla.animations ?? []),
};
for (const f of walk(path.join(rpDir ?? "", "particles"), ".json")) {
    try { known.particles.add(jsonc(f).particle_effect.description.identifier); } catch { }
}
try {
    const sd = jsonc(path.join(rpDir, "sounds", "sound_definitions.json"));
    for (const k of Object.keys(sd.sound_definitions ?? sd)) known.sounds.add(k);
} catch { }
for (const f of walk(path.join(rpDir ?? "", "animations"), ".json")) {
    try { for (const k of Object.keys(jsonc(f).animations ?? {})) known.animations.add(k); } catch { }
}

const items = [];
for (const f of walk(path.join(bpDir, "items"), ".json")) {
    try {
        const d = jsonc(f)["minecraft:item"];
        items.push({ id: d.description.identifier, wearable: d.components?.["minecraft:wearable"]?.slot });
    } catch (e) {
        REPORT.errors.push(`อ่านไฟล์ไอเทม ${path.basename(f)} ไม่ได้: ${e}`);
    }
}

// ---------- ฉาก ----------
const P = new Player("Tester", { x: 0.5, y: 64, z: 0.5 }, overworld);
const friend = new Player("Friend", { x: -2.5, y: 64, z: 2.5 }, overworld);
const zombie = new Entity("minecraft:zombie", { x: 0.5, y: 64, z: 4.5 }, overworld);
const cow = new Entity("minecraft:cow", { x: 1.5, y: 64, z: 7 }, overworld);
const near = new Entity("minecraft:skeleton", { x: 1.5, y: 64, z: 2 }, overworld);   // ศัตรูใกล้ตัว (ทดสอบออร่า/วงเล็ก)
void friend; void cow;

const man = jsonc(path.join(bpDir, "manifest.json"));
const scriptMod = (man.modules ?? []).find((m) => m.type === "script");
const result = { ok: false, errors: REPORT.errors, warnings: REPORT.warnings, items: {}, skills: {}, menus: {}, events: {}, sets: {}, timeline: {} };

function snap() {
    return { ...REPORT.stats, _err: REPORT.errors.length, _t: system.currentTick };
}

/** เริ่มจับเวลาช่วงทดสอบใหม่ (ล้างไทม์ไลน์) */
function mark() {
    REPORT.timeline.length = 0;
    return snap();
}

/** ไทม์ไลน์ของช่วงที่เริ่มจาก mark(): รวมเหตุการณ์ชนิดเดียวกันใน tick เดียวกันเป็นแถวเดียว */
function timelineSince(a) {
    const rows = new Map();
    for (const e of REPORT.timeline) {
        const t = e.t - a._t;
        const key = `${t}|${e.k}|${e.d}`;
        const r = rows.get(key) ?? { t, k: e.k, d: e.d, n: 0 };
        r.n = Math.round((r.n + (e.n ?? 1)) * 10) / 10;
        rows.set(key, r);
    }
    return [...rows.values()].sort((x, y) => x.t - y.t).slice(0, 120);
}

function record(key, s0) {
    const d = diff(s0, snap());
    result.timeline[key] = timelineSince(s0);
    return d;
}
function diff(a, b) {
    const out = {};
    for (const k of ["damage_total", "damage_calls", "heals", "effects", "particles", "sounds", "knockback", "impulse", "teleports",
        "spawnEntity", "explosions", "fire", "animations", "commands", "blocks_set", "titles", "forms", "messages", "properties_set",
        "items_given", "durability_used"]) {
        const d = (b[k] ?? 0) - (a[k] ?? 0);
        if (d) out[k] = Math.round(d * 100) / 100;
    }
    const e = b._err - a._err;
    if (e) out.errors = REPORT.errors.slice(a._err);
    return out;
}

function resetScene() {
    // สกิลวาร์ป/พุ่ง ย้ายผู้เล่นไปไกล → สกิลถัดไปยิงไม่โดนเพราะเป้าอยู่ข้างหลัง (เจอในชุดทดสอบความสามารถสำเร็จรูป)
    P.location = { x: 0.5, y: 64, z: 0.5 };
    zombie.location = { x: 0.5, y: 64, z: 4.5 };
    near.location = { x: 1.5, y: 64, z: 2 };
}

async function use(stack, sneaking = false, budget = 4) {
    resetScene();
    UI.budget = budget;     // กดได้ไม่เกิน N ฟอร์มต่อการใช้หนึ่งครั้ง แล้ว "ปิด" (กันเมนูวนไม่รู้จบ)
    P.isSneaking = sneaking;
    P.equip[EquipmentSlot.Mainhand] = stack;
    world.afterEvents.itemUse.fire({ source: P, itemStack: stack });
    P.isSneaking = false;
}

async function main() {
    if (!scriptMod) {
        result.ok = true;
        result.note = "แพ็กนี้ไม่มีสคริปต์";
        return;
    }
    const entry = path.join(bpDir, scriptMod.entry);
    if (!existsSync(entry)) {
        REPORT.errors.push(`ไม่เจอไฟล์ entry ${scriptMod.entry}`);
        return;
    }
    try {
        await import(pathToFileURL(entry).href);
    } catch (e) {
        REPORT.errors.push(`โหลดสคริปต์ไม่ผ่าน: ${e?.stack ?? e}`);
        return;
    }
    let PACK = null;
    const dataFile = path.join(bpDir, "scripts", "pack_data.js");
    if (existsSync(dataFile)) {
        try {
            PACK = (await import(pathToFileURL(dataFile).href)).PACK;     // โมดูลเดียวกับที่ gen_core ใช้ (แก้ตรงนี้ = แก้ในเกมจำลอง)
        } catch (e) {
            REPORT.errors.push(`pack_data.js พัง: ${e}`);
        }
    }
    // เหตุการณ์ทั้งแพ็ก / โบนัสเซ็ต ปิดไว้ก่อน ระหว่างทดสอบทีละไอเทม (ไม่งั้นผลปนกัน) แล้วค่อยทดสอบแยกตอนท้าย
    const packEvents = Array.isArray(PACK?.events) ? PACK.events.splice(0) : [];
    const packSets = Array.isArray(PACK?.sets) ? PACK.sets.splice(0) : [];

    const reg = {
        customCommandRegistry: { registerCommand() { }, registerEnum() { } },
        itemComponentRegistry: { registerCustomComponent() { } },
        blockComponentRegistry: { registerCustomComponent() { } },
    };
    system.beforeEvents.startup.fire(reg);
    world.afterEvents.worldLoad.fire({});
    world.afterEvents.playerJoin.fire({ playerId: P.id, playerName: P.name });
    world.afterEvents.playerSpawn.fire({ player: P, initialSpawn: true });
    await advance(10);
    P.hp.current = 10;   // เลือดไม่เต็ม — สกิลฮีลจะได้วัดผลได้

    const SLOT = { "slot.armor.head": "Head", "slot.armor.chest": "Chest", "slot.armor.legs": "Legs", "slot.armor.feet": "Feet", "slot.weapon.offhand": "Offhand" };
    const slotFor = (it) => SLOT[it.wearable] ?? EquipmentSlot.Mainhand;
    const PASSIVE = ["while_held", "while_worn"];

    /** ทดสอบตัวเริ่มหนึ่งอย่าง: ถือ/ใส่ไอเทม → ปิด "ถือไว้/ใส่ไว้" ชั่วคราว (ผลจะได้ไม่ปน) → ทำ fn → เก็บผล + ไทม์ไลน์ */
    async function trigger(it, def, stack, key, fn, ticks = 80) {
        resetScene();
        P.hp.current = 10;
        const saved = {};
        for (const k of PASSIVE) if (def[k]) { saved[k] = def[k]; delete def[k]; }
        P.equip[slotFor(it)] = stack;
        const s0 = mark();
        try {
            await fn();
            await advance(ticks);
        } finally {
            Object.assign(def, saved);
            P.equip[slotFor(it)] = undefined;
        }
        return record(`${it.id}|${key}`, s0);
    }

    for (const it of items) {
        const def = PACK?.items?.[it.id] ?? {};
        const stack = new ItemStack(it.id);
        const before = snap();
        const rec = { uses: 0 };

        if (def.skills?.length) {
            for (let k = 0; k < def.skills.length; k++) {
                const sid = def.skills[k];
                const cd = PACK.skills?.[sid]?.cooldown ?? 0;
                await advance(Math.round(cd * 20) + 25);          // รอคูลดาวน์ + มานาเติม
                P.hp.current = 10;
                const s0 = mark();
                await use(stack);
                await advance(160);                                // ปล่อยให้ลูกยิง/หน่วงเวลาทำงานจบ
                result.skills[sid] = record(`skill|${sid}`, s0);
                if (def.skills.length > 1) {
                    await use(stack, true);                        // ย่อ+กด = สลับสกิล
                    await advance(6);
                }
                rec.uses++;
            }
        } else if (def.wardrobe && PACK?.wardrobe?.categories?.length) {
            // เปิดตู้ → หมวดแรก → ใส่แบบที่ 1 แล้วเช็คว่า property เปลี่ยนจริง
            const cat = PACK.wardrobe.categories[0];
            UI.queue = [0, 1];
            const s0 = mark();
            await use(stack, false, 2);   // หน้าหลัก → หมวด → เลือก แล้วปิด
            await advance(20);
            UI.queue = [];
            const d = record(`menu|wardrobe:${cat.id}`, s0);
            d.worn = P.getProperty(cat.prop) ?? 0;
            result.menus[`wardrobe:${cat.id}`] = d;
            if (d.worn !== 1) REPORT.errors.push(`ตู้เสื้อผ้า: เลือกแบบที่ 1 ของหมวด ${cat.id} แล้ว property ${cat.prop} = ${d.worn} (ควรเป็น 1)`);
            rec.uses++;
        } else if (def.menu && PACK?.menus?.[def.menu]) {
            const menu = PACK.menus[def.menu];
            for (let b = 0; b < (menu.buttons ?? []).length; b++) {
                UI.next = b;
                P.hp.current = 10;
                const s0 = mark();
                await use(stack);
                await advance(60);
                result.menus[`${def.menu}#${b}`] = record(`menu|${def.menu}#${b}`, s0);
                rec.uses++;
            }
            UI.next = 0;
        } else if (def.use?.length) {
            rec.use = await trigger(it, def, stack, "use", async () => { await use(stack); }, 100);
            rec.uses++;
        } else {
            await use(stack);
            await advance(60);
            rec.uses++;
        }
        P.equip[EquipmentSlot.Mainhand] = undefined;

        if (def.on_hit?.length || !PACK) {
            // มีตัวนับ (คอมโบ) → ตีหลายทีจะได้เห็นท่าพิเศษทำงาน
            const hits = JSON.stringify(def.on_hit ?? []).includes('"counter"') ? 5 : 1;
            rec.on_hit = await trigger(it, def, stack, "on_hit", async () => {
                for (let h = 0; h < hits; h++) {
                    if (h) await advance(10);
                    world.afterEvents.entityHitEntity.fire({ damagingEntity: P, hitEntity: zombie });
                }
            }, 60);
            if (hits > 1) rec.on_hit.hits = hits;
        }
        if (def.charge?.length) {
            // กดค้างจนเต็ม แล้วปล่อย
            const hold = Math.round((def.charge_full ?? 1.5) * 20) + 2;
            rec.charge = await trigger(it, def, stack, "charge", async () => {
                world.afterEvents.itemStartUse.fire({ source: P, itemStack: stack, useDuration: 99999 });
                await advance(hold);
                world.afterEvents.itemReleaseUse.fire({ source: P, itemStack: stack, useDuration: 99999 - hold });
                world.afterEvents.itemStopUse.fire({ source: P, itemStack: stack, useDuration: 99999 - hold });
            }, 160);
        }
        if (def.on_kill?.length) {
            rec.on_kill = await trigger(it, def, stack, "on_kill", async () => {
                world.afterEvents.entityDie.fire({ deadEntity: zombie, damageSource: { damagingEntity: P, cause: "entityAttack" } });
            });
        }
        if (def.on_hurt?.length) {
            rec.on_hurt = await trigger(it, def, stack, "on_hurt", async () => {
                world.afterEvents.entityHurt.fire({ hurtEntity: P, damage: 3, damageSource: { damagingEntity: near, cause: "entityAttack" } });
            });
        }
        for (const [key, button] of [["on_jump", "Jump"], ["on_sneak", "Sneak"]]) {
            if (!def[key]?.length) continue;
            // กดครั้งแรกตอนยืนบนพื้น แล้วกดอีกทีตอนลอยอยู่ (แบบกระโดดสองชั้น)
            rec[key] = await trigger(it, def, stack, key, async () => {
                world.afterEvents.playerButtonInput.fire({ player: P, button, newButtonState: "Pressed" });
                await advance(5);
                P.isOnGround = false;
                world.afterEvents.playerButtonInput.fire({ player: P, button, newButtonState: "Pressed" });
                await advance(10);
                P.isOnGround = true;
            });
        }
        if (def.low_hp?.length) {
            rec.low_hp = await trigger(it, def, stack, "low_hp", async () => {
                P.hp.current = Math.max(1, Math.floor(P.hp.max * ((def.low_hp_percent ?? 30) - 5) / 100));
            }, 45);
            P.hp.current = 10;
        }
        if (def.while_held?.length) {
            resetScene();
            P.equip[EquipmentSlot.Mainhand] = stack;
            const s0 = mark();
            await advance(60);
            rec.while_held = record(`${it.id}|while_held`, s0);
            P.equip[EquipmentSlot.Mainhand] = undefined;
        }
        if (it.wearable && (def.while_worn?.length || !PACK)) {
            const slot = SLOT[it.wearable];
            if (slot) {
                resetScene();
                P.equip[slot] = stack;
                const s0 = mark();
                await advance(60);
                rec.while_worn = record(`${it.id}|while_worn`, s0);
                P.equip[slot] = undefined;
            }
        }
        rec.total = diff(before, snap());
        result.items[it.id] = rec;
    }

    // ---- เหตุการณ์ทั้งแพ็ก ----
    for (const [i, e] of packEvents.entries()) {
        PACK.events.splice(0, PACK.events.length, e);      // เปิดทีละอัน ผลจะได้ไม่ปนกัน
        resetScene();
        P.hp.current = 10;
        const s0 = mark();
        if (e.when === "every") {
            await advance(Math.round((e.seconds ?? 10) * 20) + 25);
        } else {
            world.afterEvents.playerSpawn.fire({ player: P, initialSpawn: e.when === "join" });
            await advance(80);
        }
        result.events[i] = record(`event|${i}`, s0);
    }
    PACK?.events?.splice(0);    // ทุก X วิ ไม่ต้องทำงานต่อระหว่างทดสอบเซ็ต

    // ---- ใส่ครบเซ็ต ----
    PACK?.sets?.push(...packSets);
    // ปิด "ถือไว้/ใส่ไว้" ของทุกชิ้นชั่วคราว ผลจะเป็นของโบนัสเซ็ตล้วน ๆ
    const passives = Object.values(PACK?.items ?? {}).map((d) => [d, d.while_held, d.while_worn]);
    for (const [d] of passives) { delete d.while_held; delete d.while_worn; }
    for (const [i, set] of packSets.entries()) {
        resetScene();
        P.hp.current = 10;
        for (const id of set.items ?? []) {
            const it = items.find((x) => x.id === id);
            const st = new ItemStack(id);
            if (it) P.equip[slotFor(it)] = st;
        }
        const s0 = mark();
        await advance(45);
        result.sets[i] = record(`set|${i}`, s0);
        for (const k of Object.keys(P.equip)) P.equip[k] = undefined;
    }
    for (const [d, held, worn] of passives) {
        if (held) d.while_held = held;
        if (worn) d.while_worn = worn;
    }
    await advance(600);   // ปล่อยให้ของที่หน่วงเวลาไว้ (บล็อกชั่วคราว / ลูกน้องหายเอง) ทำงานจนจบ

    for (const p of REPORT.particles) if (!known.particles.has(p)) REPORT.warnings.push(`เรียกพาร์ติเคิล "${p}" แต่ในแพ็กไม่มี และไม่ใช่ของ vanilla ที่รู้จัก`);
    for (const s of REPORT.sounds) if (!known.sounds.has(s)) REPORT.warnings.push(`เล่นเสียง "${s}" แต่ในแพ็กไม่มี และไม่อยู่ในรายชื่อเสียง vanilla ที่รู้จัก`);
    for (const a of REPORT.animations) if (!known.animations.has(a)) REPORT.warnings.push(`เล่นแอนิเมชัน "${a}" แต่ในแพ็กไม่มีไฟล์นี้ (ถ้าไม่ใช่ของ vanilla จะไม่ขยับ)`);
    result.ok = REPORT.errors.length === 0;
}

const hard = setTimeout(() => {
    REPORT.errors.push("ทดสอบนานเกิน 60 วิ — น่าจะมีลูปไม่รู้จบ");
    finish();
}, 60000);

function finish() {
    clearTimeout(hard);
    result.errors = [...new Set(REPORT.errors)].slice(0, 60);
    result.warnings = [...new Set(REPORT.warnings)].slice(0, 80);
    result.stats = REPORT.stats;
    result.commands = REPORT.commands.slice(0, 40);
    result.log = logs.slice(0, 40);
    process.stdout.write("\n@@RESULT@@" + JSON.stringify(result) + "\n");
    process.exit(0);
}

main().then(finish, (e) => {
    REPORT.errors.push(`ตัวทดสอบพัง: ${e?.stack ?? e}`);
    finish();
});

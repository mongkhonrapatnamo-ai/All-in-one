import { world, system, EquipmentSlot } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

import * as fx from "./gen_fx";
import { PACK } from "../pack_data";

/**
 * ตัวแปลสกิล/ไอเทมของ Addon Generator
 *
 * AI ไม่ได้เขียนโค้ดเกม — AI แค่เรียง "คำสั่ง" (steps) ใน pack_data.js
 * ไฟล์นี้ตัวเดียวที่แปลคำสั่งพวกนั้นเป็นการกระทำจริงในเกม และถูกทดสอบกับตัวจำลองเกมทุกครั้งที่ build
 * คำสั่งทั้งหมดดูได้ที่ agent/runtime/actions.json
 *
 *   กดใช้ไอเทมสกิล        = ร่ายสกิลที่เลือกอยู่
 *   ย่อ + กดใช้           = สลับไปสกิลถัดไป
 *   ตีด้วยอาวุธ           = ทำ on_hit
 *   ถือไว้ / ใส่ไว้       = ทำ while_held / while_worn ทุก 1 วินาที
 *   ถือหรือใส่อยู่แล้ว…   = on_kill (ฆ่าได้) · on_hurt (โดนตี) · on_jump / on_sneak (กดปุ่ม) · low_hp (เลือดต่ำ)
 *   กดค้างแล้วปล่อย       = charge (แรงตามเวลาที่ชาร์จ → ctx.power)
 *   ทั้งแพ็ก              = PACK.events (เข้าเกม / เกิดใหม่ / ทุก X วิ) · PACK.sets (ใส่ครบเซ็ต)
 */

const ITEMS = PACK.items ?? {};
const SKILLS = PACK.skills ?? {};
const MENUS = PACK.menus ?? {};
const MANA = PACK.mana ?? { enabled: false, max: 100, regen: 1 };
// อ่านแบบสด ๆ ทุกครั้ง (ไม่ก๊อปเก็บ) — ตัวทดสอบปิด/เปิดชั่วคราวได้ จะได้วัดผลแต่ละอย่างแยกกัน
const EVENTS = PACK.events ?? [];
const SETS = PACK.sets ?? [];
const TAG = `[${PACK.namespace ?? "gen"}]`;

/** ชาร์จแล้วแรงขึ้น: ค่าที่ขึ้นกับแรง (ดาเมจ ฮีล ผลัก ระเบิด) คูณด้วย ctx.power (0.2-1) */
const pw = (v, ctx) => (ctx.power !== undefined ? v * ctx.power : v);

/* ------------------------------------------------------------------ */
/* จุด / เป้าหมาย                                                      */
/* ------------------------------------------------------------------ */

function point(sel, ctx, step) {
    const c = ctx.caster;
    switch (sel ?? "self") {
        case "eyes":
            return c.getHeadLocation();
        case "origin":
            return ctx.origin;
        case "target":
            return fx.alive(ctx.target) ? fx.vec.copy(ctx.target.location) : (ctx.pos ?? c.location);
        case "pos":
            return ctx.pos ?? (fx.alive(ctx.target) ? ctx.target.location : c.location);
        case "look":
            return fx.lookPoint(c, step.range ?? 16);
        case "front": {
            const d = fx.vec.flat(c.getViewDirection());
            return fx.vec.add(c.location, fx.vec.scale(d, step.distance ?? 2));
        }
        default:
            return fx.vec.copy(c.location);
    }
}

function targets(sel, ctx, step) {
    const c = ctx.caster;
    switch (sel ?? "self") {
        case "self":
            return fx.alive(c) ? [c] : [];
        case "target":
            return fx.alive(ctx.target) ? [ctx.target] : [];
        case "look": {
            const e = fx.lookEntity(c, step.range ?? 16, step.hit_players ?? true);
            return e ? [e] : [];
        }
        case "enemies":
            return fx.enemiesAround(c, point(step.center, ctx, step), step.radius ?? 4, step.hit_players ?? true);
        case "allies":
            return fx.playersAround(c, point(step.center, ctx, step), step.radius ?? 6);
        default:
            return [];
    }
}

/* ------------------------------------------------------------------ */
/* บล็อกชั่วคราว                                                       */
/* ------------------------------------------------------------------ */

function blockCells(shape, at, radius, dir) {
    const cells = [];
    const bx = Math.floor(at.x), by = Math.floor(at.y), bz = Math.floor(at.z);
    const r = Math.max(1, Math.round(radius));
    if (shape === "wall") {
        const side = { x: -dir.z, z: dir.x };
        for (let i = -r; i <= r; i++) for (let h = 0; h < 3; h++)
            cells.push({ x: Math.floor(at.x + side.x * i), y: by + h, z: Math.floor(at.z + side.z * i) });
    } else if (shape === "ring") {
        const n = Math.max(8, r * 8);
        for (let k = 0; k < n; k++) {
            const a = (Math.PI * 2 * k) / n;
            for (let h = 0; h < 2; h++) cells.push({ x: Math.floor(at.x + Math.cos(a) * r), y: by + h, z: Math.floor(at.z + Math.sin(a) * r) });
        }
    } else if (shape === "floor") {
        for (let x = -r; x <= r; x++) for (let z = -r; z <= r; z++)
            if (x * x + z * z <= r * r) cells.push({ x: bx + x, y: by - 1, z: bz + z });
    } else { // cage
        for (let x = -r; x <= r; x++) for (let z = -r; z <= r; z++) for (let h = -1; h <= 3; h++) {
            const edge = Math.abs(x) === r || Math.abs(z) === r || h === -1 || h === 3;
            if (edge) cells.push({ x: bx + x, y: by + h, z: bz + z });
        }
    }
    const seen = new Set();
    return cells.filter((p) => {
        const k = `${p.x},${p.y},${p.z}`;
        if (seen.has(k)) return false;
        seen.add(k);
        return true;
    });
}

function placeTemporary(ctx, step) {
    const dim = ctx.caster.dimension;
    const at = point(step.at ?? "front", ctx, step);
    const placed = [];
    for (const p of blockCells(step.shape ?? "wall", at, step.radius ?? 2, fx.vec.flat(ctx.dir))) {
        try {
            const block = dim.getBlock(p);
            if (!block || !(block.isAir || block.isLiquid)) continue;   // ไม่ทับของที่มีอยู่ ไม่ทำลายบ้านใคร
            const before = block.permutation;
            block.setType(step.block);
            placed.push({ p, before });
        } catch { }
    }
    fx.delay(Math.round((step.seconds ?? 6) * 20), () => {
        for (const { p, before } of placed) {
            try {
                const block = dim.getBlock(p);
                if (block?.typeId === step.block || block?.typeId === `minecraft:${step.block}`) block.setPermutation(before);
            } catch { }
        }
    });
}

/* ------------------------------------------------------------------ */
/* คำสั่งทั้งหมด                                                        */
/* ------------------------------------------------------------------ */

const ACTIONS = {
    damage(s, ctx) {
        for (const t of targets(s.target ?? "target", ctx, s)) fx.hit(t, pw(s.amount, ctx), ctx.caster, s.cause ?? "entityAttack");
    },
    effect(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) fx.effect(t, s.effect, s.seconds ?? 5, s.level ?? 1, s.particles ?? false);
    },
    heal(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) fx.heal(t, pw(s.amount, ctx));
    },
    shield(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) fx.shield(t, pw(s.amount, ctx), s.seconds ?? 10);
    },
    dot(s, ctx) {
        for (const t of targets(s.target ?? "target", ctx, s)) fx.applyDot(ctx.caster, t, pw(s.damage_per_second, ctx), s.seconds ?? 5, s.cause ?? "magic");
    },
    knockback(s, ctx) {
        const from = point(s.from ?? "self", ctx, s);
        for (const t of targets(s.target ?? "target", ctx, s)) {
            const away = fx.vec.sub(t.location, from);
            fx.push(t, fx.vec.length(away) > 0.01 ? away : ctx.dir, pw(s.strength ?? 1.5, ctx), s.up ?? 0.4);
        }
    },
    pull(s, ctx) {
        const to = point(s.to ?? "self", ctx, s);
        for (const t of targets(s.target ?? "target", ctx, s)) fx.push(t, fx.vec.sub(to, t.location), s.strength ?? 1.2, 0.15);
    },
    launch(s, ctx) {
        for (const t of targets(s.target ?? "target", ctx, s)) fx.push(t, { x: 0.001, y: 0, z: 0 }, 0.001, s.up ?? 1.2);
    },
    fire(s, ctx) {
        for (const t of targets(s.target ?? "target", ctx, s)) fx.setFire(t, s.seconds ?? 4);
    },
    dash(s, ctx) {
        fx.dash(ctx.caster, s.strength ?? 2, s.up ?? 0.2);
    },
    blink(s, ctx) {
        fx.blink(ctx.caster, s.distance ?? 8);
    },
    lightning(s, ctx) {
        try {
            ctx.caster.dimension.spawnEntity("minecraft:lightning_bolt", point(s.at ?? "look", ctx, s));
        } catch { }
    },
    explosion(s, ctx) {
        try {
            ctx.caster.dimension.createExplosion(point(s.at ?? "pos", ctx, s), Math.max(0.5, pw(s.power ?? 2, ctx)), {
                breaksBlocks: !!s.break_blocks, causesFire: !!s.fire, source: ctx.caster,
            });
        } catch { }
    },
    projectile(s, ctx) {
        fx.shootProjectile(ctx.caster, {
            speed: s.speed ?? 1.2, maxDistance: s.range ?? 16, radius: s.radius ?? 1.2, trail: s.trail,
            pierce: !!s.pierce, steer: s.steer ?? 0, gravity: s.gravity ?? 0, hitPlayers: s.hit_players ?? true,
            onHit: (target, at) => run(s.on_hit, { ...ctx, target, pos: at }),
            onEnd: (at) => run(s.on_end, { ...ctx, target: undefined, pos: at }),
        });
    },
    beam(s, ctx) {
        const c = ctx.caster;
        const range = s.range ?? 12;
        if (s.particle) {
            const eyes = c.getHeadLocation();
            fx.particleLine(c.dimension, s.particle, eyes, fx.vec.add(eyes, fx.vec.scale(fx.vec.normalize(c.getViewDirection()), range)), 0.5);
        }
        for (const t of fx.beamTargets(c, range, s.radius ?? 1.2, s.hit_players ?? true)) run(s.on_each, { ...ctx, target: t, pos: fx.vec.copy(t.location) });
    },
    aoe(s, ctx) {
        const center = point(s.center ?? "self", ctx, s);
        const list = fx.enemiesAround(ctx.caster, center, s.radius ?? 5, s.hit_players ?? true, s.limit ?? 32);
        for (const t of list) run(s.on_each, { ...ctx, target: t, pos: fx.vec.copy(t.location) });
    },
    particle(s, ctx) {
        const dim = ctx.caster.dimension;
        const at = point(s.at ?? "self", ctx, s);
        switch (s.pattern ?? "point") {
            case "ring": return fx.particleRing(dim, s.id, at, s.radius ?? 2, s.points ?? 16);
            case "sphere": return fx.particleSphere(dim, s.id, at, s.radius ?? 2, s.points ?? 24);
            case "spiral": return fx.particleSpiral(dim, s.id, at, s.radius ?? 1, 2.5, s.points ?? 24);
            case "line": return fx.particleLine(dim, s.id, at, point(s.to ?? "look", ctx, s), 0.5);
            default: return fx.particle(dim, s.id, at, fx.directionVars(ctx.dir));
        }
    },
    sound(s, ctx) {
        fx.sound(ctx.caster.dimension, s.id, point(s.at ?? "self", ctx, s), { volume: s.volume ?? 1, pitch: s.pitch ?? 1 });
    },
    repeat(s, ctx) {
        fx.repeat(s.interval ?? 10, s.times ?? 1, (i) => {
            if (!fx.alive(ctx.caster)) return false;                                  // ตาย/ออกเกม → หยุดทั้งชุด
            if (s.while_holding && ctx.item && !fx.hasEquipped(ctx.caster, ctx.item)) return false;
            run(s.steps, { ...ctx, i });
        });
    },
    delay(s, ctx) {
        fx.delay(s.ticks ?? 20, () => {
            if (fx.alive(ctx.caster)) run(s.steps, ctx);
        });
    },
    chance(s, ctx) {
        if (Math.random() * 100 < (s.percent ?? 50)) run(s.steps, ctx);
    },
    shake(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) fx.shake(t, s.intensity ?? 0.3, s.seconds ?? 0.6);
    },
    title(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) if (t.typeId === "minecraft:player") fx.title(t, s.text, s.subtitle);
    },
    actionbar(s, ctx) {
        fx.actionBar(ctx.caster, s.text);
    },
    message(s, ctx) {
        try {
            ctx.caster.sendMessage(s.text);
        } catch { }
    },
    summon(s, ctx) {
        const c = ctx.caster;
        const at = point(s.at ?? "front", ctx, s);
        const spawned = [];
        for (let i = 0; i < (s.count ?? 1); i++) {
            try {
                const off = { x: (Math.random() - 0.5) * 1.5, y: 0, z: (Math.random() - 0.5) * 1.5 };
                const e = c.dimension.spawnEntity(s.entity, fx.vec.add(at, i ? off : { x: 0, y: 0, z: 0 }));
                e.addTag(fx.SUMMON_TAG);
                e.addTag(`gen_owner_${c.id}`);
                if (s.name) e.nameTag = s.name;
                spawned.push(e);
            } catch (err) {
                console.warn(`${TAG} summon ${s.entity} failed: ${err}`);
            }
        }
        fx.delay(Math.round((s.seconds ?? 30) * 20), () => {
            for (const e of spawned) {
                try {
                    if (fx.alive(e)) e.remove();
                } catch { }
            }
        });
    },
    animation(s, ctx) {
        for (const t of targets(s.target ?? "self", ctx, s)) fx.playAnimation(t, s.name, s.blend_out ?? 0.2);
    },
    command(s, ctx) {
        fx.command(ctx.caster, String(s.command ?? "").replace(/^\//, ""));
    },
    fog(s, ctx) {
        const tag = `gen_fog_${system.currentTick}`;
        const list = targets(s.target ?? "self", ctx, s).filter((t) => t.typeId === "minecraft:player");
        for (const t of list) fx.command(t, `fog @s push ${s.id} ${tag}`);
        fx.delay(Math.round((s.seconds ?? 5) * 20), () => {
            for (const t of list) fx.command(t, `fog @s remove ${tag}`);
        });
    },
    place_blocks(s, ctx) {
        placeTemporary(ctx, s);
    },
    open_menu(s, ctx) {
        system.run(() => showMenu(ctx.caster, s.menu));
    },
    open_wardrobe(s, ctx) {
        system.run(() => showWardrobe(ctx.caster));
    },
    if(s, ctx) {
        run(check(s, ctx) ? s.steps : s.else, ctx);
    },
    counter(s, ctx) {
        const v = counterAdd(ctx.caster, s.name, s.op ?? "add", s.value ?? 1, s.reset_after ?? 0);
        if (s.show) fx.actionBar(ctx.caster, `§e${s.name} §f${v}`);
    },
    mana(s, ctx) {
        if (!MANA.enabled || ctx.caster.typeId !== "minecraft:player") return;
        const amount = s.amount ?? 0;
        mana.set(ctx.caster.id, Math.max(0, Math.min(MANA.max, manaOf(ctx.caster) + amount)));
        fx.actionBar(ctx.caster, `${amount >= 0 ? "§b+" : "§c"}${amount} มานา  ${manaBar(manaOf(ctx.caster))}`);
    },
    give_item(s, ctx) {
        fx.giveItem(ctx.caster, s.item, s.count ?? 1);
    },
    use_durability(s, ctx) {
        if (ctx.item) fx.damageItem(ctx.caster, ctx.item, s.amount ?? 1);
    },
    wardrobe_set(s, ctx) {
        const cat = WARDROBE?.categories?.find((c) => c.id === s.category);
        if (cat) wear(ctx.caster, cat, Math.max(0, Math.min(cat.options.length, s.option ?? 1)));
    },
    cooldown(s, ctx) {
        // จำเวลาแยกตามบล็อก (อ้างอิง object ของขั้นนั้นตรง ๆ) และแยกตามคน
        let own = blockCd.get(s);
        if (!own) blockCd.set(s, (own = new Map()));
        if (system.currentTick < (own.get(ctx.caster.id) ?? 0)) return;
        own.set(ctx.caster.id, system.currentTick + Math.max(1, Math.round((s.seconds ?? 1) * 20)));
        run(s.steps, ctx);
    },
    sequence(s, ctx) {
        const gap = Math.max(1, Math.round((s.gap ?? 0.5) * 20));
        (s.steps ?? []).forEach((step, i) => {
            if (i === 0) return run([step], ctx);
            fx.delay(gap * i, () => {
                if (fx.alive(ctx.caster)) run([step], ctx);
            });
        });
    },
};

const blockCd = new WeakMap();

/* ------------------------------------------------------------------ */
/* เงื่อนไข (if) + ตัวนับ                                               */
/* ------------------------------------------------------------------ */

function isDay() {
    try {
        const t = world.getTimeOfDay();
        return t < 12500 || t >= 23500;
    } catch {
        return true;
    }
}

function check(s, ctx) {
    const e = s.who === "target" ? ctx.target : ctx.caster;
    const world_level = ["day", "night", "counter_at_least", "mana_at_least"].includes(s.check);
    if (!world_level && !fx.alive(e)) return false;
    try {
        switch (s.check) {
            case "sneaking": return !!e.isSneaking;
            case "sprinting": return !!e.isSprinting;
            case "on_ground": return !!e.isOnGround;
            case "in_air": return !e.isOnGround;
            case "in_water": return !!e.isInWater;
            case "day": return isDay();
            case "night": return !isDay();
            case "hp_below": return fx.hpPercent(e) < (s.value ?? 50);
            case "hp_above": return fx.hpPercent(e) > (s.value ?? 50);
            case "has_effect": return !!e.getEffect(s.effect);
            case "is_type": return e.typeId === s.entity || e.typeId === `minecraft:${s.entity}`;
            case "is_player": return e.typeId === "minecraft:player";
            case "counter_at_least": return counterGet(ctx.caster, s.counter) >= (s.value ?? 1);
            case "mana_at_least": return manaOf(ctx.caster) >= (s.value ?? 0);
        }
    } catch { }
    return false;
}

const counters = new Map();    // playerId -> Map(ชื่อ -> {v, until})

function counterGet(player, name) {
    const c = counters.get(player?.id)?.get(name);
    if (!c) return 0;
    return c.until && system.currentTick > c.until ? 0 : c.v;
}

function counterAdd(player, name, op, value, resetAfter) {
    let own = counters.get(player.id);
    if (!own) counters.set(player.id, (own = new Map()));
    const v = op === "set" ? value : counterGet(player, name) + value;
    own.set(name, { v, until: resetAfter > 0 ? system.currentTick + Math.round(resetAfter * 20) : 0 });
    return v;
}

/** ทำคำสั่งทีละตัว — ตัวไหนพังข้ามไป ตัวอื่นยังทำงานต่อ */
export function run(steps, ctx) {
    if (!Array.isArray(steps)) return;
    for (const step of steps) {
        const fn = ACTIONS[step?.do];
        if (!fn) {
            console.warn(`${TAG} ไม่รู้จักคำสั่ง "${step?.do}"`);
            continue;
        }
        try {
            fn(step, ctx);
        } catch (err) {
            console.warn(`${TAG} ${step.do} error: ${err}`);
        }
    }
}

function makeCtx(player, extra = {}) {
    return { caster: player, origin: fx.vec.copy(player.location), dir: fx.vec.normalize(player.getViewDirection()), ...extra };
}

/* ------------------------------------------------------------------ */
/* มานา + คูลดาวน์                                                      */
/* ------------------------------------------------------------------ */

const mana = new Map();
const cooldowns = new Map();   // playerId -> Map(key -> tick ที่พร้อม)
const selected = new Map();    // `${playerId}|${itemId}` -> index

function manaOf(player) {
    if (!mana.has(player.id)) mana.set(player.id, MANA.max ?? 100);
    return mana.get(player.id);
}

function cdLeft(player, key) {
    const until = cooldowns.get(player.id)?.get(key) ?? 0;
    return Math.max(0, Math.ceil((until - system.currentTick) / 20));
}

function startCd(player, key, seconds) {
    if (!(seconds > 0)) return;
    let own = cooldowns.get(player.id);
    if (!own) cooldowns.set(player.id, (own = new Map()));
    own.set(key, system.currentTick + Math.round(seconds * 20));
}

function slotOf(player, itemId, count) {
    const key = `${player.id}|${itemId}`;
    if (!selected.has(key)) {
        let saved = 0;
        try {
            saved = player.getDynamicProperty(`gen:slot:${itemId}`) ?? 0;
        } catch { }
        selected.set(key, Number.isInteger(saved) ? saved : 0);
    }
    return Math.min(Math.max(0, selected.get(key)), Math.max(0, count - 1));
}

function setSlot(player, itemId, index) {
    selected.set(`${player.id}|${itemId}`, index);
    try {
        player.setDynamicProperty(`gen:slot:${itemId}`, index);
    } catch { }
}

export function castSkill(player, skillId, itemId) {
    const skill = SKILLS[skillId];
    if (!skill) return false;
    const left = cdLeft(player, `skill:${skillId}`);
    if (left > 0) {
        fx.actionBar(player, `§7${skill.name} §cยังไม่พร้อม §7(${left} วิ)`);
        fx.sound(player.dimension, "note.bass", player.location, { volume: 0.5, pitch: 0.7 });
        return false;
    }
    const cost = MANA.enabled ? skill.mana ?? 0 : 0;
    if (cost > 0 && manaOf(player) < cost) {
        fx.actionBar(player, `§cมานาไม่พอ §b${manaOf(player)}§7/${MANA.max} §7(ต้องการ §b${cost}§7)`);
        return false;
    }
    if (cost > 0) mana.set(player.id, manaOf(player) - cost);
    startCd(player, `skill:${skillId}`, skill.cooldown ?? 0);
    run(skill.steps, makeCtx(player, { item: itemId }));
    fx.actionBar(player, `${skill.color ?? "§e"}§l${skill.name}${skill.thai ? ` §r§7| ${skill.thai}` : ""}`);
    return true;
}

function cycleSkill(player, itemId, item) {
    const n = item.skills.length;
    const next = (slotOf(player, itemId, n) + 1) % n;
    setSlot(player, itemId, next);
    const skill = SKILLS[item.skills[next]];
    fx.actionBar(player, `§7เลือกสกิล §f${next + 1}/${n} ${skill?.color ?? "§e"}§l${skill?.name ?? "?"}`);
    fx.sound(player.dimension, "random.orb", player.location, { volume: 0.4, pitch: 1.6 });
}

/* ------------------------------------------------------------------ */
/* ใช้ไอเทม                                                             */
/* ------------------------------------------------------------------ */

const lastUse = new Map();

function useItem(player, typeId) {
    const item = ITEMS[typeId];
    if (!item || !fx.alive(player)) return;
    const stamp = lastUse.get(player.id) ?? -99;
    if (system.currentTick - stamp < 4) return;      // กันกดเบิ้ล (itemUse + interact มาพร้อมกัน)
    lastUse.set(player.id, system.currentTick);

    if (item.skills?.length) {
        if (player.isSneaking && item.skills.length > 1) return cycleSkill(player, typeId, item);
        castSkill(player, item.skills[slotOf(player, typeId, item.skills.length)], typeId);
        return;
    }
    if (item.use?.length) {
        const left = cdLeft(player, `use:${typeId}`);
        if (left > 0) {
            fx.actionBar(player, `§7${item.name} §cรออีก ${left} วิ`);
            return;
        }
        startCd(player, `use:${typeId}`, item.use_cooldown ?? 1);
        run(item.use, makeCtx(player, { item: typeId }));
        return;
    }
    if (item.wardrobe) system.run(() => showWardrobe(player));
    else if (item.menu) system.run(() => showMenu(player, item.menu));
}

world.afterEvents.itemUse.subscribe((ev) => {
    if (ev.source?.typeId === "minecraft:player" && ev.itemStack) useItem(ev.source, ev.itemStack.typeId);
});

// กดใช้ตอนเล็งบล็อกอยู่ — itemUse ไม่ยิง เลยต้องดักตรงนี้ด้วย (มีใน 2.x)
world.afterEvents.playerInteractWithBlock?.subscribe((ev) => {
    const id = ev.itemStack?.typeId;
    if (id && ITEMS[id] && ITEMS[id].use_on_block !== false) useItem(ev.player, id);
});

// ตีด้วยอาวุธ
world.afterEvents.entityHitEntity.subscribe((ev) => {
    const player = ev.damagingEntity;
    if (player?.typeId !== "minecraft:player") return;
    const held = fx.mainHandItem(player);
    const item = held && ITEMS[held.typeId];
    if (!item?.on_hit?.length) return;
    const key = `hit:${held.typeId}`;
    if (cdLeft(player, key) > 0) return;
    startCd(player, key, item.on_hit_cooldown ?? 0);
    run(item.on_hit, makeCtx(player, { item: held.typeId, target: ev.hitEntity, pos: fx.alive(ev.hitEntity) ? fx.vec.copy(ev.hitEntity.location) : undefined }));
});

/* ------------------------------------------------------------------ */
/* ถือหรือใส่อยู่แล้ว… (ฆ่าได้ / โดนตี / กระโดด / ย่อ / เลือดต่ำ)             */
/* ------------------------------------------------------------------ */

const WORN_SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand];
const has = (key) => Object.values(ITEMS).some((i) => i[key]?.length);
const HAS = Object.fromEntries(["on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp", "charge"].map((k) => [k, has(k)]));
const DEFAULT_CD = { on_kill: 0, on_hurt: 1, on_jump: 1, on_sneak: 1, low_hp: 20 };

/** ไอเทมของแพ็กนี้ที่ถืออยู่ (มือหลัก) + ที่ใส่อยู่ — ชิ้นเดียวกันนับครั้งเดียว */
function equipped(player) {
    const out = new Map();
    const held = fx.mainHandItem(player);
    if (held && ITEMS[held.typeId]) out.set(held.typeId, ITEMS[held.typeId]);
    for (const slot of WORN_SLOTS) {
        const worn = fx.equipment(player, slot);
        if (worn && ITEMS[worn.typeId] && !out.has(worn.typeId)) out.set(worn.typeId, ITEMS[worn.typeId]);
    }
    return out;
}

function fireTrigger(player, key, extra = {}, when = () => true) {
    if (!fx.alive(player)) return;
    for (const [typeId, item] of equipped(player)) {
        if (!item[key]?.length || !when(item)) continue;
        const cdKey = `${key}:${typeId}`;
        if (cdLeft(player, cdKey) > 0) continue;
        startCd(player, cdKey, item[`${key}_cooldown`] ?? DEFAULT_CD[key] ?? 0);
        run(item[key], makeCtx(player, { item: typeId, ...extra }));
    }
}

if (HAS.on_kill) {
    world.afterEvents.entityDie.subscribe((ev) => {
        const killer = ev.damageSource?.damagingEntity;
        if (killer?.typeId !== "minecraft:player") return;
        let pos;
        try {
            pos = fx.vec.copy(ev.deadEntity.location);
        } catch { }
        fireTrigger(killer, "on_kill", { pos });
    });
}

if (HAS.on_hurt) {
    world.afterEvents.entityHurt.subscribe((ev) => {
        const attacker = ev.damageSource?.damagingEntity;
        const ok = fx.alive(attacker) && attacker.id !== ev.hurtEntity?.id;
        fireTrigger(ev.hurtEntity, "on_hurt", { target: ok ? attacker : undefined, pos: ok ? fx.vec.copy(attacker.location) : undefined });
    }, { entityTypes: ["minecraft:player"] });
}

if (HAS.on_jump || HAS.on_sneak) {
    world.afterEvents.playerButtonInput?.subscribe((ev) => {
        if (ev.newButtonState !== "Pressed") return;
        if (ev.button === "Jump") fireTrigger(ev.player, "on_jump");
        else if (ev.button === "Sneak") fireTrigger(ev.player, "on_sneak");
    });
}

/* ------------------------------------------------------------------ */
/* กดค้างชาร์จแล้วปล่อย (ไอเทมตั้ง use_duration ยาว + food ให้กดค้างได้)       */
/* ------------------------------------------------------------------ */

const charging = new Map();    // playerId -> {typeId, start, full}

function chargeInfo(item) {
    const min = Math.max(0, item.charge_min ?? 0.2);
    return { min, full: Math.max(min, item.charge_full ?? 1.5, 0.05) };
}

function releaseCharge(player) {
    const c = charging.get(player?.id);
    if (!c) return;
    charging.delete(player.id);
    const item = ITEMS[c.typeId];
    if (!item?.charge?.length || !fx.alive(player)) return;
    const held = (system.currentTick - c.start) / 20;
    const { min, full } = chargeInfo(item);
    if (held < min) return fx.actionBar(player, "§7ชาร์จไม่ทัน — กดค้างนานขึ้นอีกนิด");
    const key = `charge:${c.typeId}`;
    const left = cdLeft(player, key);
    if (left > 0) return fx.actionBar(player, `§7${item.name} §cรออีก ${left} วิ`);
    startCd(player, key, item.charge_cooldown ?? 0);
    run(item.charge, makeCtx(player, { item: c.typeId, power: Math.max(0.2, Math.min(1, held / full)) }));
}

if (HAS.charge) {
    world.afterEvents.itemStartUse.subscribe((ev) => {
        const id = ev.itemStack?.typeId;
        if (ev.source?.typeId !== "minecraft:player" || !ITEMS[id]?.charge?.length) return;
        charging.set(ev.source.id, { player: ev.source, typeId: id, start: system.currentTick, fullNoted: false });
    });
    world.afterEvents.itemReleaseUse.subscribe((ev) => releaseCharge(ev.source));
    // บางกรณีเกมแจ้งแค่ stopUse (ไม่มี releaseUse) — รอ 1 tick ถ้ายังค้างอยู่ค่อยปล่อยให้
    world.afterEvents.itemStopUse.subscribe((ev) => system.run(() => releaseCharge(ev.source)));
    system.runInterval(() => {
        for (const [pid, c] of charging) {
            const player = c.player;
            if (!fx.alive(player)) {
                charging.delete(pid);
                continue;
            }
            const item = ITEMS[c.typeId];
            const { full } = chargeInfo(item);
            const pct = Math.min(1, (system.currentTick - c.start) / 20 / full);
            const bar = Math.round(pct * 10);
            fx.actionBar(player, pct >= 1 ? "§a§lชาร์จเต็ม! §r§7ปล่อยได้เลย" : `§eชาร์จ §6${"█".repeat(bar)}§8${"█".repeat(10 - bar)} §f${Math.round(pct * 100)}%`);
            if (pct >= 1 && !c.fullNoted) {
                c.fullNoted = true;
                fx.sound(player.dimension, "random.orb", player.location, { volume: 0.5, pitch: 1.8 });
            }
        }
    }, 4);
}

/* ------------------------------------------------------------------ */
/* ทั้งแพ็ก: เข้าเกม / เกิดใหม่                                          */
/* ------------------------------------------------------------------ */

world.afterEvents.playerSpawn.subscribe((ev) => {
    for (const e of EVENTS) {
        if (!((e.when === "join" && ev.initialSpawn) || (e.when === "respawn" && !ev.initialSpawn))) continue;
        fx.delay(e.when === "join" ? 40 : 5, () => {       // รอให้โหลดตัวเสร็จก่อน (ข้อความ/เอฟเฟกต์จะได้ไม่หาย)
            if (fx.alive(ev.player)) run(e.steps, makeCtx(ev.player));
        });
    }
});

/* ------------------------------------------------------------------ */
/* ถือไว้ / ใส่ไว้ / มานา / HUD                                         */
/* ------------------------------------------------------------------ */

const HAS_PASSIVE = Object.values(ITEMS).some((i) => i.while_held?.length || i.while_worn?.length) || HAS.low_hp ||
    SETS.length > 0 || EVENTS.some((e) => e.when === "every");
const HAS_SKILLS = Object.values(ITEMS).some((i) => i.skills?.length);
let seconds = 0;

if (HAS_PASSIVE || MANA.enabled) {
    system.runInterval(() => {
        seconds++;
        for (const player of world.getAllPlayers()) {
            if (!fx.alive(player)) continue;
            if (MANA.enabled) mana.set(player.id, Math.min(MANA.max, manaOf(player) + (MANA.regen ?? 1)));
            if (!HAS_PASSIVE) continue;
            const held = fx.mainHandItem(player);
            const hi = held && ITEMS[held.typeId];
            if (hi?.while_held?.length) run(hi.while_held, makeCtx(player, { item: held.typeId }));
            const wornIds = new Set(held ? [held.typeId] : []);
            for (const slot of WORN_SLOTS) {
                const worn = fx.equipment(player, slot);
                if (worn) wornIds.add(worn.typeId);
                const wi = worn && ITEMS[worn.typeId];
                if (wi?.while_worn?.length) run(wi.while_worn, makeCtx(player, { item: worn.typeId }));
            }
            if (HAS.low_hp) {
                const hp = fx.hpPercent(player);
                fireTrigger(player, "low_hp", {}, (item) => hp <= (item.low_hp_percent ?? 30));
            }
            // ใส่ครบเซ็ต (นับของในมือด้วย เช่น ดาบ + หมวก)
            for (const set of SETS) {
                if (set.items?.length && set.items.every((id) => wornIds.has(id))) run(set.steps, makeCtx(player));
            }
            for (const e of EVENTS) {
                if (e.when === "every" && seconds % Math.max(1, Math.round(e.seconds ?? 10)) === 0) run(e.steps, makeCtx(player));
            }
        }
    }, 20);
}

function manaBar(value) {
    const filled = Math.round((value / MANA.max) * 10);
    return `§b${"█".repeat(filled)}§8${"█".repeat(10 - filled)} §b${value}§7/${MANA.max}`;
}

if (HAS_SKILLS) {
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) {
            const held = fx.mainHandItem(player);
            const item = held && ITEMS[held.typeId];
            if (!item?.skills?.length) continue;
            const idx = slotOf(player, held.typeId, item.skills.length);
            const slots = item.skills.map((id, i) => {
                const cd = cdLeft(player, `skill:${id}`);
                if (i === idx) return cd > 0 ? `§c§l[${i + 1}]§r` : `§e§l[${i + 1}]§r`;
                return cd > 0 ? `§8[${i + 1}]` : `§7[${i + 1}]`;
            }).join(" ");
            const skill = SKILLS[item.skills[idx]];
            const cd = cdLeft(player, `skill:${item.skills[idx]}`);
            const mp = MANA.enabled ? `${manaBar(manaOf(player))}   ` : "";
            fx.actionBar(player, `${mp}${slots}  ${skill?.color ?? "§f"}${skill?.name ?? ""}${cd > 0 ? ` §c(${cd}s)` : ""}`);
        }
    }, 5);
}

/* ------------------------------------------------------------------ */
/* เมนู                                                                 */
/* ------------------------------------------------------------------ */

async function forceShow(player, form, tries = 20) {
    for (let i = 0; i < tries; i++) {
        const res = await form.show(player);
        if (res.cancelationReason !== FormCancelationReason.UserBusy) return res;
        await system.waitTicks(5);
    }
    return undefined;
}

export async function showMenu(player, menuId) {
    const menu = MENUS[menuId];
    if (!menu || !fx.alive(player)) return;
    const form = new ActionFormData().title(menu.title ?? "เมนู").body(menu.body ?? "");
    for (const b of menu.buttons ?? []) {
        if (b.icon) form.button(b.text, b.icon);
        else form.button(b.text);
    }
    form.button("§cปิด");
    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;
    const button = (menu.buttons ?? [])[res.selection];
    if (button) run(button.steps, makeCtx(player));
}

/* ------------------------------------------------------------------ */
/* ตู้เสื้อผ้า — เปลี่ยนที่ตัวด้วย property ของผู้เล่น (แบบเดียวกับ Auto Clothes)   */
/* ไม่กินช่องเกราะ ไม่ต้องถือไอเทม เกมบันทึกค่า property ให้เองตอนออก/เข้าใหม่      */
/* ------------------------------------------------------------------ */

const WARDROBE = PACK.wardrobe ?? null;

function wornValue(player, cat) {
    try {
        const v = player.getProperty(cat.prop);
        return Number.isInteger(v) ? v : 0;
    } catch {
        return 0;
    }
}

function wear(player, cat, value) {
    try {
        player.setProperty(cat.prop, value);
    } catch (err) {
        player.sendMessage(`§cเปลี่ยน${cat.name}ไม่สำเร็จ: ${err}`);
        return;
    }
    fx.sound(player.dimension, "armor.equip_leather", player.location, { volume: 0.8, pitch: 1.2 });
    const opt = cat.options[value - 1];
    fx.actionBar(player, value ? `§aใส่ §f${opt?.name ?? value} §aแล้ว` : `§eถอด${cat.name}แล้ว`);
}

async function showWardrobeCategory(player, cat) {
    const cur = wornValue(player, cat);
    const form = new ActionFormData().title(`§l${cat.name}`).body("§7เลือกแบบ — เปลี่ยนที่ตัวทันที");
    form.button(cur === 0 ? "§a§l● ไม่ใส่" : "§cไม่ใส่");
    cat.options.forEach((o, i) => {
        const label = cur === i + 1 ? `§a§l● ${o.name}\n§r§8ใส่อยู่` : o.name;
        if (o.icon) form.button(label, o.icon);
        else form.button(label);
    });
    form.button("§7ย้อนกลับ");
    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;
    if (res.selection <= cat.options.length) wear(player, cat, res.selection);
    return showWardrobe(player);
}

export async function showWardrobe(player) {
    if (!WARDROBE?.categories?.length || !fx.alive(player)) return;
    const form = new ActionFormData().title(WARDROBE.title ?? "ตู้เสื้อผ้า")
        .body("§7เปลี่ยนที่ตัว ไม่กินช่องเกราะ ไม่ต้องถือไอเทม");
    for (const cat of WARDROBE.categories) {
        const v = wornValue(player, cat);
        form.button(`§l${cat.name}\n§r§8ตอนนี้: ${v ? cat.options[v - 1]?.name ?? v : "ไม่ใส่"}`);
    }
    form.button("§cถอดทั้งหมด");
    form.button("§7ปิด");
    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;
    const n = WARDROBE.categories.length;
    if (res.selection < n) return showWardrobeCategory(player, WARDROBE.categories[res.selection]);
    if (res.selection === n) for (const cat of WARDROBE.categories) wear(player, cat, 0);
}

world.afterEvents.playerLeave?.subscribe((ev) => {
    mana.delete(ev.playerId);
    cooldowns.delete(ev.playerId);
    counters.delete(ev.playerId);
    charging.delete(ev.playerId);
});

console.log(`${TAG} Addon Generator runtime พร้อม: ไอเทม ${Object.keys(ITEMS).length} · สกิล ${Object.keys(SKILLS).length} · เมนู ${Object.keys(MENUS).length}`);

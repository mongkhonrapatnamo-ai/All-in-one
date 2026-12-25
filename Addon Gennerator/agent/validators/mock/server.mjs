// ตัวจำลอง @minecraft/server 2.x สำหรับทดสอบสคริปต์แอดออนนอกเกม
// จุดประสงค์: จับ error ตอนรันจริง (เรียกฟังก์ชันที่ไม่มี, ส่ง argument ผิดแบบ, ใช้ API ที่ถูกถอดใน 2.x)
// ไม่ได้จำลองฟิสิกส์ — แค่พอให้สกิลทำงานครบทุกบรรทัดและนับว่าทำอะไรไปบ้าง
//
// รายชื่อ enum / event / เมธอดที่มีจริง มาจาก index.d.ts ของ npm (server_generated.mjs)
// ตัวไหนมีในเกมจริงแต่ตัวจำลองยังไม่ได้เขียน → คืนฟังก์ชันเปล่าให้ (ไม่แจ้งผิด)
// ตัวไหนไม่มีในเกมจริงเลย → undefined เหมือนเกม (สคริปต์จะพังให้เห็นตรงนี้เลย)
import { EVENTS_2X, METHODS } from "./server_generated.mjs";
export * from "./server_generated.mjs";

// สนามทดลองในเบราว์เซอร์ (web/v2/arena) ตั้ง globalThis.__GEN_ARENA ก่อนโหลดโมดูลนี้ → เกมเล่นได้จริง:
// ดาเมจมีตาย/เกิดใหม่ ผลักกระเด็นจริง ทิศมองจาก rotation และส่งพาร์ติเคิล/เสียง/ข้อความไปวาดบนจอ
// ไม่มี (ตัวตรวจแพ็กใน Node) → ทำงานแบบเดิมทุกอย่าง
const ARENA = globalThis.__GEN_ARENA ?? null;
const hook = (name, ...a) => {
    if (!ARENA?.[name]) return undefined;
    try {
        return ARENA[name](...a);
    } catch (e) {
        console.error(`[arena] ${name}: ${e?.stack ?? e}`);
        return undefined;
    }
};

// ของจริงจาก bedrock-samples (knowledge/extract_samples.py) — เบราว์เซอร์ส่งมาให้ทาง globalThis.__GEN_KNOWLEDGE
async function knowledgeJson(name) {
    if (globalThis.__GEN_KNOWLEDGE) return globalThis.__GEN_KNOWLEDGE[name] ?? null;
    try {
        const { readFileSync } = await import("node:fs");
        return JSON.parse(readFileSync(new URL(`../../knowledge/${name}`, import.meta.url), "utf8"));
    } catch {
        return null;
    }
}
const VANILLA = (await knowledgeJson("vanilla.json")) ?? {};
const COMMANDS = (await knowledgeJson("commands.json")) ?? {};

function realApi(obj, ...classes) {
    const cls = classes[0];
    const names = new Set(classes.flatMap((c) => METHODS[c] ?? []));
    return new Proxy(obj, {
        get(t, k, r) {
            if (typeof k !== "string" || k in t) return Reflect.get(t, k, r);
            if (names.has(k)) {
                stat(`stub:${cls}.${k}`);
                return () => undefined;
            }
            if (!k.startsWith("_") && k !== "then" && k !== "toJSON") warn(`${cls}.${k} ไม่มีใน @minecraft/server 2.x`);
            return undefined;
        },
    });
}

export const REPORT = globalThis.__GEN_REPORT ?? (globalThis.__GEN_REPORT = {
    errors: [], warnings: [], stats: {}, commands: [], particles: new Set(), sounds: new Set(), animations: new Set(),
    known: { particles: new Set(), sounds: new Set(), animations: new Set(), entities: new Set() },
    timeline: [],
});

function stat(k, n = 1) {
    REPORT.stats[k] = (REPORT.stats[k] ?? 0) + n;
}

/** ไทม์ไลน์: tick ไหนเกิดอะไรกับใคร (หน้าเว็บเอาไปโชว์ว่าวินาทีไหนเกิดอะไร) */
function tl(k, d = "", n = 1) {
    if (REPORT.timeline.length < 6000) REPORT.timeline.push({ t: tick, k, d: String(d ?? "").replace(/^minecraft:/, ""), n });
}
function err(msg) {
    REPORT.errors.push(String(msg));
}
function warn(msg) {
    if (REPORT.warnings.length < 400) REPORT.warnings.push(String(msg));
}

const EFFECTS = new Set([...(VANILLA.effects ?? []), "speed", "slowness", "haste", "mining_fatigue", "strength", "instant_health", "instant_damage", "jump_boost", "nausea", "regeneration", "resistance", "fire_resistance", "water_breathing", "invisibility", "blindness", "night_vision", "hunger", "weakness", "poison", "wither", "health_boost", "absorption", "saturation", "levitation", "fatal_poison", "conduit_power", "slow_falling", "bad_omen", "village_hero", "darkness", "trial_omen", "wind_charged", "weaving", "oozing", "infested", "raid_omen"]);

export const EntityDamageCause = Object.freeze(Object.fromEntries([
    "anvil", "blockExplosion", "campfire", "charging", "contact", "drowning", "entityAttack", "entityExplosion", "fall",
    "fallingBlock", "fire", "fireTick", "fireworks", "flyIntoWall", "freezing", "lava", "lightning", "maceSmash", "magic",
    "magma", "none", "override", "piston", "projectile", "ramAttack", "selfDestruct", "sonicBoom", "soulCampfire",
    "stalactite", "stalagmite", "starve", "suffocation", "suicide", "temperature", "thorns", "void", "wither",
].map((k) => [k, k])));

export const EquipmentSlot = Object.freeze({ Head: "Head", Chest: "Chest", Legs: "Legs", Feet: "Feet", Mainhand: "Mainhand", Offhand: "Offhand", Body: "Body" });
export const GameMode = Object.freeze({ Adventure: "Adventure", Creative: "Creative", Spectator: "Spectator", Survival: "Survival" });
export const CommandPermissionLevel = Object.freeze({ Any: 0, GameDirectors: 1, Admin: 2, Host: 3, Owner: 4 });
export const CustomCommandStatus = Object.freeze({ Success: 0, Failure: 1 });
export const CustomCommandParamType = Object.freeze({ Boolean: 0, Integer: 1, Float: 2, String: 3, EntitySelector: 4, PlayerSelector: 5, Location: 6, BlockType: 7, ItemType: 8, Enum: 9, EntityType: 10 });
export const CustomCommandSource = Object.freeze({ Block: "Block", Entity: "Entity", NPCDialogue: "NPCDialogue", Server: "Server" });
export const Direction = Object.freeze({ Down: "Down", East: "East", North: "North", South: "South", Up: "Up", West: "West" });
export const EntityComponentTypes = Object.freeze({ Health: "minecraft:health", Equippable: "minecraft:equippable", Inventory: "minecraft:inventory", MarkVariant: "minecraft:mark_variant", Variant: "minecraft:variant" });
export const ItemLockMode = Object.freeze({ inventory: "inventory", none: "none", slot: "slot" });
export const DisplaySlotId = Object.freeze({ BelowName: "BelowName", List: "List", Sidebar: "Sidebar" });
export const InputButton = Object.freeze({ Jump: "Jump", Sneak: "Sneak" });
export const ButtonState = Object.freeze({ Pressed: "Pressed", Released: "Released" });

export class MolangVariableMap {
    constructor() {
        this.v = {};
    }
    setFloat(k, n) {
        if (typeof n !== "number" || Number.isNaN(n)) throw new TypeError(`MolangVariableMap.setFloat(${k}) ต้องเป็นตัวเลข`);
        this.v[k] = n;
    }
    setColorRGB(k, c) { this.v[k] = c; }
    setColorRGBA(k, c) { this.v[k] = c; }
    setVector3(k, v) { this.v[k] = v; }
    setSpeedAndDirection(k, s, d) { this.v[k] = { s, d }; }
}

function checkVec(v, where) {
    if (!v || typeof v.x !== "number" || typeof v.y !== "number" || typeof v.z !== "number" ||
        [v.x, v.y, v.z].some((n) => !Number.isFinite(n))) {
        throw new TypeError(`${where}: ตำแหน่งไม่ถูกต้อง ${JSON.stringify(v)}`);
    }
}

/* ------------------------------------------------------------------ */
// เอนทิตี้หลักของแต่ละเหตุการณ์ — ใช้กรอง subscribe(fn, { entityTypes, entities }) แบบเกมจริง
const PRIMARY = { entityHurt: "hurtEntity", entityDie: "deadEntity", entityHitEntity: "damagingEntity", entityHitBlock: "damagingEntity",
    entityHealthChanged: "entity", effectAdd: "entity", dataDrivenEntityTrigger: "entity", entitySpawn: "entity", entityRemove: "removedEntity" };

class Signal {
    constructor(name) {
        this.name = name;
        this.handlers = [];
        this.filters = new Map();
        this.key = PRIMARY[name.split(".").pop()];
    }
    subscribe(fn, opts) {
        if (typeof fn !== "function") throw new TypeError(`${this.name}.subscribe ต้องส่งฟังก์ชัน`);
        this.handlers.push(fn);
        if (opts && this.key) this.filters.set(fn, opts);
        stat(`subscribe:${this.name}`);
        return fn;
    }
    unsubscribe(fn) {
        this.handlers = this.handlers.filter((h) => h !== fn);
        this.filters.delete(fn);
    }
    _pass(h, ev) {
        const o = this.filters.get(h);
        const e = o && ev?.[this.key];
        if (!o || !e) return true;
        if (o.entityTypes?.length && !o.entityTypes.includes(e.typeId)) return false;
        if (o.entities?.length && !o.entities.some((x) => x?.id === e.id)) return false;
        return true;
    }
    fire(ev) {
        for (const h of [...this.handlers]) {
            if (!this._pass(h, ev)) continue;
            try {
                const r = h(ev);
                if (r && typeof r.catch === "function") r.catch((e) => err(`${this.name} (async): ${e?.stack ?? e}`));
            } catch (e) {
                err(`${this.name}: ${e?.stack ?? e}`);
            }
        }
    }
}

// event ที่มีจริงใน 2.x (อ่านจาก index.d.ts) — ตัวที่ไม่อยู่ในนี้คืน undefined เหมือนเกมจริง
const AFTER_2X = EVENTS_2X["world.afterEvents"];
const BEFORE_2X = EVENTS_2X["world.beforeEvents"];
// ถูกถอด/ย้ายใน 2.x — เรียกแล้วเกมจริงพังด้วย "cannot read property 'subscribe' of undefined"
const REMOVED = { chatSend: "ถูกถอดจาก @minecraft/server 2.x (เหลือแค่ใน beta)", worldInitialize: "2.x ใช้ system.beforeEvents.startup / world.afterEvents.worldLoad แทน", itemUseOn: "2.x ไม่มีแล้ว ใช้ playerInteractWithBlock แทน" };

function events(list, prefix) {
    const obj = {};
    for (const n of list) obj[n] = new Signal(`${prefix}.${n}`);
    return new Proxy(obj, {
        get(t, k) {
            if (typeof k !== "string") return t[k];
            if (k in t) return t[k];
            if (REMOVED[k]) warn(`${prefix}.${k} ${REMOVED[k]}`);
            else warn(`${prefix}.${k} ไม่มีใน @minecraft/server 2.x (stable)`);
            return undefined;
        },
    });
}

/* ------------------------------------------------------------------ */
let tick = 0;
let nextId = 1;
const timers = new Map();

export const system = {
    get currentTick() {
        return tick;
    },
    runInterval(fn, ticks = 1) {
        if (typeof fn !== "function") throw new TypeError("system.runInterval ต้องส่งฟังก์ชัน");
        const id = nextId++;
        timers.set(id, { fn, every: Math.max(1, Math.floor(ticks)), next: tick + Math.max(1, Math.floor(ticks)), repeat: true });
        return id;
    },
    runTimeout(fn, ticks = 1) {
        if (typeof fn !== "function") throw new TypeError("system.runTimeout ต้องส่งฟังก์ชัน");
        const id = nextId++;
        timers.set(id, { fn, next: tick + Math.max(1, Math.floor(ticks)), repeat: false });
        return id;
    },
    run(fn) {
        return this.runTimeout(fn, 1);
    },
    runJob(gen) {
        const id = nextId++;
        const it = gen;
        timers.set(id, { fn: () => { const r = it.next(); if (r.done) timers.delete(id); }, every: 1, next: tick + 1, repeat: true });
        return id;
    },
    clearJob(id) {
        timers.delete(id);
    },
    clearRun(id) {
        timers.delete(id);
    },
    waitTicks(n) {
        return new Promise((res) => this.runTimeout(res, n));
    },
    beforeEvents: events(EVENTS_2X["system.beforeEvents"], "system.beforeEvents"),
    afterEvents: events(EVENTS_2X["system.afterEvents"], "system.afterEvents"),
    sendScriptEvent(id, msg) {
        system.afterEvents.scriptEventReceive.fire({ id, message: msg, sourceType: "Server" });
    },
};

export async function advance(n = 1) {
    for (let i = 0; i < n; i++) {
        tick++;
        for (const [id, t] of [...timers]) {
            if (!timers.has(id) || t.next > tick) continue;
            if (t.repeat) t.next = tick + t.every;
            else timers.delete(id);
            try {
                const r = t.fn();
                if (r && typeof r.catch === "function") r.catch((e) => err(`timer (async): ${e?.stack ?? e}`));
            } catch (e) {
                err(`ใน runInterval/runTimeout: ${e?.stack ?? e}`);
            }
        }
        hook("tick", tick);
        if (i % 20 === 0) await Promise.resolve();
    }
    await new Promise((r) => (typeof setImmediate === "function" ? setImmediate(r) : setTimeout(r, 0)));
}

export function pendingTimers() {
    return timers.size;
}

/* ------------------------------------------------------------------ */
class Container {
    constructor(size) {
        this.size = size;
        this.slots = new Array(size).fill(undefined);
    }
    get emptySlotsCount() {
        return this.slots.filter((s) => !s).length;
    }
    getItem(i) {
        return this.slots[i];
    }
    setItem(i, item) {
        this.slots[i] = item;
    }
    addItem(item) {
        const i = this.slots.findIndex((s) => !s);
        if (i >= 0) this.slots[i] = item;
        if (i >= 0) {
            stat("items_given", item?.amount ?? 1);
            tl("give", item?.typeId, item?.amount ?? 1);
        }
        return i >= 0 ? undefined : item;
    }
    getSlot(i) {
        const c = this;
        return { getItem: () => c.slots[i], setItem: (it) => { c.slots[i] = it; }, hasItem: () => !!c.slots[i], isValid: true };
    }
    clearAll() {
        this.slots.fill(undefined);
    }
}

export class ItemStack {
    constructor(typeId, amount = 1) {
        if (typeof typeId !== "string") throw new TypeError("ItemStack ต้องมี typeId เป็นข้อความ");
        this.typeId = typeId.includes(":") ? typeId : `minecraft:${typeId}`;
        this.amount = amount;
        this.nameTag = undefined;
        this.lore = [];
        this.maxAmount = 64;
        this.keepOnDeath = false;
        this.lockMode = "none";
    }
    getLore() { return [...this.lore]; }
    setLore(l) { this.lore = [...(l ?? [])]; }
    getComponent(name) {
        // ทุกไอเทมในตัวจำลองมีความทนทาน 100 (พอให้สกิล "ลดความทนทาน" ทดสอบได้)
        if (String(name).replace(/^minecraft:/, "") !== "durability") return undefined;
        const self = this;
        this._dur ??= {
            _damage: 0, maxDurability: 100, unbreakable: false, isValid: true,
            get damage() { return this._damage; },
            set damage(v) {
                if (typeof v !== "number" || v < 0 || v > this.maxDurability) throw new RangeError(`durability.damage ${v} ผิดช่วง 0-${this.maxDurability}`);
                stat("durability_used", v - this._damage);
                tl("durability", self.typeId, v - this._damage);
                this._damage = v;
            },
        };
        return this._dur;
    }
    hasComponent(name) { return !!this.getComponent(name); }
    getTags() { return []; }
    hasTag() { return false; }
    clone() { const c = new ItemStack(this.typeId, this.amount); c.nameTag = this.nameTag; c.lore = [...this.lore]; return c; }
    getDynamicProperty() { return undefined; }
    setDynamicProperty() { }
    isStackableWith(o) { return o?.typeId === this.typeId; }
}

class Block {
    constructor(dim, loc) {
        this.dimension = dim;
        this.location = { x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) };
        const key = `${this.location.x},${this.location.y},${this.location.z}`;
        this._key = key;
        this.typeId = dim.blocks.get(key) ?? (this.location.y < 60 ? "minecraft:stone" : "minecraft:air");
    }
    get isAir() { return this.typeId === "minecraft:air"; }
    get isLiquid() { return this.typeId.includes("water") || this.typeId.includes("lava"); }
    get isSolid() { return !this.isAir && !this.isLiquid; }
    get isValid() { return true; }
    get permutation() { const t = this.typeId; return { type: { id: t }, getState: () => undefined, matches: (n) => n === t, _typeId: t }; }
    setType(t) {
        if (typeof t !== "string" || !t) throw new TypeError("Block.setType ต้องเป็นชื่อบล็อก");
        this.typeId = t.includes(":") ? t : `minecraft:${t}`;
        this.dimension.blocks.set(this._key, this.typeId);
        stat("blocks_set");
        tl("block", this.typeId);
        hook("block", this.location, this.typeId);
    }
    setPermutation(p) {
        this.typeId = p?._typeId ?? "minecraft:air";
        this.dimension.blocks.set(this._key, this.typeId);
        hook("block", this.location, this.typeId);
    }
    above() { return new Block(this.dimension, { ...this.location, y: this.location.y + 1 }); }
    below() { return new Block(this.dimension, { ...this.location, y: this.location.y - 1 }); }
    center() { return { x: this.location.x + 0.5, y: this.location.y + 0.5, z: this.location.z + 0.5 }; }
    bottomCenter() { return { x: this.location.x + 0.5, y: this.location.y, z: this.location.z + 0.5 }; }
}

class Dimension {
    constructor(id) {
        this.id = id;
        this.entities = [];
        this.blocks = new Map();
        return realApi(this, "Dimension");
    }
    getEntities(opts = {}) {
        stat("getEntities");
        if (opts.location) checkVec(opts.location, "getEntities.location");
        return this.entities.filter((e) => {
            if (!e._valid) return false;
            if (opts.type && e.typeId !== opts.type) return false;
            if (opts.excludeTypes?.includes(e.typeId)) return false;
            if (opts.tags && !opts.tags.every((t) => e.tags.has(t))) return false;
            if (opts.excludeTags && opts.excludeTags.some((t) => e.tags.has(t))) return false;
            if (opts.location && opts.maxDistance !== undefined) {
                const d = Math.hypot(e.location.x - opts.location.x, e.location.y - opts.location.y, e.location.z - opts.location.z);
                if (d > opts.maxDistance) return false;
            }
            return true;
        }).slice(0, opts.maxCount ?? 9999);
    }
    getPlayers(opts = {}) {
        return this.getEntities({ ...opts, type: "minecraft:player" });
    }
    getEntitiesAtBlockLocation(loc) {
        return this.getEntities({ location: loc, maxDistance: 1 });
    }
    spawnEntity(id, loc) {
        if (typeof id !== "string" || !id.includes(":")) throw new TypeError(`spawnEntity: ต้องใส่ namespace เช่น minecraft:zombie (ได้ "${id}")`);
        checkVec(loc, "spawnEntity");
        stat("spawnEntity");
        stat(`spawn:${id}`);
        tl("spawn", id);
        const e = new Entity(id, loc, this);
        hook("spawn", e);
        return e;
    }
    spawnItem(item, loc) {
        checkVec(loc, "spawnItem");
        tl("drop", item?.typeId, item?.amount ?? 1);
        const e = new Entity("minecraft:item", loc, this);
        e._item = item;
        hook("spawn", e);
        return e;
    }
    spawnParticle(id, loc, vars) {
        if (typeof id !== "string" || !id.includes(":")) throw new TypeError(`spawnParticle: id ต้องมี namespace (ได้ "${id}")`);
        checkVec(loc, "spawnParticle");
        if (vars !== undefined && !(vars instanceof MolangVariableMap)) throw new TypeError("spawnParticle: ตัวที่ 3 ต้องเป็น MolangVariableMap");
        REPORT.particles.add(id);
        stat("particles");
        tl("particle", id);
        hook("particle", id, loc, vars?.v);
    }
    playSound(id, loc, opts) {
        if (typeof id !== "string" || !id) throw new TypeError("playSound: ต้องมีชื่อเสียง");
        checkVec(loc, "playSound");
        REPORT.sounds.add(id);
        stat("sounds");
        tl("sound", id);
        hook("sound", id, loc, opts);
    }
    getBlock(loc) {
        checkVec(loc, "getBlock");
        return new Block(this, loc);
    }
    createExplosion(loc, radius, opts) {
        checkVec(loc, "createExplosion");
        if (typeof radius !== "number") throw new TypeError("createExplosion: radius ต้องเป็นตัวเลข");
        stat("explosions");
        tl("explosion", "", 1);
        hook("explosion", loc, radius, opts);
        return true;
    }
    runCommand(cmd) {
        return runCmd(cmd, "dimension");
    }
    setBlockType(loc, t) {
        new Block(this, loc).setType(t);
    }
    getTopmostBlock(loc) {
        return new Block(this, { x: loc.x, y: 59, z: loc.z });
    }
}

const KNOWN_COMMANDS = new Set(["give", "tp", "teleport", "effect", "playsound", "particle", "summon", "kill", "say", "tell",
    "tellraw", "title", "titleraw", "camerashake", "fog", "playanimation", "execute", "scoreboard", "tag", "clear", "gamemode",
    "time", "weather", "setblock", "fill", "structure", "function", "damage", "ride", "camera", "inputpermission", "music",
    "stopsound", "spreadplayers", "xp", "enchant", "replaceitem", "event", "dialogue", "hud", "clone", "gamerule", "me",
    "spawnpoint", "setworldspawn", "difficulty", "stop",
    ...Object.keys(COMMANDS), ...Object.values(COMMANDS).flatMap((c) => c.aliases ?? [])]);

function runCmd(cmd, who) {   // who = ชื่อชนิด หรือ (สนามทดลอง) ตัวเอนทิตี้ที่สั่ง
    if (typeof cmd !== "string") throw new TypeError("runCommand ต้องเป็นข้อความ");
    const c = cmd.trim().replace(/^\//, "");
    REPORT.commands.push(c);
    stat("commands");
    tl("command", c.slice(0, 48));
    const head = c.split(/\s+/)[0].toLowerCase();
    if (!KNOWN_COMMANDS.has(head) && !head.includes(":")) {
        throw new Error(`Syntax error: Unexpected "${head}": at "${c.slice(0, 40)}"`);
    }
    if (head === "playanimation") {
        const anim = c.split(/\s+/)[2];
        if (anim) REPORT.animations.add(anim);
    }
    hook("command", c, who);
    return { successCount: 1 };
}

export class Entity {
    constructor(typeId, loc, dim) {
        this.typeId = typeId;
        this.id = String(nextId++ * 7919);
        this.location = { ...loc };
        this.dimension = dim;
        this._valid = true;
        this.tags = new Set();
        this.nameTag = "";
        this.props = new Map();
        this.dyn = new Map();
        this.effects = new Map();
        this.hp = { current: 20, max: 20 };
        this.equip = {};
        this.inventory = new Container(36);
        this.rotation = { x: 0, y: 0 };
        this.velocity = { x: 0, y: 0, z: 0 };
        const p = new.target === Player ? realApi(this, "Player", "Entity") : realApi(this, "Entity");
        dim.entities.push(p);
        return p;
    }
    get isValid() {
        return this._valid;
    }
    get scoreboardIdentity() { return undefined; }
    getComponent(name) {
        const n = name.startsWith("minecraft:") ? name : `minecraft:${name}`;
        const self = this;
        if (n === "minecraft:health") {
            return {
                get currentValue() { return self.hp.current; },
                get effectiveMax() { return self.hp.max; },
                get defaultValue() { return self.hp.max; },
                effectiveMin: 0,
                setCurrentValue(v) {
                    if (typeof v !== "number" || Number.isNaN(v)) throw new TypeError("health.setCurrentValue ต้องเป็นตัวเลข");
                    if (v > self.hp.current) {
                        stat("heals");
                        tl("heal", self.typeId, Math.round((Math.min(self.hp.max, v) - self.hp.current) * 10) / 10);
                    }
                    self.hp.current = Math.max(0, Math.min(self.hp.max, v));
                    return true;
                },
                resetToMaxValue() { self.hp.current = self.hp.max; },
                isValid: true,
            };
        }
        if (n === "minecraft:equippable") {
            return {
                getEquipment(slot) {
                    if (!Object.values(EquipmentSlot).includes(slot)) throw new TypeError(`getEquipment: ช่อง "${slot}" ไม่มีจริง`);
                    return self.equip[slot];
                },
                setEquipment(slot, item) { self.equip[slot] = item; return true; },
                getEquipmentSlot(slot) {
                    return { getItem: () => self.equip[slot], setItem: (i) => { self.equip[slot] = i; }, hasItem: () => !!self.equip[slot], isValid: true };
                },
                isValid: true,
            };
        }
        if (n === "minecraft:inventory") return { container: this.inventory, inventorySize: 36, isValid: true };
        if (n === "minecraft:mark_variant" || n === "minecraft:variant" || n === "minecraft:skin_id") return { value: 0, isValid: true };
        if (n === "minecraft:tameable") return { isTamed: false, tame: () => true, isValid: true };
        if (n === "minecraft:projectile") {
            return {
                shoot(v) {
                    stat("projectile_shoot");
                    if (ARENA && v) { self.velocity = { ...v }; self._projectile = true; }
                },
                owner: undefined, isValid: true,
            };
        }
        if (n === "minecraft:rideable" || n === "minecraft:riding") return undefined;
        return undefined;
    }
    hasComponent(name) {
        return !!this.getComponent(name);
    }
    getComponents() { return []; }
    addEffect(id, duration, opts) {
        const name = typeof id === "string" ? id.replace(/^minecraft:/, "") : id?.id;
        if (!EFFECTS.has(name)) throw new Error(`addEffect: ไม่รู้จักเอฟเฟกต์ "${id}"`);
        if (typeof duration !== "number" || duration < 1 || duration > 20000000) throw new RangeError(`addEffect: duration ${duration} ผิดช่วง`);
        if (opts?.amplifier !== undefined && (opts.amplifier < 0 || opts.amplifier > 255)) throw new RangeError("addEffect: amplifier ต้อง 0-255");
        this.effects.set(name, { duration, amplifier: opts?.amplifier ?? 0 });
        hook("effect", this, name, duration, opts?.amplifier ?? 0);
        stat("effects");
        stat(`effect:${name}`);
        tl("effect", `${name} → ${this.typeId.replace("minecraft:", "")}`);
        return { typeId: name, duration, amplifier: opts?.amplifier ?? 0 };
    }
    removeEffect(id) { return this.effects.delete(String(id).replace(/^minecraft:/, "")); }
    getEffect(id) { return this.effects.get(String(id).replace(/^minecraft:/, "")); }
    getEffects() { return [...this.effects.keys()].map((k) => ({ typeId: k })); }
    applyDamage(amount, opts) {
        if (!this._valid) throw new Error("applyDamage บนเอนทิตี้ที่หายไปแล้ว");
        if (typeof amount !== "number" || Number.isNaN(amount)) throw new TypeError("applyDamage: amount ต้องเป็นตัวเลข");
        if (opts?.cause !== undefined && !Object.values(EntityDamageCause).includes(opts.cause)) throw new TypeError(`applyDamage: cause "${opts.cause}" ไม่มีจริง`);
        if (opts?.damagingEntity !== undefined && !(opts.damagingEntity instanceof Entity)) throw new TypeError("applyDamage: damagingEntity ต้องเป็น Entity");
        stat("damage_calls");
        stat("damage_total", amount);
        tl("damage", this.typeId, amount);
        if (ARENA) return hook("damage", this, amount, opts ?? {}) ?? true;   // สนามทดลอง: ลดเลือด/ตาย/เกิดใหม่จริง
        this.hp.current -= amount;
        if (this.hp.current <= 0 && this.typeId !== "minecraft:player") {
            this.hp.current = this.hp.max;   // ฟื้นกลับมาให้ทดสอบต่อได้
            stat("kills");
            tl("kill", this.typeId);
        }
        return true;
    }
    applyKnockback(h, v) {
        if (arguments.length !== 2 || typeof h !== "object" || typeof v !== "number")
            throw new TypeError("applyKnockback (2.x) รับ 2 ค่า: ({x,z}, แรงขึ้น) — แบบเก่า 4 ค่าใช้ไม่ได้แล้ว");
        if (!Number.isFinite(h.x) || !Number.isFinite(h.z)) throw new TypeError("applyKnockback: แรงแนวนอนไม่ใช่ตัวเลข");
        stat("knockback");
        tl("push", this.typeId);
        if (ARENA) {
            this.velocity = { x: h.x, y: v, z: h.z };
            this.isOnGround = false;
        }
    }
    applyImpulse(v) {
        if (this.typeId === "minecraft:player") throw new Error("applyImpulse ใช้กับผู้เล่นไม่ได้");
        checkVec(v, "applyImpulse");
        stat("impulse");
        tl("push", this.typeId);
        if (ARENA) {
            this.velocity = { x: this.velocity.x + v.x, y: this.velocity.y + v.y, z: this.velocity.z + v.z };
            if (v.y > 0) this.isOnGround = false;
        }
    }
    clearVelocity() { this.velocity = { x: 0, y: 0, z: 0 }; }
    getVelocity() { return { ...this.velocity }; }
    teleport(loc, opts) {
        checkVec(loc, "teleport");
        if (opts?.rotation && (typeof opts.rotation.x !== "number" || typeof opts.rotation.y !== "number")) throw new TypeError("teleport.rotation ต้องเป็น {x, y}");
        this.location = { ...loc };
        if (opts?.rotation) this.rotation = { ...opts.rotation };
        if (ARENA && opts?.keepVelocity === false) this.velocity = { x: 0, y: 0, z: 0 };
        stat("teleports");
        tl("teleport", this.typeId);
        hook("teleport", this, loc);
    }
    tryTeleport(loc, opts) { this.teleport(loc, opts); return true; }
    getViewDirection() {
        // Bedrock: rotation.y = หันซ้ายขวา (0 = +Z), rotation.x = ก้มเงย (บวก = ก้ม) — ค่าเริ่ม {0,0} = มอง +Z แบบเดิม
        const yaw = (this.rotation.y * Math.PI) / 180, pitch = (this.rotation.x * Math.PI) / 180;
        return { x: -Math.sin(yaw) * Math.cos(pitch), y: -Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) };
    }
    getHeadLocation() { return { x: this.location.x, y: this.location.y + (ARENA?.eyeHeight?.(this) ?? 1.62), z: this.location.z }; }
    getRotation() { return { ...this.rotation }; }
    setRotation(r) { this.rotation = { ...r }; }
    runCommand(cmd) { return runCmd(cmd, ARENA ? this : this.typeId); }
    playAnimation(name, opts) {
        if (typeof name !== "string" || !name.startsWith("animation.")) throw new TypeError(`playAnimation: ชื่อต้องขึ้นต้นด้วย animation. (ได้ "${name}")`);
        REPORT.animations.add(name);
        stat("animations");
        tl("animation", name);
        hook("animation", this, name, opts);
    }
    setOnFire(seconds, useEffects) {
        if (typeof seconds !== "number") throw new TypeError("setOnFire: seconds ต้องเป็นตัวเลข");
        stat("fire");
        tl("fire", this.typeId);
        if (ARENA) this._fire = Math.max(this._fire ?? 0, Math.round(seconds * 20));
        return true;
    }
    extinguishFire() { this._fire = 0; return true; }
    addTag(t) { this.tags.add(t); return true; }
    removeTag(t) { return this.tags.delete(t); }
    hasTag(t) { return this.tags.has(t); }
    getTags() { return [...this.tags]; }
    triggerEvent(e) { if (typeof e !== "string") throw new TypeError("triggerEvent ต้องเป็นข้อความ"); stat("triggerEvent"); }
    getProperty(k) { return this.props.get(k); }
    setProperty(k, v) {
        if (typeof k !== "string" || !k.includes(":")) throw new TypeError(`setProperty: ชื่อ property ต้องมี namespace (ได้ "${k}")`);
        if (!["number", "boolean", "string"].includes(typeof v)) throw new TypeError("setProperty: ค่าต้องเป็นตัวเลข/boolean/ข้อความ");
        this.props.set(k, v);
        stat("properties_set");
        tl("property", `${k}=${v}`);
    }
    resetProperty(k) { this.props.delete(k); }
    getDynamicProperty(k) { return this.dyn.get(k); }
    setDynamicProperty(k, v) {
        if (v !== undefined && !["string", "number", "boolean"].includes(typeof v) && typeof v?.x !== "number")
            throw new TypeError(`setDynamicProperty(${k}) รับแค่ string/number/boolean/Vector3`);
        if (v === undefined) this.dyn.delete(k); else this.dyn.set(k, v);
    }
    getDynamicPropertyIds() { return [...this.dyn.keys()]; }
    clearDynamicProperties() { this.dyn.clear(); }
    remove() { this._valid = false; stat("removed"); hook("remove", this); }
    kill() {
        if (ARENA) return hook("kill", this) ?? true;
        this._valid = false;
        return true;
    }
    matches() { return true; }
    isOnGround = true;
    isSneaking = false;
    isSprinting = false;
    isSwimming = false;
    isInWater = false;
    isFalling = false;
    isGliding = false;
    getEntitiesFromViewDirection(opts = {}) {
        if (ARENA?.raycastEntities) return hook("raycastEntities", this, opts) ?? [];
        const max = opts.maxDistance ?? 16;
        const out = [];
        for (const e of this.dimension.entities) {
            if (e === this || !e._valid) continue;
            const dz = e.location.z - this.location.z;
            const dx = Math.abs(e.location.x - this.location.x);
            if (dz > 0 && dz <= max && dx < 1.5) out.push({ entity: e, distance: dz });
        }
        return out.sort((a, b) => a.distance - b.distance);
    }
    getBlockFromViewDirection(opts = {}) {
        if (ARENA?.raycastBlock) {
            const hit = hook("raycastBlock", this, opts);
            return hit && { block: new Block(this.dimension, hit.block), face: hit.face ?? "Up", faceLocation: hit.faceLocation ?? { x: 0.5, y: 1, z: 0.5 } };
        }
        return { block: new Block(this.dimension, { x: this.location.x, y: 59, z: this.location.z + 6 }), face: "Up", faceLocation: { x: 0.5, y: 1, z: 0.5 } };
    }
}

class ScreenDisplay {
    setActionBar(t) {
        if (typeof t !== "string" && !Array.isArray(t) && typeof t !== "object") throw new TypeError("setActionBar ต้องเป็นข้อความ");
        stat("actionbar");
        const text = String(t).replace(/§./g, "").trim();
        if (text && text !== REPORT.lastActionBarText) tl("actionbar", text.slice(0, 40));   // แถบสกิลอัปเดตทุก 5 tick — เก็บเฉพาะตอนข้อความเปลี่ยน
        REPORT.lastActionBarText = text;
        REPORT.lastActionBar = String(t);
        hook("actionBar", typeof t === "string" ? t : JSON.stringify(t));
    }
    setTitle(t, opts) {
        if (opts && opts.fadeInDuration === undefined && (opts.stayDuration !== undefined || opts.fadeOutDuration !== undefined))
            throw new TypeError("setTitle: ถ้าใส่เวลาต้องใส่ครบ fadeInDuration/stayDuration/fadeOutDuration");
        stat("titles");
        tl("title", String(t).replace(/§./g, "").slice(0, 30));
        hook("title", typeof t === "string" ? t : JSON.stringify(t), opts);
    }
    updateSubtitle(t) { hook("subtitle", String(t)); }
    setHudVisibility() { }
    isForcedHidden() { return false; }
}

export class Player extends Entity {
    constructor(name, loc, dim) {
        super("minecraft:player", loc, dim);
        this.name = name;
        this.onScreenDisplay = new ScreenDisplay();
        this.camera = { fade(opts) { hook("cameraFade", opts); }, setCamera() { }, clear() { } };
        this.inputPermissions = { setPermissionCategory() { }, isPermissionCategoryEnabled: () => true };
        this.selectedSlotIndex = 0;
        this.level = 0;
    }
    sendMessage(m) { stat("messages"); REPORT.lastMessage = typeof m === "string" ? m : JSON.stringify(m); tl("message", REPORT.lastMessage.replace(/§./g, "").slice(0, 30)); hook("message", REPORT.lastMessage, this); }
    playSound(id, opts) { REPORT.sounds.add(id); stat("sounds"); tl("sound", id); hook("sound", id, this.location, opts); }
    getGameMode() { return ARENA ? GameMode.Survival : GameMode.Creative; }
    setGameMode() { }
    isOp() { return true; }
    get commandPermissionLevel() { return CommandPermissionLevel.Admin; }
    getItemCooldown(c) { return hook("getCooldown", this, c) ?? 0; }
    startItemCooldown(c, t) { hook("startCooldown", this, c, t); }
    addExperience() { }
    addLevels() { }
    resetLevel() { }
    getSpawnPoint() { return undefined; }
    setSpawnPoint() { }
}

const overworld = new Dimension("minecraft:overworld");
const dims = { "overworld": overworld, "minecraft:overworld": overworld, "nether": new Dimension("minecraft:nether"), "the_end": new Dimension("minecraft:the_end") };
dims["minecraft:nether"] = dims.nether;
dims["minecraft:the_end"] = dims.the_end;

const worldDyn = new Map();
export const world = realApi({
    afterEvents: events(AFTER_2X, "world.afterEvents"),
    beforeEvents: events(BEFORE_2X, "world.beforeEvents"),
    getAllPlayers() { return overworld.entities.filter((e) => e instanceof Player && e._valid); },
    getPlayers(opts) { return this.getAllPlayers(); },
    getDimension(id) {
        const d = dims[id];
        if (!d) throw new Error(`getDimension: ไม่มีมิติ "${id}"`);
        return d;
    },
    getEntity(id) { return overworld.entities.find((e) => e.id === id); },
    getDynamicProperty(k) { return worldDyn.get(k); },
    setDynamicProperty(k, v) { if (v === undefined) worldDyn.delete(k); else worldDyn.set(k, v); },
    getDynamicPropertyIds() { return [...worldDyn.keys()]; },
    sendMessage(m) { stat("world_messages"); hook("message", typeof m === "string" ? m : JSON.stringify(m)); },
    playSound(id, loc, opts) { REPORT.sounds.add(id); hook("sound", id, loc, opts); },
    getAbsoluteTime() { return tick; },
    getTimeOfDay() { return tick % 24000; },
    getDay() { return 0; },
    gameRules: {},
    scoreboard: {
        getObjective() { return undefined; },
        addObjective(id) { return { id, setScore() { }, getScore() { return 0; }, addScore() { return 0; }, getParticipants() { return []; } }; },
        getObjectives() { return []; },
        removeObjective() { },
        setObjectiveAtDisplaySlot() { },
    },
}, "World");

export function __mock() {
    return { overworld, Player, Entity, ItemStack, advance, REPORT, stat, tick: () => tick };
}

export const TicksPerSecond = 20;
export const BlockPermutation = { resolve: (id) => ({ type: { id }, _typeId: id.includes(":") ? id : `minecraft:${id}` }) };
export const ItemTypes = { get: (id) => ({ id }) };
export const EntityTypes = { get: (id) => ({ id }) };
export const EffectTypes = { get: (id) => (EFFECTS.has(String(id).replace(/^minecraft:/, "")) ? { getName: () => id } : undefined) };
export const BlockTypes = { get: (id) => ({ id }) };

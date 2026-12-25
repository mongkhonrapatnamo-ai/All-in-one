import { world, system, ItemStack, EquipmentSlot, ItemLockMode } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

/**
 * ตุ๊กตา Marcus - ระบบแบบตู้เสื้อผ้า (1 ธ.ค. 2026: ใช้ร่วมกับแอดออนอื่นได้)
 *
 * ไม่มี player.json / player.entity.json แล้ว (ตัวเก่าชนกับแอดออนอื่นที่มีไฟล์ player เหมือนกัน
 * เช่น Cat/Rabbit/Axolotl Ears N Tails, Wolf Fancy ที่ตั้ง mark_variant = 99999 -> หมีขึ้นครบ 4 จุด)
 *
 * ตุ๊กตาทุกตัวที่ใส่อยู่ = ไอเท็ม "ชุดตุ๊กตา" ชิ้นเดียว  WEAR + "<a>_<b>"
 *   a = ตุ๊กตา 1 ที่จุดไหนบ้าง, b = ตุ๊กตา 2 ที่จุดไหนบ้าง (หลัง 1, ไหล่ขวา 2, เอวขวา 4, เอวซ้าย 8)
 *   ไอเท็มนี้มี attachable วาดตุ๊กตาตามแขน/ตัวผู้เล่น อยู่ "ช่องเดียว": มือซ้าย (ค่าเริ่มต้น) หรือ ช่องเกราะอก
 *
 * EDITION "v1" (Marcus v1)  เมนูแบบเดิม ระบบเอาไอเท็มไปใส่ช่องนั้นให้เอง ล็อกไว้ ไม่หายตอนตาย
 *                           จำค่าใน dynamic property mb:marcus_a / mb:marcus_b เหมือนรุ่น 1.0.x (เซฟเก่าใช้ต่อได้)
 * EDITION "v2" (Marcus v2)  ตู้ชุดตุ๊กตา: กดเลือกแล้วได้ "ไอเท็มชุดตุ๊กตา" ใส่ให้ทันที ไม่ล็อก
 *                           ถอดเก็บเข้ากระเป๋า มีหลายชุด แลกกับเพื่อนได้ ชุดที่ใส่อยู่ = สิ่งที่เมนูแสดง
 *
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/<tag>_main.js ตอนรัน _tools/build_marcus.py (CONFIG/SPOTS/DOLLS สร้างจากในนั้น)
 */

/* CONFIG */
const EDITION = "v2";
const MENU_ITEM = "mb:marcus2_doll";
const WEAR = "mb:marcus2_w_";
const ICONS = "textures/ui/marcus2/";
const MENU_NAME = "ตู้ตุ๊กตา Marcus";
const PROP = { a: "mb:marcus_a", b: "mb:marcus_b", slot: "mb:marcus2_slot" };
/* END CONFIG */

const AUTO = EDITION === "v1";
const OLD_PROP = "mb:marcus_dolls"; // รุ่นแรก (มีตุ๊กตาตัวเดียว)
const TITLE = `§l§d${MENU_NAME}`;
const SOUND_VOLUME = 0.5;

const SPOTS = [
    /* SPOTS */
    { key: "back", bit: 1, name: "หลัง (Back)" },
    { key: "shoulder", bit: 2, name: "ไหล่ขวา (Right Shoulder)" },
    { key: "hip_r", bit: 4, name: "เอวขวา (Right Hip)" },
    { key: "hip_l", bit: 8, name: "เอวซ้าย (Left Hip)" },
    /* END SPOTS */
];
const DOLLS = [
    /* DOLLS */
    { key: "1", name: "ตุ๊กตา 1" },
    { key: "2", name: "ตุ๊กตา 2" },
    /* END DOLLS */
];
const ALL = SPOTS.reduce((m, s) => m | s.bit, 0);
const NONE = { a: 0, b: 0 };
const SLOTS = {
    offhand: { slot: EquipmentSlot.Offhand, name: "มือซ้าย (Off-hand)", icon: "slot_offhand" },
    chest: { slot: EquipmentSlot.Chest, name: "ช่องเกราะอก (Chest)", icon: "slot_chest" },
};

/* ------------------------------------------------------------------ */
/* ชุดตุ๊กตา <-> ไอเท็ม                                                  */
/* ------------------------------------------------------------------ */

function clean(m) {
    const a = m.a & ALL;
    return { a, b: m.b & ALL & ~a };
}

function wearId(m) {
    return m.a | m.b ? `${WEAR}${m.a}_${m.b}` : undefined;
}

function parseWear(typeId) {
    if (typeof typeId !== "string" || !typeId.startsWith(WEAR)) return undefined;
    const parts = typeId.slice(WEAR.length).split("_");
    if (parts.length !== 2) return undefined;
    const a = Number(parts[0]);
    const b = Number(parts[1]);
    if (!Number.isInteger(a) || !Number.isInteger(b)) return undefined;
    return clean({ a, b });
}

function isWear(item) {
    return !!item && !!parseWear(item.typeId);
}

/** ตุ๊กตาที่ติดอยู่ตรงจุดนี้: 0 = ว่าง, 1 = ตุ๊กตา 1, 2 = ตุ๊กตา 2 */
function dollAt(m, spot) {
    if (m.a & spot.bit) return 1;
    if (m.b & spot.bit) return 2;
    return 0;
}

function withSpot(m, spot, doll) {
    return {
        a: (m.a & ~spot.bit) | (doll === 1 ? spot.bit : 0),
        b: (m.b & ~spot.bit) | (doll === 2 ? spot.bit : 0),
    };
}

function summary(m) {
    return SPOTS.filter((s) => dollAt(m, s))
        .map((s) => `${s.name}: ${DOLLS[dollAt(m, s) - 1].name}`)
        .join(", ");
}

function makeWear(m, from) {
    const item = new ItemStack(wearId(m), 1);
    try {
        item.setLore(SPOTS.filter((s) => dollAt(m, s)).map((s) => `§7${s.name}: §f${DOLLS[dollAt(m, s) - 1].name}`));
    } catch { }
    if (AUTO) {
        try {
            item.lockMode = ItemLockMode.slot; // ย้าย/ทิ้งไม่ได้ เปลี่ยนผ่านเมนูเท่านั้น
            item.keepOnDeath = true;
        } catch { }
    } else if (from?.nameTag) {
        item.nameTag = from.nameTag; // ชุดที่ผู้เล่นตั้งชื่อไว้ (ทั่ง) ชื่อไม่หาย
    }
    return item;
}

/* ------------------------------------------------------------------ */
/* ช่องที่ใช้: มือซ้าย / ช่องเกราะอก                                     */
/* ------------------------------------------------------------------ */

function slotKey(player) {
    try {
        return player.getDynamicProperty(PROP.slot) === "chest" ? "chest" : "offhand";
    } catch {
        return "offhand";
    }
}

function otherKey(key) {
    return key === "chest" ? "offhand" : "chest";
}

function equip(player) {
    return player.getComponent("minecraft:equippable");
}

function itemLabel(item) {
    return item.nameTag ?? item.typeId.replace("minecraft:", "");
}

/** ล็อกไว้โดยแอดออนอื่น = ไม่ไปยุ่ง */
function lockedByOther(item) {
    if (!item || isWear(item)) return false;
    try {
        return item.lockMode !== ItemLockMode.none;
    } catch {
        return false;
    }
}

/** เก็บของเข้ากระเป๋า เต็มแล้ววางที่เท้า คืนค่า true = วางที่พื้น */
function stash(player, item) {
    let left = item;
    try {
        left = player.getComponent("minecraft:inventory")?.container?.addItem(item);
    } catch { }
    if (left) {
        try {
            player.dimension.spawnItem(left, player.location);
        } catch { }
        return true;
    }
    return false;
}

/** ใส่ไอเท็มชุดตุ๊กตาลงช่อง key ของที่อยู่เดิม (ที่ไม่ใช่ชุดตุ๊กตา) ย้ายเข้ากระเป๋า; false = ช่องถูกล็อกโดยแอดออนอื่น
 *  tell: true = บอกทุกอย่าง, "move" = บอกเฉพาะตอนย้ายของออก, false = เงียบ */
function putIn(player, key, item, tell) {
    const eq = equip(player);
    if (!eq) return false;
    const slot = SLOTS[key].slot;
    const cur = eq.getEquipment(slot);
    if (lockedByOther(cur)) {
        if (tell === true) {
            player.sendMessage(
                `§c§l${SLOTS[key].name} มีของที่แอดออนอื่นล็อกไว้ (§f${itemLabel(cur)}§c§l) ` +
                `§7เปลี่ยนช่องในเมนู "ช่องที่ใช้" ได้`
            );
        }
        return false;
    }
    if (cur && !isWear(cur)) {
        eq.setEquipment(slot, undefined);
        const dropped = stash(player, cur);
        if (tell) {
            player.sendMessage(
                `§e§lย้าย §f${itemLabel(cur)} §e§lออกจาก${SLOTS[key].name} ` +
                `${dropped ? "ไปวางที่พื้น (กระเป๋าเต็ม)" : "ไปไว้ในกระเป๋า"} §7(ช่องนี้ใช้ใส่ตุ๊กตา Marcus)`
            );
        }
    }
    eq.setEquipment(slot, item);
    return true;
}

/* ------------------------------------------------------------------ */
/* v1: จำใน dynamic property แล้วระบบใส่ไอเท็มให้เอง                       */
/* ------------------------------------------------------------------ */

function readMask(player, prop) {
    try {
        const raw = player.getDynamicProperty(prop);
        return Number.isInteger(raw) ? raw & ALL : 0;
    } catch {
        return 0;
    }
}

function savedMasks(player) {
    let a = readMask(player, PROP.a);
    const b = readMask(player, PROP.b) & ~a;
    if (!a && !b) {
        const old = readMask(player, OLD_PROP);
        if (old) {
            a = old;
            try {
                player.setDynamicProperty(PROP.a, a);
                player.setDynamicProperty(OLD_PROP, undefined);
            } catch { }
        }
    }
    return { a, b };
}

/** ให้ช่องที่เลือกมีไอเท็มตรงกับที่จำไว้ (เรียกตอนเปลี่ยน, ตอนเกิด และทุก 2 วินาที) */
function syncAuto(player, tell) {
    const eq = equip(player);
    if (!eq) return false;
    const m = savedMasks(player);
    const want = wearId(m);
    const key = slotKey(player);
    const otherSlot = SLOTS[otherKey(key)].slot;
    if (isWear(eq.getEquipment(otherSlot))) eq.setEquipment(otherSlot, undefined);
    const slot = SLOTS[key].slot;
    const cur = eq.getEquipment(slot);
    if (!want) {
        if (isWear(cur)) eq.setEquipment(slot, undefined);
        return true;
    }
    if (cur?.typeId === want) return true;
    return putIn(player, key, makeWear(m), tell);
}

/** ไอเท็มชุดตุ๊กตา v1 ไม่ควรอยู่ในกระเป๋า (เช่นโดนคำสั่งย้าย) */
function removeStrays(player) {
    const inv = player.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    for (let i = 0; i < inv.size; i++) {
        if (isWear(inv.getItem(i))) inv.setItem(i, undefined);
    }
}

/* ------------------------------------------------------------------ */
/* v2: ชุดที่ใส่อยู่ = ไอเท็มในช่อง                                         */
/* ------------------------------------------------------------------ */

function worn(player) {
    const eq = equip(player);
    if (!eq) return undefined;
    const pref = slotKey(player);
    for (const key of [pref, otherKey(pref)]) {
        const item = eq.getEquipment(SLOTS[key].slot);
        const m = parseWear(item?.typeId);
        if (m) return { m, key, item };
    }
    return undefined;
}

/* ------------------------------------------------------------------ */
/* เปลี่ยนชุด                                                           */
/* ------------------------------------------------------------------ */

function current(player) {
    return AUTO ? savedMasks(player) : worn(player)?.m ?? NONE;
}

function apply(player, m) {
    m = clean(m);
    if (AUTO) {
        const previous = savedMasks(player);
        try {
            player.setDynamicProperty(PROP.a, m.a || undefined);
            player.setDynamicProperty(PROP.b, m.b || undefined);
            if (!syncAuto(player, true)) throw new Error("ช่องไม่ว่าง");
        } catch (err) {
            try {
                player.setDynamicProperty(PROP.a, previous.a || undefined);
                player.setDynamicProperty(PROP.b, previous.b || undefined);
            } catch { }
            player.sendMessage(`§4§lเปลี่ยนตุ๊กตาไม่สำเร็จ: §7§l${err?.message ?? err}`);
            return false;
        }
    } else {
        const w = worn(player);
        const key = w?.key ?? slotKey(player);
        if (!wearId(m)) {
            if (w) equip(player)?.setEquipment(SLOTS[w.key].slot, undefined);
        } else if (!putIn(player, key, makeWear(m, w?.item), true)) {
            return false;
        }
    }
    try {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: SOUND_VOLUME, pitch: 1.2 });
    } catch { }
    return true;
}

/** ติดตุ๊กตาตัวที่ doll (1/2) ที่จุดนี้ หรือ 0 = ถอด */
function setSpot(player, spot, doll) {
    if (!apply(player, withSpot(current(player), spot, doll))) return;
    player.sendMessage(
        doll ? `§a§lติด §f${DOLLS[doll - 1].name} §a§lที่ §f${spot.name} §a§lแล้ว` : `§e§lถอดตุ๊กตาที่ §f${spot.name} §e§lแล้ว`
    );
}

function takeOffAll(player) {
    if (AUTO) {
        const m = savedMasks(player);
        if (!m.a && !m.b) player.sendMessage("§4§lตอนนี้ไม่ได้ติดตุ๊กตาอยู่");
        else if (apply(player, NONE)) player.sendMessage("§4§lถอดตุ๊กตาออกหมดแล้ว");
        return;
    }
    const w = worn(player);
    if (!w) {
        player.sendMessage("§4§lตอนนี้ไม่ได้ใส่ชุดตุ๊กตาอยู่");
        return;
    }
    equip(player)?.setEquipment(SLOTS[w.key].slot, undefined);
    const dropped = stash(player, w.item);
    player.sendMessage(`§e§lถอดชุดตุ๊กตาแล้ว ${dropped ? "§7(กระเป๋าเต็ม วางไว้ที่พื้น)" : "§7(เก็บไว้ในกระเป๋า ใส่ใหม่ได้)"}`);
}

function switchSlot(player) {
    const from = slotKey(player);
    const to = otherKey(from);
    player.setDynamicProperty(PROP.slot, to === "chest" ? "chest" : undefined);
    if (AUTO) {
        if (!syncAuto(player, true)) {
            player.setDynamicProperty(PROP.slot, from === "chest" ? "chest" : undefined);
            syncAuto(player, false);
            return;
        }
    } else {
        const w = worn(player);
        if (w && w.key !== to) {
            const eq = equip(player);
            eq?.setEquipment(SLOTS[w.key].slot, undefined);
            if (!putIn(player, to, w.item, true)) {
                eq?.setEquipment(SLOTS[w.key].slot, w.item);
                player.setDynamicProperty(PROP.slot, from === "chest" ? "chest" : undefined);
                return;
            }
        }
    }
    player.sendMessage(`§a§lตุ๊กตา Marcus ใช้ §f${SLOTS[to].name} §a§lแล้ว`);
}

/* ------------------------------------------------------------------ */
/* เมนู                                                                */
/* ------------------------------------------------------------------ */

/** เปิดฟอร์มได้แม้ผู้เล่นเพิ่งกดใช้ไอเท็ม (รอจน UI ว่าง) */
async function forceShow(player, form, maxTries = 20) {
    for (let i = 0; i < maxTries; i++) {
        const res = await form.show(player);
        if (res.cancelationReason !== FormCancelationReason.UserBusy) return res;
        await system.waitTicks(10);
    }
    return undefined;
}

async function showSpot(player, spot) {
    const now = dollAt(current(player), spot);
    const form = new ActionFormData()
        .title(`§l§d${spot.name}`)
        .body(AUTO ? "§7เลือกตุ๊กตาที่จะติดตรงนี้\n§8กดแล้วขึ้นที่ตัวทันที" : "§7เลือกตุ๊กตาที่จะติดตรงนี้\n§8กดแล้วชุดตุ๊กตาที่ใส่อยู่จะเปลี่ยนทันที");
    DOLLS.forEach((doll, i) => {
        form.button(now === i + 1 ? `§a§l● ${doll.name}\n§r§2§lติดอยู่` : `§8§l${doll.name}`, `${ICONS}${spot.key}_${doll.key}`);
    });
    form.button(now === 0 ? "§a§l● ไม่ติด\n§r§2§lตอนนี้ว่างอยู่" : "§c§lไม่ติด (ถอดออก)", `${ICONS}none`);
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;
    if (res.selection <= DOLLS.length) {
        const doll = res.selection < DOLLS.length ? res.selection + 1 : 0;
        if (doll !== now) setSpot(player, spot, doll);
    }
    return showMenu(player);
}

async function showMenu(player) {
    if (!player?.isValid) return;
    const m = current(player);
    const key = AUTO ? slotKey(player) : worn(player)?.key ?? slotKey(player);
    const form = new ActionFormData()
        .title(TITLE)
        .body(
            AUTO
                ? `§7§lติดอยู่: §f${summary(m) || "§8- ไม่มี -"}\n` +
                `§7§lช่องที่ใช้: §f${SLOTS[key].name}\n` +
                `§8เลือกจุด แล้วเลือกตุ๊กตา ตุ๊กตาทั้งหมดอยู่ในไอเท็มชิ้นเดียวในช่องนี้ (ล็อกไว้ ไม่หายตอนตาย)\n`
                : `§7§lชุดที่ใส่: §f${summary(m) || "§8- ไม่ได้ใส่ -"}\n` +
                `§7§lช่องที่ใส่: §f${SLOTS[key].name}\n` +
                `§8เลือกจุด แล้วเลือกตุ๊กตา จะได้ไอเท็มชุดตุ๊กตาใส่ทันที (ชิ้นเดียวครบทุกจุด)\n` +
                `§8ถอดเก็บ มีหลายชุด หรือให้เพื่อนได้เหมือนเสื้อผ้า\n`
        );
    for (const spot of SPOTS) {
        const doll = dollAt(m, spot);
        form.button(doll ? `§8§l${spot.name}\n§r§2§l${DOLLS[doll - 1].name}` : `§8§l${spot.name}\n§r§8ว่าง`, `${ICONS}${spot.key}_${doll}`);
    }
    form.button(AUTO ? "§c§lถอดทั้งหมด" : "§c§lถอดชุด (เก็บเข้ากระเป๋า)", `${ICONS}none`);
    form.button(`§1§lช่องที่ใช้: ${SLOTS[key].name}\n§r§8กดเพื่อย้ายไป ${SLOTS[otherKey(key)].name}`, `${ICONS}${SLOTS[key].icon}`);
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;
    const sel = res.selection;
    if (sel < SPOTS.length) return showSpot(player, SPOTS[sel]);
    if (sel === SPOTS.length) takeOffAll(player);
    else if (sel === SPOTS.length + 1) {
        switchSlot(player);
        return showMenu(player);
    }
}

world.afterEvents.itemUse.subscribe((e) => {
    if (e.itemStack?.typeId !== MENU_ITEM) return;
    const player = e.source;
    if (!player?.isValid) return;
    system.run(() => showMenu(player));
});

if (AUTO) {
    /* ตอนเข้าเกม/เกิดใหม่: ใส่ไอเท็มตามที่จำไว้ (เซฟจากรุ่น 1.0.x ก็ใช้ได้) */
    world.afterEvents.playerSpawn.subscribe((e) => {
        const player = e.player;
        system.runTimeout(() => {
            if (!player?.isValid) return;
            try {
                syncAuto(player, true);
            } catch { }
        }, 20);
    });
    /* ทุก 2 วินาที: ถ้าไอเท็มหาย (เช่น /clear) ใส่คืน, ถ้าโผล่ในกระเป๋าเอาออก */
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) {
            try {
                if (!player.isValid) continue;
                syncAuto(player, "move"); // บอกเฉพาะตอนย้ายของออก ไม่บ่นซ้ำทุก 2 วินาที
                removeStrays(player);
            } catch { }
        }
    }, 40);
}

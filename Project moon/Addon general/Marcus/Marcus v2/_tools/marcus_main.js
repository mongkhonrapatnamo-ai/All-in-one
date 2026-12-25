import { world, system, ItemStack, EquipmentSlot, ItemLockMode } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

/**
 * ตุ๊กตา Marcus - ระบบแบบตู้เสื้อผ้า (1 ธ.ค. 2026: ใช้ร่วมกับแอดออนอื่นได้)
 *
 * จุดละ 1 bit (หลัง 1, ไหล่ขวา 2, เอวขวา 4, เอวซ้าย 8)  a = จุดที่ติดตุ๊กตา 1, b = จุดที่ติดตุ๊กตา 2
 *
 * EDITION "v1" (Marcus v1)  ตู้เสื้อผ้าแบบเดิม ไม่ใช้ไอเท็ม: เลือกแล้วขึ้นที่ตัวทันที
 *   เลขเก็บใน dynamic property mb:marcus_a / mb:marcus_b (เซฟเก่าใช้ต่อได้)
 *   แล้วส่งให้ตัวเกมผ่าน entity property mb:marcus_a / mb:marcus_b ที่อยู่ใน player.json ของ Marcus
 *   player.json ของ Marcus รวมของแอดออนอื่นไว้แล้ว (Wolf Fancy ฯลฯ) -> ต้องให้ Marcus อยู่บนสุด
 *   ถ้ามีแอดออนอื่นทับไฟล์ผู้เล่นอยู่ property จะไม่มี -> บอกผู้เล่นในแชตให้ย้าย Marcus ขึ้นบนสุด
 * EDITION "v2" (Marcus v2)  ตู้ชุดตุ๊กตาเป็นไอเท็ม: กดเลือกแล้วได้ "ไอเท็มชุดตุ๊กตา" ใส่ช่องเกราะอกทันที
 *   ไอเท็ม WEAR + "<a>_<b>" ชิ้นเดียวครบทุกจุด ไม่ล็อก ถอดเก็บ/มีหลายชุด/ให้เพื่อนได้
 *   ชุดที่ใส่อยู่ในช่องอก = สิ่งที่เมนูแสดง
 *
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/<tag>_main.js ตอนรัน _tools/build_marcus.py (CONFIG/SPOTS/DOLLS สร้างจากในนั้น)
 */

/* CONFIG */
const EDITION = "v2";
const MENU_ITEM = "mb:marcus2_doll";
const WEAR = "mb:marcus2_w_";
const ICONS = "textures/ui/marcus2/";
const MENU_NAME = "ตู้ตุ๊กตา Marcus";
const PROP = { a: "mb:marcus_a", b: "mb:marcus_b" };
/* END CONFIG */

const V1 = EDITION === "v1";
const OLD_PROP = "mb:marcus_dolls"; // รุ่นแรก (มีตุ๊กตาตัวเดียว)
const TITLE = `§l§d${MENU_NAME}`;
const SOUND_VOLUME = 0.5;
const CHEST = EquipmentSlot.Chest;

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

/* ------------------------------------------------------------------ */
/* เลขตุ๊กตา                                                            */
/* ------------------------------------------------------------------ */

function clean(m) {
    const a = m.a & ALL;
    return { a, b: m.b & ALL & ~a };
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

function playEquip(player) {
    try {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: SOUND_VOLUME, pitch: 1.2 });
    } catch { }
}

/* ------------------------------------------------------------------ */
/* v1: ไม่ใช้ไอเท็ม - dynamic property (จำ) + entity property (โชว์)       */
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

const warned = new Set();

/** ไฟล์ผู้เล่นของแอดออนอื่นอยู่บน Marcus -> property ของ Marcus ไม่มี */
function warnOrder(player) {
    if (warned.has(player.id)) return;
    warned.add(player.id);
    player.sendMessage(
        "§c§l[Marcus] ตุ๊กตายังไม่ขึ้น: มีแอดออนอื่นที่มีไฟล์ผู้เล่น (player.json) อยู่เหนือ Marcus\n" +
        "§e§lแก้: ตั้งค่าโลก > Resource Packs และ Behavior Packs > ลาก Marcus ไว้บนสุด แล้วออก-เข้าโลกใหม่\n" +
        "§7(Marcus v1 รวมของ Wolf Fancy / Cat / Rabbit / Axolotl Ears ไว้ในตัวแล้ว แอดออนพวกนั้นยังใช้ได้ปกติ)"
    );
}

/** ส่งเลขให้ตัวเกมโชว์ตุ๊กตา; false = Marcus ไม่ได้อยู่บนสุด */
function push(player, m) {
    try {
        player.setProperty(PROP.a, m.a);
        player.setProperty(PROP.b, m.b);
        return true;
    } catch {
        warnOrder(player);
        return false;
    }
}

/* ------------------------------------------------------------------ */
/* v2: ไอเท็มชุดตุ๊กตาในช่องเกราะอก                                       */
/* ------------------------------------------------------------------ */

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

function makeWear(m, from) {
    const item = new ItemStack(wearId(m), 1);
    try {
        item.setLore(SPOTS.filter((s) => dollAt(m, s)).map((s) => `§7${s.name}: §f${DOLLS[dollAt(m, s) - 1].name}`));
    } catch { }
    if (from?.nameTag) item.nameTag = from.nameTag; // ชุดที่ผู้เล่นตั้งชื่อไว้ (ทั่ง) ชื่อไม่หาย
    return item;
}

/** ใส่ไอเท็มชุดตุ๊กตาที่ช่องอก ของเดิม (ที่ไม่ใช่ชุดตุ๊กตา) ย้ายเข้ากระเป๋า; false = ช่องอกถูกล็อกโดยแอดออนอื่น */
function putOn(player, item, tell) {
    const eq = equip(player);
    if (!eq) return false;
    const cur = eq.getEquipment(CHEST);
    if (lockedByOther(cur)) {
        if (tell) player.sendMessage(`§c§lช่องเกราะอกมีของที่แอดออนอื่นล็อกไว้ (§f${itemLabel(cur)}§c§l) ใส่ชุดตุ๊กตาไม่ได้`);
        return false;
    }
    if (cur && !isWear(cur)) {
        eq.setEquipment(CHEST, undefined);
        const dropped = stash(player, cur);
        if (tell) {
            player.sendMessage(
                `§e§lถอด §f${itemLabel(cur)} §e§l${dropped ? "วางไว้ที่พื้น (กระเป๋าเต็ม)" : "เก็บเข้ากระเป๋า"} §7(ช่องอกใช้ใส่ชุดตุ๊กตา Marcus)`
            );
        }
    }
    eq.setEquipment(CHEST, item);
    return true;
}

function worn(player) {
    const item = equip(player)?.getEquipment(CHEST);
    const m = parseWear(item?.typeId);
    return m ? { m, item } : undefined;
}

/** รุ่น 1.0.0 เคยใส่ชุดไว้มือซ้ายได้ (แต่เกมไม่วาดตุ๊กตาตอนอยู่มือซ้าย) -> ย้ายไปช่องอก */
function moveFromOffhand(player) {
    const eq = equip(player);
    const off = eq?.getEquipment(EquipmentSlot.Offhand);
    if (!isWear(off)) return;
    eq.setEquipment(EquipmentSlot.Offhand, undefined);
    if (worn(player) || !putOn(player, off, true)) {
        stash(player, off);
        player.sendMessage("§e§lย้ายชุดตุ๊กตาจากมือซ้ายเข้ากระเป๋าแล้ว (ชุดตุ๊กตาใส่ได้ที่ช่องอกเท่านั้น)");
    } else {
        player.sendMessage("§a§lย้ายชุดตุ๊กตาจากมือซ้ายไปช่องเกราะอกแล้ว");
    }
}

/* ------------------------------------------------------------------ */
/* เปลี่ยนชุด                                                           */
/* ------------------------------------------------------------------ */

function current(player) {
    return V1 ? savedMasks(player) : worn(player)?.m ?? NONE;
}

function apply(player, m) {
    m = clean(m);
    if (V1) {
        try {
            player.setDynamicProperty(PROP.a, m.a || undefined);
            player.setDynamicProperty(PROP.b, m.b || undefined);
        } catch (err) {
            player.sendMessage(`§4§lเปลี่ยนตุ๊กตาไม่สำเร็จ: §7§l${err}`);
            return false;
        }
        warned.delete(player.id); // กดเมนูแล้วยังไม่ขึ้น = บอกอีกรอบ
        if (!push(player, m)) return false;
    } else {
        const w = worn(player);
        if (!wearId(m)) {
            if (w) equip(player)?.setEquipment(CHEST, undefined);
        } else if (!putOn(player, makeWear(m, w?.item), true)) {
            return false;
        }
    }
    playEquip(player);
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
    if (V1) {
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
    equip(player)?.setEquipment(CHEST, undefined);
    const dropped = stash(player, w.item);
    player.sendMessage(`§e§lถอดชุดตุ๊กตาแล้ว ${dropped ? "§7(กระเป๋าเต็ม วางไว้ที่พื้น)" : "§7(เก็บไว้ในกระเป๋า ใส่ใหม่ได้)"}`);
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
        .body(V1 ? "§7เลือกตุ๊กตาที่จะติดตรงนี้\n§8กดแล้วขึ้นที่ตัวทันที" : "§7เลือกตุ๊กตาที่จะติดตรงนี้\n§8กดแล้วชุดตุ๊กตาในช่องอกจะเปลี่ยนทันที");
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
    if (!V1) moveFromOffhand(player);
    const m = current(player);
    const form = new ActionFormData()
        .title(TITLE)
        .body(
            V1
                ? `§7§lติดอยู่: §f${summary(m) || "§8- ไม่มี -"}\n` +
                `§8เลือกจุด แล้วเลือกตุ๊กตา ขึ้นที่ตัวทันที ไม่กินช่องเกราะ ไม่ต้องถือไอเท็ม\n`
                : `§7§lชุดที่ใส่ (ช่องเกราะอก): §f${summary(m) || "§8- ไม่ได้ใส่ -"}\n` +
                `§8เลือกจุด แล้วเลือกตุ๊กตา จะได้ไอเท็มชุดตุ๊กตาใส่ช่องอกทันที (ชิ้นเดียวครบทุกจุด)\n` +
                `§8ถอดเก็บ มีหลายชุด หรือให้เพื่อนได้เหมือนเสื้อผ้า\n`
        );
    for (const spot of SPOTS) {
        const doll = dollAt(m, spot);
        form.button(doll ? `§8§l${spot.name}\n§r§2§l${DOLLS[doll - 1].name}` : `§8§l${spot.name}\n§r§8ว่าง`, `${ICONS}${spot.key}_${doll}`);
    }
    form.button(V1 ? "§c§lถอดทั้งหมด" : "§c§lถอดชุด (เก็บเข้ากระเป๋า)", `${ICONS}none`);
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;
    const sel = res.selection;
    if (sel < SPOTS.length) return showSpot(player, SPOTS[sel]);
    if (sel === SPOTS.length) takeOffAll(player);
}

world.afterEvents.itemUse.subscribe((e) => {
    if (e.itemStack?.typeId !== MENU_ITEM) return;
    const player = e.source;
    if (!player?.isValid) return;
    system.run(() => showMenu(player));
});

if (!V1) {
    /* v2: มือซ้ายต้องว่างจากชุดตุ๊กตาเสมอ (ถือมือซ้ายเกมวาดตุ๊กตาลอยข้างแขน) -> ย้ายไปช่องอก/กระเป๋า ทุก 2 วินาที */
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) {
            try {
                if (player.isValid) moveFromOffhand(player);
            } catch { }
        }
    }, 40);
}

/* ตอนเข้าเกม/เกิดใหม่: v1 ส่งเลขตุ๊กตาที่จำไว้ให้ตัวเกม (เซฟจากรุ่น 1.0.x ก็ใช้ได้), v2 ย้ายชุดจากมือซ้าย */
world.afterEvents.playerSpawn.subscribe((e) => {
    const player = e.player;
    system.runTimeout(() => {
        if (!player?.isValid) return;
        try {
            if (V1) {
                const m = savedMasks(player);
                if (m.a || m.b) push(player, m);
            } else {
                moveFromOffhand(player);
            }
        } catch { }
    }, 20);
});

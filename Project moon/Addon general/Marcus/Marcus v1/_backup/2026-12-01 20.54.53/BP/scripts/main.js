import { world, system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

/**
 * ตุ๊กตา Marcus - ระบบแบบตู้เสื้อผ้า
 * กดใช้ไอเท็ม "ตุ๊กตา Marcus" -> เมนู -> เลือกจุด -> เลือกตุ๊กตา 1 / ตุ๊กตา 2 / ไม่ติด -> ขึ้นที่ตัวทันที
 * ไม่กินช่องเกราะ ไม่ต้องถือไอเท็ม
 *
 * จุดละ 1 bit (หลัง 1, ไหล่ขวา 2, เอวขวา 4, เอวซ้าย 8)
 *   ตุ๊กตา 1 -> เลขรวมใน dynamic property mb:marcus_a -> event mb:marcus_a_<เลข> -> minecraft:skin_id
 *   ตุ๊กตา 2 -> เลขรวมใน dynamic property mb:marcus_b -> event mb:marcus_b_<เลข> -> minecraft:mark_variant
 * ฝั่ง RP เลือกโชว์ตุ๊กตาจาก query.skin_id / query.mark_variant
 * component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม
 *
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/main.js ตอนรัน _tools/build_marcus.py (รายการจุด/ตุ๊กตาด้านล่างสร้างจากในนั้น)
 */

const MENU_ITEM = "mb:marcus_doll";
const PROP = { a: "mb:marcus_a", b: "mb:marcus_b" };
const OLD_PROP = "mb:marcus_dolls"; // รุ่นแรก (มีตุ๊กตาตัวเดียว)
const EVENT = { a: "mb:marcus_a_", b: "mb:marcus_b_" };
const TITLE = "§l§dตุ๊กตา Marcus";
const ICONS = "textures/ui/marcus/";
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

function readMask(player, prop) {
    try {
        const raw = player.getDynamicProperty(prop);
        return Number.isInteger(raw) ? raw & ALL : 0;
    } catch {
        return 0;
    }
}

/** { a: เลขของตุ๊กตา 1, b: เลขของตุ๊กตา 2 } */
function masksOf(player) {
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

/** ตุ๊กตาที่ติดอยู่ตรงจุดนี้: 0 = ว่าง, 1 = ตุ๊กตา 1, 2 = ตุ๊กตา 2 */
function dollAt(masks, spot) {
    if (masks.a & spot.bit) return 1;
    if (masks.b & spot.bit) return 2;
    return 0;
}

function push(player, masks) {
    player.triggerEvent(`${EVENT.a}${masks.a}`);
    player.triggerEvent(`${EVENT.b}${masks.b}`);
}

function save(player, masks) {
    const previous = masksOf(player);
    try {
        player.setDynamicProperty(PROP.a, masks.a || undefined);
        player.setDynamicProperty(PROP.b, masks.b || undefined);
        push(player, masks);
    } catch (err) {
        try {
            player.setDynamicProperty(PROP.a, previous.a || undefined);
            player.setDynamicProperty(PROP.b, previous.b || undefined);
        } catch { }
        player.sendMessage(`§4§lเปลี่ยนตุ๊กตาไม่สำเร็จ: §7§l${err}`);
        return false;
    }
    try {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: SOUND_VOLUME, pitch: 1.2 });
    } catch { }
    return true;
}

/** ติดตุ๊กตาตัวที่ doll (1/2) ที่จุดนี้ หรือ 0 = ถอด */
function setSpot(player, spot, doll) {
    const m = masksOf(player);
    const masks = {
        a: (m.a & ~spot.bit) | (doll === 1 ? spot.bit : 0),
        b: (m.b & ~spot.bit) | (doll === 2 ? spot.bit : 0),
    };
    if (!save(player, masks)) return;
    player.sendMessage(
        doll ? `§a§lติด §f${DOLLS[doll - 1].name} §a§lที่ §f${spot.name} §a§lแล้ว` : `§e§lถอดตุ๊กตาที่ §f${spot.name} §e§lแล้ว`
    );
}

/** เปิดฟอร์มได้แม้ผู้เล่นเพิ่งกดใช้ไอเท็ม (รอจน UI ว่าง) */
async function forceShow(player, form, maxTries = 20) {
    for (let i = 0; i < maxTries; i++) {
        const res = await form.show(player);
        if (res.cancelationReason !== FormCancelationReason.UserBusy) return res;
        await system.waitTicks(10);
    }
    return undefined;
}

/* ------------------------------------------------------------------ */
/* หน้าเลือกตุ๊กตาของแต่ละจุด                                          */
/* ------------------------------------------------------------------ */

async function showSpot(player, spot) {
    const current = dollAt(masksOf(player), spot);
    const form = new ActionFormData()
        .title(`§l§d${spot.name}`)
        .body("§7เลือกตุ๊กตาที่จะติดตรงนี้\n§8กดแล้วขึ้นที่ตัวทันที");
    DOLLS.forEach((doll, i) => {
        form.button(
            current === i + 1 ? `§a§l● ${doll.name}\n§r§2§lติดอยู่` : `§8§l${doll.name}`,
            `${ICONS}${spot.key}_${doll.key}`
        );
    });
    form.button(current === 0 ? "§a§l● ไม่ติด\n§r§2§lตอนนี้ว่างอยู่" : "§c§lไม่ติด (ถอดออก)", `${ICONS}none`);
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;
    if (res.selection <= DOLLS.length) {
        const doll = res.selection < DOLLS.length ? res.selection + 1 : 0;
        if (doll !== current) setSpot(player, spot, doll);
    }
    return showMenu(player);
}

/* ------------------------------------------------------------------ */
/* เมนูหลัก                                                            */
/* ------------------------------------------------------------------ */

async function showMenu(player) {
    if (!player?.isValid) return;
    const masks = masksOf(player);
    const on = SPOTS.filter((s) => dollAt(masks, s)).map((s) => `${s.name}: ${DOLLS[dollAt(masks, s) - 1].name}`);

    const form = new ActionFormData()
        .title(TITLE)
        .body(
            `§7§lติดอยู่: §f${on.join(", ") || "§8- ไม่มี -"}\n` +
            `§8เลือกจุด แล้วเลือกตุ๊กตาที่จะติด ไม่กินช่องเกราะ ไม่ต้องถือไอเท็ม\n`
        );
    for (const spot of SPOTS) {
        const doll = dollAt(masks, spot);
        form.button(
            doll ? `§8§l${spot.name}\n§r§2§l${DOLLS[doll - 1].name}` : `§8§l${spot.name}\n§r§8ว่าง`,
            `${ICONS}${spot.key}_${doll}`
        );
    }
    form.button("§c§lถอดทั้งหมด", `${ICONS}none`);
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;

    const sel = res.selection;
    if (sel < SPOTS.length) return showSpot(player, SPOTS[sel]);
    if (sel === SPOTS.length) {
        if (!masks.a && !masks.b) player.sendMessage("§4§lตอนนี้ไม่ได้ติดตุ๊กตาอยู่");
        else if (save(player, { a: 0, b: 0 })) player.sendMessage("§4§lถอดตุ๊กตาออกหมดแล้ว");
    }
}

world.afterEvents.itemUse.subscribe((e) => {
    if (e.itemStack?.typeId !== MENU_ITEM) return;
    const player = e.source;
    if (!player?.isValid) return;
    system.run(() => showMenu(player));
});

/* component group ไม่ถูกเซฟข้ามเซสชัน/ตอนเกิดใหม่ ต้องสั่ง event ซ้ำ */
world.afterEvents.playerSpawn.subscribe((e) => {
    const player = e.player;
    system.runTimeout(() => {
        if (!player?.isValid) return;
        const masks = masksOf(player);
        if (masks.a || masks.b) {
            try {
                push(player, masks);
            } catch { }
        }
    }, 20);
});

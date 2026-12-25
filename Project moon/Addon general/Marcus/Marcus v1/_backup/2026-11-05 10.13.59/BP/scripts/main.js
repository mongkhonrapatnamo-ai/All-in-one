import { world, system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

/**
 * ตุ๊กตา Marcus - ระบบแบบตู้เสื้อผ้า
 * กดใช้ไอเท็ม "ตุ๊กตา Marcus" -> เปิดเมนู -> กดจุดไหนก็ติด/ถอดตุ๊กตาตรงจุดนั้นที่ตัวทันที
 * ไม่กินช่องเกราะ ไม่ต้องถือไอเท็ม
 *
 * ทั้ง 4 จุดเก็บเป็นเลขเดียว (bit: หลัง 1, ไหล่ขวา 2, เอวขวา 4, เอวซ้าย 8) ไว้ใน dynamic property
 * แล้วสั่ง event mb:marcus_<เลข> ที่ตัวผู้เล่น -> ตั้ง minecraft:skin_id -> ฝั่ง RP เลือกโชว์ตุ๊กตาจาก query.skin_id
 * component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม
 *
 * ไฟล์นี้ถูก copy ไปเป็น BP/scripts/main.js ตอนรัน _tools/build_marcus.py (รายการจุดด้านล่างสร้างจาก SPOTS ในนั้น)
 */

const MENU_ITEM = "mb:marcus_doll";
const PROP = "mb:marcus_dolls";
const EVENT = "mb:marcus_";
const TITLE = "§l§dตุ๊กตา Marcus";
const SOUND_VOLUME = 0.5;

const SPOTS = [
    /* SPOTS */
    { key: "back", bit: 1, name: "หลัง (Back)", icon: "textures/ui/marcus/back" },
    { key: "shoulder", bit: 2, name: "ไหล่ขวา (Right Shoulder)", icon: "textures/ui/marcus/shoulder" },
    { key: "hip_r", bit: 4, name: "เอวขวา (Right Hip)", icon: "textures/ui/marcus/hip_r" },
    { key: "hip_l", bit: 8, name: "เอวซ้าย (Left Hip)", icon: "textures/ui/marcus/hip_l" },
    /* END SPOTS */
];
const ALL = SPOTS.reduce((m, s) => m | s.bit, 0);

function maskOf(player) {
    try {
        const raw = player.getDynamicProperty(PROP);
        return Number.isInteger(raw) ? raw & ALL : 0;
    } catch {
        return 0;
    }
}

/** สั่ง event ให้ตัวผู้เล่นโชว์ตามค่าที่เลือก */
function push(player, mask) {
    player.triggerEvent(`${EVENT}${mask}`);
}

function setMask(player, mask) {
    const previous = maskOf(player);
    try {
        player.setDynamicProperty(PROP, mask === 0 ? undefined : mask);
        push(player, mask);
    } catch (err) {
        try {
            player.setDynamicProperty(PROP, previous === 0 ? undefined : previous);
        } catch { }
        player.sendMessage(`§4§lเปลี่ยนตุ๊กตาไม่สำเร็จ: §7§l${err}`);
        return false;
    }
    try {
        player.dimension.playSound("armor.equip_leather", player.location, { volume: SOUND_VOLUME, pitch: 1.2 });
    } catch { }
    return true;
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

async function showMenu(player) {
    if (!player?.isValid) return;
    const mask = maskOf(player);
    const on = SPOTS.filter((s) => mask & s.bit).map((s) => s.name);

    const form = new ActionFormData()
        .title(TITLE)
        .body(
            `§7§lติดอยู่: §f${on.join(", ") || "§8- ไม่มี -"}\n` +
            `§8กดที่จุดเพื่อติด/ถอดตุ๊กตา ไม่กินช่องเกราะ ไม่ต้องถือไอเท็ม\n`
        );
    for (const spot of SPOTS) {
        form.button(
            mask & spot.bit ? `§a§l● ${spot.name}\n§r§2§lติดอยู่ (กดเพื่อถอด)` : `§8§l${spot.name}\n§r§8ไม่ได้ติด (กดเพื่อติด)`,
            spot.icon
        );
    }
    form.button("§a§lติดทั้งหมด", "textures/ui/marcus/all");
    form.button("§c§lถอดทั้งหมด", "textures/ui/marcus/none");
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined || !player.isValid) return;

    const sel = res.selection;
    if (sel < SPOTS.length) {
        const spot = SPOTS[sel];
        const wearing = (mask & spot.bit) !== 0;
        if (setMask(player, mask ^ spot.bit)) {
            player.sendMessage(wearing ? `§e§lถอดตุ๊กตาที่ §f${spot.name} §e§lแล้ว` : `§a§lติดตุ๊กตาที่ §f${spot.name} §a§lแล้ว`);
        }
        return showMenu(player);
    }
    if (sel === SPOTS.length) {
        if (setMask(player, ALL)) player.sendMessage("§a§lติดตุ๊กตาครบทุกจุดแล้ว");
        return showMenu(player);
    }
    if (sel === SPOTS.length + 1) {
        if (mask === 0) player.sendMessage("§4§lตอนนี้ไม่ได้ติดตุ๊กตาอยู่");
        else if (setMask(player, 0)) player.sendMessage("§4§lถอดตุ๊กตาออกหมดแล้ว");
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
        const mask = maskOf(player);
        if (mask) {
            try {
                push(player, mask);
            } catch { }
        }
    }, 20);
});

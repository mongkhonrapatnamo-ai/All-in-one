import { world, system, CommandPermissionLevel } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

import { wardrobe } from "./wardrobe";
import { CATEGORIES, MENU_TITLE, HIDE_PROP, HIDE_BITS } from "./cosmetics";

/**
 * เมนูตู้เสื้อผ้า — โหมดคู่ Epic Fight
 * ต่างจากเมนูปกติตรงที่มีปุ่ม "แทนที่ส่วนของตัว" ในหน้าของแต่ละหมวด:
 *   โมเดลบางชิ้นเป็น "หัว" ที่ตั้งใจใส่แทนหัวจริง -> สั่งซ่อนหัวของตัวละครได้
 *   ค่าไปที่ entity property ของ Epic Fight (mb:wd_hide) แล้ว render controller ซ่อน bone ให้
 *
 * (25 ก.ย. 2026) ล็อกชุดให้เฉพาะคน: แต่ละคนเห็นเฉพาะชุดที่ไม่ได้ล็อก + ชุดที่ล็อกไว้ให้ชื่อตัวเอง
 *   หมวดที่ไม่มีอะไรให้คนนั้นเลือกจะไม่โชว์ในเมนูของเขา / ชุดของตัวเองขึ้น ★
 */

const MENU_COMPONENT = "bunny:cosmetic_menu";
const PART_NAMES = { head: "หัว", body: "ลำตัว", arms: "แขน", legs: "ขา" };
const PRIVATE_MARK = "§6★ §r";

/** เปิดฟอร์มใหม่ได้แม้ผู้เล่นเพิ่งกดใช้ไอเท็ม (รอจน UI ว่าง) */
async function forceShow(player, form, maxTries = 20) {
    for (let i = 0; i < maxTries; i++) {
        const res = await form.show(player);
        if (res.cancelationReason !== FormCancelationReason.UserBusy) return res;
        await system.waitTicks(10);
    }
    return undefined;
}

/* ------------------------------------------------------------------ */
/* หน้า "แทนที่ส่วนของตัว" ของหมวดหนึ่ง                                 */
/* ------------------------------------------------------------------ */

async function showHide(player, category) {
    const keys = Object.keys(HIDE_BITS);
    const bits = wardrobe.hideOf(player, category);
    const option = wardrobe.current(player, category);

    const form = new ActionFormData()
        .title(`§l§dแทนที่ส่วนของตัว`)
        .body(
            `§7หมวด: §f${category.name}\n§7ชิ้นที่ใส่: §f${option.name}\n\n` +
            `§8ใช้กับโมเดลที่ทำมาเพื่อ "ใส่แทน" ส่วนนั้น เช่นหัวที่มีหน้าของตัวเอง\n` +
            `§8เปิดแล้วส่วนนั้นของตัวละครจะถูกซ่อน เหลือแต่โมเดลของชุด`
        );
    for (const key of keys) {
        const on = (bits & HIDE_BITS[key]) !== 0;
        form.button(`${on ? "§a§l● " : "§f"}แทนที่${PART_NAMES[key] ?? key}\n§8${on ? "ซ่อนอยู่" : "ไม่ซ่อน"}`);
    }
    form.button("§eใช้ค่าที่ชุดกำหนดมา");
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;
    if (res.selection < keys.length) {
        wardrobe.setHide(player, category, bits ^ HIDE_BITS[keys[res.selection]]);
        return showHide(player, category);
    }
    if (res.selection === keys.length) {
        wardrobe.setHide(player, category, null);   // กลับไปใช้ค่าของชุดเอง
        return showHide(player, category);
    }
    return showCategory(player, category);
}

/* ------------------------------------------------------------------ */
/* หน้าเลือกแบบในแต่ละหมวด                                             */
/* ------------------------------------------------------------------ */

async function showCategory(player, category) {
    const current = wardrobe.get(player, category.id);
    const canHide = Boolean(HIDE_PROP) && category.modeProp;   // หมวดโมเดลซ้อนเท่านั้น (หมวดลายทั้งตัวไม่มีอะไรให้แทนที่)
    const options = wardrobe.optionsFor(player, category);      // เฉพาะที่คนนี้ใช้ได้
    const mine = options.some((o) => wardrobe.isPrivate(o));

    const form = new ActionFormData()
        .title(`§l§d${category.name}`)
        .body(
            `§7เลือกแบบที่ต้องการ §8(${options.length - 1} แบบ)\n§8กดแล้วเปลี่ยนที่ตัวทันที` +
            (mine ? `\n${PRIVATE_MARK}§8= ชุดเฉพาะของคุณ` : "")
        );

    for (const option of options) {
        const mark = wardrobe.isPrivate(option) ? PRIVATE_MARK : "";
        form.button(
            option.value === current ? `§a§l● ${mark}${option.name}\n§r§8§lใช้อยู่` : `§f${mark}${option.name}`,
            option.icon ?? category.icon   // แต่ละแบบมีรูปตัวอย่างของตัวเอง
        );
    }
    if (canHide) {
        const bits = wardrobe.hideOf(player, category);
        const on = Object.keys(HIDE_BITS).filter((k) => bits & HIDE_BITS[k]).map((k) => PART_NAMES[k] ?? k);
        form.button(`§d§lแทนที่ส่วนของตัว…\n§8${on.length ? "ซ่อน: " + on.join(", ") : "ไม่ซ่อนอะไร"}`);
    }
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    if (res.selection < options.length) {
        wardrobe.set(player, category.id, options[res.selection].value);
    } else if (canHide && res.selection === options.length) {
        return showHide(player, category);
    }
    await showMenu(player);
}

/* ------------------------------------------------------------------ */
/* เมนูหลัก                                                            */
/* ------------------------------------------------------------------ */

export async function showMenu(player) {
    if (!player?.isValid) return;

    if (CATEGORIES.length === 0) {
        player.sendMessage("§e§lตู้เสื้อผ้ายังว่างอยู่ §7§l- เพิ่มชุดด้วยโปรแกรม Wardrobe Studio ก่อนนะคะ");
        return;
    }
    if (!wardrobe.ready(player)) {
        player.sendMessage("§c§lยังใช้ไม่ได้ §7- ต้องเปิด Behavior Pack ของ Epic Fight ด้วย (property อยู่ในนั้น)");
        return;
    }
    const categories = wardrobe.categoriesFor(player);
    if (categories.length === 0) {
        // บอกชื่อที่เกมเห็นด้วย เผื่อชื่อโฟลเดอร์/ชื่อที่ล็อกไว้ไม่ตรงกับชื่อ Xbox จริง
        player.sendMessage(`§e§lยังไม่มีชุดสำหรับคุณ §7§l(ชื่อในเกม: §f${player.name}§7§l)`);
        return;
    }

    const worn = wardrobe.summary(player);

    const form = new ActionFormData()
        .title(`§l§d${MENU_TITLE}`)
        .body(
            `§7§lกำลังใส่: §f${worn.join(", ") || "§8- ไม่มี -"}\n` +
            `§8เปลี่ยนที่ตัวโดยตรง ไม่กินช่องเกราะ ไม่กินมือซ้าย ไม่ต้องมีไอเท็ม\n`
        );

    for (const category of categories) {
        const option = wardrobe.current(player, category);
        form.button(`§8§l${category.name}\n§8§lตอนนี้: ${option.name}`, wardrobe.iconFor(player, category));
    }

    form.button("§cถอดทั้งหมด");
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;
    if (sel < categories.length) return showCategory(player, categories[sel]);
    if (sel === categories.length) wardrobe.clear(player);
}

/* ------------------------------------------------------------------ */
/* Item component + คำสั่ง (ใช้ได้ทุกคน ไม่ต้อง OP / ไม่ต้องเปิด cheats) */
/* ------------------------------------------------------------------ */

const ANY = CommandPermissionLevel?.Any ?? 0;

system.beforeEvents.startup.subscribe((initEvent) => {
    try {
        initEvent.itemComponentRegistry.registerCustomComponent(MENU_COMPONENT, {
            onUse: (e) => {
                const player = e.source;
                if (!player?.isValid) return;
                system.run(() => showMenu(player));
            },
        });
    } catch (err) {
        console.warn(`[Wardrobe] register menu component failed: ${err}`);
    }

    const registry = initEvent.customCommandRegistry;
    if (!registry) return;

    const define = (name, description, handler) => {
        try {
            registry.registerCommand(
                { name, description, permissionLevel: ANY, cheatsRequired: false },
                (origin) => {
                    const player = origin?.sourceEntity;
                    if (!player || player.typeId !== "minecraft:player") {
                        return { status: 1, message: "ใช้ได้เฉพาะผู้เล่นเท่านั้น" };
                    }
                    system.run(() => handler(player));
                    return { status: 0 };
                }
            );
        } catch (err) {
            console.warn(`[Wardrobe] register command ${name} failed: ${err}`);
        }
    };

    define("bunny:menu", "เปิดตู้เสื้อผ้า", (p) => showMenu(p));
    define("bunny:unwear", "ถอดทั้งหมด", (p) => wardrobe.clear(p));
});

/* entity property ไม่ถูกเซฟข้ามเซสชัน ต้องส่งค่าซ้ำตอนเข้าเกม */
try {
    world.afterEvents.playerSpawn.subscribe((e) => {
        if (!e.player?.isValid) return;
        system.runTimeout(() => {
            if (e.player?.isValid) wardrobe.restore(e.player);
        }, 20);
    });
} catch (err) {
    console.warn(`[Wardrobe] playerSpawn subscribe failed: ${err}`);
}

/* เปิดเมนูด้วยการพิมพ์ !menu ในแชท (API รุ่น stable ไม่มี beforeEvents.chatSend แล้ว - ข้าม) */
const CHAT_WORDS = new Set(["!menu", "!wear", "!skin"]);
try {
    const before = world.beforeEvents?.chatSend;
    const after = world.afterEvents?.chatSend;
    if (before?.subscribe) {
        before.subscribe((e) => {
            if (!CHAT_WORDS.has(e.message.trim().toLowerCase())) return;
            e.cancel = true;
            const player = e.sender;
            system.run(() => showMenu(player));
        });
    } else if (after?.subscribe) {
        after.subscribe((e) => {
            if (!CHAT_WORDS.has(e.message.trim().toLowerCase())) return;
            const player = e.sender;
            system.run(() => showMenu(player));
        });
    }
} catch (err) {
    console.warn(`[Wardrobe] chat command unavailable: ${err}`);
}

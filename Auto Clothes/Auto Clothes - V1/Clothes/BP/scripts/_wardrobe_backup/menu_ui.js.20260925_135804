import { world, system, CommandPermissionLevel } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

import { wardrobe } from "./wardrobe";
import { CATEGORIES, MENU_TITLE } from "./cosmetics";

const MENU_COMPONENT = "bunny:cosmetic_menu";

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
/* หน้าเลือกแบบในแต่ละหมวด                                             */
/* ------------------------------------------------------------------ */

async function showCategory(player, category) {
    const current = wardrobe.get(player, category.id);

    const form = new ActionFormData()
        .title(`§l§d${category.name}`)
        .body(`§7เลือกแบบที่ต้องการ §8(${category.options.length - 1} แบบ)\n§8กดแล้วเปลี่ยนที่ตัวทันที`);

    for (const option of category.options) {
        form.button(
            option.value === current ? `§a§l● ${option.name}\n§r§8§lใช้อยู่` : `§f${option.name}`,
            option.icon ?? category.icon   // แต่ละแบบมีรูปตัวอย่างของตัวเอง
        );
    }
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    if (res.selection < category.options.length) {
        wardrobe.set(player, category.id, category.options[res.selection].value);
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

    const worn = wardrobe.summary(player);

    const form = new ActionFormData()
        .title(`§l§d${MENU_TITLE}`)
        .body(
            `§7§lกำลังใส่: §f${worn.join(", ") || "§8- ไม่มี -"}\n` +
            `§8เปลี่ยนที่ตัวโดยตรง ไม่กินช่องเกราะ ไม่กินมือซ้าย ไม่ต้องมีไอเท็ม\n`
        );

    for (const category of CATEGORIES) {
        const option = wardrobe.current(player, category);
        form.button(`§8§l${category.name}\n§8§lตอนนี้: ${option.name}`, category.icon);
    }

    form.button("§cถอดทั้งหมด");
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;
    if (sel < CATEGORIES.length) return showCategory(player, CATEGORIES[sel]);
    if (sel === CATEGORIES.length) wardrobe.clear(player);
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

/* component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม */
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

/* เปิดเมนูด้วยการพิมพ์ !menu ในแชท
 * chatSend แบบ "before" (ยกเลิกข้อความได้) มีเฉพาะ API รุ่น beta
 * รุ่น stable มีแต่แบบ "after" - ข้อความจะโผล่ในแชทด้วย แต่เมนูก็เปิดได้
 * ถ้าไม่มีทั้งคู่ก็แค่ข้าม ยังใช้ไอเท็ม / คำสั่ง /bunny:menu ได้อยู่ */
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

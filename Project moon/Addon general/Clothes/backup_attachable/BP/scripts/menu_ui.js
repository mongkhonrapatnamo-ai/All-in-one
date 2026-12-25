import { world, system, CommandPermissionLevel } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

import { wearManager } from "./wear_manager";
import { COSMETICS, cosmeticSlotName } from "./cosmetics";
import { MIRROR_SLOTS } from "./slots";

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

function mirrorSummary() {
    return [...MIRROR_SLOTS].sort((a, b) => a.index - b.index).map((m) => m.label).join(" ");
}

/* ------------------------------------------------------------------ */
/* หน้าเลือกสกินของแต่ละชิ้น                                            */
/* ------------------------------------------------------------------ */

async function showSkinPicker(player, cosmetic) {
    const current = wearManager.getSkinIndex(player, cosmetic);
    const worn = wearManager.isWearing(player, cosmetic.id);

    const form = new ActionFormData()
        .title(`§l§d${cosmetic.name}`)
        .body(
            `§7เลือกแบบที่ต้องการ §8(${cosmetic.skins.length} แบบ)\n` +
            `§8กดแล้วใส่ให้เลย ถ้าใส่อยู่ก็สลับทันทีไม่ต้องถอด`
        );

    for (let i = 0; i < cosmetic.skins.length; i++) {
        const skin = cosmetic.skins[i];
        const active = worn && i === current;
        form.button(active ? `§a§l● ${skin.name}\n§r§7ใส่อยู่` : `§f${skin.name}`, cosmetic.icon);
    }
    if (worn) form.button("§cถอดออก");
    form.button("§7ย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;
    if (sel < cosmetic.skins.length) wearManager.setSkin(player, cosmetic.id, sel);
    else if (worn && sel === cosmetic.skins.length) wearManager.unequip(player, cosmetic.id);
    await showMenu(player);
}

/* ------------------------------------------------------------------ */
/* เมนูหลัก                                                            */
/* ------------------------------------------------------------------ */

export async function showMenu(player) {
    if (!player?.isValid) return;

    const list = wearManager.getStatusList(player);
    const wornNames = list.filter((e) => e.worn).map((e) => e.cosmetic.name);
    const stash = wearManager.getStashSummary(player);

    const form = new ActionFormData()
        .title("§l§dตู้เสื้อผ้า (Wardrobe)")
        .body(
            `§7กำลังใส่: §f${wornNames.join(", ") || "§8- ไม่มี -"}\n` +
            `§8ไม่ต้องมีไอเท็ม กดเลือกแล้วใส่ได้เลย\n` +
            `§8ใช้ช่อง: ${COSMETICS.map((c) => `${c.name.split(" ")[0]}=${cosmeticSlotName(c)}`).join(", ")}\n` +
            `§8เกราะที่ถูกดันออกพักไว้ที่ช่องจองมุมขวาบน: ${mirrorSummary()}\n` +
            (stash.length ? `§7ฝากเกราะไว้ตอนนี้: §f${stash.length} §7ชิ้น\n` : "")
        );

    for (const entry of list) {
        const skin = entry.cosmetic.skins[entry.skinIndex]?.name ?? "-";
        form.button(
            entry.worn
                ? `§a§l✔ ${entry.cosmetic.name}\n§r§7${skin}`
                : `§f${entry.cosmetic.name}\n§8ยังไม่ได้ใส่`,
            entry.cosmetic.icon
        );
    }

    form.button("§cถอดทั้งหมด");
    form.button("§7ปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;
    if (sel < list.length) return showSkinPicker(player, list[sel].cosmetic);
    if (sel === list.length) wearManager.unequip(player);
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
        console.warn(`[Clothes] register menu component failed: ${err}`);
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
            console.warn(`[Clothes] register command ${name} failed: ${err}`);
        }
    };

    define("bunny:menu", "เปิดตู้เสื้อผ้า", (p) => showMenu(p));
    define("bunny:unwear", "ถอดทั้งหมด", (p) => wearManager.unequip(p));
    define("bunny:restore", "คืนของที่ฝากไว้ในช่องจอง", (p) => {
        if (wearManager.reconcile(p) === 0) p.sendMessage("§7ไม่มีของค้างอยู่");
    });
    define("bunny:wearcheck", "ตรวจสอบสถานะระบบสวมใส่ (debug)", (p) => wearManager.debug(p));
});

/* เปิดเมนูด้วยการพิมพ์ !menu ในแชท (เผื่อเวอร์ชันที่ custom command ใช้ไม่ได้) */
world.beforeEvents.chatSend.subscribe((e) => {
    const msg = e.message.trim().toLowerCase();
    if (msg !== "!menu" && msg !== "!wear" && msg !== "!skin") return;
    e.cancel = true;
    const player = e.sender;
    system.run(() => showMenu(player));
});

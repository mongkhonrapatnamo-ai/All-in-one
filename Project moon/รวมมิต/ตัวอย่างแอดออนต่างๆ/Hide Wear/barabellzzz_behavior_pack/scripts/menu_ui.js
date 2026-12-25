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

function buildLabel(entry) {
    const { cosmetic, worn, owned } = entry;
    const slot = cosmeticSlotName(cosmetic);
    if (worn) return `§a§l✔ ${cosmetic.name}\n§r§7สวมใส่อยู่ - แตะเพื่อถอด`;
    if (owned) return `§f${cosmetic.name}\n§7มีในกระเป๋า - แตะเพื่อสวมใส่ (${slot})`;
    return `§8${cosmetic.name}\n§c✖ ยังไม่มีไอเท็มนี้`;
}

/** สรุปว่าเครื่องประดับแต่ละชิ้นใช้ช่องอุปกรณ์ไหน */
function slotSummary() {
    const seen = new Set();
    for (const c of COSMETICS) seen.add(cosmeticSlotName(c));
    return [...seen].join(", ");
}

/** ผังช่องจอง เรียงตามที่เห็นในกระเป๋า (ซ้าย -> ขวา) */
function mirrorSummary() {
    return [...MIRROR_SLOTS]
        .sort((a, b) => a.index - b.index)
        .map((m) => m.label)
        .join(" ");
}

export async function showMenu(player) {
    if (!player?.isValid) return;

    const list = wearManager.getStatusList(player);
    const wornNames = list.filter((e) => e.worn).map((e) => e.cosmetic.name);
    const ownedCount = list.filter((e) => e.owned || e.worn).length;
    const stash = wearManager.getStashSummary(player);

    const body =
        `§7กำลังสวมใส่: §f${wornNames.join(", ") || "§8- ไม่มี -"}\n` +
        `§7มีทั้งหมด: §f${ownedCount}§7/§f${COSMETICS.length} §7ชิ้น\n` +
        `§8ใช้ช่อง: ${slotSummary()} §8(ช่องเกราะอื่นยังใส่ได้ปกติ)\n` +
        `§8ช่องจอง 5 ช่องมุมขวาบนของกระเป๋า: ${mirrorSummary()}\n` +
        `§8ของที่ถูกดันออกจะพักไว้ตรงนั้น แล้วเด้งกลับเองตอนถอด\n` +
        (stash.length ? `§7ฝากไว้ตอนนี้: §f${stash.length} §7ชิ้น\n` : "") +
        `§8ใส่แล้วไอเท็มจะหายไป (ช่องอุปกรณ์ดูเหมือนว่าง) แต่โมเดลยังอยู่บนตัว\n` +
        `§8ถอดที่เมนูนี้ หรือ /bunny:unwear\n`;

    const form = new ActionFormData()
        .title("§l§dตู้เครื่องประดับ")
        .body(body);

    for (const entry of list) {
        form.button(buildLabel(entry), entry.cosmetic.icon);
    }

    form.button("§cถอดทั้งหมด");
    form.button("§7ปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;

    if (sel < list.length) {
        const entry = list[sel];
        if (entry.worn) wearManager.unequip(player, entry.cosmetic.id);
        else if (entry.owned) wearManager.equip(player, entry.cosmetic.id);
        else player.sendMessage(`§cคุณยังไม่มี §f${entry.cosmetic.name}`);
        return;
    }

    if (sel === list.length) {
        wearManager.unequip(player);
    }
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
        console.warn(`[HideWear] register menu component failed: ${err}`);
    }

    const registry = initEvent.customCommandRegistry;
    if (!registry) return;

    const define = (name, description, handler) => {
        try {
            registry.registerCommand(
                {
                    name,
                    description,
                    permissionLevel: ANY,
                    cheatsRequired: false,
                },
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
            console.warn(`[HideWear] register command ${name} failed: ${err}`);
        }
    };

    define("bunny:menu", "เปิดตู้เครื่องประดับ", (p) => showMenu(p));
    define("bunny:wear", "สวม/ถอดเครื่องประดับ", (p) => wearManager.toggle(p));
    define("bunny:unwear", "ถอดเครื่องประดับทั้งหมดออกจากช่องสวมใส่", (p) => wearManager.unequip(p));
    define("bunny:restore", "ดึงของที่ฝากไว้ในช่องจองกลับเข้าช่องอุปกรณ์", (p) => {
        if (wearManager.reconcile(p) === 0) p.sendMessage("§7ไม่มีของฝากค้างอยู่ในช่องจอง");
    });
    define("bunny:wearcheck", "ตรวจสอบสถานะระบบสวมใส่ (debug)", (p) => wearManager.debug(p));
});

/* เปิดเมนูด้วยการพิมพ์ !menu ในแชท (เผื่อเวอร์ชันที่ custom command ใช้ไม่ได้) */
world.beforeEvents.chatSend.subscribe((e) => {
    const msg = e.message.trim().toLowerCase();
    if (msg !== "!menu" && msg !== "!wear") return;
    e.cancel = true;
    const player = e.sender;
    system.run(() => showMenu(player));
});

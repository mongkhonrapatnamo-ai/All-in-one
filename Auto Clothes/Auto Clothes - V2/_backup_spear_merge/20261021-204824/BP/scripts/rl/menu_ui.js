import { world, system, CommandPermissionLevel } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

import { MENU_PAGES, onValueOf } from "./cosmetics";
import { wardrobe } from "./wardrobe";
import { characterOf } from "./skills";
import { syncDolls } from "./skill_item";

/**
 * ตู้เสื้อผ้า
 *
 * ไอเทมตู้เสื้อผ้า (rl:wardrobe) = ชิ้นแรก กดเลือกของที่จะใส่
 * ใส่หัวริวซากิแล้วได้ตุ๊กตาสกิล (ชิ้นที่สอง) เข้ากระเป๋าเอง
 * สกิลใช้ที่ตุ๊กตาอย่างเดียว ไม่มีหน้าเมนูสกิลแยก
 */

const MENU_COMPONENT = "rl:wardrobe";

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

/** หน้าที่เลือกได้ทีละแบบ */
async function showList(player, page) {
    const category = page.categories[0];
    const current = wardrobe.get(player, category.id);

    const form = new ActionFormData()
        .title(`§l§d${category.name}`)
        .body(`§7เลือกแบบที่ต้องการ §8(${category.options.length - 1} แบบ)\n§8กดแล้วใส่ที่ตัวทันที`);

    for (const option of category.options) {
        form.button(
            option.value === current ? `§a§l● ${option.name}\n§r§8§lใส่อยู่` : `§f${option.name}`,
            option.icon ?? category.icon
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

/** หน้าที่ทุกชิ้นอยู่รวมกัน - กดใส่ กดซ้ำถอด ใส่พร้อมกันกี่ชิ้นก็ได้ */
async function showToggle(player, page) {
    const form = new ActionFormData()
        .title(`§l§d${page.name}`)
        .body("§7กดเพื่อใส่ §8· §7กดอีกครั้งเพื่อถอด\n§8ใส่พร้อมกันได้ทุกชิ้น");

    for (const category of page.categories) {
        const on = wardrobe.get(player, category.id) !== 0;
        const option = category.options.find((o) => o.value === onValueOf(category)) ?? category.options[1];
        form.button(
            on ? `§a§l● ${option.name}\n§r§8§lใส่อยู่ · กดเพื่อถอด` : `§f§l○ ${option.name}\n§8ยังไม่ได้ใส่`,
            option.icon ?? page.icon
        );
    }
    form.button("§a§lย้อนกลับ");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    if (res.selection < page.categories.length) {
        const category = page.categories[res.selection];
        wardrobe.set(player, category.id, wardrobe.get(player, category.id) !== 0 ? 0 : onValueOf(category));
        return showToggle(player, page);   // ค้างหน้าเดิม จะได้กดชิ้นอื่นต่อได้เลย
    }
    await showMenu(player);
}

const showPage = (player, page) => (page.mode === "toggle" ? showToggle(player, page) : showList(player, page));

/* ------------------------------------------------------------------ */
/* เมนูหลัก - ตู้เสื้อผ้า                                               */
/* ------------------------------------------------------------------ */

export async function showMenu(player) {
    if (!player?.isValid) return;

    const worn = wardrobe.summary(player);
    const character = characterOf(player);

    const form = new ActionFormData()
        .title("§l§dตู้เสื้อผ้า (Wardrobe)")
        .body(
            `§7§lกำลังใส่: §f${worn.join(", ") || "§8- ไม่มี -"}\n` +
            `§7§lสกิลของ: ${character ? `${character.color}§l${character.name}` : "§8- ยังไม่ได้ใส่หัว -"}\n` +
            "§8ใส่หัวแล้วได้ตุ๊กตาสกิลของตัวนั้นเลย\n"
        );

    for (const page of MENU_PAGES) {
        const wornHere = page.categories.filter((c) => wardrobe.get(player, c.id) !== 0);
        const state = page.mode === "toggle"
            ? (wornHere.length ? wornHere.map((c) => wardrobe.current(player, c).name).join(", ") : "§8- ไม่มี -")
            : wardrobe.current(player, page.categories[0]).name;
        form.button(`§8§l${page.name}\n§8§lตอนนี้: ${state}`, page.icon);
    }

    form.button("§cถอดทั้งหมด");
    form.button("§4§lปิด");

    const res = await forceShow(player, form);
    if (!res || res.canceled || res.selection === undefined) return;

    const sel = res.selection;
    if (sel < MENU_PAGES.length) return showPage(player, MENU_PAGES[sel]);
    if (sel === MENU_PAGES.length) wardrobe.clear(player);
}

/* ------------------------------------------------------------------ */
/* ไอเทมเมนู + คำสั่ง (ใช้ได้ทุกคน ไม่ต้อง OP / ไม่ต้องเปิด cheats)     */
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
        console.warn(`[Ryuzaki] register menu component failed: ${err}`);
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
            console.warn(`[Ryuzaki] register command ${name} failed: ${err}`);
        }
    };

    // (25 ก.ย. ตอนยัดเข้า EpicFight-Wardrobe) เดิมเป็น rl:wardrobe / rl:give / rl:unwear
    //   Bedrock: คำสั่งที่ลงทะเบียนในแพ็กเดียวกันต้องใช้ namespace เดียวกันทั้งหมด
    //   แพ็กนี้จองไว้แล้วว่า bunny (bunny:menu / bunny:unwear) -> ย้ายของ Ryuzaki มาใช้ bunny แล้วเติม rl_ กันชนชื่อ
    define("bunny:rl_wardrobe", "เปิดตู้เสื้อผ้า Ryuzaki", (p) => showMenu(p));
    define("bunny:rl_give", "ขอไอเทมสกิล Ryuzaki อีกครั้ง", (p) => syncDolls(p, true));
    define("bunny:rl_unwear", "ถอดของ Ryuzaki ทั้งหมด", (p) => wardrobe.clear(p));
});

/* component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่ง event ซ้ำตอนเข้าเกม */
world.afterEvents.playerSpawn.subscribe((e) => {
    if (!e.player?.isValid) return;
    system.runTimeout(() => {
        if (e.player?.isValid) wardrobe.restore(e.player);
    }, 20);
});

/* เปิดเมนูด้วยการพิมพ์ในแชท
 * (25 ก.ย.) @minecraft/server รุ่น stable (2.x) ไม่มี beforeEvents.chatSend แล้ว -> เดิมพังทั้งไฟล์ตรงนี้
 *   ("TypeError: cannot read property 'subscribe' of undefined" -> menu_ui ของ Ryuzaki ไม่ทำงานเลย)
 *   เช็กก่อนใช้แบบเดียวกับ menu_ui.js ของแพ็กนี้ + เปลี่ยนคำ: !menu/!wear เป็นของตู้หลักอยู่แล้ว */
const RL_CHAT_WORDS = new Set(["!ryuzaki", "!head"]);
try {
    const before = world.beforeEvents?.chatSend;
    const after = world.afterEvents?.chatSend;
    if (before?.subscribe) {
        before.subscribe((e) => {
            if (!RL_CHAT_WORDS.has(e.message.trim().toLowerCase())) return;
            e.cancel = true;
            const player = e.sender;
            system.run(() => showMenu(player));
        });
    } else if (after?.subscribe) {
        after.subscribe((e) => {
            if (!RL_CHAT_WORDS.has(e.message.trim().toLowerCase())) return;
            const player = e.sender;
            system.run(() => showMenu(player));
        });
    }
} catch (err) {
    console.warn(`[Ryuzaki] chat subscribe failed: ${err}`);
}

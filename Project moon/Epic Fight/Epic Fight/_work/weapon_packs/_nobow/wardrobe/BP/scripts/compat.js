import { world, system, EquipmentSlot } from "@minecraft/server";
import * as ui from "@minecraft/server-ui";

/**
 * compat.js — ใช้ EpicFight-Wardrobe ร่วมกับแอดออนอื่น (24 ก.ย. 2026)
 * ================================================================
 * ยกตรรกะมาจาก compat.js ของ "EpicFight - 4 Axe" (21 ก.ย. ผู้ใช้ออกแบบไว้แล้ว) ตัดส่วนทรงแขนออก
 * (แพ็กนี้ไม่มีโมเดลแขนเล็ก/ใหญ่) แล้วเพิ่ม "สกินหัวแบบสวมช่องหมวก"
 *
 * *** ไม่แตะแอดออนอื่นเลยสักไฟล์ *** อ่านสถานะของเขาจากภายนอกอย่างเดียว:
 *   Player-Revival by S7D  ติด tag  revival_incapacitated / revival_receiving_help / revival_providing_help
 *                          แล้วเล่นท่า animation.s7d.cpr (คีย์ bone vanilla body/head/arms/legs/root/waist)
 *   Titan Emote V2         ไม่มี tag เลย — ใช้ไอเทม titan:emote เปิดเมนู แล้ว playAnimation ตรง ๆ
 *                          ยกเลิกท่าด้วย "กดย่อ" (สคริปต์ของเขาสั่ง animation.taekung.clear ทุก tick ที่ย่อ)
 *   tk_1546 (aerastudio)   ไอเทม aerastudio:skin_* สวมช่องหมวก วาด "หัวสกิน + ผม + โมเดล" ของมันเองบน bone head
 *   MultiHealthBar / tr-health-bar  แก้แค่ HUD (title ขึ้นต้น hp:) — Epic Fight ใช้ actionbar ไม่ชนกัน ไม่ต้องทำอะไร
 *
 * 1) หยุดท่า Epic Fight ชั่วคราว  -> property mb:extanim (RP: v.mb_ext -> mb_root.ac.json)
 *    ท่าของแอดออนอื่นคีย์ bone ชื่อ vanilla ซึ่งเป็น "แม่" ของ bone P* ของ Epic Fight ถ้าท่า Epic Fight เล่นต่อ = ท่าบวกกันเละ
 *    ระหว่างนั้นจึงปิดท่า Epic Fight แล้วให้ตัวคุมท่าของเกมทำงานแทน
 * 2) ซ่อนท่อนของตัวคน             -> property mb:hide (บิต 1 หัว / 2 ลำตัว / 4 แขน / 8 ขา)
 *    = ที่ผู้เล่นตั้งเองจากเมนู  OR  บิตหัวอัตโนมัติตอนสวมสกินหัวแบบช่องหมวก (ไม่งั้นหัวสกินกับหัวจริงวาดทับกัน)
 *    (ตู้เสื้อผ้าในตัวตั้ง mb:wd_hide แยกอีกตัว — RP เอามา OR กัน)
 *
 * ให้แอดออนอื่นเข้าโหมด 1 เอง: ติด tag  mb_ext  ให้ผู้เล่น หรือ /scriptevent mb:ext on|off
 * เมนู: /scriptevent mb:menu      (หรือ /scriptevent mb:hide 0-15 | head,body,arms,legs)
 */

// ==================== ปุ่มปรับ ====================
const CFG = {
    // tag ของแอดออนอื่นที่แปลว่า "กำลังเล่นท่าของมันอยู่"
    animTags: [
        "mb_ext",                    // tag กลาง: แอดออนไหนก็ติดได้
        "revival_incapacitated",     // Player-Revival by S7D — ล้มอยู่
        "revival_receiving_help",    //                        — กำลังถูกช่วย
        "revival_providing_help",    //                        — กำลังช่วยคนอื่น (ท่า CPR)
    ],
    // ไอเทมที่กดแล้ว "น่าจะ" เล่นอีโมท -> เข้าโหมดจนกว่าจะกดย่อ / หมดเวลา
    emoteItems: ["titan:emote"],
    emoteItemKeywords: ["emote", "dance"],   // ไอเทมชื่อมีคำพวกนี้ก็นับ (เผื่ออีโมทแอดออนตัวอื่น)
    emoteMaxSeconds: 300,                     // กันค้าง
    // ไอเทมช่องหมวกที่ "เป็นหัวทั้งหัว" (สกินหัว) -> ซ่อนหัวจริงให้อัตโนมัติ
    skinHeadPrefixes: ["aerastudio:skin_"],   // tk_1546 และสกินของ aerastudio ตัวอื่น
    skinHeadItems: [],                        // ใส่ id เพิ่มเองได้ เช่น "abc:my_head"
    // ค่า mark_variant ที่แปลว่า "แอดออนอื่นวาดหัวให้แล้ว" -> ซ่อนหัวจริง
    markVariantHeads: [1],                    // 1 = หัว Ryuzaki Lunaria (rl:model_1)
    tickEvery: 2,
};

const SAVE_HIDE = "mb:save_hide";
const BITS = { head: 1, body: 2, arms: 4, legs: 8 };
const BIT_NAMES = { head: "หัว", body: "ลำตัว", arms: "แขน", legs: "ขา" };

/** ตั้ง/อ่าน property แบบไม่ให้ error ลามออกมา (ผู้เล่นอาจหลุดจากโลกกลางคัน) */
function setProp(player, prop, value) {
    try { player.setProperty(prop, value); return true; } catch { return false; }
}
function getProp(player, prop) {
    try { return player.getProperty(prop) ?? 0; } catch { return 0; }
}
function getSave(player, key, fallback = 0) {
    try {
        const v = player.getDynamicProperty(key);
        return Number.isInteger(v) ? v : fallback;
    } catch { return fallback; }
}
function setSave(player, key, value) {
    try { player.setDynamicProperty(key, value === 0 ? undefined : value); } catch { }
}

// ==================== 1) โหมด "แอดออนอื่นเล่นท่าอยู่" ====================
function isEmoteItem(typeId) {
    if (!typeId) return false;
    if (CFG.emoteItems.includes(typeId)) return true;
    const id = typeId.toLowerCase();
    return CFG.emoteItemKeywords.some((k) => id.includes(k));
}

/** player.id -> tick ที่หมดอายุ (โหมดอีโมทที่จับจากไอเทม) */
const emoteUntil = new Map();

world.afterEvents.itemUse.subscribe((ev) => {
    const player = ev.source;
    if (!player || player.typeId !== "minecraft:player") return;
    if (!isEmoteItem(ev.itemStack?.typeId)) return;
    // กดไอเทมอีโมท = เปิดเมนูของแอดออนนั้น เรารู้ไม่ได้ว่าเขาเลือกท่าไหน (หรือกดยกเลิก)
    // -> เข้าโหมดไว้ก่อน แล้วออกเมื่อ "กดย่อ" = ปุ่มยกเลิกท่าของแอดออนอีโมทเอง
    emoteUntil.set(player.id, system.currentTick + CFG.emoteMaxSeconds * 20);
});

function wantsExternal(player) {
    for (const tag of CFG.animTags) {
        if (player.hasTag(tag)) return true;
    }
    const until = emoteUntil.get(player.id);
    if (until === undefined) return false;
    if (player.isSneaking || system.currentTick > until) {
        emoteUntil.delete(player.id);
        return false;
    }
    return true;
}

// ==================== 2) ซ่อนท่อน ====================
function headItemId(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Head)?.typeId ?? "";
    } catch { return ""; }
}
function isSkinHead(typeId) {
    if (!typeId) return false;
    if (CFG.skinHeadItems.includes(typeId)) return true;
    return CFG.skinHeadPrefixes.some((p) => typeId.startsWith(p));
}
/** ค่า mark_variant ของตัวผู้เล่น (แอดออนที่วาดหัวเองใช้ช่องนี้บอกว่าใส่หัวอะไรอยู่) */
function markVariant(player) {
    try { return player.getComponent("minecraft:mark_variant")?.value ?? 0; } catch { return 0; }
}
/** บิตซ่อนที่ต้องการตอนนี้ = ที่ผู้เล่นตั้งเอง OR อัตโนมัติ */
function wantedHide(player) {
    let bits = getSave(player, SAVE_HIDE);
    if (isSkinHead(headItemId(player))) bits |= BITS.head;
    // (25 ก.ย.) Ryuzaki Lunaria: ตู้ของเขาวาดหัวเอง (controller.render.rl.head, mark_variant = 1)
    //   RC ของเขาที่ซ่อนหัวจริงคือ controller.render.rl.player ซึ่งวาดตัวคน vanilla ทับ Epic Fight
    //   -> ไม่ได้เอามา ใช้บิตหัวของที่นี่ซ่อนแทน (ไม่งั้นหัวจริงกับหัวของเขาซ้อนกัน)
    if (CFG.markVariantHeads.includes(markVariant(player))) bits |= BITS.head;
    return Math.max(0, Math.min(15, bits));
}

system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const ext = wantsExternal(player) ? 1 : 0;
        if (getProp(player, "mb:extanim") !== ext) setProp(player, "mb:extanim", ext);
        const hide = wantedHide(player);
        if (getProp(player, "mb:hide") !== hide) setProp(player, "mb:hide", hide);
    }
}, CFG.tickEvery);

function setHide(player, bits) {
    const v = Math.max(0, Math.min(15, bits | 0));
    setSave(player, SAVE_HIDE, v);
    if (!setProp(player, "mb:hide", wantedHide(player))) {
        player.sendMessage("§cตั้งการซ่อนท่อนไม่สำเร็จ §7(ต้องเปิด Behavior Pack ของ EpicFight-Wardrobe)");
        return;
    }
    const on = Object.keys(BITS).filter((k) => v & BITS[k]).map((k) => BIT_NAMES[k]);
    player.sendMessage(on.length ? `§aซ่อน: §f${on.join(", ")}` : "§aแสดงตัวครบทุกท่อนแล้ว");
}

// ==================== 3) เมนู ====================
async function menu(player) {
    const hide = getSave(player, SAVE_HIDE);
    const ext = getProp(player, "mb:extanim");
    const mark = (on) => (on ? "§a[เปิด]" : "§8[ปิด]");
    const auto = isSkinHead(headItemId(player));
    const form = new ui.ActionFormData()
        .title("Epic Fight — ใช้ร่วมกับแอดออนอื่น")
        .body(
            `§7ซ่อนอยู่ (ตั้งเอง): §f${Object.keys(BITS).filter((k) => hide & BITS[k]).map((k) => BIT_NAMES[k]).join(", ") || "-"}\n` +
            `§7ซ่อนหัวอัตโนมัติ (สกินหัวช่องหมวก): ${mark(auto)}\n` +
            `§7โหมดท่าของแอดออนอื่น: ${mark(ext)}`
        )
        .button(`§lแทนที่หัว§r\n§7ซ่อนหัวจริง ${mark(hide & BITS.head)}`)
        .button(`§lแทนที่ลำตัว§r\n§7ซ่อนลำตัว ${mark(hide & BITS.body)}`)
        .button(`§lแทนที่แขน§r\n§7ซ่อนแขน ${mark(hide & BITS.arms)}`)
        .button(`§lแทนที่ขา§r\n§7ซ่อนขา ${mark(hide & BITS.legs)}`)
        .button(`§lหยุดท่า Epic Fight§r\n§7ชั่วคราว (กดย่อเพื่อกลับ) ${mark(ext)}`)
        .button("§lแสดงตัวครบ§r\n§7เลิกซ่อนทุกท่อน");
    const res = await form.show(player);
    if (res.canceled) return;
    switch (res.selection) {
        case 0: return setHide(player, hide ^ BITS.head);
        case 1: return setHide(player, hide ^ BITS.body);
        case 2: return setHide(player, hide ^ BITS.arms);
        case 3: return setHide(player, hide ^ BITS.legs);
        case 4: {
            if (ext) emoteUntil.delete(player.id);
            else emoteUntil.set(player.id, system.currentTick + CFG.emoteMaxSeconds * 20);
            player.sendMessage(ext ? "§aกลับมาใช้ท่า Epic Fight" : "§eหยุดท่า Epic Fight ไว้ก่อน §7(กดย่อเพื่อกลับ)");
            return;
        }
        case 5: return setHide(player, 0);
    }
}

// ==================== 4) /scriptevent ====================
const TRUTHY = ["on", "1", "true", "yes", "เปิด"];
system.afterEvents.scriptEventReceive.subscribe((ev) => {
    const player = ev.sourceEntity;
    if (!player || player.typeId !== "minecraft:player") return;
    const msg = (ev.message ?? "").trim().toLowerCase();
    switch (ev.id) {
        case "mb:menu":
            system.run(() => menu(player));
            return;
        case "mb:ext": {
            const want = msg === "" ? !emoteUntil.has(player.id) : TRUTHY.includes(msg);
            if (want) emoteUntil.set(player.id, system.currentTick + CFG.emoteMaxSeconds * 20);
            else emoteUntil.delete(player.id);
            player.sendMessage(`§7โหมดท่าของแอดออนอื่น: ${want ? "§aเปิด §7(กดย่อเพื่อกลับ)" : "§8ปิด"}`);
            return;
        }
        case "mb:hide": {
            let bits = 0;
            if (/^\d+$/.test(msg)) bits = parseInt(msg, 10);
            else for (const key of Object.keys(BITS)) if (msg.includes(key)) bits |= BITS[key];
            setHide(player, bits);
            return;
        }
    }
}, { namespaces: ["mb"] });

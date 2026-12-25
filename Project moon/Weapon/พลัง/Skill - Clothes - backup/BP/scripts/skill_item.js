import { world, system, ItemStack } from "@minecraft/server";

import { CHARACTER_ITEMS, characterOf } from "./skills";
import { actionBar, mainHandItem, sound } from "./skill_fx";

/**
 * ตุ๊กตาสกิล - ไอเทมชิ้นที่สอง (ชิ้นแรกคือไอเทมเมนูเลือกโมเดล)
 *
 *   กดใช้        = ร่ายสกิลที่เลือกอยู่
 *   ย่อ + กดใช้  = สลับไปสกิลถัดไป
 *
 * เลือกโมเดลตัวไหน (ในเมนู หรือใส่ทรงผมของแอดออนตู้เสื้อผ้า)
 * จะได้ตุ๊กตาของตัวนั้นเข้ากระเป๋าเอง ตัวอื่นถูกเก็บคืน
 */

const DOLL_COMPONENT = "mb:skill_doll";
const SLOT_PROP = "mb:slot";

/** playerId -> Map(skillId -> tick ที่หมดคูลดาวน์) */
const cooldowns = new Map();
/** playerId -> id ตัวละครล่าสุด ใช้จับว่าเปลี่ยนโมเดลแล้ว */
const lastCharacter = new Map();

/* ------------------------------------------------------------------ */
/* สกิลที่เลือกอยู่                                                     */
/* ------------------------------------------------------------------ */

export function slotOf(player) {
    try {
        const raw = player.getDynamicProperty(SLOT_PROP);
        return Number.isInteger(raw) && raw >= 0 && raw <= 2 ? raw : 0;
    } catch {
        return 0;
    }
}

export function setSlot(player, slot) {
    try {
        player.setDynamicProperty(SLOT_PROP, slot === 0 ? undefined : slot);
    } catch { }
}

/** เหลืออีกกี่วินาทีถึงจะใช้สกิลนี้ได้ */
export function cooldownLeft(player, skill) {
    const until = cooldowns.get(player.id)?.get(skill.id);
    if (!until) return 0;
    return Math.max(0, Math.ceil((until - system.currentTick) / 20));
}

function startCooldown(player, skill) {
    let own = cooldowns.get(player.id);
    if (!own) cooldowns.set(player.id, (own = new Map()));
    own.set(skill.id, system.currentTick + skill.cooldown * 20);
}

/* ------------------------------------------------------------------ */
/* ร่ายสกิล                                                            */
/* ------------------------------------------------------------------ */

/** ร่ายสกิลลำดับที่ index ของตัวละครที่ระบุ */
export function castSkill(player, character, index) {
    if (!character) {
        actionBar(player, "§4§lยังไม่ได้เลือกโมเดล §7เปิดเมนูเลือกตัวละครก่อน");
        return false;
    }

    const skill = character.skills[index];
    if (!skill) return false;

    const left = cooldownLeft(player, skill);
    if (left > 0) {
        actionBar(player, `§8§l${skill.thai} §4§lยังไม่พร้อม §7§l(${left} วิ)`);
        sound(player.dimension, "note.bass", player.location, { volume: 0.5, pitch: 0.7 });
        return false;
    }

    try {
        skill.cast(player);
    } catch (err) {
        player.sendMessage(`§4§lร่ายสกิลไม่สำเร็จ: §7§l${err}`);
        console.warn(`[Skill] cast ${skill.id} failed: ${err}`);
        return false;
    }

    startCooldown(player, skill);
    actionBar(player, `${skill.color}§l${skill.thai} §7§l| §f${skill.name}`);
    return true;
}

/** ร่ายสกิลที่เลือกอยู่ของตัวละครที่ใช้อยู่ */
export function castSelected(player) {
    return castSkill(player, characterOf(player), slotOf(player));
}

/**
 * กดใช้ตุ๊กตา - ใช้สกิลของ "โมเดลที่ใส่อยู่" เสมอ
 * โมเดลกับชุดสกิลล็อกติดกัน ใส่โมเดลรันกะก็ได้พลังรันกะเลย ไม่ต้องเลือกซ้ำอีกรอบ
 */
export function castWithDoll(player) {
    return castSkill(player, characterOf(player), slotOf(player));
}

/** สลับไปสกิลถัดไป */
export function cycleSkill(player, character = characterOf(player)) {
    if (!character) {
        actionBar(player, "§4§lยังไม่ได้เลือกโมเดล §7เปิดเมนูเลือกตัวละครก่อน");
        return;
    }

    const next = (slotOf(player) + 1) % character.skills.length;
    setSlot(player, next);

    const skill = character.skills[next];
    actionBar(player, `§7§lเลือก §f§l${next + 1}/${character.skills.length} ${skill.color}§l${skill.thai}`);
    sound(player.dimension, "random.orb", player.location, { volume: 0.4, pitch: 1.6 });
}

/* ------------------------------------------------------------------ */
/* ตุ๊กตาในกระเป๋า                                                      */
/* ------------------------------------------------------------------ */

function container(player) {
    try {
        return player.getComponent("minecraft:inventory")?.container;
    } catch {
        return undefined;
    }
}

function hasItem(player, typeId) {
    const inv = container(player);
    if (!inv) return false;
    for (let i = 0; i < inv.size; i++) {
        if (inv.getItem(i)?.typeId === typeId) return true;
    }
    return false;
}

/** เก็บตุ๊กตาทุกตัวยกเว้นที่ระบุ */
function removeDollsExcept(player, keepTypeId) {
    const inv = container(player);
    if (!inv) return 0;
    let removed = 0;
    for (let i = 0; i < inv.size; i++) {
        const typeId = inv.getItem(i)?.typeId;
        if (typeId && typeId !== keepTypeId && CHARACTER_ITEMS.includes(typeId)) {
            inv.setItem(i, undefined);
            removed++;
        }
    }
    return removed;
}

/**
 * จัดตุ๊กตาให้ตรงกับโมเดลที่เลือกอยู่
 * announce = true จะบอกในแชทว่าปลดล็อกสกิลอะไร
 */
export function syncDolls(player, announce = false) {
    if (!player?.isValid) return;
    const character = characterOf(player);

    if (!character) {
        const removed = removeDollsExcept(player, undefined);
        if (removed > 0 && announce) player.sendMessage("§7§lเก็บตุ๊กตาสกิลคืนแล้ว §8(ยังไม่ได้เลือกโมเดล)");
        return;
    }

    removeDollsExcept(player, character.item);

    let gained = false;
    if (!hasItem(player, character.item)) {
        try {
            container(player)?.addItem(new ItemStack(character.item, 1));
            gained = true;
        } catch (err) {
            console.warn(`[Skill] give doll failed: ${err}`);
        }
    }

    setSlot(player, 0);
    if (!announce) return;

    player.sendMessage(
        `${character.color}§l▌ ${character.name} §7§l- ${character.subtitle}\n` +
        character.skills
            .map((s, i) => `§8§l ${i + 1}. ${s.color}§l${s.thai} §7§l(CD ${s.cooldown} วิ)`)
            .join("\n") +
        (gained ? "\n§a§lได้ตุ๊กตาสกิลแล้ว §7§lกดใช้ = ร่ายสกิล / ย่อ+กดใช้ = สลับสกิล" : "") +
        (character.canFly ? "\n§b§lบินได้ §7§lกระโดดสองครั้งรัว ๆ (หรือพิมพ์ !fly) · ย่อ = ลง" : "")
    );
}

/* ------------------------------------------------------------------ */
/* ลงทะเบียนไอเทม                                                      */
/* ------------------------------------------------------------------ */

system.beforeEvents.startup.subscribe((initEvent) => {
    try {
        initEvent.itemComponentRegistry.registerCustomComponent(DOLL_COMPONENT, {
            onUse: (e) => {
                const player = e.source;
                if (!player?.isValid) return;
                const sneaking = player.isSneaking;
                system.run(() => (sneaking ? cycleSkill(player) : castWithDoll(player)));
            },
        });
    } catch (err) {
        console.warn(`[Skill] register doll component failed: ${err}`);
    }
});

/* ------------------------------------------------------------------ */
/* คอยดูว่าเปลี่ยนโมเดลหรือยัง + HUD + พาสซีฟ                          */
/* ------------------------------------------------------------------ */

system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        if (!player.isValid) continue;

        const character = characterOf(player);
        const previous = lastCharacter.get(player.id);

        // เปลี่ยนทรงผม/เลือกตัวละครใหม่ -> สลับตุ๊กตาให้เอง
        if (previous !== character?.id) {
            lastCharacter.set(player.id, character?.id);
            if (previous !== undefined || character) syncDolls(player, true);
        }

        if (!character) continue;

        // พาสซีฟของตัวละคร (เช่น ราเวลลาร่อนได้)
        if (character.passive) {
            try {
                character.passive(player);
            } catch { }
        }

        // แถบสถานะโชว์เฉพาะตอนถือตุ๊กตา
        const held = mainHandItem(player)?.typeId;
        if (!held || !CHARACTER_ITEMS.includes(held)) continue;

        const slot = slotOf(player);
        const skill = character.skills[slot];
        if (!skill) continue;

        const left = cooldownLeft(player, skill);
        actionBar(
            player,
            `${character.color}§l${character.name} §8§l| §f§l${slot + 1}/${character.skills.length} ` +
            `${skill.color}§l${skill.thai} §8§l| ${left > 0 ? `§4§l${left} วิ` : "§a§lพร้อม"}`
        );
    }
}, 10);

/* เข้าเกมใหม่ - เช็คตุ๊กตาให้ตรงกับโมเดลที่ใส่อยู่ */
world.afterEvents.playerSpawn.subscribe((e) => {
    if (!e.player?.isValid) return;
    system.runTimeout(() => {
        if (e.player?.isValid) syncDolls(e.player);
    }, 40);
});

/* ล้างของคนที่ออกจากเกม */
world.afterEvents.playerLeave.subscribe((e) => {
    cooldowns.delete(e.playerId);
    lastCharacter.delete(e.playerId);
});

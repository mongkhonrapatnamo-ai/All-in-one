import { world, system } from "@minecraft/server";

const WEAPON_LORE = new Map([
    ["rex:api", [
        "§l§6Flaming Slash\n §iClick",
        "§l§6Double Slash  Hold\n §iHold  , CD: 8s",
        "§l§6Flaming Dash\n §iClick + Jump  , CD: 3s",
        "§l§6Fire Trail\n §iSneak + Click  , CD: 10s",
        "§l§6Flame Torpedo\n §iSneak + Jump  , CD: 15s",
        "§l§6Infernal Firestorm\n §iSneak + Hold  , CD: 35s",
        "§l§iPassive  §6(Fire Resistance)\n §iIn contact with lava/magma/fire"
    ]],
    ["rex:bluf", [
        "§l§1Dragon Punch\n §iClick",
        "§l§1Quick Punch\n §iHold  , CD: 6s",
        "§l§1Burning Punch\n §iHold (Burn Mode)  , CD: 6s",
        "§l§1Uppercut\n §iClick + Jump  , CD: 2s",
        "§l§1Punch Barrage\n §iSneak + Click  , CD: 11s",
        "§l§1Burning Barrage\n §iSneak + Click (Burn Mode)  , CD: 11s",
        "§l§1Dragon Smash\n §iSneak + Jump  , CD: 12s",
        "§l§1Burning Smash\n §iSneak + Jump (Burn Mode)  , CD: 12s",
        "§l§1Burn Mode\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:crim", [
        "§l§4Crimson Slash\n §iClick",
        "§l§4Bloody Spear\n §iHold  , CD: 12s\n §l(if hit entity) click §iSneak",
        "§l§4Blood Dash\n §iClick + Jump  , CD: 7s",
        "§l§4Blood Sucker\n §iSneak + Click  , CD: 10s",
        "§l§4Crimson Combo:Blood Pool\n §iSneak + Jump  , CD: 11s",
        "§l§4Crimson Blood Orb\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:darkn", [
        "§l§uDarkness Slash\n §iClick",
        "§l§uDarkness Hand\n §iHold  , CD: 9s",
        "§l§uDarkness Spin\n §iClick + Jump  , CD: 7s",
        "§l§uVoid Combo\n §iSneak + Click  , CD: 15s",
        "§l§uChain Impact\n §iSneak + Jump  , CD: 11s",
        "§l§uForbidden Shadow Jutsu\n §iSneak + Hold  , CD: 35s"
    ]],
    ["rex:earth", [
        "§l§nEarth Punch\n §iClick",
        "§l§nRock Impact\n §iHold  , CD: 10s",
        "§l§nEarth Slam\n §iClick + Jump  , CD: 6s",
        "§l§nCliff Crash\n §iSneak + Jump  , CD: 11s",
        "§l§nEarth Wall\n §iSneak + Click  , CD: 7s",
        "§l§nSummon:Earth Golem\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:grav", [
        "§l§uGravity Swing\n §iClick",
        "§l§uGravity Slam\n §iHold  , CD: 7s",
        "§l§uZero Gravity\n §iClick + Jump  , CD: 1s",
        "§l§uGravity Supremacy\n §iClick + Click  , CD: 15s",
        "§l§uCosmic Meteor\n §iSneak + Jump  , CD: 15s",
        "§l§uBlackhole\n §iSneak + Hold  , CD: 100s"
    ]],
    ["rex:gret", [
        "§l§4Corrupted Slash\n §iClick",
        "§l§4Summon Devil\n §iHold  , CD: 9s",
        "§l§4Triple Slash\n §iClick + Jump  , CD: 7s",
        "§l§4Devil Supremacy\n §iSneak + Click  , CD: 10s",
        "§l§4Razevenge\n §iSneak + Jump  , CD: 10s",
        "§l§4Devil Awakening\n §iSneak + Hold  , CD: 40s"
    ]],
    ["rex:greton", [
        "§l§4Devil Slash\n §iClick",
        "§l§4Chaos Storm\n §iSneak + Hold  , (Devil Mode)"
    ]],
    ["rex:grimo", [
        "§l§4Cursed Spell\n §iClick",
        "§l§4Multi Curse\n §iHold  , CD: 9s",
        "§l§4Devil Stomp\n §iSneak + Jump  , CD: 7s",
        "§l§4Cursed Flame\n §iSneak + Click  , CD: 12s",
        "§l§4Cursed Area\n §iSneak + Hold  , CD: 40s",
        "§l§iPassive  §4(Bat Aura)\n §iRun"
    ]],
    ["rex:ice", [
        "§l§iIce Shoot\n §iHold  , CD: 1s",
        "§l§iIce Dash\n §iClick + Jump  , CD: 3s",
        "§l§iIce Flow\n §iSneak + Click  , CD: 14s",
        "§l§iIce Slide\n §iSneak + Jump  , CD: 10s",
        "§l§iIcy Blizzard\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:leaf", [
        "§l§aWind Slash\n §iClick",
        "§l§aWind Spread\n §iHold  , CD: 7s",
        "§l§aWind Blink\n §iClick + Jump  , CD: 1s",
        "§l§aBreeze\n §iSneak + Click  , CD: 10s",
        "§l§aSpirit Combo\n §iSneak + Jump  , CD: 13s",
        "§l§aWind Spirit Typhoon\n §iSneak + Hold  , CD: 35s"
    ]],
    ["rex:loght", [
        "§l§eLight Slash\n §iClick",
        "§l§eHeavenly Chain\n §iHold  , CD: 7s",
        "§l§eLight Zap\n §iClick + Jump  , CD: 1s",
        "§l§eRain Of Glory\n §iSneak + Click  , CD: 17s",
        "§l§eReflective Smash\n §iSneak + Jump  , CD: 10s",
        "§l§eSummon Divine Sword\n §iSneak + Hold  , CD: 35s"
    ]],
    ["rex:magmar", [
        "§l§6Magma Slash\n §iClick",
        "§l§6Lava Spike\n §iHold  , CD: 7s",
        "§l§6Volcano Ambush\n §iClick + Jump  , CD: 3s",
        "§l§6Lava Crack\n §iSneak + Click  , CD: 15s",
        "§l§6Magma Smash\n §iSneak + Jump  , CD: 10s",
        "§l§6Magma Throw\n §iSneak + Hold  , CD: 40s",
        "§l§iPassive  §6(Fire Resistance)\n §iIn contact with lava/magma/fire"
    ]],
    ["rex:mun", [
        "§l§1Moon Slash\n §iClick",
        "§l§1Moonlit Pull\n §iHold  , CD: 8s",
        "§l§1MoonDash\n §iClick + Jump  , CD: 2s",
        "§l§1Moonburst TriSlash\n §iSneak + Click  , CD: 10s",
        "§l§1Moonfall Beam\n §iSneak + Jump  , CD: 11s",
        "§l§1Nightfall Judgement\n §iSneak + Hold  , CD: 35s"
    ]],
    ["rex:plaguevo", [
        "§l§2Plague Slash\n §iClick",
        "§l§2Poison Spread\n §iHold  , CD: 6s",
        "§l§2Plague Dash\n §iClick + Jump  , CD: 4s",
        "§l§2Acid Rain\n §iSneak + Click  , CD: 15s",
        "§l§2Poison Throw\n §iSneak + Jump  , CD: 9s",
        "§l§2Death Bringer\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:sakura", [
        "§l§dSakura Slash\n §iClick",
        "§l§4COOMING SOON",
    ]],
    ["rex:shado", [
        "§l§8Shadow Slash\n §iClick",
        "§l§8Shuriken Throw\n §iHold  , CD: 6s",
        "§l§8Crow Dash Jutsu\n §iClick + Jump  , CD: 2s",
        "§l§8Shadow Ascension Slash\n §iSneak + Jump  , CD: 7s",
        "§l§8Shadow Pierce Jutsu\n §iSneak + Click  , CD: 8s",
        "§l§8Endless Shadow Pierce Dance\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:smoke", [
        "§l§7Smoke Shoot\n §iHold  , CD: 1s",
        "§l§7Smoke Dash\n §iClick + Jump  , CD: 3s",
        "§l§7Skeletal Phoenix\n §iSneak + Click  , CD: 10s",
        "§l§7Reverse Clone\n §iSneak + Jump  , CD: 12s",
        "§l§7Infinite Shot\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:thorn", [
        "§l§aThorned Whip\n §iClick",
        "§l§aVerdant Shackles\n §iHold  , CD: 8s",
        "§l§aThornlash Charge\n §iClick + Jump  , CD: 6s",
        "§l§aThorn Slam\n §iSneak + Jump  , CD: 10s",
        "§l§aNature Embrace\n §iSneak + Click  , CD: 9s",
        "§l§aSanctum of the Eternal Garden\n §iSneak + Hold  , CD: 30s"
    ]],
    ["rex:thunder", [
        "§l§bLightning Slash\n §iClick",
        "§l§bLightning Beast Speed\n §iHold  , CD: 7s",
        "§l§bThunder Release\n §iClick + Jump  , CD: 4s",
        "§l§bStorm Slash\n §iSneak + Click  , CD: 15s",
        "§l§bThunder Beam\n §iSneak + Jump  , CD: 10s",
        "§l§bThe Thunder Dragon:Kirin\n §iSneak + Hold  , CD: 35s",
        "§l§iPassive  §b(Lightning Speed)\n §iRun"
    ]],
    ["rex:trid", [
        "§l§9Water Slash\n §iClick",
        "§l§9Shark Bomb\n §iHold  , CD: 7s",
        "§l§9Bubble Prison\n §iClick + Jump  , CD: 7s",
        "§l§9Deadly Rush\n §iSneak + Click  , CD: 10s",
        "§l§9Bubble Slam\n §iSneak + Jump  , CD: 15s",
        "§l§9Poseidon Wrath\n §iSneak + Hold  , CD: 40s",
        "§l§iPassive  §9(Water Breathing)\n §iIn contact with water"
    ]],
    ["rex:soul", [
        "§l§sSoul Rift Stomp\n §iHold  , CD: 3s",
        "§l§sSoul Escape\n §iClick + Jump  , CD: 3s",
        "§l§sWinged Soul Watchers\n §iSneak + Click  , CD: 15s",
        "§l§sSoulflame Absolution\n §iSneak + Jump  , CD: 10s",
        "§l§sRite of the Soul Beast\n §iSneak + Hold  , CD: 30s"
    ]],
]);

function applyWeaponLore(item) {
    if (!item || !item.setLore) return false;
    const loreLines = WEAPON_LORE.get(item.typeId);
    if (!loreLines) return false;
    const normalizedLore = loreLines.map((line) => line.replace(/§l/g, ""));
    const spacedLore = [];
    for (const line of normalizedLore) {
        if (spacedLore.length > 0) spacedLore.push("");
        spacedLore.push(line);
    }
    const currentLore = item.getLore ? item.getLore() : [];
    const sameLore =
        currentLore.length === spacedLore.length &&
        currentLore.every((line, idx) => line === spacedLore[idx]);
    if (sameLore) return false;
    item.setLore(spacedLore);
    return true;
}

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        const inventory = player.getComponent("inventory")?.container;
        if (inventory) {
            for (let i = 0; i < inventory.size; i++) {
                const item = inventory.getItem(i);
                if (applyWeaponLore(item)) {
                    inventory.setItem(i, item);
                }
            }
        }

        const equip = player.getComponent("equippable");
        if (equip) {
            const slots = ["Mainhand", "Offhand", "Head", "Chest", "Legs", "Feet"];
            for (const slot of slots) {
                let equipped;
                try {
                    equipped = equip.getEquipment(slot);
                } catch (e) {
                    equipped = undefined;
                }
                if (applyWeaponLore(equipped)) {
                    equip.setEquipment(slot, equipped);
                }
            }
        }
    }
}, 1);

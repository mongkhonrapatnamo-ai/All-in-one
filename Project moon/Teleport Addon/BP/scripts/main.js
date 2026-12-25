import { world, system } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";

// ==================== Configuration ====================
const ITEM_ID = "mb:teleport";
const MAX_LOCATIONS = 15;
const PROP_LOCATIONS = "teleport:locations";
const PROP_SETTINGS = "teleport:settings";

// Fade timing (seconds)
const FADE_IN  = 0.4;   // มืดลง
const FADE_HOLD = 0.3;  // ค้างดำ (ช่วงนี้จะวาร์ป)
const FADE_OUT = 0.6;   // สว่างขึ้น
const TELEPORT_TICK = Math.ceil(FADE_IN * 20) + 1; // วาร์ปตอนหน้าจอมืดสุด

const COLORS = [
    { name: "§l§fWhite",      code: "f" },
    { name: "§l§cRed",        code: "c" },
    { name: "§l§aGreen",      code: "a" },
    { name: "§l§bAqua",       code: "b" },
    { name: "§l§eYellow",     code: "e" },
    { name: "§l§dPink",       code: "d" },
    { name: "§l§6Gold",       code: "6" },
    { name: "§l§5Purple",     code: "5" },
    { name: "§l§9Blue",       code: "9" },
    { name: "§l§2Dark Green", code: "2" },
    { name: "§l§7Gray",       code: "7" },
    { name: "§l§0Black",      code: "0" }
];

// ==================== Helpers: Storage ====================
function getLocations(player) {
    const raw = player.getDynamicProperty(PROP_LOCATIONS);
    if (!raw || typeof raw !== "string") return [];
    try {
        const arr = JSON.parse(raw);
        return Array.isArray(arr) ? arr : [];
    } catch (e) {
        return [];
    }
}

function saveLocations(player, locations) {
    try {
        player.setDynamicProperty(PROP_LOCATIONS, JSON.stringify(locations));
    } catch (e) {
        player.sendMessage(`§cUnable to save locations: ${e}`);
    }
}

function getSettings(player) {
    const raw = player.getDynamicProperty(PROP_SETTINGS);
    if (!raw || typeof raw !== "string") return { effects: true, sound: true, fade: true };
    try {
        const obj = JSON.parse(raw);
        return {
            effects: obj.effects !== false,
            sound:   obj.sound   !== false,
            fade:    obj.fade    !== false   // ← ใหม่: screen fade ON โดย default
        };
    } catch (e) {
        return { effects: true, sound: true, fade: true };
    }
}

function saveSettings(player, settings) {
    try {
        player.setDynamicProperty(PROP_SETTINGS, JSON.stringify(settings));
    } catch (e) {}
}

// ==================== Form Helper (handles userBusy) ====================
function showForm(form, player, retries = 10) {
    return form.show(player).then(response => {
        if (response.canceled && response.cancelationReason === "UserBusy" && retries > 0) {
            return new Promise(resolve => {
                system.runTimeout(() => {
                    resolve(showForm(form, player, retries - 1));
                }, 5);
            });
        }
        return response;
    });
}

// ==================== Event: Right-Click Item ====================
world.afterEvents.itemUse.subscribe((event) => {
    if (!event.itemStack || event.itemStack.typeId !== ITEM_ID) return;
    const player = event.source;
    system.runTimeout(() => openMainMenu(player), 1);
});

// ==================== UI: Main Menu ====================
function openMainMenu(player) {
    const locations = getLocations(player);
    const settings  = getSettings(player);

    const form = new ActionFormData()
        .title("§l§5✦ §dTeleport Menu §5✦")
        .body(
            `§7Locations: §e${locations.length}§7/§e${MAX_LOCATIONS}\n` +
            `§l§7Effects: ${settings.effects ? "§l§aON" : "§l§cOFF"}  ` +
            `§l§7Sound: ${settings.sound ? "§l§aON" : "§l§cOFF"}  ` +
            `§l§7Fade: ${settings.fade ? "§l§aON" : "§l§cOFF"}\n` +
            `§8─────────────────────────\n` +
            `§l§7Select a destination or save a new location`
        );

    for (const loc of locations) {
        form.button(
            `§${loc.color}§l${loc.name}\n§l§7§o${Math.floor(loc.x)}, ${Math.floor(loc.y)}, ${Math.floor(loc.z)}`
        );
    }

    if (locations.length < MAX_LOCATIONS) {
        form.button("§a§l+ Add New Location §r§7(Add)");
    } else {
        form.button("§8§m+ Add New Location §r§7(Max)");
    }

    form.button("§e§l⚙ Settings");
    form.button("§c§l✖ Close");

    showForm(form, player).then(response => {
        if (response.canceled || response.selection === undefined) return;
        const sel    = response.selection;
        const lenLoc = locations.length;

        if (sel < lenLoc) {
            openLocationOptions(player, sel);
        } else if (sel === lenLoc) {
            if (lenLoc < MAX_LOCATIONS) {
                openAddMenu(player);
            } else {
                player.sendMessage(`§c✖ Cannot add location. Maximum limit of ${MAX_LOCATIONS} reached.`);
            }
        } else if (sel === lenLoc + 1) {
            openSettings(player);
        }
        // sel === lenLoc + 2 → Close
    }).catch(() => {});
}

// ==================== UI: Location Options ====================
function openLocationOptions(player, index) {
    const locations = getLocations(player);
    const loc = locations[index];
    if (!loc) { openMainMenu(player); return; }

    const form = new ActionFormData()
        .title(`§l§${loc.color}${loc.name}`)
        .body(
            `§7Coordinate Details:\n` +
            `§8─────────────────────────\n` +
            `§fX: §e${Math.floor(loc.x)}\n` +
            `§fY: §e${Math.floor(loc.y)}\n` +
            `§fZ: §e${Math.floor(loc.z)}\n` +
            `§fDimension: ${formatDimension(loc.dimension)}\n` +
            `§8─────────────────────────`
        )
        .button("§a§l⚡ Teleport")
        .button("§c§l🗑 Delete")
        .button("§7← Back");

    showForm(form, player).then(response => {
        if (response.canceled) return;
        if (response.selection === 0) {
            teleportPlayer(player, loc);
        } else if (response.selection === 1) {
            confirmDelete(player, index);
        } else {
            openMainMenu(player);
        }
    }).catch(() => {});
}

// ==================== UI: Confirm Delete ====================
function confirmDelete(player, index) {
    const locations = getLocations(player);
    const loc = locations[index];
    if (!loc) { openMainMenu(player); return; }

    const form = new MessageFormData()
        .title("§l§cConfirm Deletion")
        .body(`§7Are you sure you want to delete the waypoint\n§${loc.color}§l"${loc.name}"?`)
        .button1("§c§lDelete")
        .button2("§7Cancel");

    showForm(form, player).then(response => {
        if (response.canceled) return;
        if (response.selection === 0) {
            locations.splice(index, 1);
            saveLocations(player, locations);
            player.sendMessage(`§a✓ §7Successfully deleted waypoint §${loc.color}"${loc.name}"`);
            openMainMenu(player);
        } else {
            openLocationOptions(player, index);
        }
    }).catch(() => {});
}

// ==================== UI: Add Location ====================
function openAddMenu(player) {
    const colorOptions = COLORS.map(c => c.name);

    const form = new ModalFormData()
        .title("§l§a+ Add New Location")
        .textField(
            "§fLocation Name\n§8(Will be saved at your current coordinates)",
            "e.g., My Base, Market, Farm",
            ""
        )
        .dropdown("§fName Color", colorOptions, 5);

    showForm(form, player).then(response => {
        if (response.canceled || !response.formValues) { openMainMenu(player); return; }

        const [rawName, colorIndex] = response.formValues;
        const name = String(rawName).trim();

        if (!name) {
            player.sendMessage("§c✖ Please enter a valid location name.");
            openAddMenu(player);
            return;
        }
        if (name.length > 24) {
            player.sendMessage("§c✖ Name is too long (maximum 24 characters).");
            openAddMenu(player);
            return;
        }

        const locations = getLocations(player);
        if (locations.length >= MAX_LOCATIONS) {
            player.sendMessage(`§c✖ Maximum limit of ${MAX_LOCATIONS} locations reached.`);
            return;
        }

        const newLoc = {
            name:      name,
            color:     COLORS[colorIndex].code,
            x:         player.location.x,
            y:         player.location.y,
            z:         player.location.z,
            dimension: player.dimension.id
        };

        locations.push(newLoc);
        saveLocations(player, locations);

        player.sendMessage(
            `§a✓ §7Saved location §${newLoc.color}"${newLoc.name}" ` +
            `§8(${Math.floor(newLoc.x)}, ${Math.floor(newLoc.y)}, ${Math.floor(newLoc.z)})`
        );
        openMainMenu(player);
    }).catch(() => {});
}

// ==================== UI: Settings ====================
function openSettings(player) {
    const settings = getSettings(player);

    const form = new ModalFormData()
        .title("§l§e⚙ Teleport Settings")
        .toggle("§fTeleport Effects",     settings.effects)
        .toggle("§fTeleport Sound",       settings.sound)
        .toggle("§fScreen Fade Effect",   settings.fade);   // ← toggle ใหม่

    showForm(form, player).then(response => {
        if (response.canceled || !response.formValues) { openMainMenu(player); return; }

        const [effects, sound, fade] = response.formValues;
        saveSettings(player, { effects, sound, fade });

        player.sendMessage(
            `§a✓ §7Settings updated!  ` +
            `§7Effects: ${effects ? "§aON" : "§cOFF"}  ` +
            `§7Sound: ${sound ? "§aON" : "§cOFF"}  ` +
            `§7Fade: ${fade ? "§aON" : "§cOFF"}`
        );
        openMainMenu(player);
    }).catch(() => {});
}

// ==================== Teleport Logic ====================
function teleportPlayer(player, loc) {
    const settings = getSettings(player);
    const oldDim   = player.dimension;
    const oldLoc   = { x: player.location.x, y: player.location.y, z: player.location.z };

    let targetDim;
    try {
        targetDim = world.getDimension(loc.dimension || player.dimension.id);
    } catch (e) {
        targetDim = player.dimension;
    }

    // ── Screen Fade: เริ่มมืดลง ──────────────────────────────────────
    if (settings.fade) {
        try {
            player.camera.fade({
                fadeColor: { red: 0, green: 0, blue: 0 },
                fadeTime: {
                    fadeInTime:  FADE_IN,
                    holdTime:    FADE_HOLD,
                    fadeOutTime: FADE_OUT
                }
            });
        } catch (e) {}
    }

    // ── เสียง + Particle ที่จุดเดิม (ทันที) ─────────────────────────
    if (settings.effects) playTeleportParticles(oldDim, oldLoc);
    if (settings.sound) {
        try { oldDim.playSound("mob.endermen.portal", oldLoc, { volume: 1.0, pitch: 1.0 }); } catch (e) {}
    }

    // ── วาร์ปตอนหน้าจอมืดสุด ────────────────────────────────────────
    system.runTimeout(() => {
        try {
            player.teleport(
                { x: loc.x, y: loc.y, z: loc.z },
                { dimension: targetDim }
            );
            player.sendMessage(`§a✓ §7Successfully teleported to §${loc.color}"${loc.name}"`);
        } catch (e) {
            player.sendMessage(`§c✖ Teleportation failed: ${e}`);
        }

        // ── เสียง + Particle ที่จุดปลายทาง (หลังวาร์ป 2 tick) ──────
        system.runTimeout(() => {
            const destLoc = { x: loc.x, y: loc.y, z: loc.z };
            if (settings.effects) playTeleportParticles(targetDim, destLoc);
            if (settings.sound) {
                try { targetDim.playSound("mob.endermen.portal", destLoc, { volume: 1.0, pitch: 1.0 }); } catch (e) {}
            }
        }, 2);

    }, settings.fade ? TELEPORT_TICK : 1);
    // ↑ ถ้าเปิด Fade → รอจนหน้าจอมืดก่อนวาร์ป | ปิด Fade → วาร์ปเลย (1 tick)
}

// ==================== Particles ====================
function playTeleportParticles(dim, location) {
    try {
        for (let i = 0; i < 30; i++) {
            const ox = (Math.random() - 0.5) * 1.8;
            const oy = Math.random() * 2.2;
            const oz = (Math.random() - 0.5) * 1.8;
            try { dim.spawnParticle("minecraft:basic_portal_particle", { x: location.x + ox, y: location.y + oy, z: location.z + oz }); } catch (e) {}
        }
        for (let i = 0; i < 8; i++) {
            const ox = (Math.random() - 0.5) * 1.0;
            const oy = Math.random() * 1.5 + 0.2;
            const oz = (Math.random() - 0.5) * 1.0;
            try { dim.spawnParticle("minecraft:endrod", { x: location.x + ox, y: location.y + oy, z: location.z + oz }); } catch (e) {}
        }
    } catch (e) {}
}

// ==================== Utilities ====================
function formatDimension(dimId) {
    if (!dimId) return "§aOverworld";
    if (dimId.includes("nether"))  return "§cNether";
    if (dimId.includes("the_end")) return "§5The End";
    return "§aOverworld";
}

// ==================== Boot Message ====================
world.afterEvents.worldInitialize.subscribe(() => {
    console.warn("[Teleport by Moonveil Bunny] Loaded Successfully ✓");
});

// ============================================================
//  BLINK — Forward Dash with UI
// ============================================================

// ==================== BLINK: Config ====================
const BLINK_ITEM_ID       = "mb:blink";
const BLINK_COOLDOWN      = 20;        // ticks (1 วินาที)
const BLINK_STEP          = 0.5;       // ความละเอียด raycast
const BLINK_MAX_STEP_UP   = 3;         // step-up สูงสุด (บล็อค)
const PROP_BLINK_SETTINGS = "blink:settings";
const blinkCooldowns      = new Map();

// ==================== BLINK: Storage ====================
function getBlinkSettings(player) {
    const raw = player.getDynamicProperty(PROP_BLINK_SETTINGS);
    if (!raw || typeof raw !== "string")
        return { distance: 10, effects: true, sound: true, fade: true };
    try {
        const o = JSON.parse(raw);
        return {
            distance: Math.min(64, Math.max(1, Number(o.distance) || 10)),
            effects:  o.effects !== false,
            sound:    o.sound   !== false,
            fade:     o.fade    !== false
        };
    } catch (e) {
        return { distance: 10, effects: true, sound: true, fade: true };
    }
}

function saveBlinkSettings(player, s) {
    try { player.setDynamicProperty(PROP_BLINK_SETTINGS, JSON.stringify(s)); } catch (e) {}
}

// ==================== BLINK: Event ====================
world.afterEvents.itemUse.subscribe((event) => {
    if (!event.itemStack || event.itemStack.typeId !== BLINK_ITEM_ID) return;
    const player = event.source;
    if (player.isSneaking) {
        // ย่อ + ใช้ → เปิดหน้าตั้งค่า
        system.runTimeout(() => openBlinkMenu(player), 1);
    } else {
        // ใช้ปกติ → วาร์ปทันที
        system.runTimeout(() => doBlink(player), 1);
    }
});

// ==================== BLINK: UI — Main Menu ====================
function openBlinkMenu(player) {
    const s = getBlinkSettings(player);

    const form = new ActionFormData()
        .title("§l§b⚡ Blink Settings")
        .body(
            `§7Distance : §e${s.distance} §7blocks\n` +
            `§l§7Effects : ${s.effects ? "§l§aON" : "§l§cOFF"}  ` +
            `§l§7Sound : ${s.sound ? "§l§aON" : "§l§cOFF"}  ` +
            `§l§7Fade : ${s.fade ? "§l§aON" : "§l§cOFF"}\n` +
            `§8─────────────────────────\n` +
            `§7Right-click to Blink  §8|  §7Sneak + Right-click to open this menu`
        )
        .button("§e§l⚙ Configure")
        .button("§c§l✖ Close");

    showForm(form, player).then(response => {
        if (response.canceled || response.selection === undefined) return;
        if (response.selection === 0) openBlinkSettings(player);
        // selection === 1 → Close
    }).catch(() => {});
}

// ==================== BLINK: UI — Settings ====================
function openBlinkSettings(player) {
    const s = getBlinkSettings(player);

    const form = new ModalFormData()
        .title("§l§e⚙ Blink Settings")
        .slider("§fDistance §8(1 – 64 blocks)", 1, 64, 1, s.distance)
        .toggle("§fTeleport Effects",   s.effects)
        .toggle("§fTeleport Sound",     s.sound)
        .toggle("§fScreen Fade Effect", s.fade);

    showForm(form, player).then(response => {
        if (response.canceled || !response.formValues) {
            openBlinkMenu(player);
            return;
        }
        const [rawDist, effects, sound, fade] = response.formValues;
        const distance = Math.round(rawDist);
        saveBlinkSettings(player, { distance, effects, sound, fade });
        player.sendMessage(
            `§a✓ §7Blink settings saved!  ` +
            `§7Distance: §e${distance} §7blocks  ` +
            `§7Effects: ${effects ? "§aON" : "§cOFF"}  ` +
            `§7Sound: ${sound ? "§aON" : "§cOFF"}  ` +
            `§7Fade: ${fade ? "§aON" : "§cOFF"}`
        );
        openBlinkMenu(player);
    }).catch(() => {});
}

// ==================== BLINK: Raycast ====================
/**
 * ตรวจบล็อค passable หรือไม่
 * ใช้ isSolid เพื่อแยกบล็อคทะลุได้ (หญ้า ดอกไม้ คบเพลิง ฯลฯ)
 * ออกจาก solid จริงๆ
 */
function isPassable(dim, bx, by, bz) {
    try {
        const blk = dim.getBlock({ x: bx, y: by, z: bz });
        if (!blk) return false;
        if (blk.isAir)    return true;
        if (blk.isLiquid) return true;
        const solid = blk.isSolid !== undefined ? blk.isSolid : true;
        return !solid;
    } catch (e) {
        return false;
    }
}

/**
 * สแกนลงมาหาพื้นที่ตำแหน่ง (x, z) จาก y ลงมา
 * คืนค่า Y ที่ผู้เล่นยืนได้ (เท้าอยู่เหนือบล็อค solid)
 * ถ้าไม่พบพื้นในระยะ → คืน y เดิม (ไม่ขยับ)
 */
function snapToGround(dim, x, y, z) {
    const bx = Math.floor(x);
    const bz = Math.floor(z);
    // เริ่มสแกนจากบล็อคด้านล่างเท้า (y-1) ลงไป
    const startY = Math.floor(y) - 1;
    const minY   = Math.max(-64, startY - 128); // สแกนลึกสุด 128 บล็อค

    for (let scanY = startY; scanY >= minY; scanY--) {
        // พบบล็อค solid → ผู้เล่ายืนที่ scanY+1
        if (!isPassable(dim, bx, scanY, bz)) {
            // ตรวจว่า 2 บล็อคเหนือนั้นว่างพอให้ยืน
            if (isPassable(dim, bx, scanY + 1, bz) &&
                isPassable(dim, bx, scanY + 2, bz)) {
                return scanY + 1; // Y เท้าที่ปลอดภัย
            }
            // ถ้า solid บล็อคซ้อน (cave ceiling) → สแกนต่อลงไป
        }
    }
    return y; // ไม่พบพื้น คืนค่าเดิม
}

/**
 * Raycast หาตำแหน่งปลอดภัยสุดท้ายที่วาร์ปได้
 * รองรับ step-up สูงสุด 3 บล็อค และรับ distance จาก settings
 */
function findSafeBlinkDest(player, distance) {
    const dir  = player.getViewDirection();
    const hLen = Math.sqrt(dir.x * dir.x + dir.z * dir.z);
    if (hLen < 0.001) return null;

    const loc  = player.location;
    const dim  = player.dimension;
    const nx   = dir.x / hLen;
    const nz   = dir.z / hLen;
    const originFeetY  = Math.floor(loc.y);
    const totalSteps   = Math.ceil(distance / BLINK_STEP);

    let safeX = loc.x, safeY = loc.y, safeZ = loc.z;
    let moved = false;

    for (let i = 1; i <= totalSteps; i++) {
        const t  = i * BLINK_STEP;
        const cx = loc.x + nx * t;
        const cz = loc.z + nz * t;
        const bx = Math.floor(cx);
        const bz = Math.floor(cz);

        let foundStepUp = -1;

        // ลอง stepUp 0 → BLINK_MAX_STEP_UP
        for (let su = 0; su <= BLINK_MAX_STEP_UP; su++) {
            const testY = originFeetY + su;
            if (isPassable(dim, bx, testY, bz) && isPassable(dim, bx, testY + 1, bz)) {
                foundStepUp = su;
                break;
            }
        }

        if (foundStepUp === -1) break;   // ชนกำแพงทุก stepUp → หยุด

        safeX = cx;
        safeY = loc.y + foundStepUp;
        safeZ = cz;
        moved = true;
    }

    if (!moved) return null;
    return { x: safeX, y: safeY, z: safeZ };
}

// ==================== BLINK: Logic ====================
function doBlink(player) {
    // ── Cooldown (set ทันที กัน double-fire) ──────────────────────
    const now  = system.currentTick;
    const last = blinkCooldowns.get(player.name) ?? 0;
    if (now - last < BLINK_COOLDOWN) {
        const remaining = ((BLINK_COOLDOWN - (now - last)) / 20).toFixed(1);
        player.sendMessage(`§c✖ Blink cooldown: §e${remaining}s`);
        return;
    }
    blinkCooldowns.set(player.name, now);

    // ── ดึง settings + หาตำแหน่งปลอดภัย ─────────────────────────
    const s    = getBlinkSettings(player);
    const dest = findSafeBlinkDest(player, s.distance);
    if (!dest) {
        player.sendMessage("§c✖ Blocked! No safe position ahead.");
        return;
    }

    // ── Snap to Ground: ปรับ Y ลงพื้นถ้าปลายทางลอยอยู่ ─────────
    dest.y = snapToGround(player.dimension, dest.x, dest.y, dest.z);

    const srcDim = player.dimension;
    const srcLoc = { x: player.location.x, y: player.location.y, z: player.location.z };

    // ── Screen Fade ───────────────────────────────────────────────
    if (s.fade) {
        try {
            player.camera.fade({
                fadeColor: { red: 0, green: 0, blue: 0 },
                fadeTime: { fadeInTime: 0.15, holdTime: 0.1, fadeOutTime: 0.4 }
            });
        } catch (e) {}
    }

    // ── Particle + เสียงที่จุดเดิม ────────────────────────────────
    if (s.effects) playTeleportParticles(srcDim, srcLoc);
    if (s.sound) {
        try { srcDim.playSound("mob.endermen.portal", srcLoc, { volume: 0.8, pitch: 1.3 }); } catch (e) {}
    }

    // ── วาร์ปตอนหน้าจอมืดสุด ─────────────────────────────────────
    system.runTimeout(() => {
        try {
            player.teleport(dest, { dimension: srcDim });
        } catch (e) {
            player.sendMessage(`§c✖ Blink failed: ${e}`);
            return;
        }

        system.runTimeout(() => {
            if (s.effects) playTeleportParticles(srcDim, dest);
            if (s.sound) {
                try { srcDim.playSound("mob.endermen.portal", dest, { volume: 0.8, pitch: 1.3 }); } catch (e) {}
            }
        }, 2);

    }, s.fade ? 3 : 1);
}

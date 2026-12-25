import { system, EquipmentSlot } from "@minecraft/server";
import { CFG } from "./config";
import { mv } from "../util";

/** (upgrade 12 Nov) small helpers shared by the upgrade modules */

/** run fn, never throw into the game loop; logs each label once */
const warned = new Set();
export function safe(label, fn) {
    try {
        return fn();
    } catch (err) {
        if (!warned.has(label)) {
            warned.add(label);
            console.warn(`[EpicFight upgrade] ${label}: ${err}\n${err?.stack ?? ""}`);
        }
        return undefined;
    }
}

export const now = () => system.currentTick;

/** typeId of the main-hand item ("" = empty / unknown) */
export function heldId(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
    } catch {
        return "";
    }
}

export function isWeapon(typeId) {
    return Object.prototype.hasOwnProperty.call(CFG.WEAPON_COLOR, typeId);
}

/** Molang map { cr, cg, cb } of a weapon — built once per weapon and reused */
const colorMaps = new Map();
export function colorVars(typeId) {
    let m = colorMaps.get(typeId);
    if (m === undefined) {
        const c = CFG.WEAPON_COLOR[typeId] ?? CFG.DEFAULT_COLOR;
        m = mv({ cr: c[0], cg: c[1], cb: c[2] }) ?? null;
        colorMaps.set(typeId, m);
    }
    return m ?? undefined;
}

export function command(player, cmd) {
    try { player.runCommand(cmd); } catch { }
}

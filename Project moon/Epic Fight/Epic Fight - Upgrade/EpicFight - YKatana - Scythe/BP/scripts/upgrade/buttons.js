import { world, system, ItemStack, ItemLockMode, EquipmentSlot } from "@minecraft/server";
import { BTN } from "./config_buttons";
import { CFG } from "./config";
import { hooks } from "./hooks";
import { isWeapon } from "./common";
import { isUltimate } from "./logic";
import { isFull } from "./gauge";
import { cooldownLeft, say } from "../core";

/**
 * (R2-P, 13 Nov) ON-SCREEN BUTTONS — hotbar slots 6-9 act as skill 1 / skill 2 / ultimate / dodge buttons.
 * Config + the weapon -> skill table: config_buttons.js.   Self-registering (index.js only imports this file).
 *
 * TOKENS  While a player has an Epic Fight weapon in the hotbar (and buttons are on) a token item sits in each
 *   button slot that is EMPTY. A slot holding a player item is left alone (that button is simply missing); a
 *   token is never put under the selected slot. Tokens are locked in their slot + kept on death; any token found
 *   elsewhere (other slot, inventory, offhand) or not wanted any more is removed. Player items are never moved,
 *   replaced or deleted: every write first re-reads the slot and only touches an empty slot or one of our tokens.
 * PRESS   Selecting a button slot = press. The selection is set back at once to the slot selected before ("home");
 *   only if that slot holds an Epic Fight weapon the action fires in the same tick:
 *     skill  -> tag mbc_<id> (same signal as BP/animation_controllers/mb_input.ac.json) -> core.cast()
 *     dodge  -> hooks.requestDodge?.(player)   (upgrade/dodge.js; missing = nothing happens)
 *   Detection: world.afterEvents.playerHotbarSelectedSlotChange when it exists (sees every single step), plus a
 *   per-tick poll of player.selectedSlotIndex as the fallback.
 * WHEEL   A one-step move onto a button from mouse wheel / gamepad bumpers is not a press: the selection jumps
 *   over the buttons (config ADJACENT / WRAP_ADJACENT / SETTLE).
 * NUMBER  Token stack count = cooldown seconds left of the weapon in hand (1 = ready, no number). The ultimate
 *   token turns into the glowing mbu:btn_ult_ready while the energy gauge is full.
 * COST    per tick and player: one property read. Hotbar scan every 10 ticks, whole inventory every 40,
 *   numbers every 5 (a slot is rewritten only when its number / look changes).
 */

const KINDS = ["s1", "s2", "ult", "dodge"];
const SKILL_INDEX = { s1: 0, s2: 1, ult: 2 };
const G = CFG.GAUGE;

/** token typeId -> button kind */
const TOKEN_KIND = new Map();
/** hotbar slot -> button kind */
const SLOT_KIND = new Array(9).fill(undefined);
for (const kind of KINDS) {
    const slot = BTN.SLOT[kind];
    if (!BTN.ITEM[kind] || !(slot >= 0 && slot < 9) || SLOT_KIND[slot] !== undefined) continue;   // bad config: no such button
    TOKEN_KIND.set(BTN.ITEM[kind], kind);
    SLOT_KIND[slot] = kind;
}
if (BTN.ULT_READY_ITEM) TOKEN_KIND.set(BTN.ULT_READY_ITEM, "ult");

/** weapon typeId -> [ { id, tags } | undefined ] x 3 */
const SKILL_TABLE = new Map();
for (const [weapon, list] of Object.entries(BTN.SKILLS)) {
    SKILL_TABLE.set(weapon, [0, 1, 2].map((i) => {
        const e = list?.[i];
        if (!e) return undefined;
        if (typeof e === "string") return { id: e, tags: [e] };
        return { id: e.id, tags: e.tags?.length ? [...e.tags] : [e.id] };
    }));
}

export const isToken = (typeId) => TOKEN_KIND.has(typeId);
/** the skill a button casts for a weapon: { id, tags } | undefined */
export function skillOf(weaponId, kind) {
    return SKILL_TABLE.get(weaponId)?.[SKILL_INDEX[kind]];
}

// ------------------------------------------------------------------ small helpers
const warned = new Set();
function warnOnce(label, err) {
    if (warned.has(label)) return;
    warned.add(label);
    console.warn(`[EpicFight upgrade] buttons ${label}: ${err}\n${err?.stack ?? ""}`);
}

function container(player) {
    try { return player.getComponent("minecraft:inventory")?.container; } catch { return undefined; }
}

/** selected hotbar slot, -1 = unknown */
function selected(player) {
    let s;
    try { s = player.selectedSlotIndex; } catch { return -1; }
    return typeof s === "number" && s >= 0 && s < 9 ? s : -1;
}

/** token stacks: one template per item (locked in slot, kept on death, lore), cloned for every write */
const templates = new Map();
let broken = false;                 // the token items are not registered (BP/items/upgrade missing) -> module off
function makeStack(typeId, amount) {
    let tpl = templates.get(typeId);
    if (tpl === undefined) {
        tpl = new ItemStack(typeId, 1);
        try { tpl.lockMode = ItemLockMode.slot; } catch { }
        try { tpl.keepOnDeath = true; } catch { }
        const kind = TOKEN_KIND.get(typeId);
        const n = String((BTN.SLOT[kind] ?? 0) + 1);
        const lore = [...(BTN.LORE?.[kind] ?? []), ...(BTN.LORE_TAIL ?? [])].map((l) => l.replace("%s", n));
        try { if (lore.length) tpl.setLore(lore); } catch { }
        templates.set(typeId, tpl);
    }
    const it = tpl.clone();
    it.amount = Math.min(BTN.MAX_AMOUNT, Math.max(1, amount));
    return it;
}

/** write a token into a slot — the caller has just checked the slot is empty or holds one of our tokens */
function place(inv, slot, typeId, amount) {
    if (broken) return false;
    try {
        inv.setItem(slot, makeStack(typeId, amount));
        return true;
    } catch (err) {
        if (!templates.has(typeId)) { broken = true; warnOnce("token item missing — buttons disabled", err); }
        else warnOnce("setItem", err);
        return false;
    }
}

function clearSlot(inv, slot) {
    try { inv.setItem(slot, undefined); } catch (err) { warnOnce("clear", err); }
}

function amountOf(seconds) {
    if (!(seconds > 0)) return 1;
    return Math.min(BTN.MAX_AMOUNT, Math.max(2, Math.ceil(seconds)));     // >= 2: a number is visible for the whole cooldown
}

function gameModeAllowed(player) {
    let m;
    try { m = player.getGameMode?.(); } catch { return true; }
    return typeof m !== "string" || !BTN.OFF_IN_GAMEMODES.includes(m.toLowerCase());
}

function inputMode(player) {
    let m;
    try { m = player.inputInfo?.lastInputModeUsed; } catch { }
    return typeof m === "string" ? m : "default";
}

// ------------------------------------------------------------------ per-player state
const state = new Map();
let seq = 0;

function readPref(player) {
    let v;
    try { v = player.getDynamicProperty(BTN.PROPERTY); } catch { }
    return typeof v === "boolean" ? v : !!BTN.DEFAULT_ON;
}

function get(player, t) {
    let st = state.get(player.id);
    if (!st) {
        st = {
            on: readPref(player),
            tok: new Array(9).fill(undefined),      // slot -> kind of OUR token sitting there
            hot: new Array(9).fill(""),             // slot -> typeId at the last scan
            count: 0,                               // tokens in the hotbar
            home: -1,                               // last selected slot that is not a button
            last: -1,                               // selection seen by the last poll (-1 = not looked yet)
            wait: 0,
            weaponSlot: -1, weaponId: "",           // the weapon the numbers are shown for
            amt: {}, type: {},                      // kind -> amount / typeId currently in the slot
            nextScan: t + (seq++ % Math.max(1, BTN.SCAN_EVERY)), nextStray: t, nextAmt: t,
            lastPress: -1e9, settleUntil: -1, skipDir: 0, dodgeUntil: -1,
        };
        state.set(player.id, st);
    }
    return st;
}

export function buttonsOn(player) {
    return get(player, system.currentTick).on;
}

/** per-player switch (also used by /scriptevent mbu:buttons) */
export function setButtons(player, on) {
    const t = system.currentTick;
    const st = get(player, t);
    st.on = !!on;
    try { player.setDynamicProperty(BTN.PROPERTY, st.on); } catch { }
    reconcile(player, st, t, true);
    st.nextScan = t + BTN.SCAN_EVERY;
    st.nextStray = t + BTN.STRAY_EVERY;
    return st.on;
}

// ------------------------------------------------------------------ tokens in / out
function firstFreeSlot(st) {
    for (let i = 0; i < 9; i++) if (st.tok[i] === undefined) return i;
    return 0;
}

/** where a press goes back to when "home" is unknown */
function fallbackHome(st) {
    const w = st.weaponSlot;
    if (w >= 0 && st.tok[w] === undefined) return w;
    return firstFreeSlot(st);
}

/** which weapon the numbers belong to: the one in hand, else the last one used, else the first in the hotbar */
function pickWeapon(st, sel) {
    const hot = st.hot;
    for (const s of [sel, st.home, st.weaponSlot]) {
        if (s >= 0 && s < 9 && isWeapon(hot[s])) { st.weaponSlot = s; st.weaponId = hot[s]; return; }
    }
    for (let i = 0; i < 9; i++) {
        if (isWeapon(hot[i])) { st.weaponSlot = i; st.weaponId = hot[i]; return; }
    }
    st.weaponSlot = -1;
    st.weaponId = "";
}

/**
 * hand out / take back tokens (every SCAN_EVERY ticks). full = also sweep the rest of the inventory + offhand.
 * Reads the 9 hotbar slots once; writes only to slots that are empty or hold one of our tokens.
 */
function reconcile(player, st, t, full) {
    const inv = container(player);
    let size = 0;
    try { size = inv?.size; } catch { }
    if (!inv || typeof size !== "number" || size < 9) return;
    const sel = selected(player);
    const hot = st.hot;
    const amounts = [];
    const need = { s1: false, s2: false, ult: false, dodge: false };
    let weapons = 0;
    for (let i = 0; i < 9; i++) {
        let it;
        try { it = inv.getItem(i); } catch { }
        const id = it?.typeId ?? "";
        hot[i] = id;
        amounts[i] = it?.amount ?? 0;
        if (!id || !isWeapon(id)) continue;
        weapons++;
        const sk = SKILL_TABLE.get(id);
        if (sk?.[0]) need.s1 = true;
        if (sk?.[1]) need.s2 = true;
        if (sk?.[2]) need.ult = true;
    }
    need.dodge = !!BTN.DODGE_BUTTON && !!CFG.DODGE?.ENABLED;
    const want = !!BTN.ENABLED && st.on && weapons > 0 && !broken && gameModeAllowed(player);

    let count = 0;
    for (let i = 0; i < 9; i++) {
        const kind = SLOT_KIND[i];
        const here = hot[i] ? TOKEN_KIND.get(hot[i]) : undefined;      // kind of the token in this slot, if any
        const should = want && kind !== undefined && (need[kind] || !BTN.HIDE_UNUSED);
        if (here !== undefined) {
            if (should && here === kind) {                              // already in place
                st.tok[i] = kind;
                st.amt[kind] = amounts[i];
                st.type[kind] = hot[i];
                count++;
                continue;
            }
            clearSlot(inv, i);                                          // stray / duplicate / not wanted any more
            hot[i] = "";
        }
        st.tok[i] = undefined;
        // empty slot only, and never under the cursor (the selection would sit on a button without a press)
        if (should && hot[i] === "" && i !== sel && place(inv, i, BTN.ITEM[kind], 1)) {
            st.tok[i] = kind;
            st.amt[kind] = 1;
            st.type[kind] = BTN.ITEM[kind];
            hot[i] = BTN.ITEM[kind];
            count++;
        }
    }
    if (count === 0) { st.last = -1; st.home = -1; st.wait = 0; }       // poll is off; start fresh next time
    else if (st.count === 0) st.nextAmt = t;                            // buttons just appeared: numbers at once
    st.count = count;
    pickWeapon(st, sel);

    if (!full) return;
    for (let i = 9; i < size; i++) {
        let it;
        try { it = inv.getItem(i); } catch { continue; }
        if (it && TOKEN_KIND.has(it.typeId)) clearSlot(inv, i);
    }
    try {
        const eq = player.getComponent("minecraft:equippable");
        const off = eq?.getEquipment(EquipmentSlot.Offhand);
        if (off && TOKEN_KIND.has(off.typeId)) eq.setEquipment(EquipmentSlot.Offhand, undefined);
    } catch { }
}

// ------------------------------------------------------------------ cooldown numbers
function dodgeLeftTicks(player, st, t) {
    let left;
    try { left = hooks.dodgeCooldownLeft?.(player); } catch { }       // optional (ticks); else our own press timer
    return typeof left === "number" ? left : Math.max(0, st.dodgeUntil - t);
}

function refresh(player, st, t) {
    pickWeapon(st, st.last);
    let inv;
    for (let slot = 0; slot < 9; slot++) {
        const kind = st.tok[slot];
        if (kind === undefined) continue;
        let amount = 1;
        let type = BTN.ITEM[kind];
        if (kind === "dodge") {
            amount = amountOf(dodgeLeftTicks(player, st, t) / 20);
        } else {
            const sk = skillOf(st.weaponId, kind);
            if (sk) {
                amount = amountOf(cooldownLeft(player, sk.id));
                if (kind === "ult" && BTN.ULT_READY_ITEM && G.ENABLED && G.MODE !== "display" &&
                    isUltimate(sk.id, undefined, G) && isFull(player)) {
                    type = BTN.ULT_READY_ITEM;
                    if (G.MODE === "bypass") amount = 1;                // castable right now whatever the cooldown says
                }
            }
        }
        if (amount === st.amt[kind] && type === st.type[kind]) continue;
        inv ??= container(player);
        if (!inv) return;
        let cur;
        try { cur = inv.getItem(slot); } catch { continue; }
        if (!cur || !TOKEN_KIND.has(cur.typeId)) { st.nextScan = t; continue; }   // token gone: the scan decides, never overwrite
        if (place(inv, slot, type, amount)) {
            st.amt[kind] = amount;
            st.type[kind] = type;
            st.hot[slot] = type;
        }
    }
}

// ------------------------------------------------------------------ press
function select(player, st, slot) {
    try {
        player.selectedSlotIndex = slot;
        st.last = slot;
    } catch (err) { warnOnce("selectedSlotIndex", err); }
}

function fire(player, st, kind, weaponId, t) {
    if (kind === "dodge") {
        let ok = false;
        try { ok = !!hooks.requestDodge?.(player); } catch (err) { warnOnce("requestDodge", err); }
        if (ok) st.dodgeUntil = t + (CFG.DODGE?.COOLDOWN ?? 0);
        return;
    }
    const sk = skillOf(weaponId, kind);
    if (!sk) {
        if (BTN.NO_SKILL_TEXT) { try { say(player, BTN.NO_SKILL_TEXT, 1); } catch { } }
        return;
    }
    // same signal as mb_input.ac.json: core.js picks the tag(s) up on its next tick and runs the normal cast()
    for (const tag of sk.tags) {
        try { player.addTag(`mbc_${tag}`); } catch { }
    }
}

/** the selection landed on a button slot (from = slot before, as far as known) */
function onSelect(player, st, from, to, t) {
    const kind = st.tok[to];
    if (kind === undefined) return;
    let home = st.home;
    if (!(home >= 0 && home < 9) || st.tok[home] !== undefined) home = fallbackHome(st);

    // mouse wheel / bumpers: one step onto a button = scrolling -> jump over the buttons, fire nothing
    const mode = inputMode(player);
    if ((BTN.ADJACENT[mode] ?? BTN.ADJACENT.default) === "skip") {
        let dir = 0;
        if (t <= st.settleUntil) dir = st.skipDir;
        else if (typeof from === "number" && from >= 0) {
            const d = to - from;
            if (d === 1 || d === -1) dir = d;
            else if ((d === 8 || d === -8) && BTN.WRAP_ADJACENT?.[mode]) dir = d > 0 ? -1 : 1;
        }
        if (dir !== 0) {
            let target = to;
            for (let i = 0; i < 9; i++) {
                target = (target + dir + 9) % 9;
                if (st.tok[target] === undefined) break;
            }
            select(player, st, target);
            st.home = target;
            st.skipDir = dir;
            st.settleUntil = t + BTN.SETTLE;
            return;
        }
    }

    // press: back to the weapon first, then the action (same tick)
    select(player, st, home);
    st.home = home;
    if (t - st.lastPress < BTN.PRESS_GAP) return;
    let weaponId = "";
    try { weaponId = container(player)?.getItem(home)?.typeId ?? ""; } catch { }
    if (!isWeapon(weaponId)) return;                                   // was not holding an Epic Fight weapon: bounce only
    st.lastPress = t;
    st.weaponSlot = home;
    st.weaponId = weaponId;
    fire(player, st, kind, weaponId, t);
    st.nextAmt = Math.min(st.nextAmt, t + 2);                           // show the new cooldown quickly
}

let hasEvent = false;

/** every tick while the player has buttons: one property read */
function poll(player, st, t) {
    const cur = selected(player);
    if (cur < 0) return;
    if (st.last < 0) {                                                  // first look: never a press
        st.last = cur;
        if (st.tok[cur] === undefined) { st.home = cur; return; }
        const home = fallbackHome(st);
        select(player, st, home);
        st.home = home;
        return;
    }
    if (st.tok[cur] === undefined) {                                    // normal slot
        st.home = cur;
        st.last = cur;
        st.wait = 0;
        return;
    }
    if (cur === st.last) {                                              // resting on a button (a set failed): move off, no fire
        const home = fallbackHome(st);
        select(player, st, home);
        st.home = home;
        return;
    }
    if (hasEvent && st.wait < BTN.EVENT_WAIT) { st.wait++; return; }    // give the after-event its chance (it knows every step)
    st.wait = 0;
    onSelect(player, st, st.last, cur, t);
}

function onSlotEvent(e) {
    const player = e?.player;
    const st = player ? state.get(player.id) : undefined;
    if (!st || st.count === 0 || st.last < 0) return;
    const to = e.newSlotSelected;
    if (typeof to !== "number" || to < 0 || to > 8) return;
    if (st.tok[to] === undefined) { st.home = to; return; }
    if (selected(player) !== to) return;                                // already bounced / moved on
    st.wait = 0;
    onSelect(player, st, e.previousSlotSelected, to, system.currentTick);
}

// ------------------------------------------------------------------ loop + events
function tickPlayer(player, t) {
    const st = get(player, t);
    if (st.count > 0) poll(player, st, t);
    if (t >= st.nextScan) {
        const full = t >= st.nextStray;
        reconcile(player, st, t, full);
        st.nextScan = t + BTN.SCAN_EVERY;
        if (full) st.nextStray = t + BTN.STRAY_EVERY;
    }
    if (st.count > 0 && t >= st.nextAmt) {
        st.nextAmt = t + BTN.AMOUNT_EVERY;
        refresh(player, st, t);
    }
}

system.runInterval(() => {
    const t = system.currentTick;
    let players;
    try { players = world.getPlayers(); } catch { return; }
    for (const player of players) {
        try {
            if (player.isValid) tickPlayer(player, t);
        } catch (err) { warnOnce("tick", err); }
    }
}, 1);

function subscribe(label, fn) {
    try { fn(); return true; } catch (err) { warnOnce(label, err); return false; }
}

// every step of the hotbar selection (exists since @minecraft/server 2.1; missing = the poll does everything)
hasEvent = subscribe("sub playerHotbarSelectedSlotChange", () => {
    const ev = world.afterEvents.playerHotbarSelectedSlotChange;
    if (!ev) throw new Error("not in this API version");
    ev.subscribe((e) => { try { onSlotEvent(e); } catch (err) { warnOnce("slot event", err); } });
});

subscribe("sub playerSpawn", () => world.afterEvents.playerSpawn.subscribe((e) => {
    const st = e?.player ? state.get(e.player.id) : undefined;
    if (st) { st.nextScan = 0; st.nextStray = 0; }
}));

subscribe("sub playerLeave", () => world.afterEvents.playerLeave.subscribe((e) => state.delete(e.playerId)));

// /scriptevent mbu:buttons on | off | toggle   (from a player: that player / from console or command block: everyone)
subscribe("sub scriptEventReceive", () => system.afterEvents.scriptEventReceive.subscribe((e) => {
    try {
        if (e.id !== BTN.SCRIPT_EVENT) return;
        const msg = String(e.message ?? "").trim().toLowerCase();
        const src = e.sourceEntity;
        const targets = src?.typeId === "minecraft:player" ? [src] : world.getPlayers();
        for (const p of targets) {
            let on;
            if (msg === "on" || msg === "1" || msg === "true") on = true;
            else if (msg === "off" || msg === "0" || msg === "false") on = false;
            else if (msg === "" || msg === "toggle") on = !buttonsOn(p);
            else { try { p.sendMessage(BTN.MSG_HELP); } catch { } continue; }
            setButtons(p, on);
            try { p.sendMessage(on ? BTN.MSG_ON : BTN.MSG_OFF); } catch { }
        }
    } catch (err) { warnOnce("scriptevent", err); }
}, { namespaces: [BTN.SCRIPT_EVENT.split(":")[0]] }));

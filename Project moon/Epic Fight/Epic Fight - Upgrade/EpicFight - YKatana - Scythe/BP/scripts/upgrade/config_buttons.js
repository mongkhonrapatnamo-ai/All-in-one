/**
 * (R2-P, 13 Nov) ON-SCREEN BUTTONS — every tunable of upgrade/buttons.js.
 *
 * Bedrock cannot add HUD buttons that reach scripts, so four HOTBAR SLOTS act as buttons:
 *   touch = tap the slot / PC = press its number key.  Slot 6 = skill 1, 7 = skill 2, 8 = ultimate, 9 = dodge.
 * Each button is a token item (BP/items/upgrade/btn_*.json) the script keeps in an EMPTY hotbar slot while the
 * player has an Epic Fight weapon in the hotbar. Selecting the slot = press: the selection jumps straight back to
 * the weapon and the action fires. The stack count on the token = cooldown seconds left (no number = ready).
 * Player switch:  /scriptevent mbu:buttons on | off | toggle        (saved per player)
 * Times are in TICKS (20 = 1 s).
 */
export const BTN = {
    /** master switch (false = no buttons for anyone; tokens already handed out are taken back) */
    ENABLED: true,
    /** default for players who never used the command */
    DEFAULT_ON: true,
    PROPERTY: "mbu:buttons",            // dynamic property on the player (boolean)
    SCRIPT_EVENT: "mbu:buttons",        // /scriptevent mbu:buttons on|off|toggle

    /** button -> hotbar slot index (0-8 = slot 1-9). One slot per button, never two buttons on one slot. */
    SLOT: { s1: 5, s2: 6, ult: 7, dodge: 8 },
    /** button -> token item */
    ITEM: { s1: "mbu:btn_s1", s2: "mbu:btn_s2", ult: "mbu:btn_ult", dodge: "mbu:btn_dodge" },
    /** glowing ultimate token shown while the energy gauge is full (GAUGE.MODE "bypass" / "require") */
    ULT_READY_ITEM: "mbu:btn_ult_ready",
    /** false = no dodge button (the sprint + tap-sneak dodge keeps working) */
    DODGE_BUTTON: true,
    /** true = a button is only handed out when some weapon in the hotbar can use it
     *  (bow: no ultimate / lance, shirokane, reigirisu: no skills -> dodge button only) */
    HIDE_UNUSED: true,

    /**
     * weapon -> [skill 1, skill 2, skill 3 (ultimate)] = the ids given to defineSkill() in BP/scripts/skills/*.js,
     * in the order of the old inputs in BP/animation_controllers/mb_input.ac.json:
     *   Sneak+Click -> mbc_<id1>   Sneak+Hold -> mbc_<id2>   Sneak+Jump -> mbc_<id3>   (bow: Sneak+Click / Sneak+Jump)
     * A press adds the tag "mbc_<id>" exactly like the animation controller does, so core.cast() runs as usual
     * (cooldown, gauge gate, canCast, lore banner). tools/upgrade_test_buttons.js checks this table against
     * mb_input.ac.json, lore.js and the registered skills.
     * A combo-style skill (defineSkill(..., { combo: ["a", "b"] })) would be written { id: "x1", tags: ["a", "b"] }
     * -> both tags are added in the same tick. No skill of this pack uses combo today.
     */
    SKILLS: {
        "mb:axe": ["axe1", "axe2", "axe3"],
        "mb:dagger": ["dagger1", "dagger2", "dagger3"],
        "mb:onimaru_kunitsuna": ["katana1", "katana2", "katana3"],
        "mb:dark_spear": ["spear1", "spear2", "spear3"],
        "mb:yume_katana": ["ykatana1", "ykatana2", "ykatana3"],
        "mb:guitasyckle": ["guitar1", "guitar2", "guitar3"],
        "mb:gothic_sword": ["gothic1", "gothic2", "gothic3"],
        "mb:aegis_shield": ["shield1", "shield2", "shield3"],
        "mb:bow": ["bow1", "bow2"],
        "mb:lance": [],
        "mb:yume_shirokane": [],
        "mb:reigirisu": [],
    },

    // ------------------------------------------------------------------ timing / load
    SCAN_EVERY: 10,                     // hotbar check (hand out / take back tokens) per player
    STRAY_EVERY: 40,                    // whole inventory + offhand check for stray tokens per player
    AMOUNT_EVERY: 5,                    // cooldown number refresh (the slot is only rewritten when the number changes)
    MAX_AMOUNT: 64,                     // = minecraft:max_stack_size of the token items
    PRESS_GAP: 2,                       // per player: ignore a second press within N ticks
    /** the after-event playerHotbarSelectedSlotChange reports every single step; the per-tick poll waits this many
     *  ticks for it before acting on its own (0 = poll acts at once; used automatically when the event is missing) */
    EVENT_WAIT: 1,

    // ------------------------------------------------------------------ mouse wheel / gamepad bumpers
    /**
     * What a ONE-STEP move onto a button means, per input device (player.inputInfo.lastInputModeUsed):
     *   "press" fire the button (touch: there is no wheel, a tap on the neighbour slot is a real press)
     *   "skip"  treat it as scrolling: jump over the buttons to the next normal slot, fire nothing
     * With "skip" a number key right next to the selected slot is read as the wheel -> on PC keep the weapon in
     * slot 1-4 (not 5). Jumps of two or more slots always press.
     */
    ADJACENT: { Touch: "press", KeyboardAndMouse: "skip", Gamepad: "skip", MotionController: "press", default: "press" },
    /** is slot 1 <-> slot 9 (wrap-around) also "one step"?  PC: no — weapon in slot 1 + key 9 must dodge
     *  (cost: wheel-UP from slot 1 dodges instead of wrapping). Gamepad bumpers can only step, so yes. */
    WRAP_ADJACENT: { KeyboardAndMouse: false, Gamepad: true },
    /** after a skip: for N ticks every landing on a button keeps skipping the same way (the client was still
     *  scrolling from its old position while the correction travelled) */
    SETTLE: 6,

    /** game modes (lower case) that never get buttons */
    OFF_IN_GAMEMODES: ["spectator"],

    // ------------------------------------------------------------------ texts
    /** banner (action bar, through core.say) when the weapon has no such skill — "" = silent */
    NO_SKILL_TEXT: "§8- ไม่มีสกิลนี้ (no skill) -",
    MSG_ON: "§a[Epic Fight] ปุ่มสกิลบนแถบไอเท็ม: เปิด §7(skill buttons ON) — ช่อง 6-9 / slots 6-9",
    MSG_OFF: "§c[Epic Fight] ปุ่มสกิลบนแถบไอเท็ม: ปิด §7(skill buttons OFF) — /scriptevent mbu:buttons on",
    MSG_HELP: "§7[Epic Fight] /scriptevent mbu:buttons on | off | toggle",
    /** item lore, %s = slot number (1-9). Keep every line <= 50 characters. */
    LORE: {
        s1: ["§7แตะช่องนี้ / กดเลข %s = สกิล 1", "§8Tap this slot / press key %s = Skill 1"],
        s2: ["§7แตะช่องนี้ / กดเลข %s = สกิล 2", "§8Tap this slot / press key %s = Skill 2"],
        ult: ["§7แตะช่องนี้ / กดเลข %s = อัลติ", "§8Tap this slot / press key %s = Ultimate", "§6เรืองแสง = เกจเต็ม (gauge full)"],
        dodge: ["§7แตะช่องนี้ / กดเลข %s = หลบ", "§8Tap this slot / press key %s = Dodge"],
    },
    LORE_TAIL: ["§8เลขบนช่อง = คูลดาวน์ วินาที (cooldown s)", "§8ปิดปุ่ม: /scriptevent mbu:buttons off"],
};

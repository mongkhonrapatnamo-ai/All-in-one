# -*- coding: utf-8 -*-
"""
R2_P_rp_patch.py — (R2-P, 13 Nov 2026) PROPOSED resource-pack fix for the hotbar-button flicker. NOT applied by R2-P.

While a button token (mbu:btn_*) is the selected hotbar item (a few client frames per press, until the server's
"select the weapon again" arrives) the player's pre_animation sees "not holding an Epic Fight weapon":
v.mb_hold_* drop to 0, v.mb_global rises, the stance fades towards the generic-item set, v.mb_wkind changes
(= running attack combo is cancelled) and the mb_fx swing states switch off.

The patch adds a HOLD-GRACE to RP/entity/core/player.entity.json (pre_animation, text edit — the file has comments):
    v.mb_btn_raw = token in the main hand
    v.mb_btn     = v.mb_btn_raw for at most GRACE seconds (so a token that somehow stays in hand does not freeze the pose)
    every  v.mb_hold_X = q.is_item_name_any(...)        becomes   v.mb_hold_X = v.mb_btn ? (v.mb_hold_X ?? 0.0) : q.is_item_name_any(...)
    and    v.mb_has_item = ... != ''                    becomes   v.mb_has_item = v.mb_btn ? (v.mb_has_item ?? 0.0) : (... != '')
-> while a token is in hand all "what am I holding" flags keep their last value; with no token in hand every
   expression evaluates exactly as before.

  python -X utf8 _notes/R2_P_rp_patch.py                 dry run: says what would change
  python -X utf8 _notes/R2_P_rp_patch.py --out <file>    write the patched text somewhere else (used by the simulation)
  python -X utf8 _notes/R2_P_rp_patch.py --apply         back up to _backup/R2_P_rp_<stamp>/ and patch the pack file
Idempotent (a patched file is left alone).
"""
import re
import shutil
import sys
import time
from pathlib import Path

U = Path(__file__).resolve().parent.parent
PACK = U / "EpicFight - YKatana - Scythe"
REL = Path("RP") / "entity" / "core" / "player.entity.json"
TOKENS = ["mbu:btn_s1", "mbu:btn_s2", "mbu:btn_ult", "mbu:btn_ult_ready", "mbu:btn_dodge"]
GRACE = 0.6
MARK = "v.mb_btn_raw"


def patch(text):
    if MARK in text:
        return text, ["already patched"]
    log = []
    nl = "\r\n" if "\r\n" in text else "\n"

    # 1. initialize: two new variables
    init_anchor = '"v.mb_skill = 0.0;",'
    if text.count(init_anchor) != 1:
        raise SystemExit(f"initialize anchor not unique: {init_anchor}")
    ind = re.search(r"^([ \t]*)" + re.escape(init_anchor), text, flags=re.M).group(1)
    text = text.replace(init_anchor, init_anchor + nl + ind + '"v.mb_btn = 0.0;",' + nl + ind + '"v.mb_btn_t = -100.0;",', 1)
    log.append("initialize: + v.mb_btn, v.mb_btn_t")

    # 2. pre_animation: the grace, right before the first hold flag
    first = re.search(r'^([ \t]*)"v\.mb_hold_sword = q\.is_item_name_any\(', text, flags=re.M)
    if not first:
        raise SystemExit("v.mb_hold_sword line not found")
    ind = first.group(1)
    names = ", ".join(f"'{t}'" for t in TOKENS)
    block = [
        "// (R2-P) hotbar skill buttons: while a button token is in hand (a few frames per press) keep the last \"holding\" flags",
        f'"v.mb_btn_raw = q.is_item_name_any(\'slot.weapon.mainhand\', 0, {names});",',
        '"v.mb_btn_t = v.mb_btn_raw ? v.mb_btn_t : q.life_time;",',
        f'"v.mb_btn = v.mb_btn_raw && (q.life_time - v.mb_btn_t) < {GRACE};",',
    ]
    text = text[:first.start()] + "".join(ind + b + nl for b in block) + text[first.start():]
    log.append("pre_animation: + v.mb_btn_raw / v.mb_btn_t / v.mb_btn")

    # 3. latch every main-hand hold flag
    pat = re.compile(r'"v\.(mb_hold_\w+) = (q\.is_item_name_any\(\'slot\.weapon\.mainhand\', 0, [^;]*?\));"')
    text, n = pat.subn(lambda m: f'"v.{m.group(1)} = v.mb_btn ? (v.{m.group(1)} ?? 0.0) : {m.group(2)};"', text)
    log.append(f"pre_animation: {n} v.mb_hold_* lines latched")
    if n < 12:
        raise SystemExit(f"expected >= 12 v.mb_hold_* lines, found {n}")
    old = "\"v.mb_has_item = query.get_equipped_item_name(0, 1) != '';\""
    if text.count(old) != 1:
        raise SystemExit("v.mb_has_item line not found")
    text = text.replace(old, "\"v.mb_has_item = v.mb_btn ? (v.mb_has_item ?? 0.0) : (query.get_equipped_item_name(0, 1) != '');\"", 1)
    log.append("pre_animation: v.mb_has_item latched")
    return text, log


def main(argv):
    src = PACK / REL
    text = src.read_text(encoding="utf-8")
    new, log = patch(text)
    for line in log:
        print("  ", line)
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(new, encoding="utf-8", newline="")
        print("written:", out)
        return 0
    if "--apply" in argv:
        if new == text:
            print("nothing to do")
            return 0
        bak = U / "_backup" / ("R2_P_rp_" + time.strftime("%Y%m%d-%H%M")) / PACK.name / REL
        bak.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, bak)
        src.write_text(new, encoding="utf-8", newline="")
        print("backup:", bak)
        print("patched:", src)
        return 0
    print("dry run — nothing written (use --apply)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

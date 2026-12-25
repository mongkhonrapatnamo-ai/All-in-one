#!/usr/bin/env python3
"""upgrade_blend.py [pack_dir] [--dry] [--revert]

Sets `blend_transition` on every state of the animation controllers
(RP/animation_controllers/mb_player_body, mb_arm_layer, mb_leg_layer) by state
category. Textual edit only (comments / formatting kept); transitions, state
names, animation lists and Molang are never touched. mb_fx / mb_root skipped.

Re-runnable (idempotent). First real run stores the original files in
<U>/_backup/upgrade_blend_orig/ ; --revert restores from there.
blend_transition is the fade-IN time of the state that owns it.
"""
import os, re, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
U = os.path.dirname(HERE)
DEFAULT_PACK = os.path.join(U, "EpicFight - YKatana - Scythe")
FILES = ["mb_player_body", "mb_arm_layer", "mb_leg_layer"]

# (regex fullmatch on state name, value, category) - first match wins
RULES = {
    "mb_player_body": [
        (r"attack_\w+_end|attack_draw_end", 0.20, "attack recovery (End)"),
        (r"attack_\d+|attack_draw", 0.08, "attack entry (snappy)"),
        (r"skill", 0.08, "skill entry (snappy)"),
        (r"hurt_\d+", 0.06, "hurt in"),
        (r"stand|stand_drawn", 0.25, "idle (also hurt/attack-end out)"),
        (r"stand_draw|stand_sheathe", 0.10, "draw/sheathe"),
        (r"walk_start|walk_end|run_start|run_end", 0.20, "locomotion start/stop"),
        (r"walk|run", 0.25, "locomotion loop"),
        (r"crouch_in|crouch|crouch_walk|crouch_out", 0.25, "sneak"),
        (r"crouch_walk_start|crouch_walk_end", 0.20, "sneak start/stop"),
        (r"jump", 0.12, "jump/fall"),
        (r"swim\w*", 0.20, "swim"),
        (r"bow_draw|trident_hold|xbow_hold", 0.15, "hold-pose entry"),
        (r"trident_end|xbow_end", 0.20, "hold-pose end"),
        (r"mine", 0.10, "mine"),
        (r"ride_horse", 0.20, "ride"),
        (r"sleep", 0.25, "sleep"),
    ],
    "mb_arm_layer": [
        (r"off", 0.20, "layer release (fade arms out)"),
        (r"hold_bw|hold_ln", 0.15, "bow/lance hold"),
        (r"hold_\w+", 0.10, "shield block (snappy)"),
        (r"end_\w+|spyglass_end", 0.20, "hold end"),
        (r"spyglass|eat", 0.15, "spyglass/eat"),
    ],
    "mb_leg_layer": [
        (r"off|sit", 0.20, "sit layer"),
    ],
}
SKIP_STATES = {"init"}


def mask(t):
    """True for chars that are real code (not in strings/comments)."""
    n = len(t); code = [True] * n; i = 0; ins = False
    while i < n:
        c = t[i]
        if ins:
            code[i] = False
            if c == "\\":
                code[i + 1] = False; i += 1
            elif c == '"':
                ins = False
        elif c == '"':
            ins = True; code[i] = False
        elif t.startswith("//", i):
            while i < n and t[i] != "\n":
                code[i] = False; i += 1
            continue
        elif t.startswith("/*", i):
            j = t.index("*/", i) + 2
            for k in range(i, j): code[k] = False
            i = j; continue
        i += 1
    return code


def match_brace(t, code, i):
    d = 0
    while i < len(t):
        if code[i]:
            if t[i] == "{": d += 1
            elif t[i] == "}":
                d -= 1
                if d == 0: return i
        i += 1
    raise ValueError("unbalanced")


def members(t, code, a, b):
    """yield (key, key_start, val_start, val_end) for object members inside (a,b)."""
    i = a + 1
    while i < b:
        if not code[i] and t[i] == '"' and (i == 0 or code[i - 1] or True):
            # a string start: find its end
            j = i + 1
            while t[j] != '"':
                j += 2 if t[j] == "\\" else 1
            key = t[i + 1:j]
            k = j + 1
            while t[k] in " \t\r\n": k += 1
            if t[k] == ":" and code[k]:
                k += 1
                while k < b and (t[k] in " \t\r\n" or not code[k]): k += 1
                if t[k] == "{":
                    e = match_brace(t, code, k)
                    yield key, i, k, e
                    i = e + 1; continue
                else:  # scalar / array value: skip to , or end at depth 0
                    d = 0; e = k
                    while e < b:
                        if code[e]:
                            if t[e] in "[{": d += 1
                            elif t[e] in "]}": d -= 1
                            elif t[e] == "," and d == 0: break
                        e += 1
                    yield key, i, k, e
                    i = e; continue
            i = j + 1; continue
        if code[i] and t[i] == "{":
            i = match_brace(t, code, i)
        i += 1


def find_states(t, code):
    i = 0
    while True:
        i = t.find('"states"', i)
        if i < 0: return
        if not code[i] and i > 0:
            k = i + 8
            while t[k] in " \t\r\n": k += 1
            if t[k] == ":":
                k += 1
                while t[k] in " \t\r\n": k += 1
                e = match_brace(t, code, k)
                yield k, e
                i = e; continue
        i += 1


def rule_for(f, name):
    for rx, v, cat in RULES[f]:
        if re.fullmatch(rx, name): return v, cat
    return None, None


def process(f, text):
    code = mask(text)
    edits = []  # (pos, end, replacement)
    rows = []
    for sa, sb in find_states(text, code):
        for name, ks, vs, ve in members(text, code, sa, sb):
            if name in SKIP_STATES: continue
            new, cat = rule_for(f, name)
            if new is None:
                rows.append((name, None, None, "(no rule)")); continue
            old = None; bt = None
            for k2, ks2, vs2, ve2 in members(text, code, vs, ve):
                if k2 == "blend_transition":
                    bt = (vs2, ve2)
                    old = float(text[vs2:ve2].strip().rstrip(",").strip())
            fmt = ("%g" % new)
            if bt:
                if old != new:
                    s, e = bt
                    raw = text[s:e]
                    lead = len(raw) - len(raw.lstrip()); trail = len(raw.rstrip()) - len(raw.rstrip().rstrip(","))
                    edits.append((s, e, raw[:lead] + fmt + ("," if raw.rstrip().endswith(",") else "") + raw[len(raw.rstrip()):]))
            else:
                # insert before closing brace of the state
                p = ve - 1
                while p > vs and (text[p] in " \t\r\n" or not code[p]): p -= 1
                # indentation of the state's members
                m = re.search(r"\n([ \t]*)\S", text[vs:ve])
                ind = m.group(1) if m else "          "
                edits.append((p + 1, p + 1, ',\n%s"blend_transition": %s' % (ind, fmt)))
            rows.append((name, old, new, cat))
    for s, e, r in sorted(edits, reverse=True):
        text = text[:s] + r + text[e:]
    return text, rows


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv; rev = "--revert" in sys.argv
    pack = os.path.abspath(args[0]) if args else DEFAULT_PACK
    acd = os.path.join(pack, "RP", "animation_controllers")
    bak = os.path.join(os.path.dirname(pack), "_backup", "upgrade_blend_orig")
    if rev:
        for f in FILES:
            src = os.path.join(bak, f + ".ac.json")
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(acd, f + ".ac.json")); print("restored", f)
            else:
                print("no saved copy for", f)
        return
    tot = 0
    for f in FILES:
        p = os.path.join(acd, f + ".ac.json")
        raw = open(p, "rb").read()
        text = raw.decode("utf-8")
        new, rows = process(f, text)
        print("\n== %s" % f)
        print("%-22s %-7s %-7s %s" % ("state", "before", "after", "category"))
        for name, old, nv, cat in rows:
            mark = "" if old == nv else "  *"
            print("%-22s %-7s %-7s %s%s" % (name, "-" if old is None else old, "-" if nv is None else nv, cat, mark))
        ch = sum(1 for r in rows if r[2] is not None and r[1] != r[2]); tot += ch
        if new != text and not dry:
            os.makedirs(bak, exist_ok=True)
            b = os.path.join(bak, f + ".ac.json")
            if not os.path.exists(b): open(b, "wb").write(raw)
            open(p, "wb").write(new.encode("utf-8"))
    print("\n%d state(s) %s" % (tot, "would change (dry run)" if dry else "changed"))


if __name__ == "__main__":
    main()

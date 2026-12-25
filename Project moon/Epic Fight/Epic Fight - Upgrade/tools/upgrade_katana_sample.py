# -*- coding: utf-8 -*-
"""
upgrade_katana_sample.py - R2-T (12 Nov 2026): smooth + anticipation / follow-through SAMPLE for the katana
"Onimaru Kunitsuna" 3-hit normal combo (clips Normal-Attack-Sword-1/2/3 + Normal-Attack-Sword-End-1/2/3,
file RP/animations/katana/1-Nomal-Attack-EpicFight.animation.json).

  python tools/upgrade_katana_sample.py --dry                 # compute + print the per-clip table, write nothing
  python tools/upgrade_katana_sample.py --apply               # backup + write the FULL sample into the pack
                                                              # (+ refresh _samples/katana/full and /smooth_only)
  python tools/upgrade_katana_sample.py --apply --variant smooth_only   # milder: interpolation only, no new keys
  python tools/upgrade_katana_sample.py --revert              # restore the pristine original into the pack

Rules kept: every existing key time and every existing key value is untouched (only lerp_mode is added);
animation_length unchanged; max 2 new key times per clip; no new bones; no position keys on PHead.
"""
import argparse
import copy
import datetime
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------- tunables ----
WINDUP_BONES = ["PBody1", "PBody2", "PRightArm1", "PRightArm2", "PLeftArm1", "PLeftArm2"]  # get the extra coil / overshoot
WINDUP_MAX_DEG = 12.0      # anticipation: max rotation (largest axis) added to a bone, plan limit ~15
WINDUP_FRAC = 0.15         # ...and at most this fraction of the strike segment's rotation delta
OVERSHOOT_MAX_DEG = 8.0    # follow-through: max rotation past the strike pose (plan limit ~10)
OVERSHOOT_FRAC = 0.10      # ...and at most this fraction of the last strike segment's delta

# strike clip -> time of the new anticipation key (just after the existing key where the strike motion starts)
ANTICIPATION = {
    "Normal-Attack-Sword-1": 0.04,   # strike 0.0 -> 0.2
    "Normal-Attack-Sword-2": 0.44,   # strike 0.4 -> 0.8 (0.4 = peak wind-up pose)
    "Normal-Attack-Sword-3": 0.34,   # strike 0.3 -> 0.6 (0.3 = raised pose)
}
# recovery clip -> (time of the new follow-through key, strike clip whose last segment gives the momentum)
FOLLOW_THROUGH = {
    "Normal-Attack-Sword-End-1": (0.06, "Normal-Attack-Sword-1"),
    "Normal-Attack-Sword-End-2": (0.06, "Normal-Attack-Sword-2"),
    "Normal-Attack-Sword-End-3": (0.06, "Normal-Attack-Sword-3"),
}
CLIPS = ["Normal-Attack-Sword-1", "Normal-Attack-Sword-End-1", "Normal-Attack-Sword-2", "Normal-Attack-Sword-End-2",
         "Normal-Attack-Sword-3", "Normal-Attack-Sword-End-3"]

# smoothing: a channel (bone+rotation/position) becomes catmullrom only if the sampled spline stays inside the
# key range by no more than this (otherwise the whole channel stays linear)
ROT_OVERSHOOT_TOL = 9.0    # degrees beyond the min/max of the channel's key values
POS_OVERSHOOT_TOL = 0.6    # model units
MIN_CHANGE_ROT = 0.5       # skip channels where smoothing changes the curve by less than this (deg)
MIN_CHANGE_POS = 0.05
NEVER_SMOOTH = {("PRoot", "rotation")}          # spin / pre-post keys (atkcheck + yaw continuity) stay linear
NEVER_TOUCH = {("PHead", "position")}           # project rule: no position keys on PHead -> channel left as is
ELBOW_KNEE = {"PRightArm2", "PLeftArm2", "PRightLeg2", "PLeftLeg2"}   # x rotation must not change sign
# ---------------------------------------------------------------------------------

U = Path(__file__).resolve().parent.parent
PACK_REL = Path("EpicFight - YKatana - Scythe/RP/animations/katana/1-Nomal-Attack-EpicFight.animation.json")
PACK_FILE = U / PACK_REL
SAMPLES = U / "_samples" / "katana"
ORIG_FILE = SAMPLES / "original" / PACK_REL.name
PREFIX = "animation.player_Epic_Fight."


# ------------------------------------------------------------------ writer ----
def _sc(v):
    return json.dumps(v, ensure_ascii=False)


def dumps(obj, ind=0):
    """Blockbench style: tabs, number arrays on one line, keyframe objects (pre/post/lerp_mode) expanded."""
    t = "\t"
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        items = [f"{t * (ind + 1)}{_sc(k)}: {dumps(v, ind + 1)}" for k, v in obj.items()]
        return "{\n" + ",\n".join(items) + "\n" + t * ind + "}"
    if isinstance(obj, list):
        if all(not isinstance(x, (dict, list)) for x in obj):
            return "[" + ", ".join(_sc(x) for x in obj) + "]"
        return "[\n" + ",\n".join(f"{t * (ind + 1)}{dumps(x, ind + 1)}" for x in obj) + "\n" + t * ind + "]"
    return _sc(obj)


def num(x):
    x = round(float(x), 6)
    return int(x) if x == int(x) else x


# --------------------------------------------------------------- key model ----
class Key:
    __slots__ = ("t", "pre", "post", "lerp", "split")

    def __init__(self, t, pre, post, lerp=None, split=False):
        self.t, self.pre, self.post, self.lerp, self.split = t, pre, post, lerp, split


def parse_channel(ch):
    """dict-of-keyframes -> [Key] sorted; None when the channel is static (plain array)"""
    if not isinstance(ch, dict):
        return None
    keys = []
    for ts, v in ch.items():
        if isinstance(v, dict):
            post = [float(x) for x in v.get("post", v.get("pre"))]
            pre = [float(x) for x in v.get("pre", v.get("post"))]
            keys.append(Key(float(ts), pre, post, v.get("lerp_mode"), "pre" in v))
        else:
            val = [float(x) for x in v]
            keys.append(Key(float(ts), val, val))
    keys.sort(key=lambda k: k.t)
    return keys


def fmt_time(t):
    s = f"{t:.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def build_channel(keys, smooth, orig_ch):
    """[Key] -> JSON dict. Existing keys keep their original JSON entry byte-for-byte unless smoothing wraps them."""
    out = {}
    orig_by_t = {float(k): v for k, v in orig_ch.items()} if orig_ch else {}
    for k in keys:
        o = orig_by_t.get(k.t)
        if smooth:
            e = {}
            if k.split:
                e["pre"] = [num(x) for x in k.pre]
            e["post"] = [num(x) for x in k.post]
            e["lerp_mode"] = "catmullrom"
            out[fmt_time(k.t) if o is None else next(s for s in orig_ch if float(s) == k.t)] = e
        else:
            if o is not None:
                out[next(s for s in orig_ch if float(s) == k.t)] = o
            else:
                out[fmt_time(k.t)] = [num(x) for x in k.post]
    return out


def sample(keys, t, smooth):
    ts = [k.t for k in keys]
    if t <= ts[0]:
        return list(keys[0].pre if t < ts[0] else keys[0].post)
    if t >= ts[-1]:
        return list(keys[-1].post)
    i = max(j for j in range(len(ts)) if ts[j] <= t)
    a, b = keys[i].post, keys[i + 1].pre
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    if smooth:  # same spline as Blockbench / pose_preview.sample (uniform Catmull-Rom, ends duplicated)
        p0 = keys[i - 1].post if i > 0 else a
        p3 = keys[i + 2].pre if i + 2 < len(keys) else b
        return [0.5 * ((2 * a[k]) + (-p0[k] + b[k]) * u + (2 * p0[k] - 5 * a[k] + 4 * b[k] - p3[k]) * u * u
                       + (-p0[k] + 3 * a[k] - 3 * b[k] + p3[k]) * u ** 3) for k in range(3)]
    return [a[k] + (b[k] - a[k]) * u for k in range(3)]


def segment_dir(keys, t):
    """(next.pre - prev.post) of the segment that contains t"""
    i = max(j for j in range(len(keys)) if keys[j].t <= t)
    i = min(i, len(keys) - 2)
    return [keys[i + 1].pre[k] - keys[i].post[k] for k in range(3)]


def scaled(vec, frac, cap):
    v = [x * frac for x in vec]
    m = max(abs(x) for x in v)
    if m > cap:
        v = [x * cap / m for x in v]
    return v


def curve_stats(keys, smooth_flag, n_per_seg=24):
    """(overshoot beyond key range per channel max, max |spline - linear|, curve min/max per axis)"""
    lo = [min(min(k.pre[a], k.post[a]) for k in keys) for a in range(3)]
    hi = [max(max(k.pre[a], k.post[a]) for k in keys) for a in range(3)]
    over = diff = 0.0
    cmin, cmax = [1e9] * 3, [-1e9] * 3
    for i in range(len(keys) - 1):
        for s in range(n_per_seg + 1):
            t = keys[i].t + (keys[i + 1].t - keys[i].t) * s / n_per_seg
            c = sample(keys, t, smooth_flag)
            l = sample(keys, t, False)
            for a in range(3):
                over = max(over, c[a] - hi[a], lo[a] - c[a])
                diff = max(diff, abs(c[a] - l[a]))
                cmin[a], cmax[a] = min(cmin[a], c[a]), max(cmax[a], c[a])
    return over, diff, cmin, cmax


# -------------------------------------------------------------- the upgrade ----
def upgrade(orig, variant):
    """returns (new_json, report). variant: 'full' | 'smooth_only'"""
    new = copy.deepcopy(orig)
    report = {}
    anims = new["animations"]
    for clip in CLIPS:
        a = anims[PREFIX + clip]
        oa = orig["animations"][PREFIX + clip]
        rep = {"len": a["animation_length"], "orig_times": set(), "new_times": [], "smooth": [], "linear": [], "over": 0.0,
               "over_where": "", "clamped": []}
        chans = {}   # (bone, ch) -> [Key]
        for b, bd in a["bones"].items():
            for c, v in bd.items():
                ks = parse_channel(v)
                if ks:
                    chans[(b, c)] = ks
                    rep["orig_times"].update(k.t for k in ks)
        new_t = None
        if variant == "full":
            if clip in ANTICIPATION:
                new_t = ANTICIPATION[clip]
            elif clip in FOLLOW_THROUGH:
                new_t = FOLLOW_THROUGH[clip][0]
        if new_t is not None:
            rep["new_times"].append(new_t)
            for (b, c), ks in chans.items():
                if (b, c) in NEVER_TOUCH:
                    continue
                if any(abs(k.t - new_t) < 1e-9 for k in ks):
                    raise SystemExit(f"{clip}: key time {new_t} already exists on {b}.{c}")
                val = sample(ks, new_t, False)
                if c == "rotation" and b in WINDUP_BONES:
                    if clip in ANTICIPATION:     # coil: a little further AGAINST the strike direction
                        d = segment_dir(ks, new_t)
                        amp = scaled(d, WINDUP_FRAC, WINDUP_MAX_DEG)
                        prev = max((k for k in ks if k.t <= new_t), key=lambda k: k.t)
                        val = [prev.post[i] - amp[i] for i in range(3)] if prev.t > new_t - 0.081 else \
                              [val[i] - amp[i] for i in range(3)]
                    else:                        # follow-through: a little past the strike pose, in the strike direction
                        sk = parse_channel(orig["animations"][PREFIX + FOLLOW_THROUGH[clip][1]]["bones"][b][c])
                        d = [sk[-1].pre[i] - sk[-2].post[i] for i in range(3)]
                        amp = scaled(d, OVERSHOOT_FRAC, OVERSHOOT_MAX_DEG)
                        val = [ks[0].post[i] + amp[i] for i in range(3)]
                    if b in ELBOW_KNEE:          # elbows / knees bend one way only
                        orig_x = [k.post[0] for k in ks]
                        if min(orig_x) < 0 < val[0] or max(orig_x) > 0 > val[0]:
                            rep["clamped"].append(b)
                            val[0] = 0.0
                val = [round(x, 4) for x in val]
                ks.append(Key(new_t, list(val), list(val)))
                ks.sort(key=lambda k: k.t)
        # smoothing decisions
        for (b, c), ks in chans.items():
            ok, why = False, ""
            if (b, c) in NEVER_TOUCH or (b, c) in NEVER_SMOOTH:
                why = "never smooth"
            elif len(ks) < 3:
                why = "<3 keys"
            else:
                over, diff, cmin, cmax = curve_stats(ks, True)
                tol, mn = (ROT_OVERSHOOT_TOL, MIN_CHANGE_ROT) if c == "rotation" else (POS_OVERSHOOT_TOL, MIN_CHANGE_POS)
                if diff < mn:
                    why = "no visible change"
                elif over > tol:
                    why = f"overshoot {over:.1f}"
                elif c == "rotation" and b in ELBOW_KNEE and (
                        (all(k.post[0] <= 0 and k.pre[0] <= 0 for k in ks) and cmax[0] > 0.01) or
                        (all(k.post[0] >= 0 and k.pre[0] >= 0 for k in ks) and cmin[0] < -0.01)):
                    why = "elbow/knee would flip"
                else:
                    ok = True
                    if over > rep["over"]:
                        rep["over"], rep["over_where"] = over, f"{b}.{c[:3]}"
            if ok:
                rep["smooth"].append(f"{b}.{c[:3]}")
            elif len(ks) >= 3 and (b, c) not in NEVER_TOUCH and why != "no visible change":
                rep["linear"].append(f"{b}.{c[:3]}({why})")
            # write back (only channels that were touched: smoothed or got a new key)
            if ok or new_t is not None and (b, c) not in NEVER_TOUCH:
                a["bones"][b][c] = build_channel(ks, ok, oa["bones"][b][c])
        a["animation_length"] = oa["animation_length"]
        report[clip] = rep
    return new, report


def verify_untouched(orig, new):
    """every original key (time + value) still present & identical; lengths identical"""
    for n, oa in orig["animations"].items():
        na = new["animations"][n]
        assert na["animation_length"] == oa["animation_length"], n
        assert set(na) == set(oa), n
        assert set(na["bones"]) == set(oa["bones"]), n
        for b, bd in oa["bones"].items():
            assert set(bd) == set(na["bones"][b]), (n, b)
            for c, v in bd.items():
                ks_o, ks_n = parse_channel(v), parse_channel(na["bones"][b][c])
                if ks_o is None:
                    assert v == na["bones"][b][c], (n, b, c)
                    continue
                by = {round(k.t, 6): k for k in ks_n}
                for k in ks_o:
                    kn = by[round(k.t, 6)]
                    assert kn.pre == k.pre and kn.post == k.post, (n, b, c, k.t)
                if (b, c) == ("PHead", "position"):
                    assert len(ks_n) == len(ks_o), (n, b, c)


def print_report(report):
    print(f"{'clip':28s} {'len':>5s}  original key times -> new key times")
    for clip, r in report.items():
        ot = sorted(r["orig_times"])
        nt = sorted(set(ot) | set(r["new_times"]))
        print(f"{clip:28s} {r['len']:>5}  {', '.join(fmt_time(t) for t in ot)}\n{'':35s}-> {', '.join(fmt_time(t) for t in nt)}"
              f"   (new: {', '.join(fmt_time(t) for t in r['new_times']) or 'none'})")
        print(f"{'':35s}smooth {len(r['smooth'])} ch, kept linear {len(r['linear'])} ch, max overshoot {r['over']:.1f} ({r['over_where']})")
        if r["linear"]:
            print(f"{'':35s}linear: {'; '.join(r['linear'])}")
        if r["clamped"]:
            print(f"{'':35s}clamped elbow/knee x: {r['clamped']}")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def ensure_original():
    """pristine copy: first run copies the pack file (must be the untouched user file) into _samples/katana/original"""
    if not ORIG_FILE.exists():
        ORIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PACK_FILE, ORIG_FILE)
        print(f"pristine copy saved: {ORIG_FILE}")
    return ORIG_FILE


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--apply", action="store_true")
    g.add_argument("--revert", action="store_true")
    g.add_argument("--dry", action="store_true")
    ap.add_argument("--variant", choices=["full", "smooth_only"], default="full")
    args = ap.parse_args()

    if args.revert:
        if not ORIG_FILE.exists():
            raise SystemExit("no pristine original found in _samples/katana/original")
        shutil.copy2(ORIG_FILE, PACK_FILE)
        print(f"reverted {PACK_FILE.name} to the pristine original ({sha(ORIG_FILE)})")
        return

    orig_path = ensure_original()
    raw = orig_path.read_text(encoding="utf-8")
    eol = "\r\n" if b"\r\n" in orig_path.read_bytes() else "\n"     # keep the user line endings (CRLF)
    orig = json.loads(raw)
    new, rep = upgrade(orig, args.variant)
    verify_untouched(orig, new)
    print(f"variant: {args.variant}")
    print_report(rep)
    if args.dry:
        return

    # both sample variants always refreshed; the pack gets the chosen one
    outs = {}
    for v in ("full", "smooth_only"):
        j, _ = upgrade(orig, v)
        verify_untouched(orig, j)
        txt = dumps(j)
        json.loads(txt)
        if eol != "\n":
            txt = txt.replace("\n", eol)
        d = SAMPLES / v
        d.mkdir(parents=True, exist_ok=True)
        (d / PACK_REL.name).write_text(txt, encoding="utf-8", newline="")
        outs[v] = txt
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    if not list((U / "_backup").glob("R2_T_*/" + PACK_REL.as_posix())):
        bk = U / "_backup" / f"R2_T_{stamp}" / PACK_REL
        bk.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(orig_path, bk)
        print(f"backup: {bk}")
    PACK_FILE.write_text(outs[args.variant], encoding="utf-8", newline="")
    print(f"applied '{args.variant}' to {PACK_FILE}")


if __name__ == "__main__":
    main()

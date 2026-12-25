#!/usr/bin/env python
"""upgrade_sounds.py - workstream A (sound) of the Epic Fight upgrade. Re-runnable / idempotent.

  python -X utf8 tools/upgrade_sounds.py ["<pack name or path>"] [--target -20] [--dry-run] [--force]

Does three things to <pack>/RP/sounds/sound_definitions.json (edited TEXTUALLY, comments/format kept):
  1. VARIATION  short swing/hit events (audible length <= SHORT_S) get 3 entries of the same file at
                pitch 0.94 / 1.0 / 1.06 (volume + other fields kept). Long / music-timed skill tracks are skipped.
  2. LOUDNESS   measures every referenced file (ffmpeg ebur128). effective = LUFS + 20log10(volume).
                Events whose effective loudness is above --target get their volume LOWERED to hit it.
                Volumes are never raised. Events 'mb.u.*' and volume-0 events are left alone.
  3. NEW SOUNDS builds mb.u.* (hit_light, hit_heavy, hit_crit, skill_charge, ult, dodge, gauge_full) from E:\\All Sound
                -> RP/sounds/mb/upgrade/*.ogg (+ copy to <U>/Sound/upgrade) and defines them (volume <= 0.5).
Before the json is modified it is copied to <U>/_backup/A_sound_<timestamp>/<relative path>.
Needs ffmpeg (searched: env FFMPEG, PATH, WinGet Gyan build, E:\\AI Project\\lora) + numpy.
"""
import argparse, datetime, json, math, os, re, shutil, subprocess, sys, tempfile, wave
import numpy as np

U = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PACK = "EpicFight - YKatana - Scythe"
ALL_SOUND = r"E:\All Sound"
SHORT_S = 1.2            # audible length (last sample > -40 dBFS) for the pitch-variation rule
PITCHES = (0.94, 1.0, 1.06)
MAX_NEW_VOL = 0.5
SR = 44100

# events that are music-timed / long skill tracks: never pitch-varied (pitch would desync them)
NEVER_VARY = re.compile(r"^mb\.s\.(gt_s\d|gs_s\d|sh_s\d|sh_boom|yk_s\d|ds_s3|ds_evo\d)$|^mb\.demon_spell$|^mb\.u\.")

# ------------------------------------------------------------------ new sounds
# (id, volume, peak_dBFS, max_dur, fade_out, fade_in, pitch_spread, [(source, start_s, onset_threshold or None)])
NEW = [
 ("hit_light", 0.30, -2, 0.30, 0.10, 0.002, True, [
    ("Tecnology/audiomass-output.mp3", 0, 0.25),
    ("Tecnology/1.mp3", 0, 0.25),
    ("Tecnology/audiomass-output (1).mp3", 0, 0.25)]),
 ("hit_heavy", 0.40, -2, 0.50, 0.22, 0.002, True, [
    ("audiopapkin-sound-design-elements-impact-sfx-ps-139-500887.mp3", 0, 0.30),
    ("dragon-studio-dramatic-thud-reverb-478375.mp3", 0, 0.30),
    ("dragon-studio-hum-390295.mp3", 0, 0.30)]),
 ("hit_crit", 0.35, -2, 0.50, 0.22, 0.002, True, [
    ("Glass Break/lordsonny-glass-cinematic-hit-161212.mp3", 0, 0.30),
    ("Glass Break/2.mp3", 0, 0.30),
    ("Glass Break/dragon-studio-glass-breaking-504033.mp3", 0, 0.30)]),
 ("skill_charge", 0.35, -2, 1.20, 0.40, 0.02, False, [
    ("freesound_gamestudio-skill-charge-impact-384967.mp3", 0, None),
    ("yodguard-energy-charge-4-482504.mp3", 0, None),
    ("Wind/yodguard-warp-magic-2-382390.mp3", 0, None)]),
 ("ult", 0.50, -2, 2.50, 0.70, 0.01, False, [
    ("audiopapkin-riser-hit-sfx-031-290205.mp3", 0, None),
    ("dragon-studio-lightning-spell-impact-393920.mp3", 0, None)]),
 ("dodge", 0.30, -2, 0.40, 0.12, 0.004, True, [
    ("เสียงจากงานแอดออน/Weapon - [RPG]Elemental Weapon (bug fix+dash remove)/whooshnat.ogg", 0, 0.15),
    ("Wind/yodguard-warp-magic-2-382390.mp3", 0, 0.15),
    ("Horror/Scary/rescopicsound-cinematic-designed-sci-fi-whoosh-transition-echo-chronos-228291_[cut_1sec].mp3", 0, 0.15)]),
 ("gauge_full", 0.30, -2, 0.80, 0.35, 0.002, False, [
    ("เสียงจากงานแอดออน/Particle/Item.ogg", 0, None),
    ("เสียงจากงานแอดออน/Particle/Refresh.ogg", 0, None),
    ("เสียงจากงานแอดออน/Particle/Decision1.ogg", 0, None)]),
]


# ------------------------------------------------------------------ helpers
def find_ffmpeg():
    cands = [os.environ.get("FFMPEG")]
    from shutil import which
    cands.append(which("ffmpeg"))
    base = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages")
    if os.path.isdir(base):
        for d in os.listdir(base):
            if d.startswith("Gyan.FFmpeg"):
                for r, _, fs in os.walk(os.path.join(base, d)):
                    if "ffmpeg.exe" in fs:
                        cands.append(os.path.join(r, "ffmpeg.exe"))
    cands.append(r"E:\AI Project\lora\ffmpeg.exe")
    for c in cands:
        if c and os.path.isfile(c):
            r = subprocess.run([c, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace")
            if "libvorbis" in r.stdout:
                return c
    sys.exit("ffmpeg with libvorbis not found (set env FFMPEG)")

FF = find_ffmpeg()

def decode(path, ss=0.0, dur=None):
    cmd = [FF, "-v", "error", "-ss", str(ss), "-i", path]
    if dur:
        cmd += ["-t", str(dur)]
    cmd += ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32).copy()

def lufs(path):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    s = r[r.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", s)
    p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", s)
    return (float(i[1]) if i else None), (float(p[1]) if p else None)

def audible_len(x, thr=0.01):
    i = np.nonzero(np.abs(x) > thr)[0]
    return (i[-1] / SR) if len(i) else 0.0

def strip_comments(t):
    out, i, ins = [], 0, False
    while i < len(t):
        c = t[i]
        if ins:
            out.append(c)
            if c == "\\":
                out.append(t[i + 1]); i += 1
            elif c == '"':
                ins = False
        elif c == '"':
            ins = True; out.append(c)
        elif t.startswith("//", i):
            while i < len(t) and t[i] != "\n":
                i += 1
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)

def find_file(rp, name):
    for ext in (".ogg", ".wav", ".mp3", ".fsb"):
        p = os.path.join(rp, name + ext)
        if os.path.isfile(p):
            return p
    return None

# ------------------------------------------------------------------ build new sound files
def write_ogg(x, out):
    tmp = out + ".tmp.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([FF, "-v", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", "5", "-ac", "1", "-ar", str(SR), out], check=True)
    os.remove(tmp)

def build_variant(src, ss, onset, maxdur, fo, fi, peak_db):
    x = decode(src, ss, maxdur + 3.0)
    if len(x) == 0:
        raise RuntimeError("cannot decode " + src)
    a = np.abs(x)
    first = np.nonzero(a > 0.005)[0]
    st = int(first[0]) if len(first) else 0           # trim leading silence
    if onset is not None:                              # jump to the main transient
        win = a[st: st + int(0.8 * SR)]
        hit = np.nonzero(win >= onset * win.max())[0]
        if len(hit):
            st += max(0, int(hit[0]) - int(0.004 * SR))
    x = x[st: st + int((maxdur - 0.03) * SR)]
    n = len(x)
    f_in = min(int(fi * SR), n)
    if f_in:
        x[:f_in] *= np.linspace(0, 1, f_in)
    f_out = min(int(fo * SR), n)
    x[n - f_out:] *= np.linspace(1, 0, f_out) ** 1.5
    pk = float(np.abs(x).max()) or 1.0
    x = x * (10 ** (peak_db / 20) / pk)
    return x

def build_new(rp, usound, force, dry):
    out_dir = os.path.join(rp, "sounds", "mb", "upgrade")
    info = []
    for (nid, vol, peak, mx, fo, fi, spread, srcs) in NEW:
        files = []
        for k, (src, ss, on) in enumerate(srcs, 1):
            name = f"{nid}_{k}"
            dst = os.path.join(out_dir, name + ".ogg")
            sp = os.path.join(ALL_SOUND, src)
            if not os.path.isfile(sp):
                print("  ! missing source", sp); continue
            if force or not os.path.isfile(dst):
                if not dry:
                    os.makedirs(out_dir, exist_ok=True)
                    write_ogg(build_variant(sp, ss, on, mx, fo, fi, peak), dst)
                    if usound:
                        os.makedirs(os.path.join(usound, "upgrade"), exist_ok=True)
                        shutil.copy2(dst, os.path.join(usound, "upgrade", name + ".ogg"))
                print("  built", name, "<-", src)
            elif usound and not dry and not os.path.isfile(os.path.join(usound, "upgrade", name + ".ogg")):
                os.makedirs(os.path.join(usound, "upgrade"), exist_ok=True)
                shutil.copy2(dst, os.path.join(usound, "upgrade", name + ".ogg"))
            dur = len(decode(dst)) / SR if os.path.isfile(dst) else 0.0
            files.append((name, src, dur))
        info.append((nid, vol, spread, files))
    return info

# ------------------------------------------------------------------ json text editing
def block_span(text, key):
    """(start, end) of the '"key": { ... }' object value (positions of '{' and matching '}')."""
    m = re.search(r'"%s"\s*:\s*\{' % re.escape(key), text)
    if not m:
        return None
    i, depth, ins = m.end() - 1, 0, False
    j = i
    while j < len(text):
        c = text[j]
        if ins:
            if c == "\\": j += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i, j
        j += 1
    return None

def render_sounds(entries, indent="      "):
    lines = []
    for e in entries:
        if isinstance(e, str):
            lines.append(f'{indent}  "{e}"')
        else:
            body = ",\n".join(f'{indent}    {json.dumps(k)}: {json.dumps(v)}' for k, v in e.items())
            lines.append(f'{indent}  {{\n{body}\n{indent}  }}')
    return '"sounds": [\n' + ",\n".join(lines) + f'\n{indent}]'

def set_sounds(text, key, entries):
    sp = block_span(text, key)
    b, e = sp
    blk = text[b:e + 1]
    m = re.search(r'"sounds"\s*:\s*\[', blk)
    k = m.end() - 1
    depth, ins, j = 0, False, k
    while j < len(blk):
        c = blk[j]
        if ins:
            if c == "\\": j += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == "[": depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0: break
        j += 1
    new_blk = blk[:m.start()] + render_sounds(entries) + blk[j + 1:]
    return text[:b] + new_blk + text[e + 1:]

def add_event(text, key, body):
    """append event object (dict -> rendered) before the closing of sound_definitions"""
    m = re.search(r'\n(\s*)\}\s*\n\}\s*$', text)
    ind = "    "
    lines = [f'{ind}"{key}": {{']
    items = []
    for k, v in body.items():
        if k == "sounds":
            items.append(f'{ind}  ' + render_sounds(v, ind + "  "))
        else:
            items.append(f'{ind}  {json.dumps(k)}: {json.dumps(v)}')
    lines.append(",\n".join(items))
    lines.append(f'{ind}}}')
    chunk = "\n".join(lines)
    head = text[:m.start()].rstrip()
    return head + ",\n" + chunk + text[m.start():]

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", default=DEFAULT_PACK)
    ap.add_argument("--target", type=float, default=-20.0, help="max effective loudness (LUFS) of any existing event")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="rebuild new sound files even if present")
    a = ap.parse_args()
    pack = a.pack if os.path.isabs(a.pack) else os.path.join(U, a.pack)
    rp = os.path.join(pack, "RP")
    jp = os.path.join(rp, "sounds", "sound_definitions.json")
    usound = os.path.join(U, "Sound") if os.path.isdir(os.path.join(U, "Sound")) else None
    text0 = open(jp, encoding="utf-8").read()
    text = text0
    defs = json.loads(strip_comments(text))["sound_definitions"]

    # --- 3a. new files first (so they exist when defined)
    print("== new sounds")
    new_info = build_new(rp, usound, a.force, a.dry_run)

    # --- measure
    meas = {}
    for k, v in defs.items():
        for e in v.get("sounds", []):
            n = e if isinstance(e, str) else e["name"]
            if n not in meas:
                p = find_file(rp, n)
                if p:
                    L, P = lufs(p)
                    x = decode(p)
                    meas[n] = (L, P, len(x) / SR, audible_len(x))
    rows, varied, skipped = [], [], []
    lowered = 0
    for k, v in defs.items():
        if k.startswith("mb.u."):
            continue
        ents = v.get("sounds", [])
        if not ents:
            continue
        ents = [dict(name=e) if isinstance(e, str) else dict(e) for e in ents]
        was_str = [isinstance(e, str) for e in v["sounds"]]
        name = ents[0]["name"]
        L, P, dur, aud = meas.get(name, (None, None, 0, 0))
        old_vol = ents[0].get("volume", 1.0)
        changed = False
        # 2. loudness (lower only)
        new_vol = old_vol
        if L is not None and old_vol > 0 and math.isfinite(L):
            eff = L + 20 * math.log10(old_vol)
            if eff > a.target + 0.5:
                new_vol = min(old_vol, math.floor(old_vol * 10 ** ((a.target - eff) / 20) * 100) / 100)
                new_vol = max(new_vol, 0.05)
        if new_vol < old_vol - 1e-9:
            for e in ents:
                e["volume"] = round(e.get("volume", 1.0) * new_vol / old_vol, 2) if e.get("volume", 1.0) != old_vol else new_vol
            changed = True; lowered += 1
        # 1. variation
        if old_vol > 0 and len(ents) == 1 and L is not None:
            if NEVER_VARY.search(k) or aud > SHORT_S:
                skipped.append((k, name, aud, "music-timed/skill" if NEVER_VARY.search(k) else "long"))
            else:
                base = ents[0]
                ents = []
                for p in PITCHES:
                    e = {"name": base["name"]}
                    if "volume" in base: e["volume"] = base["volume"]
                    e["pitch"] = p
                    for kk, vv in base.items():
                        if kk not in e: e[kk] = vv
                    ents.append(e)
                varied.append((k, name, aud)); changed = True
        elif len(ents) > 1:
            varied.append((k, name, aud))  # already varied (re-run)
        eff_new = (L + 20 * math.log10(ents[0].get("volume", 1.0))) if (L is not None and ents[0].get("volume", 1.0) > 0) else None
        rows.append((k, name, L, P, aud, old_vol, ents[0].get("volume", 1.0), eff_new))
        if changed:
            if all(was_str) and len(ents) == 1 and list(ents[0]) == ["name"]:
                continue
            text = set_sounds(text, k, ents)

    # --- 3b. definitions for new ids
    for (nid, vol, spread, files) in new_info:
        key = "mb.u." + nid
        ents = []
        pit = PITCHES if spread else (None,)
        for (name, src, dur) in files:
            for p in pit:
                e = {"name": "sounds/mb/upgrade/" + name, "volume": min(vol, MAX_NEW_VOL)}
                if p is not None: e["pitch"] = p
                e["load_on_low_memory"] = True
                ents.append(e)
        if not ents:
            continue
        if block_span(text, key):
            text = set_sounds(text, key, ents)
        else:
            text = add_event(text, key, {"category": "player", "max_distance": 24.0,
                                         "__use_legacy_max_distance": True, "sounds": ents})

    # validate before writing
    d2 = json.loads(strip_comments(text))["sound_definitions"]
    for k, v in defs.items():
        assert k in d2, "lost id " + k
    for k, v in d2.items():
        for e in v["sounds"]:
            n = e if isinstance(e, str) else e["name"]
            assert a.dry_run or find_file(rp, n), f"missing file {k} -> {n}"
            if k.startswith("mb.u.") and not isinstance(e, str):
                assert e["volume"] <= MAX_NEW_VOL
    for k, v in defs.items():                 # never raise
        for e0, e1 in zip(v["sounds"], d2[k]["sounds"]):
            v0 = 1.0 if isinstance(e0, str) else e0.get("volume", 1.0)
            v1 = 1.0 if isinstance(e1, str) else e1.get("volume", 1.0)
            assert v1 <= v0 + 1e-9, f"volume raised {k}"

    if text != text0 and not a.dry_run:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
        bk = os.path.join(U, "_backup", "A_sound_" + stamp, os.path.relpath(jp, U))
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(jp, bk)
        with open(jp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("backup ->", bk)

    # report tables
    out = []
    out.append(f"### Loudness (target effective <= {a.target} LUFS; new = old unless lowered)\n")
    out.append("| event | file | LUFS | peak dBFS | audible s | old vol | new vol | eff LUFS |")
    out.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        k, n, L, P, aud, ov, nv, eff = r
        out.append(f"| {k} | {n.replace('sounds/mb/', '')} | {L} | {P} | {aud:.2f} | {ov} | {nv} | {'' if eff is None else round(eff, 1)} |")
    out.append("\n### Pitch variation applied (3 entries 0.94/1.0/1.06)\n")
    out += [f"- {k} ({n.replace('sounds/mb/', '')}, audible {aud:.2f}s)" for k, n, aud in varied]
    out.append("\n### Skipped for variation\n")
    out += [f"- {k} ({n.replace('sounds/mb/', '')}, audible {aud:.2f}s): {why}" for k, n, aud, why in skipped]
    out.append("\n### New sounds\n")
    out.append("| id | vol | file | source | dur s |")
    out.append("|---|---|---|---|---|")
    for (nid, vol, spread, files) in new_info:
        for (name, src, dur) in files:
            out.append(f"| mb.u.{nid}{' (+pitch spread)' if spread else ''} | {vol} | mb/upgrade/{name}.ogg | {src} | {dur:.2f} |")
    nd = os.path.join(U, "_notes")
    if not a.dry_run:
        os.makedirs(nd, exist_ok=True)
        open(os.path.join(nd, "A_sound_tables.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))
    print(f"\nlowered events: {lowered}; varied: {len(varied)}; skipped: {len(skipped)}; changed json: {text != text0}")

if __name__ == "__main__":
    main()

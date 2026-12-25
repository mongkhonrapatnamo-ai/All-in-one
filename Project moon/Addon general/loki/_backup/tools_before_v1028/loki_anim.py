"""loki - third-person body animations for players holding mb:loki (12 Dec 2026).

Source: the user's clips in "ค้อนดำ ท่า idle + walk + attack.bbmodel" (idle, walk, walk-start, walk-end).
Played by BP/scripts/main.js with player.playAnimation (no player.entity.json, so no clash with other packs).

Lessons carried over from Moon Rapier (8 Dec 2026, the user's videos):
  - the game STOPS every non-looping clip at its last key (loop false, hold_on_last_frame, a padded length) and the
    player falls back to the straight pose until the next clip. So the one-shots here (walk-start, walk-end and the
    switch clips) are LOOPING 600 s clips whose Molang time is math.min(q.anim_time, L): they hold their last pose.
  - no Molang cross-fades (math.lerp of two live poses): every switch clip is plain number keys (2 linear keys,
    like the user's own walk-start / walk-end) from the pose the player is in to where the next clip starts.
  - idle / walk are the user's keys as they are (looping clips are never stopped).
The head is left to the game (follows the camera); the hammer's own 'bone' key is baked into the held model.
"""
import json, math, re

PA = 'animation.loki.body.'
PAD_LENGTH = 600.0   # s, one-shots: looping, time clamped -> the last pose stays
WALK_STEP = 2        # ticks between the sampled walk phases for walk-end.from.walk.<k>
D_REST = 0.25        # s, fade in from the plain pose (first equip, after first person / swimming / sneaking)
SKIP = ('head',)     # the head follows the camera (the game's look-at)
ITEM_BONES = ('bone', 'loki', 'rightItem', 'leftItem')  # not player bones: baked into the held model
PLAYER_BONES = ('body', 'rightArm', 'leftArm', 'rightLeg', 'leftLeg', 'waist', 'root')
NEEDED = ('idle', 'walk', 'walk-start', 'walk-end')


def f(x, nd=5):
    x = round(float(x), nd)
    if x == 0:
        return '0'
    return f'{x:.{nd}f}'.rstrip('0').rstrip('.')


# ---------------------------------------------------------------- the user's clips (Bedrock values)

def rig_clips(rig):
    """-> {short name: {'length', 'loop', 'keys': {bone: {ch: [(t, [x, y, z]), ...]}}}}, exported like Blockbench:
    rotation (-x, -y, z), position (-x, y, z). Every key must be linear (all of the user's are)."""
    out = {}
    for a in rig.get('animations', []):
        name = a['name']
        short = name.split('.')[-1] if name.startswith('animation.loki.') else name
        keys = {}
        for an in a.get('animators', {}).values():
            for k in an.get('keyframes', []):
                if k.get('interpolation', 'linear') != 'linear':
                    raise SystemExit(f'{name} {an["name"]}: {k["interpolation"]} keys - only linear is handled')
                dp = k['data_points'][0]
                try:
                    x, y, z = (float(dp[c]) for c in 'xyz')
                except ValueError:
                    raise SystemExit(f'{name} {an["name"]}: a Molang key ({dp}) - only numbers are handled')
                ch = k['channel']
                if ch == 'rotation':
                    v = [-x, -y, z]
                elif ch == 'position':
                    v = [-x, y, z]
                else:
                    v = [x, y, z]
                keys.setdefault(an['name'], {}).setdefault(ch, []).append((round(float(k['time']), 4), v))
        for chans in keys.values():
            for ch in chans:
                chans[ch].sort(key=lambda tv: tv[0])
        out[short] = {'length': float(a.get('length') or 0), 'loop': a.get('loop'), 'keys': keys}
    missing = [n for n in NEEDED if n not in out]
    if missing:
        raise SystemExit(f'the rig has no {missing} (it has {sorted(out)})')
    return out


def ev(ks, t):
    """Linear value of [(t, xyz)] at time t (held before the first / after the last key)."""
    if t <= ks[0][0]:
        return list(ks[0][1])
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1:
            w = 0 if t1 - t0 < 1e-9 else (t - t0) / (t1 - t0)
            return [a[i] + (b[i] - a[i]) * w for i in range(3)]
    return list(ks[-1][1])


def pose(clip, t):
    return {b: {ch: ev(ks, t) for ch, ks in chans.items()} for b, chans in clip['keys'].items()
            if b not in SKIP and b not in ITEM_BONES}


def item_bone_rotation(clips):
    """The hammer 'bone' key: the same in every clip -> (rotation, position) for the held model."""
    seen = set()
    for n, c in clips.items():
        b = c['keys'].get('bone', {})
        for ch in ('rotation', 'position'):
            for _, v in b.get(ch, []):
                seen.add((ch, tuple(round(x, 3) for x in v)))
    rots = {v for ch, v in seen if ch == 'rotation'}
    poss = {v for ch, v in seen if ch == 'position'}
    if len(rots) > 1 or len(poss) > 1 or any(abs(x) > 1e-3 for v in poss for x in v):
        raise SystemExit(f"the hammer 'bone' moves between keys ({sorted(seen)}) - only a fixed grip is handled; "
                         f"put the hammer's motion on rightArm / rightItem")
    for n, c in clips.items():
        for b in ('loki', 'rightItem', 'leftItem'):
            if any(abs(x) > 1e-3 for ks in c['keys'].get(b, {}).values() for _, v in ks for x in v):
                raise SystemExit(f'{n} keys {b} - not handled (only the player bones and a fixed hammer bone)')
    return list(rots.pop()) if rots else [0.0, 0.0, 0.0]


def check_export(clips, exported_path):
    """The user's own export (loki_person.animation.json) must match what is read from the bbmodel."""
    try:
        ex = json.load(open(exported_path, encoding='utf-8'))['animations']
    except (OSError, ValueError, KeyError):
        return 'no export to compare'
    worst = 0.0
    for full, e in ex.items():
        c = clips.get(full.split('.')[-1])
        if not c:
            continue
        for b, chans in e.get('bones', {}).items():
            for ch, frames in chans.items():
                ks = c['keys'].get(b, {}).get(ch)
                if ks is None or not isinstance(frames, dict):
                    continue
                for t, v in frames.items():
                    got = ev(ks, float(t))
                    worst = max(worst, max(abs(got[i] - float(v[i])) for i in range(3)))
    if worst > 0.01:
        raise SystemExit(f'the bbmodel and loki_person.animation.json differ by {worst:.3f} - save/export again')
    return f'matches the export (max diff {worst:.4f})'


# ---------------------------------------------------------------- clips for the pack

def plain_loop(clip):
    bones = {}
    for b, chans in clip['keys'].items():
        if b in SKIP or b in ITEM_BONES:
            continue
        for ch, ks in chans.items():
            bones.setdefault(b, {})[ch] = {f(t, 4) if t else '0.0': [round(x, 5) for x in v] for t, v in ks}
    return {'loop': True, 'animation_length': clip['length'], 'override_previous_animation': True, 'bones': bones}


def held(keys, L, twins=None):
    """{bone: {ch: [(t, xyz)]}} -> looping 600 s clip, Molang of min(q.anim_time, L): never 'finishes'.
    twins (dict) gets the same expressions as Python text of AT, for the offline self-check."""
    T, TP = f'math.min(q.anim_time, {f(L)})', f'min(AT, {f(L)})'
    bones = {}
    for b, chans in keys.items():
        for ch, ks in chans.items():
            vals, pys = [], []
            for c in range(3):
                vs = [v[c] for _, v in ks]
                if max(vs) - min(vs) < 1e-6:
                    vals.append(round(vs[0], 5))
                    pys.append(f(vs[0]))
                    continue
                out = op = f(vs[-1])
                for (t0, a), (t1, z) in reversed(list(zip(ks, ks[1:]))):
                    if t1 - t0 < 1e-9:
                        continue
                    k = f((z[c] - a[c]) / (t1 - t0))
                    out = f'(({T}) < {f(t1)} ? ({f(a[c])} + (({T}) - {f(t0)}) * {k}) : {out})'
                    op = f'(({f(a[c])} + (({TP}) - {f(t0)}) * {k}) if ({TP}) < {f(t1)} else {op})'
                if ks[0][0] > 1e-9:
                    out = f'(({T}) < {f(ks[0][0])} ? {f(vs[0])} : {out})'
                    op = f'({f(vs[0])} if ({TP}) < {f(ks[0][0])} else {op})'
                vals.append(out)
                pys.append(op)
            bones.setdefault(b, {})[ch] = vals
            if twins is not None:
                twins[(b, ch)] = pys
    return {'loop': True, 'animation_length': PAD_LENGTH, 'override_previous_animation': True, 'bones': bones}


def two_key(src, dst, L):
    """Keys from pose src at 0 to pose dst at L (every channel either side has; missing = 0)."""
    keys = {}
    for b in sorted(set(src) | set(dst)):
        for ch in sorted(set(src.get(b, {})) | set(dst.get(b, {}))):
            a = src.get(b, {}).get(ch, [0.0, 0.0, 0.0])
            z = dst.get(b, {}).get(ch, [0.0, 0.0, 0.0])
            keys.setdefault(b, {})[ch] = [(0.0, list(a)), (L, list(z))]
    return keys


def player_keys(clip):
    return {b: chans for b, chans in clip['keys'].items() if b not in SKIP and b not in ITEM_BONES}


def build(clips):
    """-> (animations {full name: entry}, plan for main.js)."""
    I, W, S, E = (clips[n] for n in NEEDED)
    ticks = lambda c: max(1, int(math.ceil(c['length'] * 20 - 1e-6)))
    out, twins = {}, {}

    def put(n, e):
        out[PA + n] = e
    put('idle', plain_loop(I))
    put('walk', plain_loop(W))
    put('walk-start', held(player_keys(S), S['length'], twins.setdefault(PA + 'walk-start', {})))
    put('walk-end', held(player_keys(E), E['length'], twins.setdefault(PA + 'walk-end', {})))
    rest = {b: {'rotation': [0.0, 0.0, 0.0]} for b in ('rightArm', 'leftArm', 'rightLeg', 'leftLeg')}
    put('idle.from.rest', held(two_key(rest, pose(I, 0), D_REST), D_REST))
    put('walk-start.from.rest', held(two_key(rest, pose(S, S['length']), S['length']), S['length']))
    # stopping mid-walk: from the walk pose at that phase to walk-end's last pose (walk-end itself = phase 0)
    wt = ticks(W)
    for k in range(WALK_STEP, wt, WALK_STEP):
        put(f'walk-end.from.walk.{k}', held(two_key(pose(W, k / 20), pose(E, E['length']), E['length']), E['length']))
    # changing your mind during walk-start / walk-end
    for k in range(1, ticks(S)):
        put(f'walk-end.from.start.{k}', held(two_key(pose(S, k / 20), pose(E, E['length']), E['length']), E['length']))
    for k in range(1, ticks(E)):
        put(f'walk-start.from.end.{k}', held(two_key(pose(E, k / 20), pose(S, S['length']), S['length']), S['length']))
    plan = {'idle': ticks(I), 'walk': ticks(W), 'start': ticks(S), 'end': ticks(E),
            'rest': int(math.ceil(D_REST * 20)), 'walk_step': WALK_STEP, 'clips': sorted(out)}
    return out, plan, twins


# ---------------------------------------------------------------- offline checks

def py_eval(expr, t):
    # only ever evaluates the arithmetic text this module generated from the user's numbers (no outside input)
    return float(eval(expr, {'__builtins__': {}}, {'AT': t, 'min': min}))


def selfcheck(clips, twins):
    """The Python twins of the one-shot Molang against the user's keys at many times, and the gaps where the
    clips join (walk-start end = walk start, walk-end end = idle start ...). -> (worst error, {join: gap})."""
    worst = 0.0
    for short in ('walk-start', 'walk-end'):
        c = clips[short]
        tw = twins[PA + short]
        for b, chans in player_keys(c).items():
            for ch, ks in chans.items():
                for i in range(41):
                    t = (c['length'] + 0.3) * i / 40
                    want = ev(ks, min(t, c['length']))
                    got = [py_eval(x, t) for x in tw[(b, ch)]]
                    worst = max(worst, max(abs(got[j] - want[j]) for j in range(3)))
    I, W, S, E = (clips[n] for n in NEEDED)

    def gap(p, q):
        g = 0.0
        for b in set(p) | set(q):
            for ch in set(p.get(b, {})) | set(q.get(b, {})):
                a = p.get(b, {}).get(ch, [0, 0, 0])
                z = q.get(b, {}).get(ch, [0, 0, 0])
                g = max(g, max(abs(a[i] - z[i]) for i in range(3)))
        return g
    joins = {'walk-start end -> walk 0': gap(pose(S, S['length']), pose(W, 0)),
             'walk-end end -> idle 0': gap(pose(E, E['length']), pose(I, 0)),
             'idle 0 -> walk-start 0': gap(pose(I, 0), pose(S, 0)),
             'walk 0 -> walk-end 0': gap(pose(W, 0), pose(E, 0))}
    return worst, joins


def molang_ok(out):
    errs = []
    for n, e in out.items():
        for b, chans in e['bones'].items():
            for ch, v in chans.items():
                vals = v if isinstance(v, list) else [x for k in v.values() for x in k]
                for x in vals:
                    if isinstance(x, str):
                        if x.count('(') != x.count(')'):
                            errs.append(f'{n} {b}.{ch}: unbalanced parentheses')
                        if x.count('?') != x.count(':'):
                            errs.append(f'{n} {b}.{ch}: ? and : do not pair')
                        if re.search(r'\b(if|else|AT)\b', x):
                            errs.append(f'{n} {b}.{ch}: python text in Molang')
    return errs

"""loki - third-person body animations for players with mb:loki in the OFF hand (shield slot).

Source: the user's clips in "ค้อนดำ ท่า idle + walk + attack.bbmodel" (idle, walk, walk-start, walk-end).
Played by BP/scripts/main.js with player.playAnimation (no player.entity.json, so no clash with other packs).

1.0.30-1.0.31 (12 Dec 2026, user: "บัคไปนิดนึงตอนสลับมุมมอง คนที่ 1 กับ 3"):
  The client ends our clip in first person (it would bend the first-person arms). Back in third person nothing
  played until the server's next replay (idle every 2 s, walk every 2.3 s) - the plain pose flashed. Now idle and
  walk run on the player's OWN clock (math.mod(q.life_time, L), the same on every replay), so the server replays
  them every 2 ticks and a replay never jumps: back in third person the pose returns within 0.1 s.
  walk-start / walk-end keep the user's motion and slide from the live loop they leave into the live loop they
  reach (start: user's keys + (idle now - idle at 0) * (1 - w) + (walk now - walk at 0) * w, w = 0 -> 1 over the
  clip), then stay on that loop - one clip, no second switch. Plain arithmetic only (no math.lerp).
Kept from Moon Rapier (8 Dec): every clip is LOOPING (the game stops non-looping clips at their last key ->
straight pose). The head is left to the game (follows the camera); the hammer's 'bone' key is baked into the
held model.
"""
import json, math, re

PA = 'animation.loki.body.'
PAD_LENGTH = 600.0   # s, one-shots: looping, time clamped -> the last pose stays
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
        return f'NOTE: loki_person.animation.json differs from the bbmodel by {worst:.3f} - the bbmodel is used'
    return f'matches the export (max diff {worst:.4f})'


# ---------------------------------------------------------------- clips for the pack

class X:
    """A Molang expression and its Python twin (AT = q.anim_time, LT = q.life_time) for the offline check."""
    def __init__(self, mol, py):
        self.mol, self.py = mol, py

    @staticmethod
    def n(v):
        return X(f(v), f(v))

    def const(self):
        try:
            return float(self.mol)
        except ValueError:
            return None

    def __add__(self, o):
        return comb([(1, self), (1, o)])

    def __sub__(self, o):
        return comb([(1, self), (-1, o)])


def comb(terms):
    """sum(k * x) with constants folded and zero terms dropped."""
    c, parts = 0.0, []
    for k, x in terms:
        if isinstance(x, (int, float)):
            c += k * x
            continue
        v = x.const()
        if v is not None:
            c += k * v
        else:
            parts.append((k, x))
    if not parts:
        return X.n(c)
    mol = ' + '.join(x.mol if k == 1 else f'({x.mol}) * {f(k)}' for k, x in parts)
    py = ' + '.join(x.py if k == 1 else f'({x.py}) * {f(k)}' for k, x in parts)
    if abs(c) > 1e-6:
        mol, py = f'{mol} + {f(c)}', f'{py} + {f(c)}'
    return X(f'({mol})', f'({py})')


def mul(x, w):
    """x * w, w an X weight (0..1)."""
    xc = x.const()
    if xc is not None and abs(xc) < 1e-6:
        return X.n(0)
    return X(f'({x.mol}) * ({w.mol})', f'({x.py}) * ({w.py})')


def lin(ks, c, T):
    """Piecewise-linear value of component c of keys ks at time expression T (an X)."""
    vs = [v[c] for _, v in ks]
    if max(vs) - min(vs) < 1e-6:
        return X.n(vs[0])
    out, op = f(vs[-1]), f(vs[-1])
    for (t0, a), (t1, z) in reversed(list(zip(ks, ks[1:]))):
        if t1 - t0 < 1e-9:
            continue
        k = f((z[c] - a[c]) / (t1 - t0))
        out = f'(({T.mol}) < {f(t1)} ? ({f(a[c])} + (({T.mol}) - {f(t0)}) * {k}) : {out})'
        op = f'(({f(a[c])} + (({T.py}) - {f(t0)}) * {k}) if ({T.py}) < {f(t1)} else {op})'
    if ks[0][0] > 1e-9:
        out = f'(({T.mol}) < {f(ks[0][0])} ? {f(vs[0])} : {out})'
        op = f'({f(vs[0])} if ({T.py}) < {f(ks[0][0])} else {op})'
    return X(out, op)


def T_live(L):
    return X(f'math.mod(q.life_time, {f(L)})', f'math.fmod(LT, {f(L)})')


def T_once(L):
    return X(f'math.min(q.anim_time, {f(L)})', f'min(AT, {f(L)})')


def W_once(L):
    """0 -> 1 over L seconds, then 1."""
    return X(f'math.min(q.anim_time / {f(L)}, 1)', f'min(AT / {f(L)}, 1)')


def player_keys(clip):
    return {b: chans for b, chans in clip['keys'].items() if b not in SKIP and b not in ITEM_BONES}


def entry(chans, length=PAD_LENGTH):
    bones = {}
    for (b, ch), xs in chans.items():
        vals = []
        for x in xs:
            v = x.const()
            vals.append(round(v, 5) if v is not None else x.mol)
        bones.setdefault(b, {})[ch] = vals
    return {'loop': True, 'animation_length': length, 'override_previous_animation': True, 'bones': bones}


def build(clips):
    """-> (animations {full name: entry}, plan for main.js, twins {full name: {(bone, ch): [X, X, X]}})."""
    I, W, S, E = (clips[n] for n in NEEDED)
    K = {n: player_keys(clips[n]) for n in NEEDED}
    chans = sorted({(b, ch) for n in NEEDED for b, cc in K[n].items() for ch in cc},
                   key=lambda bc: (PLAYER_BONES.index(bc[0]) if bc[0] in PLAYER_BONES else 99, bc[1]))
    zero = [(0.0, [0.0, 0.0, 0.0])]
    ks = lambda n, b, ch: K[n].get(b, {}).get(ch, zero)
    Ls, Le, Li, Lw = S['length'], E['length'], I['length'], W['length']

    def live(n, L):        # the loop at the player's own clock
        return {bc: [lin(ks(n, *bc), c, T_live(L)) for c in range(3)] for bc in chans}

    def at(n, t):          # a clip's keys at a fixed time
        return {bc: [X.n(ev(ks(n, *bc), t)[c]) for c in range(3)] for bc in chans}

    def keyed(n, L):       # a one-shot's own keys, held at its end
        return {bc: [lin(ks(n, *bc), c, T_once(L)) for c in range(3)] for bc in chans}

    IL, WL = live('idle', Li), live('walk', Lw)
    I0, W0 = at('idle', 0), at('walk', 0)

    def slide(own, a_live, a0, b_live, b0, w):
        """own keys + (a_live - a0) * (1 - w) + (b_live - b0) * w   (own goes from a0 to b0)."""
        inv = X(f'(1 - {w.mol})', f'(1 - {w.py})')
        return {bc: [comb([(1, own[bc][c]), (1, mul(a_live[bc][c] - a0[bc][c], inv)), (1, mul(b_live[bc][c] - b0[bc][c], w))])
                     for c in range(3)] for bc in chans}

    def fade(a, b, w):
        """a * (1 - w) + b * w   (two poses, either live)."""
        inv = X(f'(1 - {w.mol})', f'(1 - {w.py})')
        return {bc: [comb([(1, mul(a[bc][c], inv)), (1, mul(b[bc][c], w))]) for c in range(3)] for bc in chans}

    def frozen_slide(own_at, a_live, a0, b_live, b0, wk):
        """slide() frozen at a fixed point of its own clip: wk a number."""
        return {bc: [comb([(1, own_at[bc][c]), (1 - wk, a_live[bc][c] - a0[bc][c]), (wk, b_live[bc][c] - b0[bc][c])])
                     for c in range(3)] for bc in chans}

    out, twins = {}, {}

    def put(name, ch_map):
        out[PA + name] = entry(ch_map)
        twins[PA + name] = ch_map

    put('idle', IL)
    put('walk', WL)
    put('walk-start', slide(keyed('walk-start', Ls), IL, I0, WL, W0, W_once(Ls)))
    put('walk-end', slide(keyed('walk-end', Le), WL, W0, IL, I0, W_once(Le)))
    zero_pose = {bc: [X.n(0)] * 3 for bc in chans}
    put('idle.from.rest', fade(zero_pose, IL, W_once(D_REST)))
    # sneaking / swimming / gliding / riding: only the right arm keeps the idle pose (user 12 Dec); the game does the rest
    arm_ch = {bc: IL[bc] for bc in chans if bc[0] == 'rightArm'}
    if not arm_ch:
        raise SystemExit('idle keys no rightArm - nothing for the sneak / swim arm')
    out[PA + 'arm'] = entry(arm_ch)
    twins[PA + 'arm'] = arm_ch
    arm_pose = {bc: (IL[bc] if bc[0] == 'rightArm' else [X.n(0)] * 3) for bc in chans}
    put('idle.from.arm', fade(arm_pose, IL, W_once(D_REST)))
    put('walk-start.from.arm', fade(arm_pose, WL, W_once(Ls)))
    put('walk-start.from.rest', fade(zero_pose, WL, W_once(Ls)))
    ticks = lambda L: max(1, int(math.ceil(L * 20 - 1e-6)))
    # changing your mind during walk-start / walk-end: from where that clip is (live) to the other loop
    for k in range(1, ticks(Ls)):
        src = frozen_slide(at('walk-start', k / 20), IL, I0, WL, W0, min(k / 20 / Ls, 1))
        put(f'walk-end.from.start.{k}', fade(src, IL, W_once(Le)))
    for k in range(1, ticks(Le)):
        src = frozen_slide(at('walk-end', k / 20), WL, W0, IL, I0, min(k / 20 / Le, 1))
        put(f'walk-start.from.end.{k}', fade(src, WL, W_once(Ls)))
    plan = {'start': ticks(Ls), 'end': ticks(Le), 'rest': ticks(D_REST), 'replay': REPLAY_TICKS, 'clips': sorted(out)}
    return out, plan, twins


REPLAY_TICKS = 2   # idle / walk are replayed this often (back within 0.1 s after first person); a replay never jumps


def py_eval(expr, at_, lt):
    # only ever evaluates the arithmetic text this module generated from the user's numbers (no outside input)
    return float(eval(expr, {'__builtins__': {}}, {'AT': at_, 'LT': lt, 'min': min, 'math': math}))


def selfcheck(clips, twins):
    """Offline: the loops give the user's keys at the player's clock; every clip starts exactly on the pose of the
    clip it replaces and ends exactly on the live loop it hands over to. -> (worst error, {check: worst})."""
    I, W, S, E = (clips[n] for n in NEEDED)
    K = {n: player_keys(clips[n]) for n in NEEDED}
    tw = {n[len(PA):]: v for n, v in twins.items()}
    chans = list(tw['idle'])
    zero = [(0.0, [0.0, 0.0, 0.0])]
    ks = lambda n, bc: K[n].get(bc[0], {}).get(bc[1], zero)

    def val(clip, at_, lt):
        return {bc: [py_eval(x.py, at_, lt) for x in xs] for bc, xs in tw[clip].items()}

    def keys_live(n, L, lt):
        return {bc: ev(ks(n, bc), math.fmod(lt, L)) for bc in chans}

    def diff(p, q):
        return max(abs(p[bc][c] - q[bc][c]) for bc in chans for c in range(3))
    res = {}
    lts = [100.0 + 0.137 * i for i in range(40)]
    res['idle = keys'] = max(diff(val('idle', 0, lt), keys_live('idle', I['length'], lt)) for lt in lts)
    res['walk = keys'] = max(diff(val('walk', 0, lt), keys_live('walk', W['length'], lt)) for lt in lts)
    res['walk-start starts on idle'] = max(diff(val('walk-start', 0, lt), val('idle', 0, lt)) for lt in lts)
    res['walk-start ends on walk'] = max(diff(val('walk-start', S['length'] + 0.2, lt), val('walk', 0, lt)) for lt in lts)
    res['walk-end starts on walk'] = max(diff(val('walk-end', 0, lt), val('walk', 0, lt)) for lt in lts)
    res['walk-end ends on idle'] = max(diff(val('walk-end', E['length'] + 0.2, lt), val('idle', 0, lt)) for lt in lts)
    arm_lt = lambda lt: {bc: (val('arm', 0, lt)[bc] if bc in tw['arm'] else [0.0, 0.0, 0.0]) for bc in chans}
    res['from.arm starts on arm, ends on loop'] = max(max(diff(val('idle.from.arm', 0, lt), arm_lt(lt)),
                                                          diff(val('walk-start.from.arm', 0, lt), arm_lt(lt)),
                                                          diff(val('idle.from.arm', 1, lt), val('idle', 0, lt)),
                                                          diff(val('walk-start.from.arm', 1, lt), val('walk', 0, lt))) for lt in lts)
    res['from.rest ends on loop'] = max(max(diff(val('idle.from.rest', 1, lt), val('idle', 0, lt)),
                                            diff(val('walk-start.from.rest', 1, lt), val('walk', 0, lt))) for lt in lts)
    m1 = m2 = 0.0
    for k in range(1, 7):
        for lt in lts:
            if f'walk-end.from.start.{k}' in tw:
                m1 = max(m1, diff(val(f'walk-end.from.start.{k}', 0, lt + k / 20), val('walk-start', k / 20, lt + k / 20)),
                         diff(val(f'walk-end.from.start.{k}', 1, lt), val('idle', 0, lt)))
            if f'walk-start.from.end.{k}' in tw:
                m2 = max(m2, diff(val(f'walk-start.from.end.{k}', 0, lt + k / 20), val('walk-end', k / 20, lt + k / 20)),
                         diff(val(f'walk-start.from.end.{k}', 1, lt), val('walk', 0, lt)))
    res['turn back in walk-start'] = m1
    res['turn back in walk-end'] = m2
    # the user's own walk-start / walk-end shape is kept where the loops sit at their first frame
    for n, L in (('walk-start', S['length']), ('walk-end', E['length'])):
        # life_time at a multiple of both loops' lengths is not exact; compare the slide terms instead: own keys
        own = {bc: [lin(ks(n, bc), c, T_once(L)) for c in range(3)] for bc in chans}
        res[f'{n} keys'] = max(abs(py_eval(own[bc][c].py, t, 0) - ev(ks(n, bc), min(t, L))[c])
                               for bc in chans for c in range(3) for t in (0, L / 3, L / 2, L, L + 1))
    return max(res.values()), res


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

"""Moon Rapier - smooth third-person playback (19 Nov 2026, replaces the per-tick transition copies of 1.0.3/1.0.4).

Why the old way jerked (user's videos 19 Nov):
  1. A clip that reached its end "finished" on the client and faded back to the vanilla pose while the server was
     still waiting (combo window / slack), then the next clip snapped back in.
  2. Loops (idle / idle3) were restarted by the server every 2 s and every switch guessed the client's loop phase
     from server ticks; network jitter made that guess wrong -> small pops. Slow movement (water, sneaking) flipped
     idle <-> idle3 many times a second (threshold right at the walking speed) -> the arm kept snapping.
  3. Swimming pose + our arm pose fought each other.

How it works now (all of it decided on the client, the way Epic Fight's animation controllers blend):
  - idle and idle3 are PROCEDURAL: every channel is a Molang expression of math.mod(q.life_time, length) (exact
    Catmull-Rom / linear segments of the user's keys). Restarting them changes nothing on screen, so the server can
    replay them for F5 without a pop.
  - Every switch between two different poses plays a CROSS-FADE clip "<target>.from.<source>": each channel is
    math.lerp(source(now), target(now), hermite(q.anim_time / D)). The source is evaluated LIVE on the client (the
    loop at the client's own phase, idle2 at its own time, a held end pose, or the vanilla walk for legs), so it never
    depends on server timing.
  - One-shot clips (hits, recoveries, idle2) never finish on their own (animation_length padded): their last pose is
    held until the server plays the next clip, whose first pose is the same (the user's clips join exactly).
  - The head follows the camera (no head keys) except in idle2.
  - Legs: idle keys the legs, idle3 / *_move do not (the game's walk). In cross-fades a missing leg channel is the
    vanilla walk expression (v.tcos0), so the legs ease into / out of walking.
"""
import copy, math, re

PAD_LENGTH = 600.0          # s: one-shot clips are this long, so they hold their last pose (never "finish")
D_ATTACK = 0.12             # s cross-fade into the first hit
D_LOOP = 0.25               # s idle <-> idle3, recovery -> idle / idle3, back from swimming / first equip
D_IDLE2 = 0.3               # s idle -> idle2
I2_STEP = 5                 # ticks between the sampled idle2 times for fades out of a cut-short idle2
I2_VAR = 'v.moon_rapier_i2' # client variable: q.life_time when idle2 started (idle2's timeline sets it)
VANILLA = {                 # what the game shows on a bone none of our clips keys (vanilla_1.21.130)
    ('rightLeg', 'rotation'): ['(v.tcos0 ?? 0.0) * 1.4', 0.1, 0.1],
    ('leftLeg', 'rotation'): ['(v.tcos0 ?? 0.0) * -1.4', -0.1, -0.1],
}
REST_ARMS = {               # vanilla walking arms (only used when fading in from "nothing": first equip, after swim)
    ('rightArm', 'rotation'): ['-(v.tcos0 ?? 0.0)', 0.0, 0.0],
    ('leftArm', 'rotation'): ['(v.tcos0 ?? 0.0)', 0.0, 0.0],
}
SKIP_BONES = ('head',)      # never cross-faded: the head snaps between look-at and idle2's own head keys


def f(x, nd=4):
    x = round(float(x), nd)
    if x == 0:
        return '0'
    s = f'{x:.{nd}f}'.rstrip('0').rstrip('.')
    return s


# ---------------------------------------------------------------- Molang (and a Python twin for the self-check)

class Ex:
    """A Molang expression and the same thing as Python (for checking the numbers offline)."""
    def __init__(self, mol, py):
        self.mol, self.py = mol, py

    @staticmethod
    def num(x):
        s = f(x, 5)
        return Ex(s, s)

    def const(self):
        try:
            return float(self.mol)
        except ValueError:
            return None


def ex_raw(mol, py):
    return Ex(mol, py)


def segment(T, t0, t1, p0, p1, p2, p3, catmull):
    """Value on one key segment [t0, t1] as a function of time expression T."""
    k = 1.0 / (t1 - t0)
    s_m = f'(({T.mol}) - {f(t0, 5)}) * {f(k, 5)}'
    s_p = f'(({T.py}) - {f(t0, 5)}) * {f(k, 5)}'
    if catmull:
        c0 = p1
        c1 = 0.5 * (-p0 + p2)
        c2 = 0.5 * (2 * p0 - 5 * p1 + 4 * p2 - p3)
        c3 = 0.5 * (-p0 + 3 * p1 - 3 * p2 + p3)
        if max(abs(c1), abs(c2), abs(c3)) < 1e-6:
            return Ex.num(c0)
        return Ex(f'({f(c0, 5)} + {s_m} * ({f(c1, 5)} + {s_m} * ({f(c2, 5)} + {s_m} * {f(c3, 5)})))',
                  f'({f(c0, 5)} + {s_p} * ({f(c1, 5)} + {s_p} * ({f(c2, 5)} + {s_p} * {f(c3, 5)})))')
    d = p2 - p1
    if abs(d) < 1e-6:
        return Ex.num(p1)
    return Ex(f'({f(p1, 5)} + {s_m} * {f(d, 5)})', f'({f(p1, 5)} + {s_p} * {f(d, 5)})')


def channel_expr(keys, c, T):
    """keys: [(time, xyz, lerp mode)] (Bedrock values, sorted) -> Ex of component c at time T. Same maths as
    build_rapier.kf_eval (linear, or Catmull-Rom with the neighbouring keys where either key is catmullrom)."""
    vals = [float(k[1][c]) for k in keys]
    if len(keys) == 1 or max(vals) - min(vals) < 1e-6:
        return Ex.num(vals[0])
    segs = []
    for i in range(len(keys) - 1):
        t0, t1 = keys[i][0], keys[i + 1][0]
        if t1 - t0 < 1e-6:
            continue
        p1, p2 = vals[i], vals[i + 1]
        p0 = vals[i - 1] if i > 0 else p1
        p3 = vals[i + 2] if i + 2 < len(keys) else p2
        cat = 'catmullrom' in (keys[i][2], keys[i + 1][2])
        segs.append((t0, t1, segment(T, t0, t1, p0, p1, p2, p3, cat)))
    out_m = f(vals[-1], 5)
    out_p = out_m
    for t0, t1, e in reversed(segs):
        out_m = f'(({T.mol}) < {f(t1, 5)} ? {e.mol} : {out_m})'
        out_p = f'({e.py} if ({T.py}) < {f(t1, 5)} else {out_p})'
    if keys[0][0] > 1e-6:
        out_m = f'(({T.mol}) < {f(keys[0][0], 5)} ? {f(vals[0], 5)} : {out_m})'
        out_p = f'({f(vals[0], 5)} if ({T.py}) < {f(keys[0][0], 5)} else {out_p})'
    return Ex(out_m, out_p)


# ---------------------------------------------------------------- pose sources

class Source:
    """Something that gives a 3-vector Ex per (bone, channel), or None when it does not touch that channel."""
    def get(self, bone, ch):
        raise NotImplementedError

    def channels(self):
        return set()


class ClipSource(Source):
    """A keyed clip played at time expression T (q.anim_time, a loop phase, idle2's own clock...)."""
    def __init__(self, keys, T):
        self.keys, self.T = keys, T

    def get(self, bone, ch):
        ks = self.keys.get(bone, {}).get(ch)
        if ks is None:
            v = VANILLA.get((bone, ch))
            return [ex_raw(str(x), 'VAN') if isinstance(x, str) else Ex.num(x) for x in v] if v else None
        return [channel_expr(ks, c, self.T) for c in range(3)]

    def channels(self):
        return {(b, ch) for b, chans in self.keys.items() for ch in chans}


class ConstSource(Source):
    """A held pose (the last frame of a one-shot clip)."""
    def __init__(self, pose, legs_vanilla=True):
        self.pose, self.legs_vanilla = pose, legs_vanilla

    def get(self, bone, ch):
        v = self.pose.get(bone, {}).get(ch)
        if v is None:
            v = VANILLA.get((bone, ch))
            return [ex_raw(str(x), 'VAN') if isinstance(x, str) else Ex.num(x) for x in v] if v else None
        return [Ex.num(x) for x in v]

    def channels(self):
        return {(b, ch) for b, chans in self.pose.items() for ch in chans}


class RestSource(Source):
    """The vanilla pose (fading in after swimming / first equip)."""
    def get(self, bone, ch):
        v = VANILLA.get((bone, ch)) or REST_ARMS.get((bone, ch))
        if v:
            return [ex_raw(str(x), 'VAN') if isinstance(x, str) else Ex.num(x) for x in v]
        return [Ex.num(0), Ex.num(0), Ex.num(0)]


T_ANIM = Ex('q.anim_time', 'AT')


def T_LOOP(L):
    return Ex(f'math.mod(q.life_time, {f(L, 5)})', f'math.fmod(LT, {f(L, 5)})')


def T_ONCE(L):
    """A one-shot played as a never-ending LOOP (8 Dec): time runs to L and stays there, so the last pose is held.
    Non-looping clips were stopped by the game at their last key (loop false, hold_on_last_frame, a padded length
    - all of them), and the player fell back to the straight pose until the next clip."""
    return Ex(f'math.min(q.anim_time, {f(L, 5)})', f'min(AT, {f(L, 5)})')


def T_I2(L):
    return Ex(f'math.clamp(q.life_time - ({I2_VAR} ?? q.life_time), 0, {f(L, 5)})',
              f'min(max(LT - I2, 0), {f(L, 5)})')


def mol_value(e):
    c = e.const()
    return c if c is not None else e.mol


def crossfade(src, tgt, D, bones_order):
    """Channels: lerp(src, tgt, hermite(q.anim_time / D)) for every channel either side keys (head excluded)."""
    chans = sorted((tgt.channels() | src.channels()), key=lambda bc: (bones_order.index(bc[0]) if bc[0] in bones_order else 99, bc[1]))
    bones = {}
    for bone, ch in chans:
        if bone in SKIP_BONES:
            continue
        a = src.get(bone, ch) or [Ex.num(0)] * 3
        b = tgt.get(bone, ch) or [Ex.num(0)] * 3
        # 20 Nov: a 2-keyframe version (1.0.9) was WORSE in game (user: "หนักกว่าเดิม") - back to the 1.0.5 lerp form
        c = f'math.clamp(q.anim_time * {f(1.0 / D, 5)}, 0, 1)'
        w = f'({c} * {c} * (3 - 2 * {c}))'  # smoothstep (= math.hermite_blend, written out: vanilla never uses it)
        out = []
        for x, y in zip(a, b):
            xc, yc = x.const(), y.const()
            if xc is not None and yc is not None and abs(xc - yc) < 1e-4:
                out.append(xc)
                continue
            out.append(f'(q.anim_time >= {f(D, 5)} ? {y.mol} : math.lerp({x.mol}, {y.mol}, {w}))')
        bones.setdefault(bone, {})[ch] = out
    return bones


def procedural(src, bones_order, skip=()):
    chans = sorted(src.channels(), key=lambda bc: (bones_order.index(bc[0]) if bc[0] in bones_order else 99, bc[1]))
    bones = {}
    for bone, ch in chans:
        if bone in skip:
            continue
        bones.setdefault(bone, {})[ch] = [mol_value(e) for e in src.get(bone, ch)]
    return bones


# ---------------------------------------------------------------- the clip set + the script plan

def build(B, panims):
    """B = the build_rapier module, panims = player_animations(person rig). Returns (animations for the pack, plan)."""
    S = {n[len(B.PA):]: e for n, e in panims.items() if n.startswith(B.PA)}
    if 'idle' not in S or 'attack-1' not in S:
        raise SystemExit(f'the person rig needs idle and attack-1; it has {sorted(S)}')
    keys = {s: B.entry_keys(e) for s, e in S.items()}
    L = {s: float(e.get('animation_length') or 0) for s, e in S.items()}
    ticks = {s: max(1, int(math.ceil(L[s] * 20 - 1e-6))) for s in S}
    order = ['body', 'head', 'rightArm', 'leftArm', 'rightItem', 'rightLeg', 'leftLeg']
    hits = []
    n = 1
    while f'attack-{n}' in S:
        hits.append(f'attack-{n}')
        n += 1
    has2, has3 = 'idle2' in S, 'idle3' in S
    mv = lambda s: s + B.MOVE_SUFFIX if s + B.MOVE_SUFFIX in S else s
    end_of = lambda s: s + '-end' if s + '-end' in S else None
    ends = sorted({x for h in hits for x in (end_of(h), end_of(h) and mv(end_of(h))) if x})

    out = {}
    clips = []

    def put(name, entry):
        out[B.PA + name] = entry
        clips.append(name)

    def held_proc(e, Lh):
        """Any keyed clip -> the same motion as Molang of min(q.anim_time, Lh) in a looping 600 s clip, so the game
        never sees it "finish" (8 Dec: loop false / hold_on_last_frame / a padded length were all stopped at the last
        key -> straight pose until the next clip). Checked here against the keys (kf_eval) at many times."""
        ks = B.entry_keys(e)
        T = T_ONCE(Lh)
        bones = {}
        for b, chans in ks.items():
            for ch, kk in chans.items():
                exprs = [channel_expr(kk, c, T) for c in range(3)]
                for i in range(41):
                    t = (Lh + 0.3) * i / 40
                    want = B.kf_eval(kk, min(t, Lh))
                    for c, ex in enumerate(exprs):
                        got = float(eval(ex.py, {'AT': t, 'min': min, 'max': max, 'math': math}))
                        if abs(got - float(want[c])) > 0.01:
                            raise SystemExit(f'procedural one-shot check failed: {b}.{ch}[{c}] t={t:.3f} {got} != {want[c]}')
                bones.setdefault(b, {})[ch] = [mol_value(ex) for ex in exprs]
        return {'loop': True, 'animation_length': PAD_LENGTH, 'override_previous_animation': True, 'bones': bones}

    def oneshot(s, timeline=None):
        e = held_proc(S[s], L[s])
        if timeline:
            e['timeline'] = timeline
        return e

    def loop_src(s):
        return ClipSource(keys[s], T_LOOP(L[s]))

    def held(s):
        pose = {b: {ch: [float(x) for x in B.kf_eval(ks, L[s])] for ch, ks in chans.items()} for b, chans in keys[s].items()}
        return ConstSource(pose)

    def proc_entry(bones, timeline=None):
        e = {'loop': True, 'animation_length': PAD_LENGTH, 'override_previous_animation': True, 'bones': bones}
        if timeline:
            e['timeline'] = timeline
        return e

    def fade_entry(bones, timeline=None):
        e = {'loop': False, 'animation_length': PAD_LENGTH, 'override_previous_animation': True, 'bones': bones}
        if timeline:
            e['timeline'] = timeline
        return e

    loops = ['idle'] + (['idle3'] if has3 else [])
    # plain procedural loops (the server replays these; no pop)
    for s in loops:
        put(s, proc_entry(procedural(loop_src(s), order, skip=SKIP_BONES)))
    # one-shots, held on their last pose
    for h in hits:
        put(h, oneshot(h))
        if mv(h) != h:
            put(mv(h), oneshot(mv(h)))
    for e in ends:
        put(e, oneshot(e))
    if has2:
        put('idle2', oneshot('idle2'))

    # ---- fades: PLAIN NUMBER keyframes only (8 Dec 2026). The Molang cross-fades (math.lerp of two live poses) came
    # out as 0 in game for the whole fade window - the user's video showed the arms dropping straight down for
    # 0.1-0.4 s at every switch ("ค้างไปท่าตรงพักนึง"). A fade is now a copy of the target clip whose first D seconds
    # ease (linear keys) from the source pose, exactly like the user's own keys, so nothing depends on Molang.
    # Source poses: a loop at its start (idle / idle3 move <= 0.3 px and 1 deg over their loop, so the phase does
    # not matter), a one-shot at its held last frame, the plain pose after sneaking / swimming, or idle2 at the time
    # it has run (sampled every I2_STEP ticks; the script picks the nearest).
    pose = lambda s, t: B.entry_pose(S[s], t)
    rest_pose = {b: {'rotation': B.np.zeros(3), 'position': B.np.zeros(3)} for b in ('rightArm', 'leftArm', 'body', 'rightItem')}

    def numeric_fade(tgt, src_pose, D):
        e = B.blend_in(S[tgt], {b: v for b, v in src_pose.items() if b not in SKIP_BONES}, D)
        return held_proc(e, L[tgt])  # looping procedural, never "finishes" (see held_proc)

    def fade(tgt, label, src_pose, D):
        if not B.pose_differs(src_pose, pose(tgt, 0)):
            return  # the poses already join: the script plays the clip itself
        put(f'{tgt}.from.{label}', numeric_fade(tgt, src_pose, D))

    # into the loops
    for tgt in loops:
        fade(tgt, 'rest', rest_pose, D_LOOP)
        for s in loops:
            if s != tgt:
                fade(tgt, s, pose(s, 0), D_LOOP)
        for e in ends:
            fade(tgt, e, pose(e, L[e]), D_LOOP)
        if has2:
            fade(tgt, 'idle2', pose('idle2', L['idle2']), D_LOOP)  # idle2 ran to its end
    # idle2 starts from idle's pose (the user's clip); its head keys take over at once (the head is never faded)
    # the first hit from a loop, or from idle2 / moving away from idle2 at the time it has run
    first = hits[0]
    for tgt in {first, mv(first)}:
        for s in loops:
            fade(tgt, s, pose(s, 0), D_ATTACK)
    if has2:
        for k in range(0, ticks['idle2'] + 1, I2_STEP):
            p2 = pose('idle2', k / 20)
            for tgt in {first, mv(first)}:
                fade(tgt, f'idle2.{k}', p2, D_ATTACK)
            for tgt in loops:
                fade(tgt, f'idle2.{k}', p2, D_LOOP)

    plan = {
        'idle': {'name': B.PA + 'idle', 'ticks': ticks['idle']},
        'idle2': {'name': B.PA + 'idle2', 'ticks': ticks['idle2']} if has2 else None,
        'idle3': {'name': B.PA + 'idle3', 'ticks': ticks['idle3']} if has3 else None,
        'hits': [{'name': B.PA + h, 'move': B.PA + mv(h), 'ticks': ticks[h],
                  'end': (B.PA + end_of(h)) if end_of(h) else None,
                  'end_move': (B.PA + mv(end_of(h))) if end_of(h) else None,
                  'end_ticks': ticks[end_of(h)] if end_of(h) else 0} for h in hits],
        'idle2_every': int(B.IDLE2_EVERY * 20), 'slack': SLACK_TICKS, 'hold': B.HOLD_TICKS, 'replay': REPLAY_TICKS,
        'fade_ticks': int(math.ceil(D_LOOP * 20)) + 1,
        'variants': {}, 'clips': [B.PA + c for c in clips], 'i2_step': I2_STEP,
    }
    return out, plan


SLACK_TICKS = 2     # extra ticks before chaining to the next one-shot (the client has surely reached the last pose)
REPLAY_TICKS = 30   # idle / idle3 are replayed this often (comes back after F5 / first person; seamless)


# ---------------------------------------------------------------- offline self-check

def selfcheck(B, panims, out):
    """The procedural loops must give exactly the user's poses: evaluate the Python twin of every expression and
    compare with build_rapier.kf_eval at many times. Returns the worst error (deg / px)."""
    S = {n[len(B.PA):]: e for n, e in panims.items() if n.startswith(B.PA)}
    worst = 0.0
    for s in ('idle', 'idle3', 'idle2'):
        if s not in S:
            continue
        keys = B.entry_keys(S[s])
        L = float(S[s].get('animation_length') or 0)
        T = T_LOOP(L) if s != 'idle2' else T_ANIM
        for bone, chans in keys.items():
            for ch, ks in chans.items():
                for c in range(3):
                    e = channel_expr(ks, c, T)
                    for i in range(97):
                        t = L * i / 96 * 0.999
                        lt = 1234.0 * L + t  # some life_time with that phase
                        env = {'math': math, 'LT': lt, 'AT': t, 'I2': 0.0, 'min': min, 'max': max}
                        got = eval(e.py, env)
                        want = float(B.kf_eval(ks, t)[c])
                        worst = max(worst, abs(got - want))
    return worst


def molang_ok(entry_map):
    """Light syntax check of every Molang string: balanced parentheses, ? / : paired, no Python leftovers."""
    errs = []
    for name, e in entry_map.items():
        for bone, chans in e.get('bones', {}).items():
            for ch, v in chans.items():
                if isinstance(v, list):
                    vals = v
                else:
                    vals = [x for k in v.values() for x in (k.get('post', k.get('pre', [])) if isinstance(k, dict) else k)]
                for x in vals:
                    if not isinstance(x, str):
                        continue
                    if x.count('(') != x.count(')'):
                        errs.append(f'{name} {bone}.{ch}: unbalanced parentheses')
                    if x.count('?') - x.count('??') * 2 != x.count(':'):
                        errs.append(f'{name} {bone}.{ch}: ? and : do not pair')
                    if re.search(r'\b(if|else|fmod|LT|AT|I2|VAN)\b', x):
                        errs.append(f'{name} {bone}.{ch}: python text in Molang')
    return errs

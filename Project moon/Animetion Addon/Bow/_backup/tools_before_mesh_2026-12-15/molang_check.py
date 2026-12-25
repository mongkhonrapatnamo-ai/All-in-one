"""Tiny Molang evaluator for the generated player clips (numbers, + - * /, <, ?:, ??, parens, math.clamp)."""
import json, re, sys
TOK = re.compile(r'\s*(\d+\.?\d*(?:e-?\d+)?|[A-Za-z_][A-Za-z_0-9.]*|\?\?|[-+*/()<>?:,])')

def tokens(s):
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m: raise ValueError('bad token at ' + s[i:])
        out.append(m.group(1)); i = m.end()
        while i < len(s) and s[i].isspace(): i += 1
    return out

def evaluate(s, env):
    t = tokens(s); pos = [0]
    peek = lambda: t[pos[0]] if pos[0] < len(t) else None
    def take(x=None):
        v = t[pos[0]]; pos[0] += 1
        if x and v != x: raise ValueError(f'expected {x} got {v}')
        return v
    def ternary():
        c = coalesce()
        if peek() == '?':
            take('?'); a = ternary(); take(':'); b = ternary()
            return a if c else b
        return c
    def coalesce():
        a = comp()
        while peek() == '??':
            take(); b = comp(); a = a if a is not None else b
        return a
    def comp():
        a = add()
        while peek() in ('<', '>'):
            op = take(); b = add(); a = 1.0 if (a < b if op == '<' else a > b) else 0.0
        return a
    def add():
        a = mul()
        while peek() in ('+', '-'):
            op = take(); b = mul(); a = a + b if op == '+' else a - b
        return a
    def mul():
        a = unary()
        while peek() in ('*', '/'):
            op = take(); b = unary(); a = a * b if op == '*' else a / b
        return a
    def unary():
        if peek() == '-': take(); return -unary()
        return atom()
    def atom():
        x = take()
        if x == '(':
            v = ternary(); take(')'); return v
        if x == 'math.clamp':
            take('('); a = ternary(); take(','); lo = ternary(); take(','); hi = ternary(); take(')')
            return max(lo, min(hi, a))
        if re.match(r'\d', x): return float(x)
        return env.get(x)
    v = ternary()
    if pos[0] != len(t): raise ValueError('trailing ' + ' '.join(t[pos[0]:]))
    return v

if __name__ == '__main__':
    d = json.load(open(sys.argv[1]))['animations']
    for clip, a in d.items():
        for b, ch in a['bones'].items():
            for t in (0, 0.08, 0.175, 0.35, 10):
                env = {'q.anim_time': t, 'q.target_x_rotation': 0, 'q.target_y_rotation': 0}
                r = [round(evaluate(e, env), 2) for e in ch['rotation']]
                fp = [evaluate(e, dict(env, **{'v.is_first_person': 1.0})) for e in ch['rotation']]
                env2 = dict(env, **{'q.target_x_rotation': 30})
                p = [round(evaluate(e, env2), 2) for e in ch['rotation']]
                print(f'{clip.split(".")[-1]:8} {b:9} t={t:<6} {r}  first_person={fp}  look_down30={p}')

"""Tiny Molang evaluator (the subset smooth.py writes) - used only to check the generated clips offline."""
import math, re

TOKEN = re.compile(r'\s*(?:(\d+\.\d*|\.\d+|\d+)|([A-Za-z_][A-Za-z_0-9.]*)|(\?\?|>=|<=|==|!=|&&|\|\||[-+*/()<>?:,!]))')


def tokenize(s):
    out, i = [], 0
    s = s.strip()
    while i < len(s):
        m = TOKEN.match(s, i)
        if not m or m.end() == i:
            raise ValueError(f'bad Molang near: {s[i:i + 30]!r}')
        num, name, op = m.groups()
        out.append(('n', float(num)) if num else ('id', name.lower()) if name else ('op', op))
        i = m.end()
        while i < len(s) and s[i].isspace():
            i += 1
    return out


class Parser:
    def __init__(self, toks, env):
        self.t, self.i, self.env = toks, 0, env

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ('eof', None)

    def eat(self, v=None):
        tok = self.peek()
        if v is not None and tok[1] != v:
            raise ValueError(f'expected {v}, got {tok}')
        self.i += 1
        return tok

    def parse(self):
        v = self.ternary()
        if self.peek()[0] != 'eof':
            raise ValueError(f'trailing {self.peek()}')
        return v

    def ternary(self):
        c = self.coalesce()
        if self.peek() == ('op', '?'):
            self.eat('?')
            a = self.ternary()
            self.eat(':')
            b = self.ternary()
            return a if c else b
        return c

    def coalesce(self):
        a = self.logic()
        while self.peek() == ('op', '??'):
            self.eat('??')
            b = self.logic()
            a = b if a is None else a
        return a

    def logic(self):
        a = self.cmp()
        while self.peek()[1] in ('&&', '||'):
            op = self.eat()[1]
            b = self.cmp()
            a = float(bool(a) and bool(b)) if op == '&&' else float(bool(a) or bool(b))
        return a

    def cmp(self):
        a = self.add()
        while self.peek()[1] in ('<', '>', '<=', '>=', '==', '!='):
            op = self.eat()[1]
            b = self.add()
            a = float({'<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b, '==': a == b, '!=': a != b}[op])
        return a

    def add(self):
        a = self.mul()
        while self.peek()[1] in ('+', '-'):
            op = self.eat()[1]
            b = self.mul()
            a = a + b if op == '+' else a - b
        return a

    def mul(self):
        a = self.unary()
        while self.peek()[1] in ('*', '/'):
            op = self.eat()[1]
            b = self.unary()
            a = a * b if op == '*' else a / b
        return a

    def unary(self):
        if self.peek() == ('op', '-'):
            self.eat()
            return -self.unary()
        if self.peek() == ('op', '!'):
            self.eat()
            return float(not self.unary())
        return self.atom()

    def atom(self):
        kind, v = self.eat()
        if kind == 'n':
            return v
        if kind == 'op' and v == '(':
            x = self.ternary()
            self.eat(')')
            return x
        if kind == 'id':
            if self.peek() == ('op', '('):
                self.eat('(')
                args = []
                if self.peek() != ('op', ')'):
                    args.append(self.ternary())
                    while self.peek() == ('op', ','):
                        self.eat(',')
                        args.append(self.ternary())
                self.eat(')')
                return FUNCS[v](*args)
            name = v.replace('query.', 'q.').replace('variable.', 'v.')
            if name not in self.env:
                return None if name.startswith('v.') else 0.0
            return self.env[name]
        raise ValueError(f'unexpected {kind} {v}')


FUNCS = {
    'math.mod': lambda a, b: math.fmod(a, b),
    'math.lerp': lambda a, b, t: a + (b - a) * t,
    'math.clamp': lambda x, lo, hi: min(max(x, lo), hi),
    'math.hermite_blend': lambda t: 3 * t * t - 2 * t * t * t,
}


def ev(expr, env):
    if isinstance(expr, (int, float)):
        return float(expr)
    return Parser(tokenize(expr), env).parse()

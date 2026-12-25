// VM runtime: the interpreter that is put into a locked script file. Every build gets new opcode numbers and new
// names, so what one build's bytecode means can't be read off another build.
//
// Bytecode is a stack machine. A "unit" = one protected function plus the functions written inside it:
//   { c: code numbers (xor-scrambled with seed s), k: constants, f: [[entryPc, slots, params, flags], ...], s }
// flags: 1 = arrow (keeps the outer `this`), 2 = async, 4 = rest parameter.
// Variables live in environments (arrays): env[0] = the outer environment, env[1..] = variables.

export const OPS = [
  'CONST', 'UNDEF', 'THIS', 'POP', 'DUP', 'DUP2', 'SWAP', 'LOAD', 'STORE', 'OLOAD', 'OSTORE', 'GLOAD', 'GTYPEOF',
  'GSTORE', 'GET', 'SET', 'DEL', 'BIN', 'UN', 'JMP', 'JF', 'JT', 'JFK', 'JTK', 'JNK', 'JNUL', 'CALL', 'CALLM', 'CALLA',
  'CALLMA', 'NEW', 'NEWA', 'ARR', 'APUSH', 'ASPREAD', 'OBJ', 'OSET', 'OSPREAD', 'OREST', 'CLOS', 'RET', 'THROW', 'TRY',
  'ENDTRY', 'EPUSH', 'EPOP', 'ECOPY', 'ITER', 'INEXT', 'KEYS', 'AWAIT', 'NOP',
];
export const BINS = ['+', '-', '*', '/', '%', '**', '==', '!=', '===', '!==', '<', '>', '<=', '>=', '&', '|', '^', '<<', '>>', '>>>', 'in', 'instanceof'];
export const UNS = ['!', '-', '+', '~', 'typeof', 'void', 'num', 'str'];

// Distinct random numbers for a list of names.
function numbering(names, rand, lo, hi) {
  const used = new Set();
  const out = {};
  for (const name of names) {
    let n;
    do n = lo + Math.floor(rand() * (hi - lo)); while (used.has(n));
    used.add(n);
    out[name] = n;
  }
  return out;
}

// A fresh numbering + fresh names for one build.
export function makeVmSpec(rand, ident) {
  const letters = [...'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'];
  for (let i = letters.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [letters[i], letters[j]] = [letters[j], letters[i]];
  }
  return {
    op: numbering(OPS, rand, 1, 997),
    bin: numbering(BINS, rand, 1, 251),
    un: numbering(UNS, rand, 1, 251),
    alphabet: letters.slice(0, 32).join(''),
    names: { cache: ident(), load: ident(), mk: ident(), call: ident(), run: ident(), runA: ident(), tab: ident() },
  };
}

const BIN_JS = {
  '+': 'x + y', '-': 'x - y', '*': 'x * y', '/': 'x / y', '%': 'x % y', '**': 'x ** y', '==': 'x == y', '!=': 'x != y',
  '===': 'x === y', '!==': 'x !== y', '<': 'x < y', '>': 'x > y', '<=': 'x <= y', '>=': 'x >= y', '&': 'x & y',
  '|': 'x | y', '^': 'x ^ y', '<<': 'x << y', '>>': 'x >> y', '>>>': 'x >>> y', in: 'x in y', instanceof: 'x instanceof y',
};
const UN_JS = { '!': '!x', '-': '-x', '+': '+x', '~': '~x', typeof: 'typeof x', void: 'void x', num: '+x', str: '`${x}`' };

function shuffled(list, rand) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// The interpreter source for one build. `tabExpr` is the array of unit strings.
export function vmRuntimeSource(spec, rand, tabExpr) {
  const { op, bin, un, names: N } = spec;
  const binCases = shuffled(Object.keys(BIN_JS), rand).map((b) => `case ${bin[b]}: st.push(${BIN_JS[b]}); break;`).join('\n');
  const unCases = shuffled(Object.keys(UN_JS), rand).map((u) => `case ${un[u]}: st.push(${UN_JS[u]}); break;`).join('\n');
  const cases = (isAsync) => shuffled([
    `case ${op.CONST}: st.push(k[c[pc++]]); break;`,
    `case ${op.UNDEF}: st.push(undefined); break;`,
    `case ${op.THIS}: st.push(self); break;`,
    `case ${op.POP}: st.pop(); break;`,
    `case ${op.DUP}: st.push(st[st.length - 1]); break;`,
    `case ${op.DUP2}: x = st[st.length - 2]; y = st[st.length - 1]; st.push(x, y); break;`,
    `case ${op.SWAP}: y = st.pop(); x = st.pop(); st.push(y, x); break;`,
    `case ${op.LOAD}: x = env; for (y = c[pc++]; y > 0; y--) x = x[0]; st.push(x[c[pc++]]); break;`,
    `case ${op.STORE}: x = env; for (y = c[pc++]; y > 0; y--) x = x[0]; x[c[pc++]] = st[st.length - 1]; break;`,
    `case ${op.OLOAD}: st.push(acc[c[pc++]]()); break;`,
    `case ${op.OSTORE}: acc[c[pc++]](st[st.length - 1]); break;`,
    `case ${op.GLOAD}: x = k[c[pc++]]; if (!(x in globalThis)) throw new ReferenceError(x + " is not defined"); st.push(globalThis[x]); break;`,
    `case ${op.GTYPEOF}: st.push(typeof globalThis[k[c[pc++]]]); break;`,
    `case ${op.GSTORE}: globalThis[k[c[pc++]]] = st[st.length - 1]; break;`,
    `case ${op.GET}: y = st.pop(); x = st.pop(); st.push(x[y]); break;`,
    `case ${op.SET}: z = st.pop(); y = st.pop(); x = st.pop(); x[y] = z; st.push(z); break;`,
    `case ${op.DEL}: y = st.pop(); x = st.pop(); st.push(delete x[y]); break;`,
    `case ${op.BIN}: y = st.pop(); x = st.pop(); switch (c[pc++]) {\n${binCases}\ndefault: throw new Error("vm"); } break;`,
    `case ${op.UN}: x = st.pop(); switch (c[pc++]) {\n${unCases}\ndefault: throw new Error("vm"); } break;`,
    `case ${op.JMP}: pc = c[pc]; break;`,
    `case ${op.JF}: x = c[pc++]; if (!st.pop()) pc = x; break;`,
    `case ${op.JT}: x = c[pc++]; if (st.pop()) pc = x; break;`,
    `case ${op.JFK}: x = c[pc++]; if (!st[st.length - 1]) pc = x; else st.pop(); break;`,
    `case ${op.JTK}: x = c[pc++]; if (st[st.length - 1]) pc = x; else st.pop(); break;`,
    `case ${op.JNK}: x = c[pc++]; if (st[st.length - 1] != null) pc = x; else st.pop(); break;`,
    `case ${op.JNUL}: x = c[pc++]; y = c[pc++]; if (st[st.length - 1] == null) { st.length -= x; st.push(undefined); pc = y; } break;`,
    `case ${op.CALL}: x = c[pc++]; y = st.splice(st.length - x, x); z = st.pop(); st.push(Reflect.apply(z, undefined, y)); break;`,
    `case ${op.CALLM}: x = c[pc++]; y = st.splice(st.length - x, x); z = st.pop(); x = st.pop(); st.push(Reflect.apply(z, x, y)); break;`,
    `case ${op.CALLA}: y = st.pop(); z = st.pop(); st.push(Reflect.apply(z, undefined, y)); break;`,
    `case ${op.CALLMA}: y = st.pop(); z = st.pop(); x = st.pop(); st.push(Reflect.apply(z, x, y)); break;`,
    `case ${op.NEW}: x = c[pc++]; y = st.splice(st.length - x, x); z = st.pop(); st.push(Reflect.construct(z, y)); break;`,
    `case ${op.NEWA}: y = st.pop(); z = st.pop(); st.push(Reflect.construct(z, y)); break;`,
    `case ${op.ARR}: x = c[pc++]; st.push(st.splice(st.length - x, x)); break;`,
    `case ${op.APUSH}: x = st.pop(); st[st.length - 1].push(x); break;`,
    `case ${op.ASPREAD}: x = st.pop(); y = st[st.length - 1]; for (z of x) y.push(z); break;`,
    `case ${op.OBJ}: st.push({}); break;`,
    `case ${op.OSET}: z = st.pop(); y = st.pop(); Object.defineProperty(st[st.length - 1], y, { value: z, writable: true, enumerable: true, configurable: true }); break;`,
    `case ${op.OSPREAD}: x = st.pop(); Object.assign(st[st.length - 1], x); break;`,
    `case ${op.OREST}: y = st.pop(); x = st.pop(); z = Object.assign({}, x); for (const q of y) delete z[q]; st.push(z); break;`,
    `case ${op.CLOS}: st.push(${N.mk}(u, c[pc++], env, self, acc)); break;`,
    `case ${op.RET}: return st.pop();`,
    `case ${op.THROW}: throw st.pop();`,
    `case ${op.TRY}: (hs || (hs = [])).push([c[pc++], st.length, env]); break;`,
    `case ${op.ENDTRY}: hs.pop(); break;`,
    `case ${op.EPUSH}: x = new Array(c[pc++] + 1); x[0] = env; env = x; break;`,
    `case ${op.EPOP}: env = env[0]; break;`,
    `case ${op.ECOPY}: env = env.slice(); break;`,
    `case ${op.ITER}: x = st.pop(); st.push(x[Symbol.iterator]()); break;`,
    `case ${op.INEXT}: x = c[pc++]; y = st[st.length - 1].next(); if (y.done) { st.pop(); pc = x; } else st.push(y.value); break;`,
    `case ${op.KEYS}: x = st.pop(); y = []; for (const q in x) y.push(q); st.push(y[Symbol.iterator]()); break;`,
    isAsync ? `case ${op.AWAIT}: st.push(await st.pop()); break;` : `case ${op.AWAIT}: throw new Error("vm");`,
    `case ${op.NOP}: break;`,
  ], rand).join('\n');

  const runner = (name, isAsync) => `${isAsync ? 'async ' : ''}function ${name}(u, fi, penv, self, a, acc) {
  const c = u.c, k = u.k, f = u.f[fi];
  let pc = f[0];
  let env = new Array(f[1] + 1);
  env[0] = penv;
  const np = f[2];
  for (let i = 0; i < np; i++) env[i + 1] = a[i];
  if (f[3] & 4) env[np + 1] = Array.prototype.slice.call(a, np);
  const st = [];
  let hs = null, x, y, z;
  for (;;) {
    try {
      for (;;) {
        switch (c[pc++]) {
${cases(isAsync)}
default: throw new Error("vm");
        }
      }
    } catch (e) {
      if (!hs || !hs.length) throw e;
      x = hs.pop(); pc = x[0]; st.length = x[1]; env = x[2]; st.push(e);
    }
  }
}`;

  return `const ${N.tab} = ${tabExpr};
const ${N.cache} = [];
function ${N.load}(i) {
  let u = ${N.cache}[i];
  if (u) return u;
  const j = JSON.parse(${N.tab}[i]);
  const t = j.c, a = ${JSON.stringify(spec.alphabet)}, r = [], c = [];
  for (let q = 0; q < 32; q++) r[a.charCodeAt(q)] = q;
  let s = j.s >>> 0, v;
  for (let p = 0; p < t.length;) {
    if (t.charCodeAt(p) === 126) {
      v = 0;
      for (let q = 1; q <= 6; q++) v = v * 32 + r[t.charCodeAt(p + q)];
      p += 7;
    } else {
      v = (r[t.charCodeAt(p)] << 10) | (r[t.charCodeAt(p + 1)] << 5) | r[t.charCodeAt(p + 2)];
      p += 3;
    }
    s = (Math.imul(s, 1103515245) + 12345) >>> 0;
    c.push(v ^ (s >>> 17));
  }
  u = { c, k: j.k, f: j.f };
  ${N.cache}[i] = u;
  return u;
}
function ${N.mk}(u, fi, env, self, acc) {
  const f = u.f[fi];
  const run = f[3] & 2 ? ${N.runA} : ${N.run};
  if (f[3] & 1) return (...a) => run(u, fi, env, self, a, acc);
  return function (...a) { return run(u, fi, env, this, a, acc); };
}
function ${N.call}(i, self, a, acc) {
  const u = ${N.load}(i);
  return (u.f[0][3] & 2 ? ${N.runA} : ${N.run})(u, 0, null, self, a, acc);
}
${runner(N.run, false)}
${runner(N.runA, true)}
`;
}

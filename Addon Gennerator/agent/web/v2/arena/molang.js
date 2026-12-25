// Molang (ภาษาสูตรของ Bedrock) ฉบับย่อสำหรับสนามทดลอง: อนิเมชัน · คอนโทรลเลอร์ · สคริปต์ของเอนทิตี้ · เรนเดอร์คอนโทรลเลอร์
// แปลงข้อความเป็นฟังก์ชันครั้งเดียว (แคชไว้) แล้วเรียกซ้ำทุกเฟรมด้วย ctx = { q(name, args), v, t, c, this, arrays, arrow(ref) }
// ชื่อไม่สนตัวพิมพ์ · ตรีโกณใช้องศา (แบบเกม) · ตัวแปรที่ไม่เคยตั้ง = 0 · คิวรีที่สนามไม่รู้จัก = 0
const cache = new Map();

export const num = (x) => (typeof x === "number" ? (Number.isFinite(x) ? x : 0) : typeof x === "boolean" ? +x : 0);
export const truthy = (x) => (typeof x === "string" ? x !== "" : num(x) !== 0);

export function compile(src) {
  if (typeof src === "number") return () => src;
  if (typeof src === "boolean") return src ? () => 1 : () => 0;
  if (src == null || src === "") return () => 0;
  const key = String(src);
  let f = cache.get(key);
  if (!f) {
    try { f = build(key); } catch (e) { f = () => 0; f.error = e.message; }
    f.src = key;
    cache.set(key, f);
  }
  return f;
}
/** ข้อความที่เป็นตัวเลขล้วน → ตัวเลข (ไม่ต้องคำนวณซ้ำทุกเฟรม) */
export function constant(src) {
  if (typeof src === "number") return src;
  if (typeof src === "string" && /^\s*-?(\d+\.?\d*|\.\d+)f?\s*$/i.test(src)) return parseFloat(src);
  return null;
}
/** รันสคริปต์หลายบรรทัด (initialize / pre_animation / on_entry) */
export function run(list, ctx) {
  if (list == null) return;
  for (const s of Array.isArray(list) ? list : [list]) if (typeof s === "string") compile(s)(ctx);
}

/* ---------------- ตัดคำ ---------------- */
const OPS = ["&&", "||", "==", "!=", "<=", ">=", "??", "->", "+", "-", "*", "/", "(", ")", "[", "]", "{", "}", ",", ";", "!", "<", ">", "?", ":", "="];
function lex(s) {
  const out = [];
  let i = 0;
  while (i < s.length) {
    const ch = s[i];
    if (/\s/.test(ch)) { i++; continue; }
    let m = /^(\d+\.?\d*|\.\d+)f?/i.exec(s.slice(i, i + 40));
    if (m && !(ch === "." && !/\d/.test(s[i + 1]))) { out.push({ k: "n", v: parseFloat(m[1]) }); i += m[0].length; continue; }
    if (ch === "'") {
      const j = s.indexOf("'", i + 1);
      if (j < 0) throw new Error("ข้อความไม่มี ' ปิด");
      out.push({ k: "s", v: s.slice(i + 1, j) });
      i = j + 1;
      continue;
    }
    m = /^[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)*/i.exec(s.slice(i, i + 200));
    if (m) { out.push({ k: "id", v: m[0].toLowerCase() }); i += m[0].length; continue; }
    const op = OPS.find((o) => s.startsWith(o, i));
    if (!op) throw new Error(`อักษรแปลก "${ch}"`);
    out.push({ k: "op", v: op });
    i += op.length;
  }
  return out;
}

/* ---------------- คณิต (องศา) ---------------- */
const R = Math.PI / 180;
const ease = (f) => (a, b, t) => a + (b - a) * f(Math.max(0, Math.min(1, num(t))));
const inOut = (fin) => (t) => (t < 0.5 ? fin(t * 2) / 2 : 1 - fin((1 - t) * 2) / 2);
const outOf = (fin) => (t) => 1 - fin(1 - t);
const EASE_IN = {
  quad: (t) => t * t, cubic: (t) => t ** 3, quart: (t) => t ** 4, quint: (t) => t ** 5,
  sine: (t) => 1 - Math.cos((t * Math.PI) / 2), expo: (t) => (t === 0 ? 0 : 2 ** (10 * t - 10)),
  circ: (t) => 1 - Math.sqrt(1 - t * t), back: (t) => 2.70158 * t ** 3 - 1.70158 * t * t,
  elastic: (t) => (t === 0 || t === 1 ? t : -(2 ** (10 * t - 10)) * Math.sin((t * 10 - 10.75) * ((2 * Math.PI) / 3))),
  bounce: (t) => 1 - bounceOut(1 - t),
};
function bounceOut(t) {
  const n = 7.5625, d = 2.75;
  if (t < 1 / d) return n * t * t;
  if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75;
  if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375;
  return n * (t -= 2.625 / d) * t + 0.984375;
}
const wrap180 = (a) => { a = num(a) % 360; if (a >= 180) a -= 360; if (a < -180) a += 360; return a; };
const rnd = (a, b) => num(a) + Math.random() * (num(b) - num(a));
export const MATH = {
  abs: Math.abs, ceil: Math.ceil, floor: Math.floor, round: Math.round, trunc: Math.trunc, sign: Math.sign,
  sin: (a) => Math.sin(num(a) * R), cos: (a) => Math.cos(num(a) * R),
  asin: (a) => Math.asin(num(a)) / R, acos: (a) => Math.acos(num(a)) / R, atan: (a) => Math.atan(num(a)) / R,
  atan2: (y, x) => Math.atan2(num(y), num(x)) / R,
  sqrt: (a) => Math.sqrt(Math.max(0, num(a))), pow: (a, b) => num(a) ** num(b), exp: (a) => Math.exp(num(a)), ln: (a) => Math.log(num(a)),
  min: (a, b) => Math.min(num(a), num(b)), max: (a, b) => Math.max(num(a), num(b)),
  clamp: (v, a, b) => Math.max(num(a), Math.min(num(b), num(v))),
  lerp: (a, b, t) => num(a) + (num(b) - num(a)) * num(t),
  lerprotate: (a, b, t) => num(a) + wrap180(num(b) - num(a)) * num(t),
  inverse_lerp: (a, b, v) => (num(b) === num(a) ? 0 : (num(v) - num(a)) / (num(b) - num(a))),
  mod: (a, b) => (num(b) === 0 ? 0 : num(a) % num(b)),
  hermite_blend: (t) => 3 * num(t) ** 2 - 2 * num(t) ** 3,
  min_angle: wrap180, copy_sign: (a, b) => Math.abs(num(a)) * (num(b) < 0 ? -1 : 1),
  random: rnd, random_integer: (a, b) => Math.round(rnd(a, b)),
  die_roll: (n, a, b) => { let s = 0; for (let i = 0; i < num(n); i++) s += rnd(a, b); return s; },
  die_roll_integer: (n, a, b) => { let s = 0; for (let i = 0; i < num(n); i++) s += Math.round(rnd(a, b)); return s; },
};
for (const [k, f] of Object.entries(EASE_IN)) {
  MATH[`ease_in_${k}`] = ease(f);
  MATH[`ease_out_${k}`] = ease(outOf(f));
  MATH[`ease_in_out_${k}`] = ease(inOut(f));
}

/* ---------------- แปลงเป็นฟังก์ชัน ---------------- */
const BRK = Symbol("break"), CONT = Symbol("continue");

function build(src) {
  const tk = lex(src);
  let p = 0;
  const peek = (v) => tk[p] && tk[p].k === "op" && tk[p].v === v;
  const eat = (v) => { if (peek(v)) { p++; return true; } return false; };
  const need = (v) => { if (!eat(v)) throw new Error(`ต้องมี "${v}"`); };

  function statements(end) {
    const list = [];
    let semis = 0;
    while (p < tk.length && !(end && peek(end))) {
      if (eat(";")) { semis++; continue; }
      list.push(statement());
    }
    return { list, semis };
  }
  function statement() {
    const t = tk[p];
    if (t.k === "id" && t.v === "return") { p++; const e = expr(); return (ctx, st) => { st.ret = e(ctx); }; }
    if (t.k === "id" && t.v === "break") { p++; return (ctx, st) => { st.flow = BRK; }; }
    if (t.k === "id" && t.v === "continue") { p++; return (ctx, st) => { st.flow = CONT; }; }
    const e = expr();
    const f = (ctx) => { e(ctx); };
    f.value = e;
    return f;
  }
  const runList = (list, ctx, st) => { for (const s of list) { s(ctx, st); if (st.ret !== undefined || st.flow) return; } };

  const expr = () => assign();
  function assign() {
    const left = ternary();
    if (peek("=") && left.ref) {
      p++;
      const right = assign(), [scope, key] = left.ref;
      return (ctx) => { const v = right(ctx); (ctx[scope] ??= {})[key] = v; return v; };
    }
    return left;
  }
  function ternary() {
    const c = coalesce();
    if (!eat("?")) return c;
    const a = ternary();
    if (!eat(":")) return (ctx) => (truthy(c(ctx)) ? a(ctx) : 0);
    const b = ternary();
    return (ctx) => (truthy(c(ctx)) ? a(ctx) : b(ctx));
  }
  function coalesce() {
    let l = or();
    while (eat("??")) { const a = l, b = or(); l = (ctx) => { const v = a(ctx); return v === undefined || v === null ? b(ctx) : v; }; }
    return l;
  }
  function or() {
    let l = and();
    while (eat("||")) { const a = l, b = and(); l = (ctx) => (truthy(a(ctx)) || truthy(b(ctx)) ? 1 : 0); }
    return l;
  }
  function and() {
    let l = eq();
    while (eat("&&")) { const a = l, b = eq(); l = (ctx) => (truthy(a(ctx)) && truthy(b(ctx)) ? 1 : 0); }
    return l;
  }
  const same = (x, y) => (typeof x === "string" || typeof y === "string" ? String(x ?? "") === String(y ?? "") && typeof x === typeof y : num(x) === num(y));
  function eq() {
    let l = rel();
    for (;;) {
      if (eat("==")) { const a = l, b = rel(); l = (ctx) => (same(a(ctx), b(ctx)) ? 1 : 0); continue; }
      if (eat("!=")) { const a = l, b = rel(); l = (ctx) => (same(a(ctx), b(ctx)) ? 0 : 1); continue; }
      return l;
    }
  }
  function rel() {
    let l = add();
    for (;;) {
      const op = ["<=", ">=", "<", ">"].find((o) => peek(o));
      if (!op) return l;
      p++;
      const a = l, b = add();
      l = op === "<" ? (ctx) => +(num(a(ctx)) < num(b(ctx))) : op === ">" ? (ctx) => +(num(a(ctx)) > num(b(ctx)))
        : op === "<=" ? (ctx) => +(num(a(ctx)) <= num(b(ctx))) : (ctx) => +(num(a(ctx)) >= num(b(ctx)));
    }
  }
  function add() {
    let l = mul();
    for (;;) {
      if (eat("+")) { const a = l, b = mul(); l = (ctx) => num(a(ctx)) + num(b(ctx)); continue; }
      if (eat("-")) { const a = l, b = mul(); l = (ctx) => num(a(ctx)) - num(b(ctx)); continue; }
      return l;
    }
  }
  function mul() {
    let l = unary();
    for (;;) {
      if (eat("*")) { const a = l, b = unary(); l = (ctx) => num(a(ctx)) * num(b(ctx)); continue; }
      if (eat("/")) { const a = l, b = unary(); l = (ctx) => { const d = num(b(ctx)); return d === 0 ? 0 : num(a(ctx)) / d; }; continue; }
      return l;
    }
  }
  function unary() {
    if (eat("!")) { const a = unary(); return (ctx) => (truthy(a(ctx)) ? 0 : 1); }
    if (eat("-")) { const a = unary(); return (ctx) => -num(a(ctx)); }
    if (eat("+")) return unary();
    return postfix();
  }
  function postfix() {
    let l = primary();
    for (;;) {
      if (eat("[")) {
        const a = l, i = expr();
        need("]");
        l = (ctx) => { const arr = a(ctx); if (!Array.isArray(arr) || !arr.length) return 0; const k = Math.floor(num(i(ctx))); return arr[((k % arr.length) + arr.length) % arr.length]; };
        continue;
      }
      if (eat("->")) {
        const a = l, b = primary();
        l = (ctx) => { const ref = a(ctx); const other = ref && ctx.arrow?.(ref); return other ? b(other) : 0; };
        continue;
      }
      return l;
    }
  }
  function args() {
    const out = [];
    if (eat(")")) return out;
    do out.push(peek("{") ? block() : expr()); while (eat(","));
    need(")");
    return out;
  }
  function block() {
    need("{");
    const { list } = statements("}");
    need("}");
    const f = (ctx, st) => runList(list, ctx, st);
    f.isBlock = true;
    return f;
  }
  function primary() {
    const t = tk[p++];
    if (!t) throw new Error("สูตรจบกลางคัน");
    if (t.k === "n") { const v = t.v; return () => v; }
    if (t.k === "s") { const v = t.v; return () => v; }
    if (t.k === "op" && t.v === "(") { const e = expr(); need(")"); return e; }
    if (t.k === "op" && t.v === "{") { p--; const b = block(); return (ctx) => { const st = {}; b(ctx, st); return st.ret ?? 0; }; }
    if (t.k !== "id") throw new Error(`ไม่คาดว่าจะเจอ "${t.v}"`);
    const name = t.v;
    const call = eat("(") ? args() : null;
    return ident(name, call);
  }
  function ident(name, call) {
    const dot = name.indexOf(".");
    const head = dot < 0 ? name : name.slice(0, dot), rest = dot < 0 ? "" : name.slice(dot + 1);
    if (name === "true") return () => 1;
    if (name === "false") return () => 0;
    if (name === "this") return (ctx) => ctx.this ?? 0;
    if (name === "loop" && call) {
      const [n, body] = call;
      return (ctx) => { const st = {}; const max = Math.min(1024, num(n(ctx))); for (let i = 0; i < max; i++) { st.flow = null; body(ctx, st); if (st.ret !== undefined || st.flow === BRK) break; } return 0; };
    }
    if (name === "for_each" && call) {
      const [v, list, body] = call;
      return (ctx) => { const arr = list(ctx); if (!Array.isArray(arr) || !v.ref) return 0; const st = {}; for (const x of arr) { st.flow = null; (ctx[v.ref[0]] ??= {})[v.ref[1]] = x; body(ctx, st); if (st.ret !== undefined || st.flow === BRK) break; } return 0; };
    }
    const A = call ?? [];
    const ev = (ctx) => A.map((a) => a(ctx));
    switch (head) {
      case "q": case "query":
        return (ctx) => ctx.q?.(rest, ev(ctx)) ?? 0;
      case "math": {
        if (rest === "pi") return () => Math.PI;
        const f = MATH[rest];
        if (!f) return () => 0;
        return (ctx) => num(f(...ev(ctx)));
      }
      case "v": case "variable": case "t": case "temp": case "c": case "context": {
        const scope = head[0];
        const f = (ctx) => ctx[scope]?.[rest];
        f.ref = [scope, rest];
        return f;
      }
      case "geometry": case "texture": case "material":
        return () => name;
      case "array":
        return (ctx) => ctx.arrays?.[name] ?? [];
      default:
        return () => 0;
    }
  }

  const { list, semis } = statements(null);
  if (p < tk.length) throw new Error(`เหลือ "${tk[p].v}"`);
  if (list.length === 1 && semis === 0 && list[0].value) return list[0].value;     // สูตรสั้น (ไม่มี ;) = ค่าของสูตร
  return (ctx) => { const st = {}; runList(list, ctx, st); return st.ret ?? 0; };
}

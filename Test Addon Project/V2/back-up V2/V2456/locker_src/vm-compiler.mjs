// VM compiler: turns one JavaScript function (Babel AST) — and the functions written inside it — into bytecode for
// the interpreter in vm-runtime.mjs. Anything it doesn't support throws Unsupported, and the caller leaves that
// function as normal JavaScript (so a locked addon never breaks because of the VM).
//
// Supported: let/const/var, functions and arrows (also async + await), closures (each loop round gets its own
// variables, like real JS), if/for/for-of/for-in/while/do/switch, break/continue, return, throw, try/catch,
// objects/arrays with spread, destructuring, default and rest parameters, optional chaining, template strings,
// regex literals, compound and logical assignment, ++/--.
// Not supported (function stays normal JS): classes, generators, labels, try/finally, getters/setters in object
// literals, `arguments`, `super`, new.target, tagged templates, BigInt, import(), for await, `delete name`.

export class Unsupported extends Error {}

const fail = (node, what) => {
  throw new Unsupported(`${what} (line ${node?.loc?.start?.line ?? '?'})`);
};

const ASSIGN_OPS = { '+=': '+', '-=': '-', '*=': '*', '/=': '/', '%=': '%', '**=': '**', '<<=': '<<', '>>=': '>>', '>>>=': '>>>', '&=': '&', '|=': '|', '^=': '^' };

// Code numbers → text: each number xor a 15-bit key stream, then 3 letters of a 32-letter alphabet (shuffled for
// every build); numbers of 32768 and up (only in very long code) take "~" + 6 letters.
function encodeCode(code, seed, alphabet) {
  let s = seed >>> 0;
  let out = '';
  for (const n of code) {
    s = (Math.imul(s, 1103515245) + 12345) >>> 0;
    const v = n ^ (s >>> 17);
    if (v < 32768) out += alphabet[v >> 10] + alphabet[(v >> 5) & 31] + alphabet[v & 31];
    else {
      out += '~';
      for (let q = 5; q >= 0; q--) out += alphabet[Math.floor(v / 32 ** q) % 32];
    }
  }
  return out;
}

// Names declared by a pattern (let { a, b: [c] } = ... → a, c).
function patternNames(node, out = []) {
  if (!node) return out;
  switch (node.type) {
    case 'Identifier': out.push(node.name); break;
    case 'ObjectPattern': for (const p of node.properties) patternNames(p.type === 'RestElement' ? p.argument : p.value, out); break;
    case 'ArrayPattern': for (const e of node.elements) if (e) patternNames(e.type === 'RestElement' ? e.argument : e, out); break;
    case 'AssignmentPattern': patternNames(node.left, out); break;
    case 'RestElement': patternNames(node.argument, out); break;
    default: break;
  }
  return out;
}

const isFunction = (n) => n && (n.type === 'FunctionDeclaration' || n.type === 'FunctionExpression' || n.type === 'ArrowFunctionExpression' || n.type === 'ObjectMethod' || n.type === 'ClassMethod');

// `var` names of a function body (not inside nested functions).
function varNames(node, out = new Set()) {
  if (!node || typeof node !== 'object') return out;
  if (Array.isArray(node)) {
    for (const n of node) varNames(n, out);
    return out;
  }
  if (isFunction(node)) return out;
  if (node.type === 'VariableDeclaration' && node.kind === 'var') for (const d of node.declarations) patternNames(d.id, out instanceof Set ? [] : out).forEach((n) => out.add(n));
  for (const key of Object.keys(node)) {
    if (key === 'loc' || key === 'start' || key === 'end' || key === 'leadingComments' || key === 'trailingComments' || key === 'innerComments' || key === 'extra') continue;
    const v = node[key];
    if (v && typeof v === 'object') varNames(v, out);
  }
  return out;
}

// let/const/function declared directly in a list of statements.
function lexicalNames(stmts) {
  const out = [];
  for (const s of stmts) {
    if (s.type === 'VariableDeclaration' && s.kind !== 'var') for (const d of s.declarations) patternNames(d.id, out);
    else if (s.type === 'FunctionDeclaration') out.push(s.id.name);
    else if (s.type === 'ClassDeclaration') fail(s, 'class');
  }
  return out;
}

class FnBuf {
  constructor() {
    this.code = [];
    this.relocs = []; // positions holding a jump target inside this function
  }
}

export class UnitCompiler {
  // spec: opcode numbering from makeVmSpec; isOuter(name): whether a binding with that name exists around the
  // protected function (it is reached through accessor functions the stub passes in); otherwise names are globals.
  constructor({ spec, isOuter, seed }) {
    this.spec = spec;
    this.isOuter = isOuter;
    this.seed = seed >>> 0;
    this.funcs = []; // [buf, slots, params, flags]
    this.consts = [];
    this.constIndex = new Map();
    this.acc = []; // [{ name, set }]
    this.accIndex = new Map();
    this.fn = null; // current function context
  }

  // ---- output ----

  emit(op, ...operands) {
    const n = this.spec.op[op];
    if (n === undefined) throw new Error('bad op ' + op);
    this.fn.buf.code.push(n, ...operands);
  }

  label() {
    return { pos: null, refs: [] };
  }

  // A jump-like op: extra operands first, the target last.
  jump(op, target, ...extra) {
    this.emit(op, ...extra);
    const at = this.fn.buf.code.length;
    this.fn.buf.code.push(0);
    this.fn.buf.relocs.push(at);
    if (target.pos !== null) this.fn.buf.code[at] = target.pos;
    else target.refs.push(at);
  }

  place(target) {
    target.pos = this.fn.buf.code.length;
    for (const at of target.refs) this.fn.buf.code[at] = target.pos;
  }

  constant(value) {
    const key = typeof value + ':' + String(value);
    let i = this.constIndex.get(key);
    if (i === undefined) {
      i = this.consts.length;
      this.consts.push(value);
      this.constIndex.set(key, i);
    }
    return i;
  }

  accessor(name, set) {
    const key = (set ? 's:' : 'g:') + name;
    let i = this.accIndex.get(key);
    if (i === undefined) {
      i = this.acc.length;
      this.acc.push({ name, set });
      this.accIndex.set(key, i);
    }
    return i;
  }

  // ---- functions ----

  // Compiles a function node; returns its index in the unit. `asRoot`: the protected function itself.
  compileFunction(node, { selfName = null } = {}) {
    if (node.generator) fail(node, 'generator');
    if (node.type === 'ObjectMethod' && node.kind !== 'method') fail(node, 'getter/setter');
    if (node.type === 'ClassMethod' && (node.kind !== 'method')) fail(node, 'class constructor/getter/setter');
    const index = this.funcs.length;
    const entry = [new FnBuf(), 0, 0, 0];
    this.funcs.push(entry);
    const parent = this.fn;
    const ctx = {
      buf: entry[0],
      parent,
      parentDepth: parent ? parent.depth : 0,
      depth: 0,
      scopes: [],
      slots: 0,
      isAsync: Boolean(node.async),
      control: [],
      temps: 0,
    };
    this.fn = ctx;
    const fnScope = { vars: new Map(), level: 0 };
    ctx.scopes.push(fnScope);
    const declare = (name) => {
      if (!fnScope.vars.has(name)) fnScope.vars.set(name, ++ctx.slots);
      return fnScope.vars.get(name);
    };

    // parameters: slots 1..n hold the raw arguments, then the rest array
    const params = node.params;
    let restParam = null;
    const plain = [];
    params.forEach((p, i) => {
      if (p.type === 'RestElement') {
        if (i !== params.length - 1) fail(p, 'rest not last');
        restParam = p.argument;
      } else plain.push(p);
    });
    const np = plain.length;
    const rawSlots = plain.map((p, i) => (p.type === 'Identifier' ? declare(p.name) : declare('\u0000p' + i)));
    let restSlot = 0;
    if (restParam) restSlot = restParam.type === 'Identifier' ? declare(restParam.name) : declare('\u0000rest');
    if (restSlot && restSlot !== np + 1) fail(node, 'parameter names repeat');
    rawSlots.forEach((s, i) => {
      if (s !== i + 1) fail(node, 'parameter names repeat');
    });

    // names declared in the body
    const body = node.body.type === 'BlockStatement' ? node.body.body : null;
    for (const p of [...plain, ...(restParam ? [restParam] : [])]) for (const n of patternNames(p)) declare(n);
    if (body) {
      for (const n of varNames(body)) declare(n);
      for (const n of lexicalNames(body)) declare(n);
    }
    if (selfName && !fnScope.vars.has(selfName)) {
      // a named function expression can call itself by its name: reached through the outer accessor
    }

    // defaults and patterns in parameters
    plain.forEach((p, i) => {
      if (p.type === 'Identifier') return;
      this.emit('LOAD', 0, i + 1);
      this.assignTarget(p, true);
    });
    if (restParam && restParam.type !== 'Identifier') {
      this.emit('LOAD', 0, np + 1);
      this.assignTarget(restParam, true);
    }

    if (body) {
      this.hoistFunctions(body);
      for (const s of body) this.statement(s);
      this.emit('UNDEF');
      this.emit('RET');
    } else {
      this.expression(node.body);
      this.emit('RET');
    }

    entry[1] = ctx.slots;
    entry[2] = np;
    entry[3] = (node.type === 'ArrowFunctionExpression' ? 1 : 0) | (node.async ? 2 : 0) | (restParam ? 4 : 0);
    this.fn = parent;
    return index;
  }

  // Top-level statements of a module, run as one function (the wiring of event handlers etc.).
  compileStatements(stmts) {
    const fake = { type: 'FunctionExpression', params: [], async: false, generator: false, body: { type: 'BlockStatement', body: stmts } };
    return this.compileFunction(fake);
  }

  finish(watermark) {
    let base = 0;
    const code = [];
    const f = [];
    for (const [buf, slots, np, flags] of this.funcs) {
      for (const at of buf.relocs) buf.code[at] += base;
      f.push([base, slots, np, flags]);
      code.push(...buf.code);
      base += buf.code.length;
    }
    for (const n of code) if (!Number.isInteger(n) || n < 0 || n >= 2 ** 30) throw new Error('bad code value ' + n);
    const out = { c: encodeCode(code, this.seed, this.spec.alphabet), k: this.consts, f, s: this.seed };
    if (watermark) out.w = watermark;
    return JSON.stringify(out);
  }

  // ---- variables ----

  temp() {
    const name = '\u0000t' + ++this.fn.temps;
    const scope = this.fn.scopes[0];
    scope.vars.set(name, ++this.fn.slots);
    return name;
  }

  lookup(name) {
    let hops = 0;
    let ctx = this.fn;
    let depth = ctx.depth;
    while (ctx) {
      for (let i = ctx.scopes.length - 1; i >= 0; i--) {
        const sc = ctx.scopes[i];
        if (sc.vars.has(name)) return { hops: hops + depth - sc.level, slot: sc.vars.get(name) };
      }
      hops += depth + 1;
      depth = ctx.parentDepth;
      ctx = ctx.parent;
    }
    return null;
  }

  load(name, node) {
    if (name === 'arguments') fail(node, 'arguments');
    const v = this.lookup(name);
    if (v) return this.emit('LOAD', v.hops, v.slot);
    if (this.isOuter(name)) return this.emit('OLOAD', this.accessor(name, false));
    if (name === 'undefined') return this.emit('UNDEF');
    this.emit('GLOAD', this.constant(name));
  }

  // value on the stack stays on the stack
  store(name, node) {
    if (name === 'arguments') fail(node, 'arguments');
    const v = this.lookup(name);
    if (v) return this.emit('STORE', v.hops, v.slot);
    if (this.isOuter(name)) return this.emit('OSTORE', this.accessor(name, true));
    this.emit('GSTORE', this.constant(name));
  }

  pushScope(names) {
    if (!names.length) return false;
    const scope = { vars: new Map(), level: this.fn.depth + 1 };
    let n = 0;
    for (const name of names) if (!scope.vars.has(name)) scope.vars.set(name, ++n);
    this.emit('EPUSH', n);
    this.fn.depth++;
    this.fn.scopes.push(scope);
    return true;
  }

  popScope() {
    this.emit('EPOP');
    this.fn.depth--;
    this.fn.scopes.pop();
  }

  hoistFunctions(stmts) {
    for (const s of stmts) {
      if (s.type !== 'FunctionDeclaration') continue;
      this.emit('CLOS', this.compileFunction(s));
      this.store(s.id.name, s);
      this.emit('POP');
    }
  }

  block(stmts) {
    const pushed = this.pushScope(lexicalNames(stmts));
    this.hoistFunctions(stmts);
    for (const s of stmts) this.statement(s);
    if (pushed) this.popScope();
  }

  // ---- statements ----

  statement(node) {
    switch (node.type) {
      case 'EmptyStatement':
      case 'DebuggerStatement':
      case 'FunctionDeclaration': // hoisted already
        return;
      case 'ExpressionStatement':
        this.expression(node.expression);
        return this.emit('POP');
      case 'VariableDeclaration':
        return this.declaration(node);
      case 'BlockStatement':
        return this.block(node.body);
      case 'IfStatement': {
        const otherwise = this.label();
        const end = this.label();
        this.expression(node.test);
        this.jump('JF', otherwise);
        this.statement(node.consequent);
        if (node.alternate) {
          this.jump('JMP', end);
          this.place(otherwise);
          this.statement(node.alternate);
        } else this.place(otherwise);
        return this.place(end);
      }
      case 'ReturnStatement':
        if (node.argument) this.expression(node.argument);
        else this.emit('UNDEF');
        return this.emit('RET');
      case 'ThrowStatement':
        this.expression(node.argument);
        return this.emit('THROW');
      case 'WhileStatement': {
        const top = this.label();
        const brk = this.label();
        this.place(top);
        this.expression(node.test);
        this.jump('JF', brk);
        this.loopBody(node.body, { brk, cont: top, depth: this.fn.depth, contDepth: this.fn.depth, pops: 0 });
        this.jump('JMP', top);
        return this.place(brk);
      }
      case 'DoWhileStatement': {
        const top = this.label();
        const cont = this.label();
        const brk = this.label();
        this.place(top);
        this.loopBody(node.body, { brk, cont, depth: this.fn.depth, contDepth: this.fn.depth, pops: 0 });
        this.place(cont);
        this.expression(node.test);
        this.jump('JT', top);
        return this.place(brk);
      }
      case 'ForStatement':
        return this.forStatement(node);
      case 'ForOfStatement':
      case 'ForInStatement':
        return this.forOf(node);
      case 'BreakStatement':
      case 'ContinueStatement':
        return this.jumpOut(node);
      case 'SwitchStatement':
        return this.switchStatement(node);
      case 'TryStatement':
        return this.tryStatement(node);
      default:
        fail(node, node.type);
    }
  }

  declaration(node) {
    for (const d of node.declarations) {
      if (d.init) {
        this.expression(d.init);
        this.assignTarget(d.id, true);
      } else if (node.kind !== 'var') {
        if (d.id.type !== 'Identifier') fail(d, 'pattern without value');
        this.emit('UNDEF');
        this.store(d.id.name, d);
        this.emit('POP');
      }
    }
  }

  loopBody(body, entry) {
    this.fn.control.push({ kind: 'loop', ...entry });
    this.statement(body);
    this.fn.control.pop();
  }

  forStatement(node) {
    const init = node.init;
    let scoped = false;
    if (init && init.type === 'VariableDeclaration' && init.kind !== 'var') {
      scoped = this.pushScope(init.declarations.flatMap((d) => patternNames(d.id)));
    }
    if (init) {
      if (init.type === 'VariableDeclaration') this.declaration(init);
      else {
        this.expression(init);
        this.emit('POP');
      }
    }
    const test = this.label();
    const cont = this.label();
    const brk = this.label();
    if (scoped) this.emit('ECOPY'); // each round its own copies (closures made in the loop keep their round)
    this.place(test);
    if (node.test) {
      this.expression(node.test);
      this.jump('JF', brk);
    }
    this.loopBody(node.body, { brk, cont, depth: this.fn.depth, contDepth: this.fn.depth, pops: 0 });
    this.place(cont);
    if (scoped) this.emit('ECOPY');
    if (node.update) {
      this.expression(node.update);
      this.emit('POP');
    }
    this.jump('JMP', test);
    this.place(brk);
    if (scoped) this.popScope();
  }

  forOf(node) {
    if (node.await) fail(node, 'for await');
    const next = this.label();
    const cont = this.label();
    const done = this.label();
    this.expression(node.right);
    this.emit(node.type === 'ForOfStatement' ? 'ITER' : 'KEYS');
    const outer = this.fn.depth;
    this.place(next);
    this.jump('INEXT', done);
    const left = node.left;
    let scoped = false;
    if (left.type === 'VariableDeclaration') {
      if (left.declarations.length !== 1) fail(left, 'several declarations');
      const id = left.declarations[0].id;
      scoped = left.kind !== 'var' && this.pushScope(patternNames(id));
      this.assignTarget(id, true);
    } else {
      this.assignTarget(left, false);
    }
    this.loopBody(node.body, { brk: done, cont, depth: outer, contDepth: this.fn.depth, pops: 1, brkJumpsPastIter: true });
    this.place(cont);
    if (scoped) this.popScope();
    this.jump('JMP', next);
    this.place(done);
  }

  jumpOut(node) {
    if (node.label) fail(node, 'label');
    const isBreak = node.type === 'BreakStatement';
    const control = this.fn.control;
    let trys = 0;
    for (let i = control.length - 1; i >= 0; i--) {
      const c = control[i];
      if (c.kind === 'try') {
        trys++;
        continue;
      }
      if (!isBreak && c.kind !== 'loop') continue;
      for (let t = 0; t < trys; t++) this.emit('ENDTRY');
      const targetDepth = isBreak ? c.depth : c.contDepth;
      for (let d = this.fn.depth; d > targetDepth; d--) this.emit('EPOP');
      if (isBreak) for (let p = 0; p < c.pops; p++) this.emit('POP');
      return this.jump('JMP', isBreak ? c.brk : c.cont);
    }
    fail(node, isBreak ? 'break outside loop' : 'continue outside loop');
  }

  switchStatement(node) {
    const disc = this.temp();
    this.expression(node.discriminant);
    this.store(disc, node);
    this.emit('POP');
    const stmts = node.cases.flatMap((c) => c.consequent);
    const scoped = this.pushScope(lexicalNames(stmts));
    this.hoistFunctions(stmts);
    const labels = node.cases.map(() => this.label());
    const end = this.label(); // after the cases, still inside the switch scope (popped right after)
    let fallback = end;
    node.cases.forEach((c, i) => {
      if (!c.test) {
        fallback = labels[i];
        return;
      }
      this.load(disc, node);
      this.expression(c.test);
      this.emit('BIN', this.spec.bin['===']);
      this.jump('JT', labels[i]);
    });
    this.jump('JMP', fallback);
    this.fn.control.push({ kind: 'switch', brk: end, depth: this.fn.depth, pops: 0 });
    node.cases.forEach((c, i) => {
      this.place(labels[i]);
      for (const s of c.consequent) this.statement(s);
    });
    this.fn.control.pop();
    this.place(end);
    if (scoped) this.popScope();
  }

  tryStatement(node) {
    if (node.finalizer) fail(node, 'finally');
    const handler = this.label();
    const end = this.label();
    this.jump('TRY', handler);
    this.fn.control.push({ kind: 'try' });
    this.block(node.block.body);
    this.fn.control.pop();
    this.emit('ENDTRY');
    this.jump('JMP', end);
    this.place(handler); // the error is on the stack
    const param = node.handler.param;
    if (param) {
      const scoped = this.pushScope(patternNames(param));
      this.assignTarget(param, true);
      this.block(node.handler.body.body);
      if (scoped) this.popScope();
    } else {
      this.emit('POP');
      this.block(node.handler.body.body);
    }
    this.place(end);
  }

  // ---- assignment targets: the value is on the stack and is used up ----

  assignTarget(target, declaring) {
    switch (target.type) {
      case 'Identifier':
        this.store(target.name, target);
        return this.emit('POP');
      case 'MemberExpression': {
        if (declaring) fail(target, 'member in declaration');
        const t = this.temp();
        this.store(t, target);
        this.emit('POP');
        this.expression(target.object);
        this.memberKey(target);
        this.load(t, target);
        this.emit('SET');
        return this.emit('POP');
      }
      case 'AssignmentPattern': {
        const skip = this.label();
        this.emit('DUP');
        this.emit('UNDEF');
        this.emit('BIN', this.spec.bin['===']);
        this.jump('JF', skip);
        this.emit('POP');
        this.expression(target.right);
        this.place(skip);
        return this.assignTarget(target.left, declaring);
      }
      case 'ObjectPattern': {
        const t = this.temp();
        this.store(t, target);
        this.emit('POP');
        const used = [];
        for (const p of target.properties) {
          if (p.type === 'RestElement') {
            if (used.some((u) => u === null)) fail(p, 'rest after computed key');
            this.load(t, target);
            for (const u of used) this.emit('CONST', this.constant(u));
            this.emit('ARR', used.length);
            this.emit('OREST');
            this.assignTarget(p.argument, declaring);
            continue;
          }
          this.load(t, target);
          if (p.computed) {
            this.expression(p.key);
            used.push(null);
          } else {
            const key = p.key.type === 'Identifier' ? p.key.name : String(p.key.value);
            this.emit('CONST', this.constant(key));
            used.push(key);
          }
          this.emit('GET');
          this.assignTarget(p.value, declaring);
        }
        return;
      }
      case 'ArrayPattern': {
        const t = this.temp();
        this.store(t, target);
        this.emit('POP');
        this.emit('ARR', 0);
        this.load(t, target);
        this.emit('ASPREAD');
        this.store(t, target);
        this.emit('POP');
        target.elements.forEach((e, i) => {
          if (!e) return;
          if (e.type === 'RestElement') {
            this.load(t, target);
            this.emit('DUP');
            this.emit('CONST', this.constant('slice'));
            this.emit('GET');
            this.emit('CONST', this.constant(i));
            this.emit('CALLM', 1);
            return this.assignTarget(e.argument, declaring);
          }
          this.load(t, target);
          this.emit('CONST', this.constant(i));
          this.emit('GET');
          this.assignTarget(e, declaring);
        });
        return;
      }
      default:
        fail(target, 'assignment to ' + target.type);
    }
  }

  // ---- expressions: each leaves one value on the stack ----

  memberKey(node) {
    if (node.property.type === 'PrivateName') fail(node, 'private field');
    if (node.computed) this.expression(node.property);
    else this.emit('CONST', this.constant(node.property.name));
  }

  args(list) {
    if (list.some((a) => a.type === 'SpreadElement')) {
      this.emit('ARR', 0);
      for (const a of list) {
        if (a.type === 'SpreadElement') {
          this.expression(a.argument);
          this.emit('ASPREAD');
        } else {
          this.expression(a);
          this.emit('APUSH');
        }
      }
      return -1;
    }
    for (const a of list) this.expression(a);
    return list.length;
  }

  expression(node, chainEnd = null) {
    switch (node.type) {
      case 'NumericLiteral':
        if (!Number.isFinite(node.value)) fail(node, 'number too big');
        return this.emit('CONST', this.constant(node.value));
      case 'StringLiteral':
      case 'BooleanLiteral':
        return this.emit('CONST', this.constant(node.value));
      case 'NullLiteral':
        return this.emit('CONST', this.constant(null));
      case 'RegExpLiteral':
        this.emit('GLOAD', this.constant('RegExp'));
        this.emit('CONST', this.constant(node.pattern));
        this.emit('CONST', this.constant(node.flags));
        return this.emit('NEW', 2);
      case 'TemplateLiteral': {
        this.emit('CONST', this.constant(node.quasis[0].value.cooked ?? fail(node, 'bad template')));
        node.expressions.forEach((e, i) => {
          this.expression(e);
          this.emit('UN', this.spec.un.str);
          this.emit('BIN', this.spec.bin['+']);
          const q = node.quasis[i + 1].value.cooked;
          if (q) {
            this.emit('CONST', this.constant(q));
            this.emit('BIN', this.spec.bin['+']);
          }
        });
        return;
      }
      case 'Identifier':
        return this.load(node.name, node);
      case 'ThisExpression':
        return this.emit('THIS');
      case 'ArrayExpression': {
        if (node.elements.every((e) => e && e.type !== 'SpreadElement')) {
          for (const e of node.elements) this.expression(e);
          return this.emit('ARR', node.elements.length);
        }
        this.emit('ARR', 0);
        for (const e of node.elements) {
          if (!e) {
            this.emit('UNDEF');
            this.emit('APUSH');
          } else if (e.type === 'SpreadElement') {
            this.expression(e.argument);
            this.emit('ASPREAD');
          } else {
            this.expression(e);
            this.emit('APUSH');
          }
        }
        return;
      }
      case 'ObjectExpression':
        this.emit('OBJ');
        for (const p of node.properties) {
          if (p.type === 'SpreadElement') {
            this.expression(p.argument);
            this.emit('OSPREAD');
            continue;
          }
          if (p.computed) this.expression(p.key);
          else {
            const key = p.key.type === 'Identifier' ? p.key.name : String(p.key.value);
            if (key === '__proto__') fail(p, '__proto__ key');
            this.emit('CONST', this.constant(key));
          }
          if (p.type === 'ObjectMethod') this.emit('CLOS', this.compileFunction(p));
          else this.expression(p.value);
          this.emit('OSET');
        }
        return;
      case 'FunctionExpression':
      case 'ArrowFunctionExpression':
        if (node.type === 'FunctionExpression' && node.id) fail(node, 'named function expression inside');
        return this.emit('CLOS', this.compileFunction(node));
      case 'UnaryExpression':
        return this.unary(node);
      case 'BinaryExpression':
        if (node.left.type === 'PrivateName') fail(node, 'private name');
        this.expression(node.left);
        this.expression(node.right);
        return this.emit('BIN', this.spec.bin[node.operator] ?? fail(node, 'operator ' + node.operator));
      case 'LogicalExpression': {
        const end = this.label();
        this.expression(node.left);
        this.jump(node.operator === '&&' ? 'JFK' : node.operator === '||' ? 'JTK' : 'JNK', end);
        this.expression(node.right);
        return this.place(end);
      }
      case 'ConditionalExpression': {
        const otherwise = this.label();
        const end = this.label();
        this.expression(node.test);
        this.jump('JF', otherwise);
        this.expression(node.consequent);
        this.jump('JMP', end);
        this.place(otherwise);
        this.expression(node.alternate);
        return this.place(end);
      }
      case 'SequenceExpression':
        node.expressions.forEach((e, i) => {
          this.expression(e);
          if (i < node.expressions.length - 1) this.emit('POP');
        });
        return;
      case 'AssignmentExpression':
        return this.assignment(node);
      case 'UpdateExpression':
        return this.update(node);
      case 'MemberExpression':
        if (node.object.type === 'Super') fail(node, 'super');
        this.expression(node.object, chainEnd);
        this.memberKey(node);
        return this.emit('GET');
      case 'OptionalMemberExpression':
      case 'OptionalCallExpression': {
        if (chainEnd) return this.optional(node, chainEnd);
        const end = this.label();
        this.optional(node, end);
        return this.place(end);
      }
      case 'CallExpression':
        return this.call(node, chainEnd);
      case 'NewExpression': {
        this.expression(node.callee);
        const n = this.args(node.arguments);
        return n < 0 ? this.emit('NEWA') : this.emit('NEW', n);
      }
      case 'AwaitExpression':
        if (!this.fn.isAsync) fail(node, 'await outside async');
        this.expression(node.argument);
        return this.emit('AWAIT');
      case 'ParenthesizedExpression':
        return this.expression(node.expression, chainEnd);
      default:
        fail(node, node.type);
    }
  }

  // inside an optional chain: a nullish link jumps to `end` with undefined
  optional(node, end) {
    const inChain = (n) => n.type === 'OptionalMemberExpression' || n.type === 'OptionalCallExpression';
    if (node.type === 'OptionalMemberExpression') {
      this.expression(node.object, inChain(node.object) ? end : null);
      if (node.optional) this.jump('JNUL', end, 1);
      this.memberKey(node);
      return this.emit('GET');
    }
    return this.call(node, end);
  }

  call(node, end) {
    const callee = node.callee;
    if (callee.type === 'Super' || callee.type === 'Import') fail(node, callee.type);
    const inChain = (n) => n.type === 'OptionalMemberExpression' || n.type === 'OptionalCallExpression';
    let method = false;
    if (callee.type === 'MemberExpression' || callee.type === 'OptionalMemberExpression') {
      if (callee.object.type === 'Super') fail(node, 'super');
      method = true;
      this.expression(callee.object, inChain(callee.object) ? end : null);
      if (callee.type === 'OptionalMemberExpression' && callee.optional) this.jump('JNUL', end, 1);
      this.emit('DUP');
      this.memberKey(callee);
      this.emit('GET');
      if (node.optional) this.jump('JNUL', end, 2);
    } else {
      this.expression(callee, inChain(callee) ? end : null);
      if (node.optional) this.jump('JNUL', end, 1);
    }
    const n = this.args(node.arguments);
    if (method) return n < 0 ? this.emit('CALLMA') : this.emit('CALLM', n);
    return n < 0 ? this.emit('CALLA') : this.emit('CALL', n);
  }

  unary(node) {
    const op = node.operator;
    if (op === 'delete') {
      const a = node.argument;
      if (a.type !== 'MemberExpression') fail(node, 'delete of a name');
      this.expression(a.object);
      this.memberKey(a);
      return this.emit('DEL');
    }
    if (op === 'typeof' && node.argument.type === 'Identifier') {
      const name = node.argument.name;
      if (!this.lookup(name) && !this.isOuter(name) && name !== 'undefined') return this.emit('GTYPEOF', this.constant(name));
    }
    this.expression(node.argument);
    if (op === 'void') {
      this.emit('POP');
      return this.emit('UNDEF');
    }
    this.emit('UN', this.spec.un[op] ?? fail(node, 'operator ' + op));
  }

  assignment(node) {
    const { operator: op, left, right } = node;
    if (op === '=') {
      if (left.type === 'Identifier') {
        this.expression(right);
        return this.store(left.name, left);
      }
      if (left.type === 'MemberExpression') {
        this.expression(left.object);
        this.memberKey(left);
        this.expression(right);
        return this.emit('SET');
      }
      // destructuring assignment: the value of the expression is the right side
      this.expression(right);
      this.emit('DUP');
      return this.assignTarget(left, false);
    }
    if (op === '&&=' || op === '||=' || op === '??=') {
      const jumpOp = op === '&&=' ? 'JFK' : op === '||=' ? 'JTK' : 'JNK';
      const end = this.label();
      if (left.type === 'Identifier') {
        this.load(left.name, left);
        this.jump(jumpOp, end);
        this.expression(right);
        this.store(left.name, left);
        return this.place(end);
      }
      if (left.type !== 'MemberExpression') fail(node, 'logical assignment target');
      const o = this.temp();
      const k = this.temp();
      this.expression(left.object);
      this.store(o, node);
      this.emit('POP');
      this.memberKey(left);
      this.store(k, node);
      this.emit('POP');
      this.load(o, node);
      this.load(k, node);
      this.emit('GET');
      this.jump(jumpOp, end);
      this.load(o, node);
      this.load(k, node);
      this.expression(right);
      this.emit('SET');
      return this.place(end);
    }
    const bin = ASSIGN_OPS[op] ?? fail(node, 'operator ' + op);
    if (left.type === 'Identifier') {
      this.load(left.name, left);
      this.expression(right);
      this.emit('BIN', this.spec.bin[bin]);
      return this.store(left.name, left);
    }
    if (left.type !== 'MemberExpression') fail(node, 'assignment target');
    this.expression(left.object);
    this.memberKey(left);
    this.emit('DUP2');
    this.emit('GET');
    this.expression(right);
    this.emit('BIN', this.spec.bin[bin]);
    this.emit('SET');
  }

  update(node) {
    const bin = this.spec.bin[node.operator === '++' ? '+' : '-'];
    const arg = node.argument;
    const one = this.constant(1);
    if (arg.type === 'Identifier') {
      this.load(arg.name, arg);
      this.emit('UN', this.spec.un.num);
      if (node.prefix) {
        this.emit('CONST', one);
        this.emit('BIN', bin);
        return this.store(arg.name, arg);
      }
      this.emit('DUP');
      this.emit('CONST', one);
      this.emit('BIN', bin);
      this.store(arg.name, arg);
      return this.emit('POP');
    }
    if (arg.type !== 'MemberExpression') fail(node, 'update target');
    const o = this.temp();
    const k = this.temp();
    const old = this.temp();
    this.expression(arg.object);
    this.store(o, node);
    this.emit('POP');
    this.memberKey(arg);
    this.store(k, node);
    this.emit('POP');
    this.load(o, node);
    this.load(k, node);
    this.emit('GET');
    this.emit('UN', this.spec.un.num);
    this.store(old, node);
    this.emit('POP');
    this.load(o, node);
    this.load(k, node);
    this.load(old, node);
    this.emit('CONST', one);
    this.emit('BIN', bin);
    this.emit('SET');
    if (!node.prefix) {
      this.emit('POP');
      this.load(old, node);
    }
  }
}

// Auto Addon Injector V2 — code lock, the Node part (layers 1, 2, 4 and 5 for script files). Layer 3
// (javascript-obfuscator) runs afterwards in Deno, see obf.mjs. The Python program writes a job file and runs:
//   node lock2.mjs job.json
// job: { modules: ".../node_modules", files: [{ src, out, rel, newRel }], decoys: [{ out, rel }], renames: { rel: newRel },
//        vm: "off" | "marked" | "top" | "all", strings: bool, owner: "", build: "", seed?: number, report: "report.json" }
//
// Layer 1  VM: functions marked // @vm (and with vm "top" also the module's start-up code, with "all" every function)
//          become bytecode for an interpreter whose opcodes are shuffled for every build.
// Layer 2  strings: all texts and property names go into an encrypted table (strings.mjs).
// Layer 4  pack: script files get random names (imports are rewritten); decoy scripts that are never loaded.
// Layer 5  tamper guard + watermark: the string key depends on the table's hash; owner text is hidden inside.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import crypto from 'node:crypto';
import { UnitCompiler, Unsupported } from './vm-compiler.mjs';
import { makeVmSpec, vmRuntimeSource } from './vm-runtime.mjs';
import { decoderSource, encryptTable, moveStrings } from './strings.mjs';

const job = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const req = createRequire(path.join(job.modules, '..', 'package.json'));
const parser = req('@babel/parser');
const traverse = req('@babel/traverse').default;
const generate = req('@babel/generator').default;
const t = req('@babel/types');

// ---- randomness: crypto by default, a fixed seed for tests ----
function makeRand(seed) {
  if (seed === undefined || seed === null) return () => crypto.randomInt(0, 0x100000000) / 0x100000000;
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 0x100000000;
  };
}
const rand = makeRand(job.seed);
const rand32 = () => Math.floor(rand() * 0x100000000) >>> 0;

function nameMaker(taken) {
  return () => {
    let n;
    do n = '_0x' + rand32().toString(16).padStart(8, '0').slice(0, 5 + Math.floor(rand() * 2)); while (taken.has(n));
    taken.add(n);
    return n;
  };
}

const parse = (code) => parser.parse(code, { sourceType: 'module', allowAwaitOutsideFunction: true, errorRecovery: false, plugins: ['typescript', 'decorators-legacy'] });

function namesIn(ast) {
  const taken = new Set();
  traverse(ast, {
    Identifier(p) {
      taken.add(p.node.name);
    },
  });
  return taken;
}

const hasMark = (node) => [...(node?.leadingComments ?? [])].some((c) => /@vm\b/.test(c.value));

// nodes the locker made itself (never protected again)
const mine = (node) => {
  node._vz = true;
  return node;
};

// The function (or the statement holding it) carries a // @vm comment.
function isMarked(p) {
  if (hasMark(p.node)) return true;
  let q = p.parentPath;
  for (let i = 0; i < 4 && q; i++, q = q.parentPath) {
    if (hasMark(q.node)) return true;
    if (q.isProgram()) break;
    // stop at the statement holding the function (its export keyword may carry the comment)
    if (q.isStatement() && !q.parentPath?.isExportDeclaration()) break;
  }
  return false;
}

const describe = (p) => {
  const n = p.node;
  const name = n.id?.name ?? n.key?.name ?? n.key?.value ?? (p.parentPath.isVariableDeclarator() ? p.parentPath.node.id.name : null);
  return `${name ?? '(ไม่มีชื่อ)'}:${n.loc?.start?.line ?? '?'}`;
};

// ---- layer 1: VM ----
function vmPass(ast, file, ctx) {
  const units = [];
  const done = [];
  const skipped = [];
  if (job.vm === 'off' || !job.vm) return { units, done, skipped };
  const spec = ctx.spec;
  const call = spec.names.call;
  let programPath;
  traverse(ast, {
    Program(p) {
      programPath = p;
      p.stop();
    },
  });

  const accessors = (acc) => {
    const v = ctx.ident();
    return t.arrayExpression(acc.map(({ name, set }) => mine(set
      ? t.arrowFunctionExpression([t.identifier(v)], t.assignmentExpression('=', t.identifier(name), t.identifier(v)))
      : t.arrowFunctionExpression([], t.identifier(name)))));
  };
  const stubCall = (unit, self, args, acc) => t.callExpression(t.identifier(call), [t.numericLiteral(unit), self, args, accessors(acc)]);

  function protect(fnPath) {
    const node = fnPath.node;
    let isOuter;
    if (node.type === 'FunctionExpression' && node.id) {
      const own = node.id.name;
      isOuter = (name) => name === own || Boolean(fnPath.parentPath.scope.getBinding(name));
    } else {
      isOuter = (name) => Boolean(fnPath.parentPath.scope.getBinding(name));
    }
    const comp = new UnitCompiler({ spec, isOuter, seed: rand32() });
    try {
      comp.compileFunction(node);
    } catch (e) {
      if (e instanceof Unsupported) {
        skipped.push(`${describe(fnPath)} — ${e.message}`);
        return false;
      }
      throw e;
    }
    const unit = units.length;
    units.push(comp.finish(ctx.watermark));
    const a = ctx.ident();
    const args = t.identifier(a);
    const rest = [t.restElement(t.identifier(a))];
    const body = t.blockStatement([t.returnStatement(stubCall(unit, t.thisExpression(), args, comp.acc))]);
    done.push(describe(fnPath));
    switch (node.type) {
      case 'FunctionDeclaration':
        fnPath.replaceWith(mine(t.functionDeclaration(node.id, rest, body)));
        break;
      case 'FunctionExpression':
        fnPath.replaceWith(mine(t.functionExpression(node.id, rest, body)));
        break;
      case 'ArrowFunctionExpression':
        fnPath.replaceWith(mine(t.arrowFunctionExpression(rest, stubCall(unit, t.thisExpression(), args, comp.acc))));
        break;
      case 'ObjectMethod':
        fnPath.replaceWith(mine(t.objectMethod('method', node.key, rest, body, node.computed)));
        break;
      case 'ClassMethod':
        fnPath.replaceWith(mine(t.classMethod('method', node.key, rest, body, node.computed, node.static)));
        break;
      default:
        return false;
    }
    fnPath.skip();
    return true;
  }

  // marked functions (and with "all", every function), outermost first; when one can't be protected, the
  // functions inside it are tried on their own
  const wantAll = job.vm === 'all';
  function visit(p) {
    p.traverse({
      Function(fp) {
        if (fp.node._vz) return fp.skip(); // our own stubs and accessors
        if (fp.node.generator || fp.isClassPrivateMethod() || (fp.isClassMethod() && fp.node.kind !== 'method') || (fp.isObjectMethod() && fp.node.kind !== 'method')) return;
        const marked = isMarked(fp);
        if (marked || wantAll) {
          if (protect(fp)) return;
        }
      },
    });
  }
  visit(programPath);

  // start-up code of the module (subscribing to events, registering commands ...)
  if (job.vm === 'top' || job.vm === 'all') topLevel(programPath, { units, done, skipped, spec, ctx, stubCall });
  return { units, done, skipped };
}

// Is this name a use of a variable (not a property name or a declaration)?
function nameUse(ip) {
  const parent = ip.parent;
  if ((parent.type === 'MemberExpression' || parent.type === 'OptionalMemberExpression') && parent.property === ip.node && !parent.computed) return false;
  if ((parent.type === 'ObjectProperty' || parent.type === 'ObjectMethod' || parent.type === 'ClassMethod' || parent.type === 'ClassProperty') && parent.key === ip.node && !parent.computed) return false;
  if (parent.type === 'LabeledStatement' || parent.type === 'BreakStatement' || parent.type === 'ContinueStatement') return false;
  if (parent.type === 'ImportSpecifier' || parent.type === 'ExportSpecifier') return false;
  return true;
}

function inside(scope, outer) {
  for (let s = scope; s; s = s.parent) if (s === outer) return true;
  return false;
}

function topLevel(programPath, { units, done, skipped, spec, ctx, stubCall }) {
  const programScope = programPath.scope;
  const statementOk = (sp) => {
    if (!(sp.isExpressionStatement() || sp.isIfStatement() || sp.isForStatement() || sp.isForOfStatement() || sp.isForInStatement() || sp.isWhileStatement() || sp.isDoWhileStatement() || sp.isSwitchStatement() || sp.isTryStatement() || sp.isBlockStatement())) return false;
    let ok = true;
    sp.traverse({
      Function(fp) {
        fp.skip();
      },
      AwaitExpression(ap) {
        ok = false;
        ap.stop();
      },
      VariableDeclaration(vp) {
        if (vp.node.kind === 'var') {
          ok = false;
          vp.stop();
        }
      },
      LabeledStatement(lp) {
        ok = false;
        lp.stop();
      },
    });
    if (!ok) return false;
    // functions written inside go out as normal (fast) functions, which works when they only use names of the
    // module or their own
    const inner = [];
    sp.traverse({
      Function(fp) {
        inner.push(fp);
        fp.skip();
      },
    });
    for (const fp of inner) {
      let free = true;
      fp.traverse({
        Identifier(ip) {
          if (!nameUse(ip)) return;
          const b = ip.scope.getBinding(ip.node.name);
          if (!b || b.scope === programScope || inside(b.scope, fp.scope)) return;
          free = false;
          ip.stop();
        },
      });
      if (!free) return false;
    }
    return inner;
  };

  const body = programPath.get('body');
  const groups = [];
  let cur = [];
  for (const sp of body) {
    const inner = statementOk(sp);
    if (inner) cur.push({ sp, inner });
    else if (cur.length) {
      groups.push(cur);
      cur = [];
    }
  }
  if (cur.length) groups.push(cur);

  for (const group of groups) {
    // take the inner functions out
    for (const { sp, inner } of group) {
      for (const fp of inner) {
        const name = ctx.ident();
        group[0].sp.insertBefore(t.variableDeclaration('const', [t.variableDeclarator(t.identifier(name), fp.node)]));
        fp.replaceWith(t.identifier(name));
      }
      void sp;
    }
    programScope.crawl();
    const comp = new UnitCompiler({ spec, isOuter: (name) => Boolean(programScope.getBinding(name)), seed: rand32() });
    try {
      comp.compileStatements(group.map((g) => g.sp.node));
    } catch (e) {
      if (e instanceof Unsupported) {
        skipped.push(`โค้ดเริ่มต้นของไฟล์ บรรทัด ${group[0].sp.node.loc?.start?.line ?? '?'} — ${e.message}`);
        continue;
      }
      throw e;
    }
    const unit = units.length;
    units.push(comp.finish(ctx.watermark));
    group[0].sp.replaceWith(t.expressionStatement(stubCall(unit, t.unaryExpression('void', t.numericLiteral(0)), t.arrayExpression([]), comp.acc)));
    for (const g of group.slice(1)) g.sp.remove();
    done.push(`โค้ดเริ่มต้นของไฟล์ (${group.length} คำสั่ง)`);
  }
}

// ---- layer 4: imports follow the renamed files ----
function renameImports(ast, rel, report) {
  const renames = job.renames ?? {};
  if (!Object.keys(renames).length) return;
  const dir = path.posix.dirname(rel);
  const fix = (source) => {
    const spec = source.value;
    if (!spec.startsWith('./') && !spec.startsWith('../')) return;
    const target = path.posix.normalize(path.posix.join(dir, spec));
    const key = renames[target] ? target : renames[target + '.js'] ? target + '.js' : null;
    if (!key) {
      report.unresolved.push(spec);
      return;
    }
    let out = path.posix.relative(dir, renames[key]);
    if (!out.startsWith('.')) out = './' + out;
    source.value = out;
    if (source.extra) {
      source.extra.raw = JSON.stringify(out);
      source.extra.rawValue = out;
    }
  };
  traverse(ast, {
    'ImportDeclaration|ExportAllDeclaration|ExportNamedDeclaration'(p) {
      if (p.node.source) fix(p.node.source);
    },
  });
}

function stripComments(ast) {
  ast.comments = [];
  traverse.cheap(ast, (node) => {
    node.leadingComments = null;
    node.trailingComments = null;
    node.innerComments = null;
  });
}

const afterImports = (ast) => {
  let i = 0;
  while (i < ast.program.body.length && ast.program.body[i].type === 'ImportDeclaration') i++;
  return i;
};

// One script file through layers 1, 2, 4, 5.
function lockSource(code, rel, opts) {
  const report = { rel, vm: [], vmSkipped: [], strings: 0, unresolved: [] };
  const ast = parse(code);
  const taken = namesIn(ast);
  const ident = nameMaker(taken);
  const ctx = { ident, spec: makeVmSpec(rand, ident), watermark: opts.watermark };

  const { units, done, skipped } = vmPass(ast, rel, ctx);
  report.vm = done;
  report.vmSkipped = skipped;
  renameImports(ast, rel, report);
  stripComments(ast);

  // the bytecode table goes through the string layer (it is the protected code); the interpreter itself is put in
  // afterwards, so its hot loop keeps plain property access (it holds nothing secret, only shuffled numbers)
  let interpreter = [];
  if (units.length) {
    const runtime = parse(vmRuntimeSource(ctx.spec, rand, JSON.stringify(units))).program.body;
    ast.program.body.splice(afterImports(ast), 0, runtime[0]);
    interpreter = runtime.slice(1);
  }

  if (opts.strings) {
    const tableName = ident();
    const strings = moveStrings(ast, { t, traverse, tableName, extra: opts.watermark ? [opts.watermark] : [] });
    report.strings = strings.length;
    const names = { alpha: ident(), table: ident(), offsets: ident(), strings: tableName };
    const decoder = parse(decoderSource(encryptTable(strings, rand), names));
    ast.program.body.splice(afterImports(ast), 0, ...decoder.program.body);
  }
  if (interpreter.length) {
    // right after the bytecode table
    const tabAt = ast.program.body.findIndex((s) => s.type === 'VariableDeclaration' && s.declarations[0]?.id?.name === ctx.spec.names.tab);
    ast.program.body.splice(tabAt + 1, 0, ...interpreter);
  }
  const out = generate(ast, { comments: true, compact: false, jsescOption: { minimal: true } }).code;
  return { code: out, report };
}

// ---- decoys: scripts that look like the real ones but are never loaded ----
const WORDS = ['ready', 'cooldown', 'mana', 'skill', 'combo', 'boss', 'quest', 'level', 'shop', 'rank', 'zone', 'spawn', 'reward', 'guard', 'stamina', 'dash', 'shield', 'curse', 'pet', 'mount', 'drop', 'stack', 'timer', 'buff'];
const MSGS = ['§aพร้อมแล้ว', '§cยังใช้ไม่ได้', '§eคูลดาวน์', '§bได้รับรางวัล', '§6เลเวลอัป', '§dสกิลทำงาน', '§7ไม่พอ'];
const pick = (list) => list[Math.floor(rand() * list.length)];
function decoySource() {
  const id = () => '_' + pick(WORDS) + Math.floor(rand() * 900 + 100);
  const store = id();
  const lines = [`import { world, system } from "@minecraft/server";`, `const ${store} = new Map();`];
  const fns = [];
  const count = 3 + Math.floor(rand() * 5);
  for (let i = 0; i < count; i++) {
    const f = id();
    const pl = id();
    const v = id();
    fns.push(f);
    const kind = Math.floor(rand() * 3);
    if (kind === 0) {
      lines.push(`function ${f}(${pl}) {
  const ${v} = ${store}.get(${pl}.id) ?? 0;
  if (${v} > ${Math.floor(rand() * 200)}) { ${pl}.sendMessage("${pick(MSGS)}"); return false; }
  ${store}.set(${pl}.id, ${v} + ${Math.floor(rand() * 9) + 1});
  ${pl}.addTag("${pick(WORDS)}_${pick(WORDS)}");
  return true;
}`);
    } else if (kind === 1) {
      lines.push(`function ${f}() {
  for (const ${pl} of world.getAllPlayers()) {
    if (!${pl}.hasTag("${pick(WORDS)}")) continue;
    const ${v} = ${pl}.location;
    if (${v}.y < ${Math.floor(rand() * 64)}) ${pl}.runCommand("effect @s ${pick(['speed', 'regeneration', 'slowness', 'strength'])} ${Math.floor(rand() * 10) + 1} 0 true");
  }
}`);
    } else {
      lines.push(`function ${f}(${pl}, ${v} = ${Math.floor(rand() * 50)}) {
  const t = system.currentTick % ${Math.floor(rand() * 400) + 20};
  return ${pl} ? (${v} * ${Math.floor(rand() * 7) + 2} + t) % ${Math.floor(rand() * 90) + 10} : -1;
}`);
    }
  }
  lines.push(`system.runInterval(() => { for (const p of world.getAllPlayers()) ${fns[0]}(p); }, ${Math.floor(rand() * 80) + 20});`);
  lines.push(`world.afterEvents.playerSpawn.subscribe((e) => { ${store}.set(e.player.id, ${Math.floor(rand() * 5)}); });`);
  return lines.join('\n') + '\n';
}

// ---- run the job ----
const reports = [];
const watermark = job.owner || job.build ? `© ${job.owner || 'unknown'} · build ${job.build || '-'}` : '';
for (const f of job.files) {
  try {
    const { code, report } = lockSource(readFileSync(f.src, 'utf8').replace(/^﻿/, ''), f.rel, { strings: job.strings !== false, watermark });
    mkdirSync(path.dirname(f.out), { recursive: true });
    writeFileSync(f.out, code, 'utf8');
    reports.push({ ...report, ok: true });
  } catch (e) {
    reports.push({ rel: f.rel, ok: false, error: e instanceof SyntaxError ? `อ่านโค้ดไม่ได้: ${e.message}` : String(e.stack || e) });
  }
}
for (const d of job.decoys ?? []) {
  try {
    const { code } = lockSource(decoySource(), d.rel, { strings: job.strings !== false, watermark: '' });
    mkdirSync(path.dirname(d.out), { recursive: true });
    writeFileSync(d.out, code, 'utf8');
  } catch (e) {
    reports.push({ rel: d.rel, ok: false, decoy: true, error: String(e.stack || e) });
  }
}
writeFileSync(job.report, JSON.stringify(reports, null, 1), 'utf8');
console.log('LOCK2_DONE ' + reports.filter((r) => r.ok).length + '/' + job.files.length);

// String layer: every text in the code (also property names like getAllPlayers / sendMessage, object keys and
// template text) moves into one encrypted table that is decoded when the script loads. Our own scheme, so ready-made
// unlockers (made for javascript-obfuscator) don't know it.
//
// Tamper guard: the decode key is stored XOR the hash of the encrypted table. Change one character of the table and
// the key is wrong, so every text decodes to garbage and the addon stops working — there is no single "if" to patch.
//
// Encoding: 85 letters (shuffled per build). A character below 4096 (English, Thai, symbols) xor a 12-bit key stream
// → 2 letters (first letter 0-48); any other character xor a 16-bit key stream → 3 letters (first letter 49-58).

const LETTERS = '!#$%&()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[]^_`abcdefghijklmnopqrstuvwxyz{|}~';
const GOLD = 0x9e3779b1 | 0;

function xorshift(s) {
  s ^= s << 13;
  s >>>= 0;
  s ^= s >>> 17;
  s ^= s << 5;
  return s >>> 0;
}

function shuffle(list, rand) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// Encrypts the strings; returns what the decoder needs.
export function encryptTable(strings, rand) {
  const alpha = shuffle([...LETTERS], rand).slice(0, 85).join('');
  const key = Math.floor(rand() * 0x100000000) >>> 0;
  let table = '';
  const offsets = [0];
  strings.forEach((str, i) => {
    let s = ((key ^ Math.imul(i + 1, GOLD)) >>> 0) || 1;
    for (let p = 0; p < str.length; p++) {
      s = xorshift(s);
      const u = str.charCodeAt(p);
      if (u < 4096) {
        const e = u ^ (s & 0xfff);
        table += alpha[Math.floor(e / 85)] + alpha[e % 85];
      } else {
        const v = u ^ (s & 0xffff);
        table += alpha[49 + Math.floor(v / 7225)] + alpha[Math.floor(v / 85) % 85] + alpha[v % 85];
      }
    }
    offsets.push(table.length);
  });
  let h = 0x811c9dc5 | 0;
  for (let i = 0; i < table.length; i++) {
    h ^= table.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  for (let i = 0; i < offsets.length; i++) {
    h ^= offsets[i];
    h = Math.imul(h, 0x01000193);
  }
  const stored = (key ^ h) >>> 0;
  return { alpha, table, offsets, stored };
}

// The decoder source (names come from the caller). The table lines are kept away from javascript-obfuscator.
export function decoderSource({ alpha, table, offsets, stored }, n) {
  return `// javascript-obfuscator:disable
const ${n.alpha} = ${JSON.stringify(alpha)};
const ${n.table} = ${JSON.stringify(table)};
const ${n.offsets} = [${offsets.join(',')}];
// javascript-obfuscator:enable
const ${n.strings} = (() => {
  const r = [];
  for (let i = 0; i < 85; i++) r[${n.alpha}.charCodeAt(i)] = i;
  let h = 0x811c9dc5 | 0;
  for (let i = 0; i < ${n.table}.length; i++) { h ^= ${n.table}.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  for (let i = 0; i < ${n.offsets}.length; i++) { h ^= ${n.offsets}[i]; h = Math.imul(h, 0x01000193); }
  const key = (${stored} ^ h) >>> 0;
  const out = [];
  for (let i = 0; i + 1 < ${n.offsets}.length; i++) {
    let s = ((key ^ Math.imul(i + 1, ${GOLD})) >>> 0) || 1;
    let w = "";
    for (let p = ${n.offsets}[i], end = ${n.offsets}[i + 1]; p < end;) {
      s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      const c = r[${n.table}.charCodeAt(p)];
      if (c < 49) {
        w += String.fromCharCode((c * 85 + r[${n.table}.charCodeAt(p + 1)]) ^ (s & 0xfff));
        p += 2;
      } else {
        w += String.fromCharCode((((c - 49) * 7225 + r[${n.table}.charCodeAt(p + 1)] * 85 + r[${n.table}.charCodeAt(p + 2)]) ^ s) & 0xffff);
        p += 3;
      }
    }
    out.push(w);
  }
  return out;
})();
`;
}

// Rewrites the AST: property names and keys become computed, templates become plain joins, then every string
// literal becomes TABLE[n]. Returns the list of strings (index = n).
export function moveStrings(ast, { t, traverse, tableName, extra = [] }) {
  const toComputed = (node) => {
    if (node.computed) return;
    if (node.key.type === 'Identifier') node.key = t.stringLiteral(node.key.name);
    else if (node.key.type === 'NumericLiteral') return; // 0: {...} keeps its number key
    else if (node.key.type !== 'StringLiteral') return;
    node.computed = true;
    if ('shorthand' in node) node.shorthand = false;
  };
  const keyName = (node) => (node.key.type === 'Identifier' ? node.key.name : node.key.type === 'StringLiteral' ? node.key.value : null);

  traverse(ast, {
    'MemberExpression|OptionalMemberExpression'(p) {
      const n = p.node;
      if (n.computed || n.property.type !== 'Identifier') return;
      n.property = t.stringLiteral(n.property.name);
      n.computed = true;
    },
    ObjectProperty(p) {
      if (keyName(p.node) === '__proto__' && !p.node.computed && !p.parentPath.isObjectPattern()) return;
      toComputed(p.node);
    },
    ObjectMethod(p) {
      toComputed(p.node);
    },
    'ClassMethod|ClassPrivateMethod'(p) {
      if (p.node.kind === 'constructor' || p.node.type === 'ClassPrivateMethod') return;
      toComputed(p.node);
    },
    ClassProperty(p) {
      if (keyName(p.node) === 'constructor') return;
      toComputed(p.node);
    },
    TemplateLiteral(p) {
      if (p.parentPath.isTaggedTemplateExpression()) return;
      const { quasis, expressions } = p.node;
      if (quasis.some((q) => q.value.cooked == null)) return;
      if (quasis.every((q) => !q.value.cooked)) return;
      let out = null;
      const add = (e) => {
        out = out ? t.binaryExpression('+', out, e) : e;
      };
      quasis.forEach((q, i) => {
        if (q.value.cooked) add(t.stringLiteral(q.value.cooked));
        if (i < expressions.length) {
          add(t.templateLiteral([t.templateElement({ raw: '', cooked: '' }, false), t.templateElement({ raw: '', cooked: '' }, true)], [expressions[i]]));
        }
      });
      p.replaceWith(out);
    },
  });

  const strings = [];
  const index = new Map();
  const slot = (value) => {
    let i = index.get(value);
    if (i === undefined) {
      i = strings.length;
      strings.push(value);
      index.set(value, i);
    }
    return i;
  };
  for (const s of extra) slot(s);

  traverse(ast, {
    StringLiteral(p) {
      const parent = p.parentPath;
      if (parent.isImportDeclaration() || parent.isExportAllDeclaration() || parent.isExportNamedDeclaration()) return;
      if (parent.isImportSpecifier() || parent.isExportSpecifier() || parent.isImportAttribute?.()) return;
      if (parent.isCallExpression() && parent.node.callee.type === 'Import') return;
      if ((parent.isObjectProperty() || parent.isObjectMethod() || parent.isClassMethod() || parent.isClassProperty()) && parent.node.key === p.node && !parent.node.computed) return;
      p.replaceWith(t.memberExpression(t.identifier(tableName), t.numericLiteral(slot(p.node.value)), true));
      p.skip();
    },
  });
  return strings;
}

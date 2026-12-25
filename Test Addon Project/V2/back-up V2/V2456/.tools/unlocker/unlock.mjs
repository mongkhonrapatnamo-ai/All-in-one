import { webcrack } from 'webcrack';
import { parse } from '@babel/parser';
import _traverse from '@babel/traverse';
import _generate from '@babel/generator';
import { readFile, writeFile } from 'node:fs/promises';

const traverse = _traverse.default || _traverse;
const generate = _generate.default || _generate;
const BT = String.fromCharCode(96);
const BS = String.fromCharCode(92);
const HEXNAME = /^_0x[0-9a-f]{3,}$/i;

// รับงานเป็นชุด: argv[2]=jobs.json (รายชื่อไฟล์) argv[3]=results.json
// ทำทั้งหมดใน process เดียว เพราะเปิด node ทีละไฟล์ช้ามากเมื่อมีหลายร้อยไฟล์
const files = JSON.parse(await readFile(process.argv[2], 'utf8'));
const results = [];

for (const file of files) {
  let status = 'none';
  const note = [];
  try {
    const src = await readFile(file, 'utf8');
    let code = src;

    try {
      code = (await webcrack(src)).code;
      note.push('webcrack');
      status = 'webcrack';
    } catch (e) {
      note.push('wc-fail');
    }

    try {
      const ast = parse(code, {
        sourceType: 'unambiguous', allowReturnOutsideFunction: true,
        errorRecovery: true, plugins: ['jsx']
      });

      // template literal -> แสดงตัวอักษรจริงแทน escape
      traverse(ast, {
        TemplateElement(p) {
          const cooked = p.node.value.cooked;
          if (typeof cooked === 'string') {
            let r = cooked.split(BS).join(BS + BS);
            r = r.split(BT).join(BS + BT);
            r = r.split('${').join(BS + '${');
            p.node.value.raw = r;
          }
        }
      });

      // _0xABCDEF -> v1, v2, ... ให้อ่านง่าย
      let n = 0;
      traverse(ast, {
        Scopable(p) {
          for (const name of Object.keys(p.scope.bindings)) {
            if (!HEXNAME.test(name)) continue;
            let cand;
            do { cand = 'v' + (++n); }
            while (p.scope.hasBinding(cand) || p.scope.hasGlobal(cand));
            try { p.scope.rename(name, cand); } catch (e) {}
          }
        }
      });
      if (n) note.push('renamed:' + n);

      code = generate(ast, { jsescOption: { minimal: true }, comments: true }).code;
      status = 'webcrack';
    } catch (e) {
      note.push('parse-fail');
    }

    if (status === 'webcrack' && code && code !== src) {
      await writeFile(file, code, 'utf8');
    } else if (code === src) {
      status = 'none';
    }
  } catch (e) {
    status = 'error';
    note.push(e.message);
  }
  results.push({ p: file, s: status, n: note.join('+') });
}

await writeFile(process.argv[3], JSON.stringify(results), 'utf8');
console.log('DONE ' + results.length);

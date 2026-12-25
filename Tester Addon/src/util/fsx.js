import fs from 'node:fs';
import path from 'node:path';

export function exists(p) {
  try { fs.accessSync(p); return true; } catch { return false; }
}

export function isDir(p) {
  try { return fs.statSync(p).isDirectory(); } catch { return false; }
}

/** Recursively lists files (not directories), returning absolute paths. */
export function walk(root, { skip = new Set(['node_modules', '.git', '.mcsim']) } = {}) {
  const out = [];
  if (!isDir(root)) return out;
  const stack = [root];
  while (stack.length) {
    const dir = stack.pop();
    let entries;
    try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { continue; }
    for (const e of entries) {
      const full = path.join(dir, e.name);
      if (e.isDirectory()) {
        if (skip.has(e.name)) continue;
        stack.push(full);
      } else if (e.isFile()) {
        out.push(full);
      }
    }
  }
  return out;
}

/** Strips BOM and // + /* comments so Minecraft's tolerant JSON files still parse. */
export function stripJsonc(text) {
  let s = text.replace(/^﻿/, '');
  let out = '';
  let inStr = false, strCh = '', inLine = false, inBlock = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i], n = s[i + 1];
    if (inLine) { if (c === '\n') { inLine = false; out += c; } continue; }
    if (inBlock) { if (c === '*' && n === '/') { inBlock = false; i++; } continue; }
    if (inStr) {
      out += c;
      if (c === '\\') { out += n ?? ''; i++; continue; }
      if (c === strCh) inStr = false;
      continue;
    }
    if (c === '"' || c === "'") { inStr = true; strCh = c; out += c; continue; }
    if (c === '/' && n === '/') { inLine = true; i++; continue; }
    if (c === '/' && n === '*') { inBlock = true; i++; continue; }
    out += c;
  }
  // Trailing commas are common in hand-written pack files.
  return out.replace(/,(\s*[}\]])/g, '$1');
}

/**
 * Reads JSON and, on failure, reports the offending line/column.
 * @returns {{ok:true,value:any}|{ok:false,error:string,line:number,column:number}}
 */
export function readJson(file) {
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch (err) {
    return { ok: false, error: `อ่านไฟล์ไม่ได้: ${err.message}`, line: 0, column: 0 };
  }
  try {
    return { ok: true, value: JSON.parse(stripJsonc(text)) };
  } catch (err) {
    const m = /position (\d+)/.exec(err.message);
    let line = 0, column = 0;
    if (m) {
      const pos = Number(m[1]);
      const before = text.slice(0, pos);
      line = before.split('\n').length;
      column = pos - before.lastIndexOf('\n');
    }
    return { ok: false, error: err.message, line, column };
  }
}

export function relative(root, file) {
  return path.relative(root, file).split(path.sep).join('/');
}

export function ensureDir(p) {
  fs.mkdirSync(p, { recursive: true });
  return p;
}

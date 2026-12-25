/**
 * Minimal ZIP reader so .mcaddon / .mcpack / .zip files work with zero dependencies.
 * Supports stored (0) and deflate (8) entries, which is everything Minecraft ships.
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const EOCD_SIG = 0x06054b50;
const CD_SIG = 0x02014b50;
const LFH_SIG = 0x04034b50;

function findEocd(buf) {
  const min = Math.max(0, buf.length - 22 - 0xffff);
  for (let i = buf.length - 22; i >= min; i--) {
    if (buf.readUInt32LE(i) === EOCD_SIG) return i;
  }
  return -1;
}

function inflateEntry(buf, entry) {
  if (buf.readUInt32LE(entry.offset) !== LFH_SIG) {
    throw new Error(`local file header เสียหายที่ entry "${entry.name}"`);
  }
  const nameLen = buf.readUInt16LE(entry.offset + 26);
  const extraLen = buf.readUInt16LE(entry.offset + 28);
  const start = entry.offset + 30 + nameLen + extraLen;
  const raw = buf.subarray(start, start + entry.compressedSize);
  if (entry.method === 0) return Buffer.from(raw);
  if (entry.method === 8) return zlib.inflateRawSync(raw);
  throw new Error(`compression method ${entry.method} ยังไม่รองรับ (${entry.name})`);
}

/** @returns {{name:string,isDir:boolean,size:number,read:()=>Buffer}[]} */
export function readZip(file) {
  const buf = fs.readFileSync(file);
  const eocd = findEocd(buf);
  if (eocd < 0) throw new Error(`ไม่ใช่ไฟล์ zip ที่อ่านได้: ${file}`);

  const count = buf.readUInt16LE(eocd + 10);
  let p = buf.readUInt32LE(eocd + 16);
  const out = [];

  for (let i = 0; i < count; i++) {
    if (p + 46 > buf.length || buf.readUInt32LE(p) !== CD_SIG) break;
    const method = buf.readUInt16LE(p + 10);
    const compressedSize = buf.readUInt32LE(p + 20);
    const size = buf.readUInt32LE(p + 24);
    const nameLen = buf.readUInt16LE(p + 28);
    const extraLen = buf.readUInt16LE(p + 30);
    const commentLen = buf.readUInt16LE(p + 32);
    const offset = buf.readUInt32LE(p + 42);
    const name = buf.toString('utf8', p + 46, p + 46 + nameLen);
    const entry = { name, method, compressedSize, size, offset };
    out.push({
      name,
      isDir: name.endsWith('/'),
      size,
      read: () => inflateEntry(buf, entry),
    });
    p += 46 + nameLen + extraLen + commentLen;
  }
  return out;
}

/** Extracts the archive into destDir (created if missing) and returns destDir. */
export function extractZip(file, destDir) {
  fs.mkdirSync(destDir, { recursive: true });
  for (const entry of readZip(file)) {
    // Reject path traversal; archives from the internet are untrusted input.
    const target = path.resolve(destDir, entry.name);
    if (!target.startsWith(path.resolve(destDir))) continue;
    if (entry.isDir) {
      fs.mkdirSync(target, { recursive: true });
      continue;
    }
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, entry.read());
  }
  return destDir;
}

export function isArchive(file) {
  return /\.(mcaddon|mcpack|zip|mcworld|mctemplate)$/i.test(file);
}

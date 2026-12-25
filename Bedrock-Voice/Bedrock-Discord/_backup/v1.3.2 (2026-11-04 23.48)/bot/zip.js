// Reads .zip / .mcpack / .mcaddon files without packages: stored and deflated entries (what every zip tool writes).
// ZIP64 (archives over 4 GB) is not supported.
import zlib from 'node:zlib';

const EOCD = 0x06054b50;
const CENTRAL = 0x02014b50;
const LOCAL = 0x04034b50;

// Entry names inside the archive, made safe: forward slashes, no leading slash, no ".." (a zip can't write outside).
export function safeEntryName(name) {
  const parts = String(name).replace(/\\/g, '/').split('/').filter((p) => p && p !== '.');
  if (parts.some((p) => p === '..' || /^[a-z]:$/i.test(p))) return null;
  return parts.join('/');
}

// Returns [{ name, dir, size, read() }]; read() gives the file's bytes.
export function readZip(buffer) {
  let eocd = -1;
  for (let i = buffer.length - 22; i >= Math.max(0, buffer.length - 65557); i--) {
    if (buffer.readUInt32LE(i) === EOCD) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) throw new Error('ไฟล์นี้ไม่ใช่ zip / .mcpack / .mcaddon');
  const count = buffer.readUInt16LE(eocd + 10);
  let p = buffer.readUInt32LE(eocd + 16);
  const entries = [];
  for (let n = 0; n < count; n++) {
    if (p + 46 > buffer.length || buffer.readUInt32LE(p) !== CENTRAL) throw new Error('ไฟล์ zip เสีย');
    const method = buffer.readUInt16LE(p + 10);
    const compressed = buffer.readUInt32LE(p + 20);
    const size = buffer.readUInt32LE(p + 24);
    const nameLength = buffer.readUInt16LE(p + 28);
    const extraLength = buffer.readUInt16LE(p + 30);
    const commentLength = buffer.readUInt16LE(p + 32);
    const local = buffer.readUInt32LE(p + 42);
    const raw = buffer.subarray(p + 46, p + 46 + nameLength).toString('utf8');
    p += 46 + nameLength + extraLength + commentLength;
    const name = safeEntryName(raw);
    if (name === null) throw new Error(`ไฟล์ zip มีชื่อไฟล์ที่ไม่ปลอดภัย: ${raw}`);
    if (!name) continue;
    entries.push({
      name,
      dir: raw.endsWith('/') || raw.endsWith('\\'),
      size,
      read() {
        if (buffer.readUInt32LE(local) !== LOCAL) throw new Error('ไฟล์ zip เสีย');
        const start = local + 30 + buffer.readUInt16LE(local + 26) + buffer.readUInt16LE(local + 28);
        const data = buffer.subarray(start, start + compressed);
        if (method === 0) return Buffer.from(data);
        if (method === 8) return zlib.inflateRawSync(data);
        throw new Error(`ไฟล์ zip ใช้วิธีบีบอัดที่ไม่รองรับ (${method}) — ลอง zip ใหม่ด้วยโปรแกรมทั่วไป`);
      },
    });
  }
  return entries;
}

// All files of an archive as a Map(path -> Buffer). Archives inside it (.mcpack/.mcaddon/.zip) are opened too,
// under a folder named after them, so an .mcaddon holding two .mcpack files gives both packs.
export function unzipAll(buffer, prefix = '', depth = 0) {
  const files = new Map();
  for (const entry of readZip(buffer)) {
    if (entry.dir) continue;
    const data = entry.read();
    const name = prefix + entry.name;
    if (/\.(mcpack|mcaddon|zip)$/i.test(entry.name) && depth < 3) {
      for (const [inner, bytes] of unzipAll(data, name.replace(/\.[^.]+$/, '') + '/', depth + 1)) files.set(inner, bytes);
    } else {
      files.set(name, data);
    }
  }
  return files;
}

// Reads .zip / .mcpack / .mcaddon files without packages: stored and deflated entries (what every zip tool writes).
// Also writes simple zips (to upload folders to a hosted server). ZIP64 (archives over 4 GB) is not supported.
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

const CRC_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    table[n] = c >>> 0;
  }
  return table;
})();

export function crc32(buffer) {
  let c = 0xffffffff;
  for (let i = 0; i < buffer.length; i++) c = CRC_TABLE[(c ^ buffer[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

// Packs files (Map or object: path -> Buffer | string) into a .zip, deflated where that makes them smaller.
// Used to send a whole folder to a hosted server in one upload.
export function makeZip(files) {
  const now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1);
  const date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  const parts = [];
  const central = [];
  let offset = 0;
  let count = 0;
  for (const [raw, content] of files instanceof Map ? files : Object.entries(files)) {
    const clean = safeEntryName(raw);
    if (!clean) throw new Error(`ชื่อไฟล์ใส่ zip ไม่ได้: ${raw}`);
    const name = Buffer.from(clean, 'utf8');
    const data = Buffer.isBuffer(content) ? content : Buffer.from(String(content), 'utf8');
    const deflated = zlib.deflateRawSync(data);
    const method = deflated.length < data.length ? 8 : 0;
    const body = method ? deflated : data;
    const crc = crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(LOCAL, 0);
    local.writeUInt16LE(20, 4); // version needed
    local.writeUInt16LE(0x0800, 6); // names are UTF-8
    local.writeUInt16LE(method, 8);
    local.writeUInt16LE(time, 10);
    local.writeUInt16LE(date, 12);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(body.length, 18);
    local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(name.length, 26);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(CENTRAL, 0);
    entry.writeUInt16LE(20, 4); // made by
    entry.writeUInt16LE(20, 6);
    entry.writeUInt16LE(0x0800, 8);
    entry.writeUInt16LE(method, 10);
    entry.writeUInt16LE(time, 12);
    entry.writeUInt16LE(date, 14);
    entry.writeUInt32LE(crc, 16);
    entry.writeUInt32LE(body.length, 20);
    entry.writeUInt32LE(data.length, 24);
    entry.writeUInt16LE(name.length, 28);
    entry.writeUInt32LE(offset, 42);
    parts.push(local, name, body);
    central.push(entry, name);
    offset += local.length + name.length + body.length;
    count++;
  }
  if (count > 0xffff || offset > 0xffffffff) throw new Error('ไฟล์เยอะหรือใหญ่เกินกว่าที่ zip ธรรมดารองรับ');
  const centralSize = central.reduce((n, b) => n + b.length, 0);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(EOCD, 0);
  end.writeUInt16LE(count, 8);
  end.writeUInt16LE(count, 10);
  end.writeUInt32LE(centralSize, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, ...central, end]);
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

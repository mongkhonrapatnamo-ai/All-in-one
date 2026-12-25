// The server folder, the same way for both kinds of server: localFiles for server\ on this computer, hostFiles for the
// server at a game host (through its panel). Paths are relative to the server folder with forward slashes, like
// "worlds/Bedrock level/world_behavior_packs.json". Everything is async.
//   read(path)            Buffer, or null when the file isn't there
//   write(path, data)     makes the folders it needs
//   list(path)            [{ name, dir }], [] when the folder isn't there
//   move(from, to)        rename / move (makes the folders it needs)
//   putFolder(path, files) writes many files (Map name -> Buffer) under one folder; at a host: one zip upload
import fsp from 'node:fs/promises';
import path from 'node:path';
import { makeZip, safeEntryName } from './zip.js';

const missing = (e) => e.code === 'ENOENT' || e.code === 'ENOTDIR';

export function localFiles(root) {
  const base = path.resolve(root);
  const abs = (rel = '') => {
    const target = path.resolve(base, String(rel));
    if (target !== base && !target.startsWith(base + path.sep)) throw new Error(`ที่อยู่ไฟล์อยู่นอกโฟลเดอร์เซิร์ฟ: ${rel}`);
    return target;
  };
  const files = {
    kind: 'local',
    async read(rel) {
      try {
        return await fsp.readFile(abs(rel));
      } catch (e) {
        if (missing(e)) return null;
        throw e;
      }
    },
    async write(rel, data) {
      const target = abs(rel);
      await fsp.mkdir(path.dirname(target), { recursive: true });
      await fsp.writeFile(target, data);
    },
    async list(rel = '') {
      try {
        return (await fsp.readdir(abs(rel), { withFileTypes: true })).map((d) => ({ name: d.name, dir: d.isDirectory() }));
      } catch (e) {
        if (missing(e)) return [];
        throw e;
      }
    },
    async move(from, to) {
      const target = abs(to);
      await fsp.mkdir(path.dirname(target), { recursive: true });
      await fsp.rename(abs(from), target);
    },
    async putFolder(rel, entries) {
      for (const [name, data] of entries) {
        const clean = safeEntryName(name);
        if (clean) await files.write(path.posix.join(String(rel), clean), data);
      }
    },
  };
  return files;
}

// `getId` gives the server's id at the panel (it can be found after this is made).
export function hostFiles(panel, getId) {
  const abs = (rel = '') => '/' + String(rel).replace(/\\/g, '/').replace(/^\/+/, '');
  return {
    kind: 'host',
    read: (rel) => panel.readFile(getId(), abs(rel)),
    write: (rel, data) => panel.writeFile(getId(), abs(rel), data),
    list: (rel = '') => panel.listFiles(getId(), abs(rel)),
    async move(from, to) {
      await panel.rename(getId(), '/', [{ from: abs(from).slice(1), to: abs(to).slice(1) }]);
    },
    // One zip upload, unpacked there, then the zip is removed again.
    async putFolder(rel, entries) {
      const dir = abs(rel);
      const name = `.vz-upload-${Date.now().toString(36)}.zip`;
      await panel.upload(getId(), dir, [{ name, data: makeZip(entries) }]);
      try {
        await panel.decompress(getId(), dir, name);
      } finally {
        await panel.deleteFiles(getId(), dir, [name]).catch(() => {});
      }
    },
  };
}

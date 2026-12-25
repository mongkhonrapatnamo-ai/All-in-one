import { system } from "@minecraft/server";
import { SOUL as C, PARTICLE } from "./config.js";
import { valid, isDead, queryEnemies, dealDamage, applyFx, cleanse, ring, line, sfx, say, cdRemaining, cdStart, notifyCooldown, dbg } from "./util.js";

const links = new Map(); // casterId -> { caster, friends, until, nextVis }

// ผู้ที่ติดข้อเสีย Slowness ของ Soul อยู่ ห้ามถูกล้าง slowness (ให้สกิลอื่นเรียกใช้)
export function soulKeep(p) { return links.has(p.id) ? ["slowness"] : []; }

export function useSoul(p, item) {
  // กดซ้ำระหว่างลิงก์ = ปล่อยระเบิดก่อนเวลา
  if (links.has(p.id)) { detonate(p.id); return; }

  const rem = cdRemaining(p, "soul");
  if (rem > 0) { notifyCooldown(p, C.name, rem); return; }
  cdStart(p, "soul", C.cooldown, item);
  say(p, "§5" + C.name);

  const now = system.currentTick;
  const dim = p.dimension;
  const friends = dim.getPlayers({ location: p.location, maxDistance: C.radius, closest: C.maxTargets + 1 })
    .filter((x) => x.id !== p.id)
    .slice(0, C.maxTargets);

  for (const f of friends) applyFx(f, C.friendFx, C.duration);
  applyFx(p, C.casterFx, C.duration);

  links.set(p.id, { caster: p, friends, until: now + C.duration * 20, nextVis: now });
  cleanse(p, ["slowness"]);
  for (const f of friends) cleanse(f);
  sfx(p, "beacon.power");
  dbg(`Soul link ${friends.length} friends`);
}

function detonate(id) {
  const s = links.get(id);
  if (!s) return;
  links.delete(id);
  const p = s.caster;
  if (!valid(p) || isDead(p)) return;
  const loc = p.location, dim = p.dimension;
  const dmg = C.blastBase + C.blastPerLink * s.friends.length;
  const hit = queryEnemies(dim, loc, C.blastRadius);
  for (const e of hit) {
    dealDamage(e, dmg, p);
    applyFx(e, C.blastMobFx, C.blastMobFxSec);
  }
  ring(dim, loc, C.blastRadius, PARTICLE.soul, 48);
  sfx(p, "random.explode");

  dbg(`Soul blast ${dmg} HP x${hit.length}`);
}

export function soulTick(now) {
  for (const [id, s] of links) {
    const p = s.caster;
    if (!valid(p) || isDead(p)) { links.delete(id); continue; } // ซัพพอร์ตตาย/ออกเกม = สกิลหาย ไม่ระเบิด
    if (now >= s.until) { detonate(id); continue; }
    cleanse(p, ["slowness"]);
    for (const f of s.friends) if (valid(f) && !isDead(f)) cleanse(f);
    if (now >= s.nextVis) {
      s.nextVis = now + 10;
      for (const f of s.friends) {
        if (valid(f) && !isDead(f)) line(p.dimension, p.location, f.location, PARTICLE.soul);
      }
    }
  }
}

export function soulForget(id) { links.delete(id); }

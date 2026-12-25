import { system } from "@minecraft/server";
import { SANCTUARY as C, PARTICLE } from "./config.js";
import { valid, queryEnemies, applyFx, cleanse, ring, sfx, say, cdRemaining, cdStart, notifyCooldown, dbg } from "./util.js";
import { soulKeep } from "./soul.js";

const domes = []; // { caster, dim, center, end, nextFx, nextVis }

export function useSanctuary(p, item) {
  const rem = cdRemaining(p, "sanctuary");
  if (rem > 0) { notifyCooldown(p, C.name, rem); return; }
  cdStart(p, "sanctuary", C.cooldown, item);
  say(p, "§b" + C.name);

  const now = system.currentTick;
  const l = p.location;
  const dim = p.dimension;
  domes.push({ caster: p, dim: p.dimension, center: { x: l.x, y: l.y, z: l.z }, end: now + C.duration * 20, nextFx: now, nextVis: now });
  sfx(p, "beacon.activate");
  dbg("Sanctuary placed");
}

function horiz(a, b) { return Math.hypot(a.x - b.x, a.z - b.z); }

export function sanctuaryTick(now) {
  for (let i = domes.length - 1; i >= 0; i--) {
    const d = domes[i];
    if (now >= d.end) {
      // ตอนจบ: มอนในวงในติด Freeze เบา
      for (const e of queryEnemies(d.dim, d.center, C.outer)) {
        if (horiz(e.location, d.center) <= C.inner) applyFx(e, C.freezeFx, C.freezeSec);
      }
      ring(d.dim, d.center, C.inner, PARTICLE.sanctuary, 48);
      if (valid(d.caster)) sfx(d.caster, "beacon.deactivate");
      domes.splice(i, 1);
      continue;
    }

    // ล้างดีบัพผู้เล่นในวงใน (ทุกรอบของลูป = ทุก 5 tick)
    let inner = [];
    try { inner = d.dim.getPlayers({ location: d.center, maxDistance: C.inner }); } catch {}
    for (const pl of inner) cleanse(pl, soulKeep(pl));

    if (now >= d.nextFx) {
      d.nextFx = now + 20; // ให้เอฟเฟกต์ซ้ำทุก 1 วิ
      for (const pl of inner) applyFx(pl, C.playerFx, C.fxSec);
      for (const e of queryEnemies(d.dim, d.center, C.outer)) {
        if (horiz(e.location, d.center) <= C.inner) applyFx(e, C.innerMobFx, C.fxSec);
        else applyFx(e, C.outerMobFx, C.fxSec);
      }
    }
    if (now >= d.nextVis) {
      d.nextVis = now + 10;
      ring(d.dim, d.center, C.inner, PARTICLE.sanctuary, 36); // วงในถี่
      ring(d.dim, d.center, C.outer, PARTICLE.sanctuary, 16); // วงนอกห่าง
    }
  }
}

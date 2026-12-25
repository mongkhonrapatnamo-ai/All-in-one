import { system } from "@minecraft/server";
import { AEGIS as C, PARTICLE } from "./config.js";
import { valid, isDead, queryEnemies, knockFrom, applyFx, cleanse, ring, sfx, say, cdRemaining, cdStart, notifyCooldown, dbg } from "./util.js";
import { soulKeep } from "./soul.js";

const active = new Map(); // casterId -> { caster, until, nextFx }

export function useAegis(p, item) {
  const rem = cdRemaining(p, "aegis");
  if (rem > 0) { notifyCooldown(p, C.name, rem); return; }
  cdStart(p, "aegis", C.cooldown, item);
  say(p, "§6" + C.name);

  const now = system.currentTick;
  const dim = p.dimension, loc = p.location;

  // ผู้เล่นในวงตอนกด (รวมตัวเอง): Resistance V 20 วิ + ล้างดีบัพ
  for (const pl of dim.getPlayers({ location: loc, maxDistance: C.radius })) {
    applyFx(pl, C.playerFx, C.playerFxSec);
    cleanse(pl, soulKeep(pl));
  }
  // มอนในวงตอนกด: ผลักถอย + Weakness II + Wither V (ตรวจครั้งเดียว)
  for (const e of queryEnemies(dim, loc, C.radius)) {
    knockFrom(e, loc, C.knock.h, C.knock.v);
    applyFx(e, C.mobFx, C.mobFxSec);
  }
  active.set(p.id, { caster: p, until: now + C.duration * 20, nextFx: now });
  ring(dim, loc, C.radius, PARTICLE.aegis, 28);
  sfx(p, "item.shield.block");
  dbg(`Aegis cast by ${p.name}`);
}

export function aegisTick(now) {
  for (const [id, s] of active) {
    const p = s.caster;
    if (!valid(p) || isDead(p)) { active.delete(id); continue; }
    if (now >= s.until) {
      // ตอนจบ: ระเบิดผลักถอย (ไม่มีดาเมจ)
      const loc = p.location;
      for (const e of queryEnemies(p.dimension, loc, C.blastRadius)) knockFrom(e, loc, C.endKnock.h, C.endKnock.v);
      ring(p.dimension, loc, Math.min(C.blastRadius, 12), PARTICLE.aegis, 48);
      sfx(p, "random.explode");
      active.delete(id);
      continue;
    }
    // ล้างดีบัพต่อเนื่อง: ทุกคนที่ "ยังอยู่ในวง" รอบตัวซัพพอร์ตตอนนี้ (วงตามตัว)
    try {
      for (const pl of p.dimension.getPlayers({ location: p.location, maxDistance: C.radius })) cleanse(pl, soulKeep(pl));
    } catch {}
    if (now >= s.nextFx) {
      ring(p.dimension, p.location, C.radius, PARTICLE.aegis, 28);
      s.nextFx = now + 10;
    }
  }
}

export function aegisForget(id) { active.delete(id); }

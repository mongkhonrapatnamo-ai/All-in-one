// Sci-Fi Bow (mb:scifi_bow) - generated into BP/scripts/main.js by _tools/build_scifi_bow.py
// - no arrows: every shot spawns a glowing bolt (mb:scifi_bolt) and costs HUNGER_COST hunger points (survival/adventure)
// - damage = vanilla bow damage for the same draw + EXTRA_DAMAGE
// - player arm poses: looping clips played with playAnimation (hold / draw / release), no player.json
// - bow on the back: while the bow is in the inventory but not in the main hand, a display copy (mb:scifi_bow_back)
//   sits in the EMPTY off hand slot; it is removed again as soon as it is not needed (never stays in the inventory)
import { world, system, EquipmentSlot, ItemStack, GameMode, EntityDamageCause } from '@minecraft/server';

const BOW = 'mb:scifi_bow';
const BACK = 'mb:scifi_bow_back';
const BOLT = 'mb:scifi_bolt';
const HUNGER_COST = 1;          // 1 point = half a drumstick
const EXTRA_DAMAGE = 4;         // + vanilla bow damage
const MIN_DRAW_TICKS = 3;       // shorter taps do not shoot (like vanilla)
const RELEASE_TICKS = __RELEASE_TICKS__;
const HOLD_REPLAY = 100;        // replay the (static) hold clip now and then for players who join later
const A = 'animation.scifi_bow.player.';
const DEBUG = false;             // true = log damage details to the content log
const STOP = "!q.equipped_item_any_tag('slot.weapon.mainhand', 'mb:scifi_bow')";

const state = new Map();        // player.id -> { mode, since, drawStart, lastPlay, holding }
const bolts = new Map();        // bolt id -> { dmg, ownerId, born }

function st(p) {
  let s = state.get(p.id);
  if (!s) { s = { mode: 'off', since: 0, drawStart: -1, lastPlay: 0, holding: false }; state.set(p.id, s); }
  return s;
}

function play(p, clip) {
  try {
    p.playAnimation(A + clip, { controller: 'mb_scifi_bow', blendOutTime: 0, stopExpression: STOP });
  } catch (e) { /* player left */ }
  st(p).lastPlay = system.currentTick;
}

function sound(p, id, pitch = 1) {
  try { p.dimension.playSound(id, p.location, { pitch }); } catch (e) {}
}

function mainhand(p) {
  try { return p.getComponent('minecraft:equippable')?.getEquipment(EquipmentSlot.Mainhand); } catch (e) { return undefined; }
}

function survivalLike(p) {
  const m = p.getGameMode();
  return m === GameMode.Survival || m === GameMode.Adventure;
}

function hunger(p) {
  try { const h = p.getComponent('minecraft:player.hunger'); if (h) return h.currentValue; } catch (e) {}
  return 20;
}

function payHunger(p) {
  try {
    const h = p.getComponent('minecraft:player.hunger');
    if (h) { h.setCurrentValue(Math.max(h.effectiveMin ?? 0, h.currentValue - HUNGER_COST)); return; }
  } catch (e) {}
  try {  // fallback: 4 exhaustion = 1 hunger point (after saturation)
    const x = p.getComponent('minecraft:player.exhaustion');
    if (x) x.setCurrentValue(Math.min(x.effectiveMax ?? 40, x.currentValue + 4 * HUNGER_COST));
  } catch (e) {}
}

// vanilla bow: power = (t^2 + 2t) / 3 with t = seconds drawn, max 1; arrow speed 3 * power; damage = ceil(speed * 2)
function power(ticks) {
  const t = ticks / 20;
  return Math.min(1, (t * t + 2 * t) / 3);
}

function shoot(p, ticks) {
  const f = power(ticks);
  if (f < 0.1) return false;
  const speed = 3 * f;
  const dmg = Math.ceil(speed * 2) + EXTRA_DAMAGE;
  const head = p.getHeadLocation();
  const d = p.getViewDirection();
  const loc = { x: head.x + d.x * 0.6, y: head.y + d.y * 0.6 - 0.1, z: head.z + d.z * 0.6 };
  let bolt;
  try { bolt = p.dimension.spawnEntity(BOLT, loc); } catch (e) { return false; }
  const pr = bolt.getComponent('minecraft:projectile');
  if (pr) {
    pr.owner = p;
    pr.shoot({ x: d.x * speed, y: d.y * speed, z: d.z * speed });
  }
  bolts.set(bolt.id, { dmg, ownerId: p.id, born: system.currentTick });
  st(p).lastDmg = dmg;
  sound(p, 'mb.scifi_bow.shoot', 0.95 + Math.random() * 0.1);
  return true;
}

// ---------------------------------------------------------------- use: start / release / stop
world.beforeEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== BOW) return;
  const p = ev.source;
  if (survivalLike(p) && hunger(p) < HUNGER_COST) {
    ev.cancel = true;
    system.run(() => {
      try { p.onScreenDisplay.setActionBar('§bSci-Fi Bow§r: §cหิวเกินไป ยิงไม่ได้ (ต้องมีอาหารอย่างน้อยครึ่งน่อง)'); } catch (e) {}
    });
  }
});

world.afterEvents.itemStartUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== BOW) return;
  const p = ev.source;
  const s = st(p);
  s.mode = 'draw'; s.since = system.currentTick; s.drawStart = system.currentTick;
  play(p, 'draw');
  sound(p, 'mb.scifi_bow.draw');
});

function endDraw(p, ticks, released) {
  const s = st(p);
  if (s.mode !== 'draw') return;
  if (released && ticks >= MIN_DRAW_TICKS) {
    if (survivalLike(p) && hunger(p) < HUNGER_COST) {
      try { p.onScreenDisplay.setActionBar('§bSci-Fi Bow§r: §cหิวเกินไป ยิงไม่ได้'); } catch (e) {}
    } else if (shoot(p, ticks) && survivalLike(p)) {
      payHunger(p);
    }
  }
  s.mode = 'release'; s.since = system.currentTick;
  play(p, 'release');
}

world.afterEvents.itemReleaseUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== BOW) return;
  const p = ev.source;
  const s = st(p);
  let ticks = s.drawStart >= 0 ? system.currentTick - s.drawStart : 72000 - (ev.useDuration ?? 72000);
  endDraw(p, ticks, true);
});

world.afterEvents.itemStopUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== BOW) return;
  const p = ev.source;
  // next tick: if this stop belongs to a normal release, itemReleaseUse has handled it by then
  system.run(() => { try { endDraw(p, 0, false); } catch (e) {} });
});

// ---------------------------------------------------------------- hits
function boltInfo(ev) {
  let id;
  try { id = ev.projectile.id; } catch (e) {}
  let info = id !== undefined ? bolts.get(id) : undefined;
  if (info) bolts.delete(id);
  return info;
}

function isBolt(ev) {
  try { return ev.projectile.typeId === BOLT; } catch (e) { return false; }
}

// 'projectile' damage needs the projectile itself; if it is already gone, count it as the owner's hit
function hurt(target, dmg, owner, proj) {
  const tries = [];
  try { if (proj && proj.isValid) tries.push(owner ? { damagingProjectile: proj, damagingEntity: owner } : { damagingProjectile: proj }); } catch (e) {}
  if (owner && owner.isValid) tries.push({ cause: EntityDamageCause.entityAttack, damagingEntity: owner });
  tries.push({ cause: EntityDamageCause.magic });
  for (const o of tries) {
    try { target.applyDamage(dmg, o); DEBUG && console.warn('[scifi_bow] damage', dmg, Object.keys(o).join('+'), o.cause ?? ''); return; } catch (e) { DEBUG && console.warn('[scifi_bow] damage option failed', String(e)); }
  }
}

world.afterEvents.projectileHitEntity.subscribe((ev) => {
  if (!isBolt(ev)) return;
  const info = boltInfo(ev);
  const owner = ev.source ?? (info && world.getEntity(info.ownerId));
  const target = ev.getEntityHit()?.entity;
  const dmg = info?.dmg ?? (owner && state.get(owner.id)?.lastDmg) ?? (6 + EXTRA_DAMAGE);
  if (target && target.isValid && (!owner || target.id !== owner.id)) hurt(target, dmg, owner, ev.projectile);
  try {
    ev.dimension.playSound('mb.scifi_bow.hit', ev.location);
    ev.dimension.spawnParticle('mb:scifi_bolt_hit', ev.location);
  } catch (e) {}
  try { if (ev.projectile.isValid) ev.projectile.remove(); } catch (e) {}
});

world.afterEvents.projectileHitBlock.subscribe((ev) => {
  if (!isBolt(ev)) return;
  boltInfo(ev);
  try {
    ev.dimension.playSound('mb.scifi_bow.hit', ev.location, { volume: 0.5, pitch: 1.3 });
    ev.dimension.spawnParticle('mb:scifi_bolt_hit', ev.location);
  } catch (e) {}
  try { if (ev.projectile.isValid) ev.projectile.remove(); } catch (e) {}
});

// the back display copy never lies around as a dropped item
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  try {
    if (e.typeId === 'minecraft:item' && e.getComponent('minecraft:item')?.itemStack?.typeId === BACK) e.remove();
  } catch (err) {}
});

// ---------------------------------------------------------------- every tick: poses, equip sound; every 5 ticks: back copy
function updateBack(p) {
  const eq = p.getComponent('minecraft:equippable');
  const inv = p.getComponent('minecraft:inventory')?.container;
  if (!eq || !inv) return;
  const sel = p.selectedSlotIndex;
  let bowStored = false;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (!it) continue;
    if (it.typeId === BACK) { inv.setItem(i, undefined); continue; }   // a copy that left the off hand
    if (it.typeId === BOW && i !== sel) bowStored = true;
  }
  const off = eq.getEquipment(EquipmentSlot.Offhand);
  const main = eq.getEquipment(EquipmentSlot.Mainhand);
  const want = bowStored && main?.typeId !== BOW;
  if (want && !off) eq.setEquipment(EquipmentSlot.Offhand, new ItemStack(BACK, 1));
  else if (!want && off?.typeId === BACK) eq.setEquipment(EquipmentSlot.Offhand, undefined);
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    const s = st(p);
    const holding = mainhand(p)?.typeId === BOW;
    if (holding && !s.holding) sound(p, 'mb.scifi_bow.equip');
    s.holding = holding;
    if (!holding) {
      if (s.mode !== 'off') { s.mode = 'off'; s.drawStart = -1; }   // the clip stops itself (STOP)
    } else if (s.mode === 'off') {
      s.mode = 'hold'; s.since = now; play(p, 'hold');
    } else if (s.mode === 'release' && now - s.since >= RELEASE_TICKS) {
      s.mode = 'hold'; s.since = now; s.drawStart = -1; play(p, 'hold');
    } else if (s.mode === 'hold' && now - s.lastPlay >= HOLD_REPLAY) {
      play(p, 'hold');
    }
    if (now % 5 === 0) {
      try { updateBack(p); } catch (e) {}
    }
  }
  if (now % 100 === 0) {
    for (const [id, b] of bolts) if (now - b.born > 200) bolts.delete(id);
  }
}, 1);

world.afterEvents.playerLeave.subscribe((ev) => state.delete(ev.playerId));

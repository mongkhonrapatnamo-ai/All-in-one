/**
 * wardrobe.js — เมนูตู้เสื้อผ้าในเกม (โปรแกรม AddonWeb ก๊อปไฟล์นี้ใส่ให้อัตโนมัติ)
 *
 *  [1] เปิดเมนู: ใช้ไอเทม "ตู้เสื้อผ้า"  หรือพิมพ์  /<namespace>:wardrobe  (ไม่ต้องเปิด cheats)
 *  [2] เลือกหมวด -> เลือกชุด -> ใส่ทันที (เก็บค่าไว้ใน property ของผู้เล่น คนอื่นในเซิร์ฟเวอร์เห็นด้วย)
 *  [3] เข้าเกมครั้งแรก แจกไอเทมตู้เสื้อผ้าให้ 1 อัน
 * ชุดในตู้เป็นของตกแต่ง ไม่กินช่องเกราะ/มือ — ใส่เกราะ หมวก โล่ ได้ตามปกติ
 */
import { world, system, CommandPermissionLevel, ItemStack } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { WD } from "./wardrobe_data.js";

function tryRun(fn) {
  try {
    return fn();
  } catch (e) {
    return undefined;
  }
}

/** เปิดฟอร์มได้แม้เพิ่งกดใช้ไอเทม (รอให้หน้าจอว่าง) */
async function forceShow(player, form) {
  for (let i = 0; i < 20; i++) {
    const res = await form.show(player);
    if (res.cancelationReason !== FormCancelationReason.UserBusy) return res;
    await system.waitTicks(10);
  }
  return undefined;
}

const current = (player, cat) => tryRun(() => player.getProperty(cat.prop)) ?? 0;
const optionName = (cat, value) => (cat.options.find((o) => o.value === value) || {}).name;

async function showCategory(player, cat) {
  const now = current(player, cat);
  const form = new ActionFormData().title(`§l§c${cat.name}`).body("§7เลือกแล้วใส่ทันที");
  form.button(now === 0 ? "§a§l● ไม่ใส่\n§r§8ใช้อยู่" : "§fไม่ใส่", "textures/ui/cancel");
  for (const o of cat.options) {
    form.button(o.value === now ? `§a§l● ${o.name}\n§r§8ใช้อยู่` : `§f${o.name}`, o.icon);
  }
  form.button("§l« ย้อนกลับ");
  const res = await forceShow(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  if (res.selection === 0) tryRun(() => player.setProperty(cat.prop, 0));
  else if (res.selection <= cat.options.length) tryRun(() => player.setProperty(cat.prop, cat.options[res.selection - 1].value));
  await showMenu(player);
}

// 🎮 ล็อกเจ้าของ (ชื่อผู้เล่น Xbox): คนอื่นเปิดตู้ไม่ได้ + ชุดในตู้ที่ใส่อยู่ถูกถอด
const OWNERS = WD.owners || [];
const normName = (s) => String(s || "").toLowerCase().replace(/[\s#]/g, "");
function allowed(player) {
  if (!OWNERS.length) return true;
  const n = normName(tryRun(() => player.name));
  return OWNERS.some((o) => normName(o) === n);
}
function stripAll(player) {
  let took = false;
  for (const c of WD.categories) {
    if (current(player, c) !== 0) {
      tryRun(() => player.setProperty(c.prop, 0));
      took = true;
    }
  }
  return took;
}
function denied(player) {
  stripAll(player);
  tryRun(() => player.sendMessage(`§c🔒 ตู้เสื้อผ้านี้ล็อกไว้ให้ §f${OWNERS.join(", ")}§c เท่านั้น`));
  tryRun(() => player.playSound("note.bass"));
}
if (OWNERS.length) {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) if (!allowed(p) && stripAll(p)) denied(p);
  }, 20);
}

export async function showMenu(player) {
  if (!player) return;
  if (!allowed(player)) return denied(player);
  const worn = WD.categories.map((c) => optionName(c, current(player, c))).filter(Boolean);
  const form = new ActionFormData()
    .title(`§l§4${WD.title}`)
    .body(`§7กำลังใส่: §f${worn.join(", ") || "§8- ไม่มี -"}\n§8ของตกแต่ง ไม่กินช่องเกราะ ใส่พร้อมเกราะ/โล่ได้`);
  for (const c of WD.categories) {
    form.button(`§l${c.name}\n§r§8ตอนนี้: ${optionName(c, current(player, c)) || "ไม่ใส่"}`, c.icon);
  }
  form.button("§cถอดทั้งหมด");
  form.button("§4§lปิด");
  const res = await forceShow(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  if (res.selection < WD.categories.length) return showCategory(player, WD.categories[res.selection]);
  if (res.selection === WD.categories.length) {
    for (const c of WD.categories) tryRun(() => player.setProperty(c.prop, 0));
  }
}

// ── [1] ไอเทม + คำสั่ง ─────────────────────────────────────────
system.beforeEvents.startup.subscribe((init) => {
  tryRun(() => init.itemComponentRegistry.registerCustomComponent(`${WD.ns}:wardrobe_menu`, {
    onUse: (e) => {
      const p = e.source;
      if (p) system.run(() => showMenu(p));
    },
  }));
  tryRun(() => init.customCommandRegistry.registerCommand(
    { name: `${WD.ns}:wardrobe`, description: "เปิดตู้เสื้อผ้า", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    (origin) => {
      const p = origin && origin.sourceEntity;
      if (!p || p.typeId !== "minecraft:player") return { status: 1, message: "ใช้ได้เฉพาะผู้เล่น" };
      system.run(() => showMenu(p));
      return { status: 0 };
    }
  ));
});

// ── [2.5] ใส่ชุดด้วยคำสั่ง (ไว้ทดสอบ/คอมมานด์บล็อก): /scriptevent <ns>:wd <ลำดับหมวด> <ลำดับชุด>  (0 = ถอด)
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== `${WD.ns}:wd`) return;
  const p = ev.sourceEntity;
  if (!p || p.typeId !== "minecraft:player") return;
  if (!allowed(p)) return denied(p);
  const [ci, oi] = String(ev.message || "").trim().split(/\s+/).map((x) => parseInt(x, 10));
  const cat = WD.categories[(ci || 1) - 1];
  if (!cat) return;
  const opt = oi > 0 ? cat.options[oi - 1] : null;
  tryRun(() => p.setProperty(cat.prop, opt ? opt.value : 0));
  tryRun(() => p.sendMessage(`§d[ตู้เสื้อผ้า] §f${cat.name}: ${opt ? opt.name : "ไม่ใส่"}`));
});

// ── [3] แจกไอเทมตู้เสื้อผ้าครั้งแรก ─────────────────────────────
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const p = ev.player;
  if (!allowed(p)) return;                         // ล็อกเจ้าของ: ไม่แจกตู้ให้คนอื่น
  const key = `${WD.ns}:got_wardrobe`;
  if (tryRun(() => p.getDynamicProperty(key))) return;
  system.runTimeout(() => {
    tryRun(() => {
      p.getComponent("minecraft:inventory").container.addItem(new ItemStack(WD.item, 1));
      p.setDynamicProperty(key, true);
      p.sendMessage(`§d[ตู้เสื้อผ้า] §fได้รับไอเทมตู้เสื้อผ้าแล้ว — กดใช้เพื่อเลือกชุด (หรือพิมพ์ /${WD.ns}:wardrobe)`);
    });
  }, 40);
});

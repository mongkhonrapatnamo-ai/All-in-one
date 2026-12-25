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

// (Auto Clothes V3) 🔒 ล็อกชุดให้เฉพาะคน: o.owners = คีย์ชื่อ Xbox (ว่าง/ไม่มี = ทุกคน) — ownerKey ต้องตรงกับ wardrobe.owner_key ฝั่ง Python
const ownerKey = (name) => String(name || "").replace(/[\s#]+/g, "").toLowerCase();
function canUse(player, o) {
  if (!o || !o.owners || o.owners.length === 0) return true;
  if (tryRun(() => player.hasTag(WD.admin_tag || "wd_admin"))) return true;
  return o.owners.includes(ownerKey(player.name));
}
const usable = (player, cat) => cat.options.filter((o) => canUse(player, o));

async function showCategory(player, cat) {
  const now = current(player, cat);
  const form = new ActionFormData().title(`§l§c${cat.name}`).body("§7เลือกแล้วใส่ทันที");
  const opts = usable(player, cat);
  form.button(now === 0 ? "§a§l● ไม่ใส่\n§r§8ใช้อยู่" : "§fไม่ใส่", "textures/ui/cancel");
  for (const o of opts) {
    const lock = o.owners && o.owners.length ? " §6🔒" : "";
    form.button(o.value === now ? `§a§l● ${o.name}${lock}\n§r§8ใช้อยู่` : `§f${o.name}${lock}`, o.icon);
  }
  form.button("§l« ย้อนกลับ");
  const res = await forceShow(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  if (res.selection === 0) tryRun(() => player.setProperty(cat.prop, 0));
  else if (res.selection <= opts.length) tryRun(() => player.setProperty(cat.prop, opts[res.selection - 1].value));
  await showMenu(player);
}

export async function showMenu(player) {
  if (!player) return;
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

// ── [3] แจกไอเทมตู้เสื้อผ้าครั้งแรก ─────────────────────────────
//   (V3) + ถอดชุดที่ล็อกให้คนอื่นออก (เช่น เปลี่ยนชื่อในรายการล็อกแล้ว / property ค้างจากโลกเดิม)
function dropLocked(p) {
  for (const c of WD.categories) {
    const now = current(p, c);
    const o = c.options.find((x) => x.value === now);
    if (now !== 0 && o && !canUse(p, o)) tryRun(() => p.setProperty(c.prop, 0));
  }
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  tryRun(() => dropLocked(ev.player));
  if (!ev.initialSpawn) return;
  const p = ev.player;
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

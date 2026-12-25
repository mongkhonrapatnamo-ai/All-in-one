import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

const TRIGGER_ITEM = "emotesize:emote_size";
const PROP_NAME = "emotesize:breast_type";
const DYN_PROP = "emotesize_breast_mode";
const lastOpenTick = new Map();

const OPTIONS = [
  {
    mode: 1,
    title: "§l[หน้าอกเล็ก]",
    icon: "textures/ui/breast1.png",
    event: "emotesize:to_small",
    msg: "§l§d[Skin 128] §fเปิดใช้งานโมเดล §e§l[หน้าอกเล็ก] §r§fเรียบร้อยแล้ว! (ไม่เปลืองช่องใส่หรือมือซ้าย)"
  },
  {
    mode: 2,
    title: "§l[หน้าอกกลาง]",
    icon: "textures/ui/breast2.png",
    event: "emotesize:to_medium",
    msg: "§l§d[Skin 128] §fเปิดใช้งานโมเดล §e§l[หน้าอกกลาง] §r§fเรียบร้อยแล้ว! (ไม่เปลืองช่องใส่หรือมือซ้าย)"
  },
  {
    mode: 3,
    title: "§l[หน้าอกใหญ่]",
    icon: "textures/ui/breast3.png",
    event: "emotesize:to_large",
    msg: "§l§d[Skin 128] §fเปิดใช้งานโมเดล §e§l[หน้าอกใหญ่] §r§fเรียบร้อยแล้ว! (ไม่เปลืองช่องใส่หรือมือซ้าย)"
  }
];

function isPlayerValid(player) {
  if (!player) return false;
  return typeof player.isValid === "function" ? player.isValid() : Boolean(player.isValid);
}

function applyBodyMode(player, mode, notify = true) {
  try {
    player.runCommand("clear @s emotesize:breast_small");
    player.runCommand("clear @s emotesize:breast_medium");
    player.runCommand("clear @s emotesize:breast_large");
  } catch (e) {}

  if (mode >= 1 && mode <= 3) {
    const opt = OPTIONS[mode - 1];
    try { player.setProperty("skin128:square_chest_type", 0); } catch (e) {}
    try { player.setDynamicProperty("skin128_sq_chest_mode", 0); } catch (e) {}

    try { player.triggerEvent(opt.event); } catch (e) {}
    try { player.runCommand(`event entity @s ${opt.event}`); } catch (e) {}
    try { player.setProperty(PROP_NAME, mode); } catch (e) {}
    try { player.setDynamicProperty(DYN_PROP, mode); } catch (e) {}

    if (notify) {
      player.sendMessage(opt.msg);
      try { player.onScreenDisplay.setActionBar(`§a✓ สวมใส่ ${opt.title} เรียบร้อย (ไม่เปลืองช่อง)`); } catch (e) {}
      try { player.runCommand("playsound random.levelup @s ~ ~ ~ 1 1"); } catch (e) {}
    }
  } else {
    try { player.triggerEvent("emotesize:to_reset"); } catch (e) {}
    try { player.runCommand("event entity @s emotesize:to_reset"); } catch (e) {}
    try { player.setProperty(PROP_NAME, 0); } catch (e) {}
    try { player.setDynamicProperty(DYN_PROP, 0); } catch (e) {}

    if (notify) {
      player.sendMessage("§e[Skin 128] §l§2ถอดโมเดลหน้าอกกลมออกแล้ว (กลับเป็นร่างปกติ)");
      try { player.onScreenDisplay.setActionBar("§e✓ ถอดโมเดลหน้าอกกลมออกแล้ว"); } catch (e) {}
      try { player.runCommand("playsound random.levelup @s ~ ~ ~ 1 1"); } catch (e) {}
    }
  }
}

function showMenu(player) {
  if (!isPlayerValid(player)) return;
  const form = new ActionFormData()
    .title("§l§d♡ Bearlolipop ♡")
    .body(
      "§5§l✿------------------------------------✿\n\n" +
      "§e§lAddon : อกกลมสำเร็จ bearlolipop\n" +
      "§a§l(ระบบสวมใส่ไม่เปลืองช่องเกราะ/มือซ้าย)\n" +
      "§5§l✿------------------------------------✿\n\n" +
      "§7§lเลือกขนาดหน้าอกที่ต้องการสวมใส่ด้านล่าง\n" +
      "§5§l✿------------------------------------✿"
    );

  for (const opt of OPTIONS) {
    form.button(opt.title, opt.icon);
  }
  form.button("§l§4Remove All", "textures/ui/bear_icon.png");

  form.show(player).then((res) => {
    if (res.canceled || res.selection === undefined) return;
    if (res.selection >= 0 && res.selection < OPTIONS.length) {
      applyBodyMode(player, OPTIONS[res.selection].mode, true);
    } else if (res.selection === OPTIONS.length) {
      applyBodyMode(player, 0, true);
    }
  }).catch((err) => {
    console.warn("UI error: " + err);
  });
}

function requestMenu(player) {
  if (!isPlayerValid(player)) return;
  const now = system.currentTick;
  if (now - (lastOpenTick.get(player.id) ?? -100) < 5) return;
  lastOpenTick.set(player.id, now);
  system.run(() => showMenu(player));
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === TRIGGER_ITEM) {
    requestMenu(ev.source);
  }
});

if (world.beforeEvents?.chatSend) {
  world.beforeEvents.chatSend.subscribe((ev) => {
    const msg = ev.message.trim().toLowerCase();
    if (msg === "!menu" || msg === "!breast") {
      ev.cancel = true;
      requestMenu(ev.sender);
    }
  });
}

world.afterEvents.playerSpawn.subscribe((ev) => {
  system.runTimeout(() => {
    if (!isPlayerValid(ev.player)) return;
    const saved = ev.player.getDynamicProperty(DYN_PROP) ?? 0;
    if (saved > 0) {
      applyBodyMode(ev.player, saved, false);
    }
  }, 10);
});

import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";

// ================== ตั้งค่า ==================
const REVEAL_INTERVAL_SECONDS = 5 * 60; // ผู้ล่าเห็นพิกัดผู้ถูกล่าทุก ๆ 5 นาที
const MENU_ITEM = "minecraft:compass"; // ใช้ไอเทมนี้เพื่อเปิดเมนูเลือกบทบาท
const SHOW_COUNTDOWN = true; // แสดงเวลานับถอยหลังบน action bar
// =============================================

const PREFIX = "§l§4[MAN HUNT]§r";

const ROLES = {
  hunter: { tag: "manhunt_hunter", name: "§cผู้ล่า§r" },
  runner: { tag: "manhunt_runner", name: "§aผู้ถูกล่า§r" },
};

const DIMENSION_NAMES = {
  "minecraft:overworld": "โลกปกติ",
  "minecraft:nether": "เนเธอร์",
  "minecraft:the_end": "ดิเอนด์",
};

const openMenus = new Set();
let secondsLeft = REVEAL_INTERVAL_SECONDS;

// ---------- บทบาท ----------

function getRole(player) {
  if (player.hasTag(ROLES.hunter.tag)) return "hunter";
  if (player.hasTag(ROLES.runner.tag)) return "runner";
  return undefined;
}

function setRole(player, role) {
  for (const r of Object.values(ROLES)) player.removeTag(r.tag);
  player.addTag(ROLES[role].tag);
}

function playersWithRole(role) {
  return world.getAllPlayers().filter((p) => getRole(p) === role);
}

// isValid เป็นฟังก์ชันใน API 1.x และเป็น property ใน 2.x
function isOnline(player) {
  return typeof player.isValid === "function" ? player.isValid() : player.isValid;
}

// ---------- ป็อปอัปเลือกบทบาท ----------

async function showRoleMenu(player, busyRetries = 0) {
  if (openMenus.has(player.id)) return;

  const current = getRole(player);
  const minutes = REVEAL_INTERVAL_SECONDS / 60;
  const form = new ActionFormData()
    .title("§l§4MAN HUNT")
    .body(
      `เลือกบทบาทของคุณ\n\n` +
        `บทบาทปัจจุบัน: ${current ? ROLES[current].name : "§7ยังไม่ได้เลือก§r"}\n\n` +
        `${ROLES.hunter.name} จะเห็นพิกัดของ ${ROLES.runner.name} ทุก ๆ ${minutes} นาที`
    )
    .button("§l§cผู้ล่า\n§r§8ตามล่าและดูพิกัดเป้าหมาย", "textures/items/iron_sword")
    .button("§l§2ผู้ถูกล่า\n§r§8หนีให้รอดจากผู้ล่า", "textures/items/feather");

  openMenus.add(player.id);
  let response;
  try {
    response = await form.show(player);
  } catch {
    return; // ผู้เล่นออกจากเกมระหว่างเปิดเมนู
  } finally {
    openMenus.delete(player.id);
  }

  if (response.canceled) {
    // ผู้เล่นยังโหลดเกม/เปิดหน้าจออื่นอยู่ -> ลองใหม่ทุก 1 วินาที
    if (response.cancelationReason === FormCancelationReason.UserBusy && busyRetries < 60) {
      system.runTimeout(() => {
        if (isOnline(player)) showRoleMenu(player, busyRetries + 1);
      }, 20);
    } else if (!getRole(player)) {
      player.sendMessage(`${PREFIX} §7ใช้ §fเข็มทิศ §7เพื่อเปิดเมนูเลือกบทบาทอีกครั้ง`);
    }
    return;
  }

  const role = response.selection === 0 ? "hunter" : "runner";
  if (role === current) {
    player.sendMessage(`${PREFIX} §7คุณเป็น ${ROLES[role].name} §7อยู่แล้ว`);
    return;
  }

  setRole(player, role);
  world.sendMessage(`${PREFIX} §f${player.name} §7เลือกเป็น ${ROLES[role].name}`);
  if (role === "hunter") {
    player.sendMessage(`${PREFIX} §7พิกัดผู้ถูกล่าจะส่งให้คุณทุก ๆ §f${minutes} นาที`);
  } else {
    player.sendMessage(`${PREFIX} §7พิกัดของคุณจะถูกเปิดเผยให้ผู้ล่าทุก ๆ §f${minutes} นาที §7— รีบหนี!`);
  }
  player.playSound("random.orb");
}

function giveMenuItemIfMissing(player) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return;
  for (let i = 0; i < container.size; i++) {
    if (container.getItem(i)?.typeId === MENU_ITEM) return;
  }
  container.addItem(new ItemStack(MENU_ITEM, 1));
}

// ---------- เปิดเผยพิกัด ----------

function formatTime(totalSeconds) {
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

function formatCoords(location) {
  return `X: §e${Math.floor(location.x)} §fY: §e${Math.floor(location.y)} §fZ: §e${Math.floor(location.z)}`;
}

function revealRunners() {
  const hunters = playersWithRole("hunter");
  const runners = playersWithRole("runner");
  if (hunters.length === 0 || runners.length === 0) return;

  for (const hunter of hunters) {
    const lines = runners.map((runner) => {
      const dimensionId = runner.dimension.id;
      let line =
        `§a${runner.name} §7» §f${formatCoords(runner.location)} ` +
        `§7(${DIMENSION_NAMES[dimensionId] ?? dimensionId})`;
      if (dimensionId === hunter.dimension.id) {
        const dx = runner.location.x - hunter.location.x;
        const dz = runner.location.z - hunter.location.z;
        line += ` §8ห่าง ${Math.round(Math.hypot(dx, dz))} บล็อก`;
      }
      return line;
    });

    hunter.sendMessage([`${PREFIX} §fพิกัดผู้ถูกล่า:`, ...lines].join("\n"));
    hunter.onScreenDisplay.setTitle("§cพิกัดอัปเดต!", {
      subtitle: runners.length === 1 ? `§f${formatCoords(runners[0].location)}` : `§fดูพิกัดในแชท`,
      fadeInDuration: 5,
      stayDuration: 60,
      fadeOutDuration: 10,
    });
    hunter.playSound("random.orb");
  }

  for (const runner of runners) {
    runner.sendMessage(`${PREFIX} §eพิกัดของคุณถูกส่งให้ผู้ล่าแล้ว! รีบหนีเร็ว!`);
    runner.playSound("note.pling");
  }
}

function showCountdown() {
  const time = formatTime(secondsLeft);
  for (const player of world.getAllPlayers()) {
    const role = getRole(player);
    if (role === "hunter") {
      player.onScreenDisplay.setActionBar(`§cพิกัดผู้ถูกล่าจะแสดงในอีก §f${time}`);
    } else if (role === "runner") {
      player.onScreenDisplay.setActionBar(`§aพิกัดของคุณจะถูกเปิดเผยในอีก §f${time}`);
    }
  }
}

// ---------- อีเวนต์ ----------

// เข้าเกมครั้งแรก: ถ้ายังไม่มีบทบาทให้เด้งป็อปอัปเลือก
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(() => {
    if (!isOnline(player)) return;
    giveMenuItemIfMissing(player);
    const role = getRole(player);
    if (role) {
      player.sendMessage(`${PREFIX} §7คุณเป็น ${ROLES[role].name} §7— ใช้ §fเข็มทิศ §7เพื่อเปลี่ยนบทบาท`);
    } else {
      showRoleMenu(player);
    }
  }, 40);
});

// ใช้เข็มทิศ (คลิกขวา / แตะค้าง) เพื่อเปิดเมนู
world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (source.typeId === "minecraft:player" && itemStack.typeId === MENU_ITEM) {
    showRoleMenu(source);
  }
});

// คำสั่งเสริม: /scriptevent manhunt:menu  และ  /scriptevent manhunt:reveal
system.afterEvents.scriptEventReceive.subscribe(({ id, sourceEntity }) => {
  if (id === "manhunt:menu" && sourceEntity?.typeId === "minecraft:player") {
    showRoleMenu(sourceEntity);
  } else if (id === "manhunt:reveal") {
    revealRunners();
    secondsLeft = REVEAL_INTERVAL_SECONDS;
  }
});

// ตัวจับเวลา: ทำงานทุก 1 วินาที (20 ticks)
system.runInterval(() => {
  secondsLeft--;
  if (secondsLeft <= 0) {
    revealRunners();
    secondsLeft = REVEAL_INTERVAL_SECONDS;
  }
  if (SHOW_COUNTDOWN) showCountdown();
}, 20);

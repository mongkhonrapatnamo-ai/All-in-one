import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { grantStarterKit } from "./kit.js";

const PREFIX = "!";
const SCORE_OBJECTIVE = "demo_uses";

world.afterEvents.worldLoad.subscribe(() => {
  console.log("MCSim Demo: โหลดแอดออนเรียบร้อย");
  if (!world.scoreboard.getObjective(SCORE_OBJECTIVE)) {
    world.scoreboard.addObjective(SCORE_OBJECTIVE, "จำนวนครั้งที่ใช้ไม้กายสิทธิ์");
  }
});

world.afterEvents.playerSpawn.subscribe((event) => {
  if (!event.initialSpawn) return;
  const player = event.player;
  player.sendMessage(`§aยินดีต้อนรับ ${player.name}! พิมพ์ ${PREFIX}menu เพื่อเปิดเมนู`);
  player.onScreenDisplay.setActionBar("MCSim Demo พร้อมใช้งาน");
  grantStarterKit(player);
});

world.beforeEvents.chatSend.subscribe((event) => {
  const message = event.message.trim();
  if (!message.startsWith(PREFIX)) return;

  event.cancel = true;
  const [command, ...args] = message.slice(PREFIX.length).split(/\s+/);
  const player = event.sender;

  // beforeEvents ห้ามแก้ไขโลกโดยตรง ต้องเด้งออกมาที่ system.run ก่อน
  system.run(() => handleCommand(player, command.toLowerCase(), args));
});

function handleCommand(player, command, args) {
  switch (command) {
    case "menu":
      showMenu(player);
      break;
    case "kit":
      grantStarterKit(player);
      player.sendMessage("§eได้รับชุดเริ่มต้นแล้ว");
      break;
    case "uses": {
      const objective = world.scoreboard.getObjective(SCORE_OBJECTIVE);
      const score = objective?.getScore(player.name) ?? 0;
      player.sendMessage(`§bคุณใช้ไม้กายสิทธิ์ไปแล้ว ${score} ครั้ง`);
      break;
    }
    case "heal":
      player.getComponent("minecraft:health")?.resetToMaxValue();
      player.sendMessage("§aฟื้นฟูพลังชีวิตแล้ว");
      break;
    default:
      player.sendMessage(`§cไม่รู้จักคำสั่ง "${command}" — ลอง ${PREFIX}menu`);
  }
}

async function showMenu(player) {
  const form = new ActionFormData()
    .title("เมนู MCSim Demo")
    .body("เลือกสิ่งที่อยากทำ")
    .button("รับชุดเริ่มต้น")
    .button("ดูจำนวนครั้งที่ใช้")
    .button("ตั้งค่า");

  const response = await form.show(player);
  if (response.canceled) {
    console.log(`${player.name} ปิดเมนู (${response.cancelationReason})`);
    return;
  }

  if (response.selection === 0) {
    grantStarterKit(player);
    player.sendMessage("§eได้รับชุดเริ่มต้นแล้ว");
  } else if (response.selection === 1) {
    handleCommand(player, "uses", []);
  } else {
    await showSettings(player);
  }
}

async function showSettings(player) {
  const form = new ModalFormData()
    .title("ตั้งค่า")
    .toggle("เปิดข้อความต้อนรับ", true)
    .slider("ความแรงของเวทมนตร์", 1, 10, 1, 3)
    .textField("ชื่อเล่น", "พิมพ์ชื่อเล่น", player.name);

  const response = await form.show(player);
  if (response.canceled) return;
  const [welcome, power, nickname] = response.formValues;
  player.setDynamicProperty("demo:power", power);
  player.setDynamicProperty("demo:nickname", nickname);
  player.sendMessage(`§7บันทึกแล้ว: welcome=${welcome} power=${power} ชื่อเล่น=${nickname}`);
}

world.afterEvents.itemUse.subscribe((event) => {
  if (event.itemStack.typeId !== "mcsim:magic_wand") return;
  const player = event.source;

  const objective = world.scoreboard.getObjective(SCORE_OBJECTIVE);
  objective?.addScore(player.name, 1);

  const origin = player.getHeadLocation();
  const direction = player.getViewDirection();
  const target = {
    x: origin.x + direction.x * 5,
    y: origin.y + direction.y * 5,
    z: origin.z + direction.z * 5,
  };

  player.dimension.spawnParticle("minecraft:heart_particle", target);
  player.dimension.spawnEntity("minecraft:chicken", target);
  player.playSound("random.orb");
  player.onScreenDisplay.setActionBar("§dเสกไก่สำเร็จ!");
  console.log(`${player.name} ใช้ไม้กายสิทธิ์ที่ ${Math.round(target.x)},${Math.round(target.y)},${Math.round(target.z)}`);
});

world.afterEvents.playerBreakBlock.subscribe((event) => {
  const broken = event.brokenBlockPermutation.type.id;
  if (broken !== "minecraft:grass_block") return;
  event.player.sendMessage("§7คุณทุบหญ้า — ระวังโดนปรับ!");
});

system.afterEvents.scriptEventReceive.subscribe((event) => {
  if (event.id !== "mcsim:ping") return;
  world.sendMessage(`§aPONG จาก MCSim Demo (message="${event.message}")`);
});

// ตัวอย่างงานที่รันทุก 5 วินาที
system.runInterval(() => {
  const players = world.getAllPlayers();
  if (players.length === 0) return;
  console.log(`[heartbeat] tick=${system.currentTick} ผู้เล่นออนไลน์ ${players.length} คน`);
}, 100);

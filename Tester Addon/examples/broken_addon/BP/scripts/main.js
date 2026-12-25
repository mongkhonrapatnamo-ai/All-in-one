import { world, system } from "@minecraft/server";

// บั๊ก 1: ใช้ setTimeout ซึ่งไม่มีใน Bedrock — จะพังตอนถูกเรียก
world.afterEvents.playerSpawn.subscribe((event) => {
  setTimeout(() => {
    event.player.sendMessage("ข้อความนี้จะไม่มีวันถูกส่ง");
  }, 1000);
});

// บั๊ก 2: เรียกเมธอดที่ไม่มีจริงบน Player
world.beforeEvents.chatSend.subscribe((event) => {
  event.sender.giveSuperPowers();
});

// บั๊ก 3: ลืมเช็ค undefined ก่อนใช้งาน
world.afterEvents.playerBreakBlock.subscribe((event) => {
  const objective = world.scoreboard.getObjective("ไม่ได้สร้างไว้");
  objective.addScore(event.player.name, 1);
});

// บั๊ก 4: loop หนักใน interval — บนมือถือจะกระตุกหนัก
system.runInterval(() => {
  let total = 0;
  for (let i = 0; i < 40_000_000; i++) total += i % 7;
  console.log("รวม " + total);
}, 20);

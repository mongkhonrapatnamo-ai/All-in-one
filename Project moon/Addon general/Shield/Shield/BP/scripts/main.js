import { world, system } from "@minecraft/server";
import { forgetPlayer } from "./util.js";
import { aegisTick, aegisForget } from "./aegis.js";
import { sanctuaryTick } from "./sanctuary.js";
import { soulTick, soulForget } from "./soul.js";
import { guardForget } from "./guard.js";  // ย่อเฉย ๆ -> กางโล่
import { inputForget } from "./input.js"; // ย่อ+ตี / ย่อ+กดใช้ / ย่อ+กระโดด -> ยิงสกิล

// ทุกสกิลรวมอยู่ในโล่ mb:mb_shield อันเดียว
import "./hud.js";    // แถบคูลดาวน์บน action bar

world.afterEvents.playerLeave.subscribe((ev) => {
  aegisForget(ev.playerId);
  soulForget(ev.playerId);
  guardForget(ev.playerId);
  inputForget(ev.playerId);
  forgetPlayer(ev.playerId);
});

// ลูปกลาง ทุก 5 tick (จัดการพาร์ติเคิล เอฟเฟกต์โดม ล้างดีบัพ และหมดเวลา)
system.runInterval(() => {
  const now = system.currentTick;
  aegisTick(now);
  sanctuaryTick(now);
  soulTick(now);
}, 5);

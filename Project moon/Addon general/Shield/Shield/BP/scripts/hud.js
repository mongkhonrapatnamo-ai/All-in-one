import { world, system } from "@minecraft/server";
import { HUD, BINDINGS } from "./config.js";
import { heldShield, cdRemaining, takeBanner } from "./util.js";

const SLOTS = ["skill1", "skill2", "skill3"];

// ไอเทมเดียวสามสกิล -> โชว์แถบคูลดาวน์บน hotbar ไม่ได้ เลยมาโชว์บน action bar ตอนย่อถือโล่แทน
// ข้อความชั่วคราว (ชื่อสกิล / เตือนคูลดาวน์) มาก่อนเสมอ
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    let text = takeBanner(p);

    if (text === undefined && HUD.enabled) {
      let show = false;
      try { show = !!p.isSneaking && !!heldShield(p); } catch {}
      if (show) {
        const parts = [];
        for (let i = 0; i < SLOTS.length; i++) {
          const skill = BINDINGS[SLOTS[i]];
          if (!skill) continue;
          const name = HUD.labels[skill] ?? skill;
          const rem = cdRemaining(p, skill);
          parts.push(rem > 0 ? `§8${i + 1} ${name} ${Math.ceil(rem / 20)}s` : `§a${i + 1} ${name}`);
        }
        if (parts.length) text = parts.join(" §7| ");
      }
    }

    if (text !== undefined) { try { p.onScreenDisplay.setActionBar(text); } catch {} }
  }
}, 5);

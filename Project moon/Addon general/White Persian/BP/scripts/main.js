// White Persian - buff while worn on the head OR held in hand
// by Moonveil bunny
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM_ID = "bunny:white_persian";

// duration in ticks (a bit longer than the check interval so the buff never flickers)
const DURATION = 60;

const BUFFS = [
  { effect: "strength",   amplifier: 0 }, // Strength I  -> ตีแรงขึ้น
  { effect: "speed",      amplifier: 0 }, // Speed I     -> วิ่งเร็ว
  { effect: "jump_boost", amplifier: 1 }  // Jump Boost II -> กระโดดสูง
];

// ใส่บนหัว หรือ ถือในมือ ก็ได้บัฟเหมือนกัน
const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Mainhand, EquipmentSlot.Offhand];

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    const equippable = player.getComponent("minecraft:equippable");
    if (!equippable) continue;

    const hasItem = SLOTS.some(
      (slot) => equippable.getEquipment(slot)?.typeId === ITEM_ID
    );
    if (!hasItem) continue;

    for (const { effect, amplifier } of BUFFS) {
      player.addEffect(effect, DURATION, {
        amplifier,
        showParticles: false
      });
    }
  }
}, 20);

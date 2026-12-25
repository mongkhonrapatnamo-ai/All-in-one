import { ItemStack } from "@minecraft/server";

const KIT = [
  ["mcsim:magic_wand", 1],
  ["minecraft:bread", 8],
  ["minecraft:torch", 16],
];

export function grantStarterKit(player) {
  const inventory = player.getComponent("minecraft:inventory");
  if (!inventory) return false;
  for (const [typeId, amount] of KIT) {
    inventory.container.addItem(new ItemStack(typeId, amount));
  }
  player.addTag("got_kit");
  return true;
}

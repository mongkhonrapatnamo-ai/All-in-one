import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

world.afterEvents.itemUse.subscribe((event) => {
    const player = event.source;
    const item = event.itemStack;

    if (item.typeId !== "mb:change") return;

    system.run(() => {
        const isMimikyu = player.hasTag("mb_is_mimikyu");
        const isMeowth = player.hasTag("mb_is_meowth");

        let bodyText = "§7ต้องการแปลงร่างเป็นอะไร?";
        if (isMimikyu) bodyText = "§7คุณกำลังอยู่ในร่าง §eMimikyu§7 อยู่\nต้องการทำอะไร?";
        else if (isMeowth) bodyText = "§7คุณกำลังอยู่ในร่าง §bMeowth§7 อยู่\nต้องการทำอะไร?";

        const form = new ActionFormData()
            .title("§e§l✦ Morph ✦")
            .body(bodyText)
            .button("§e§lแปลงร่างเป็น Mimikyu")
            .button("§b§lแปลงร่างเป็น Meowth")
            .button("§f§lกลับเป็นคนเหมือนเดิม")
            .button("§c§lยกเลิก");

        form.show(player).then((result) => {
            if (result.canceled || result.selection === 3) return;

            if (result.selection === 0) {
                player.addTag("mb_is_mimikyu");
                player.removeTag("mb_is_meowth");
                player.runCommand("event entity @s mb:transform_mimikyu");
                player.runCommand(
                    'titleraw @s actionbar {"rawtext":[{"text":"§e✦ แปลงร่างเป็น Mimikyu แล้ว! ✦"}]}'
                );
            } else if (result.selection === 1) {
                player.addTag("mb_is_meowth");
                player.removeTag("mb_is_mimikyu");
                player.runCommand("event entity @s mb:transform_meowth");
                player.runCommand(
                    'titleraw @s actionbar {"rawtext":[{"text":"§b✦ แปลงร่างเป็น Meowth แล้ว! ✦"}]}'
                );
            } else if (result.selection === 2) {
                player.removeTag("mb_is_mimikyu");
                player.removeTag("mb_is_meowth");
                player.runCommand("event entity @s mb:transform_human");
                player.runCommand(
                    'titleraw @s actionbar {"rawtext":[{"text":"§f✦ กลับเป็นคนเหมือนเดิมแล้ว ✦"}]}'
                );
            }
        }).catch((err) => {
            console.warn("[Morph] Form error:", err);
        });
    });
});

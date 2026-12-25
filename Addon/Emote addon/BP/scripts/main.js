import { world, system } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";

// ===============================================
// KEY สำหรับเก็บค่าเสียง
// ===============================================
const VOLUME_KEY = "as:bangx3_volume";

function getBangVolume() {
    const val = world.getDynamicProperty(VOLUME_KEY);
    if (typeof val === "number") return val;
    return 1.0; // default เต็ม 100%
}

// ===============================================
// เปิดเมนูหลัก
// ===============================================
world.beforeEvents.itemUse.subscribe((event) => {
    const { source: player, itemStack } = event;

    if (itemStack.typeId === "as:emote") {
        system.run(() => {
            openMyMenu(player);
        });
    }
});

function openMyMenu(player) {
    const volPct = Math.round(getBangVolume() * 100);

    const form = new ActionFormData()
        .title("§l--- เมนูทางลัด ---")
        .body("เลือกท่าทาง :")
        .button("ท่าทางที่ 1") //low_cortisol
        .button("ท่าทางที่ 2") //scuba dance
        .button("ท่าทางที่ 3") //bang bang
        .button("ท่าทางที่ 4") //stranger things
        .button("ท่าทางที่ 5") //ดิ่น ดิ๋น
        .button(`ปรับเสียง §7(${volPct}%)`) //volume
        .button("§cปิดเมนู");

    form.show(player).then((response) => {
        if (response.canceled) return;

        if (response.selection === 0) {
            player.runCommandAsync("playanimation @s animation.player.low_cortisol a 0 query.is_sneaking");
        }
        else if (response.selection === 1) {
            player.runCommandAsync("playanimation @s animation.player.low-cortisol a 99");
            const tickEvent = system.runInterval(() => {
                if (!player || !player.isValid()) {
                    system.clearRun(tickEvent);
                    return;
                }
                if (player.isSneaking) {
                    player.runCommandAsync("playanimation @s animation.player.sleeping a 0");
                    system.clearRun(tickEvent);
                }
            }, 2);
        }

        // ==========================================
        // ท่าที่ 3 : เตือนเสียง → BANG BANG BANG
        // ==========================================
        else if (response.selection === 2) {
            showSoundWarning(player);
        }

        else if (response.selection === 3) {
            player.runCommandAsync("playanimation @s animation.player.strangers_things a 99");
            const tickEvent = system.runInterval(() => {
                if (!player || !player.isValid()) {
                    system.clearRun(tickEvent);
                    return;
                }
                if (player.isSneaking) {
                    player.runCommandAsync("playanimation @s animation.player.sleeping a 0");
                    system.clearRun(tickEvent);
                }
            }, 2);
        }
        else if (response.selection === 4) {
            player.runCommandAsync("playanimation @s animation.player.play_wriggle a 99");

            const wriggleTimeout = system.runTimeout(() => {
                if (player.isValid()) {
                    player.runCommandAsync("playanimation @s animation.player.wriggle a 99");
                }
            }, 40);

            const tickEvent = system.runInterval(() => {
                if (!player || !player.isValid()) {
                    system.clearRun(tickEvent);
                    system.clearRun(wriggleTimeout);
                    return;
                }
                if (player.isSneaking) {
                    player.runCommandAsync("playanimation @s animation.player.sleeping a 0");
                    system.clearRun(tickEvent);
                    system.clearRun(wriggleTimeout);
                }
            }, 2);
        }

        // ==========================================
        // ปรับเสียง
        // ==========================================
        else if (response.selection === 5) {
            showVolumeControl(player);
        }
    });
}

// ===============================================
// หน้าเตือนเรื่องเสียง (มี ตกลง / ยกเลิก)
// ===============================================
function showSoundWarning(player) {
    const volPct = Math.round(getBangVolume() * 100);

    const form = new MessageFormData()
        .title("§l⚠ แจ้งเตือนเสียง")
        .body(
            `§rท่านี้มีเสียงประกอบดังเล่นขึ้น\n` +
            `ระดับเสียงปัจจุบัน: §e${volPct}%§r\n\n` +
            `§rต้องการดำเนินการต่อหรือไม่?`
        )
        .button1("§aตกลง")    // selection === 0
        .button2("§cยกเลิก"); // selection === 1

    form.show(player).then((res) => {
        if (res.canceled) return;
        if (res.selection !== 0) return; // กด ยกเลิก

        // กด ตกลง → เล่นท่า
        playBangBang(player);
    });
}

// ===============================================
// หน้าปรับระดับเสียง (slider)
// ===============================================
function showVolumeControl(player) {
    const current = getBangVolume();
    const currentStep = Math.round(current * 10); // 0-10 step

    const form = new ModalFormData()
        .title("§l--- ปรับระดับเสียง ---")
        .slider("§rระดับเสียงเพลง Bang Bang", 0, 10, 1, currentStep);

    form.show(player).then((res) => {
        if (res.canceled) return;
        const step = res.formValues[0]; // 0-10
        const newVol = step / 10;       // 0.0-1.0
        world.setDynamicProperty(VOLUME_KEY, newVol);
        player.sendMessage(`§l§aปรับเสียงสำเร็จ! §r§eระดับเสียง: §f${step * 10}%`);
    });
}

// ===============================================
// ท่าที่ 3 : BANG BANG BANG
// ===============================================
function playBangBang(player) {
    const vol = getBangVolume();

    const pRot = player.getRotation();
    const yawRad = (pRot.y + 90) * (Math.PI / 180);
    const spawnLoc = {
        x: player.location.x + (Math.cos(yawRad) * 4),
        y: player.location.y,
        z: player.location.z + (Math.sin(yawRad) * 4)
    };

    const target = player.dimension.spawnEntity("as:steve_dummy", spawnLoc);
    target.setRotation({ x: 0, y: pRot.y + 180 });

    const dummyTag = "dummy_" + Date.now();
    target.addTag(dummyTag);

    let isShot = false;

    let auraHeight = 0;
    let auraAngle = 0;

    player.runCommandAsync("inputpermission set @s camera disabled");
    player.runCommandAsync(`playsound bangx3 @s ~ ~ ~ ${vol.toFixed(2)} 1`);

    player.runCommandAsync(`tp @s ~ ~ ~ ${pRot.y} 0`);
    player.runCommandAsync("playanimation @s animation.player.standbang a 99");
    target.runCommandAsync("playanimation @s animation.player.standdead a 99");

    player.runCommandAsync(`effect @e[tag=${dummyTag}] resistance 99999 255 true`);

    player.runCommandAsync("execute as @s at @s run camera @s set minecraft:free pos ^2 ^1.5 ^-1.5 facing ^ ^1.5 ^3.5");
    player.runCommandAsync("execute as @s at @s run camera @s set minecraft:free ease 3.5 linear pos ^-2 ^1.5 ^-1.5 facing ^ ^1.5 ^3.5");

    const cam2Timeout = system.runTimeout(() => {
        if (player.isValid() && target.isValid()) {
            player.runCommandAsync(`execute as @s at @e[tag=${dummyTag}] run camera @s set minecraft:free pos ^2 ^1.5 ^-1.5 facing ^ ^1.5 ^3.5`);
            player.runCommandAsync(`execute as @s at @e[tag=${dummyTag}] run camera @s set minecraft:free ease 3.5 linear pos ^-2 ^1.5 ^-1.5 facing ^ ^1.5 ^3.5`);
        }
    }, 70);

    const bangTimeout = system.runTimeout(() => {
        isShot = true;

        if (player.isValid()) {
            player.runCommandAsync("playanimation @s animation.player.bangbang a 99");
            player.runCommandAsync("camera @s set minecraft:free pos ^3 ^4 ^2 facing ^ ^ ^2");

            system.runTimeout(() => {
                if (player.isValid()) {
                    player.runCommandAsync("tp @s ~ ~ ~ facing ^3 ^4 ^2");
                }
            }, 1);
        }

        if (target.isValid()) {
            target.runCommandAsync("playanimation @s animation.player.downdead a 99");
            target.runCommandAsync("particle minecraft:mobspell_emitter ~ ~1 ~");
        }
    }, 140);

    const removeTimeout = system.runTimeout(() => {
        if (player.isValid()) {
            player.runCommandAsync("inputpermission set @s camera enabled");
            player.runCommandAsync("camera @s clear");
        }
        if (target.isValid()) target.remove();
    }, 440);

    // ===============================================
    // Loop หลักสำหรับเสกออร่า + ตรวจ Sneak หยุด
    // ===============================================
    const tickEvent = system.runInterval(() => {
        if (!player || !player.isValid()) {
            system.clearRun(tickEvent);
            system.clearRun(cam2Timeout);
            system.clearRun(bangTimeout);
            system.clearRun(removeTimeout);
            if (target && target.isValid()) target.remove();
            return;
        }

        if (!isShot) {
            // ช่วงที่ 1 : ก่อนยิง
            if (target && target.isValid()) {
                target.runCommandAsync("particle minecraft:lava_particle ~ ~ ~");
            }

            auraHeight += 0.2;
            if (auraHeight > 2.2) auraHeight = 0;
            auraAngle += Math.PI / 3;
            const radius = 1.2;

            for (let i = 0; i < 3; i++) {
                let currentAngle = auraAngle + (i * (Math.PI * 2 / 3));
                let px = Math.cos(currentAngle) * radius;
                let pz = Math.sin(currentAngle) * radius;
                player.runCommandAsync(`particle minecraft:sculk_charge_particle ~${px.toFixed(2)} ~${auraHeight.toFixed(2)} ~${pz.toFixed(2)}`);
            }

        } else {
            // ช่วงที่ 2 : หลังยิง
            for (let i = 0; i < 3; i++) {
                let rx = (Math.random() - 0.5) * 3;
                let ry = (Math.random() * 2) + 0.5;
                let rz = (Math.random() - 0.5) * 3;
                player.runCommandAsync(`particle minecraft:endrod ~${rx.toFixed(2)} ~${ry.toFixed(2)} ~${rz.toFixed(2)}`);
            }
        }

        if (player.isSneaking) {
            player.runCommandAsync("stopsound @s bangx3");
            player.runCommandAsync("playanimation @s animation.player.sleeping a 0");
            player.runCommandAsync("inputpermission set @s camera enabled");
            player.runCommandAsync("camera @s clear");
            if (target.isValid()) target.remove();
            system.clearRun(tickEvent);
            system.clearRun(cam2Timeout);
            system.clearRun(bangTimeout);
            system.clearRun(removeTimeout);
        }
    }, 2);
}

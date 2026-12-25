import { world, system, CommandPermissionLevel } from "@minecraft/server";

/**
 * โหมดทดสอบ: render โมเดลด้วย "เอนทิตี้ตามตัว" แทน attachable
 * -------------------------------------------------------------
 * เป็นทางเดียวที่ไม่กินช่องอุปกรณ์เลย แลกกับข้อเสียที่ต้องดูเองว่ารับได้ไหม
 *
 *   1. ดีเลย์  - เอนทิตี้ถูก teleport ทุก tick ตัว client จะ interpolate ตามทีหลัง
 *                วิ่ง/กระโดดเร็ว ๆ จะเห็นโมเดลตามหลังตัวผู้เล่น
 *   2. หัวไม่ตาม - เอนทิตี้หมุนตามลำตัวได้อย่างเดียว ก้ม/เงยหัวแล้วหูไม่ขยับตาม
 *   3. โมเดลเป็น cube - แปลงอัตโนมัติจาก poly_mesh มุมมนหายไปหมด
 *
 * ระบบ attachable ตัวจริงไม่ถูกแตะเลย เปิด/ปิดโหมดนี้ด้วย /bunny:cube
 * ถ้าทดสอบแล้วไม่เอา ลบไฟล์นี้ + entities/ + entity/ + render_controllers/ + geo cube ทิ้งได้เลย
 */

const ENTITY_ID = "bunny:barabellzzz_cube";

/** playerId -> Entity */
const followers = new Map();
let runner;

function despawn(playerId) {
    const entity = followers.get(playerId);
    followers.delete(playerId);
    try {
        if (entity?.isValid) entity.remove();
    } catch { }
    if (followers.size === 0 && runner !== undefined) {
        system.clearRun(runner);
        runner = undefined;
    }
}

/** เกาะตำแหน่งผู้เล่นทุก tick - ดีเลย์ที่เห็นมาจากตรงนี้ */
function follow() {
    for (const [playerId, entity] of followers) {
        const player = world.getEntity(playerId);
        if (!player?.isValid || !entity?.isValid) {
            despawn(playerId);
            continue;
        }
        try {
            entity.teleport(player.location, {
                dimension: player.dimension,
                rotation: { x: 0, y: player.getRotation().y },
                keepVelocity: false,
            });
        } catch {
            despawn(playerId);
        }
    }
}

function toggle(player) {
    if (followers.has(player.id)) {
        despawn(player.id);
        player.sendMessage("§eปิดโหมดทดสอบ cube แล้ว");
        return;
    }

    let entity;
    try {
        entity = player.dimension.spawnEntity(ENTITY_ID, player.location);
    } catch (err) {
        player.sendMessage(`§cสร้างเอนทิตี้ไม่สำเร็จ: §7${err}`);
        return;
    }

    followers.set(player.id, entity);
    if (runner === undefined) runner = system.runInterval(follow, 1);

    player.sendMessage(
        "§aเปิดโหมดทดสอบ cube แล้ว §7- โมเดลมาจากเอนทิตี้ ไม่ได้กินช่องอุปกรณ์เลย\n" +
        "§8ลองวิ่ง / กระโดด / ก้มเงยหัว ดูว่าดีเลย์กับหัวที่ไม่ขยับตามรับได้ไหม\n" +
        "§8สั่ง /bunny:cube อีกครั้งเพื่อปิด"
    );
}

world.afterEvents.playerLeave.subscribe((e) => despawn(e.playerId));

system.beforeEvents.startup.subscribe((initEvent) => {
    const registry = initEvent.customCommandRegistry;
    if (!registry) return;

    try {
        registry.registerCommand(
            {
                name: "bunny:cube",
                description: "เปิด/ปิดโหมดทดสอบ render ด้วยเอนทิตี้ตามตัว (โมเดล cube)",
                permissionLevel: CommandPermissionLevel?.Any ?? 0,
                cheatsRequired: false,
            },
            (origin) => {
                const player = origin?.sourceEntity;
                if (!player || player.typeId !== "minecraft:player") {
                    return { status: 1, message: "ใช้ได้เฉพาะผู้เล่นเท่านั้น" };
                }
                system.run(() => toggle(player));
                return { status: 0 };
            }
        );
    } catch (err) {
        console.warn(`[HideWear] register bunny:cube failed: ${err}`);
    }
});

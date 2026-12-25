import { system } from "@minecraft/server";

const WINGS_SPEED = 0.8;
const WINGS_FORCE = 0.15;

/**
 * ประมวล flight physics ทุก tick
 * @returns "land"  — ถึงพื้น ให้ caller reset + CD
 *          "hover" — กด sneak ให้เปลี่ยนเป็น hover
 *          null    — บินต่อปกติ
 */
export function isFlying(player) {
    player.addEffect("slow_falling", 20, { showParticles: false });

    const vel   = player._wVel;
    const speed = player.isSprinting ? WINGS_SPEED * 1.2 : WINGS_SPEED;
    const vd    = player.getViewDirection();
    const tx = vd.x * speed, ty = vd.y * speed, tz = vd.z * speed;

    // จำกัด velocity ไม่เกิน speed
    const vMag = Math.sqrt(vel.x**2 + vel.y**2 + vel.z**2);
    if (vMag > speed) { const s = speed / vMag; vel.x *= s; vel.y *= s; vel.z *= s; }

    // Steering force
    let sx = tx - vel.x, sy = ty - vel.y, sz = tz - vel.z;
    const sMag = Math.sqrt(sx**2 + sy**2 + sz**2);
    if (sMag > WINGS_FORCE) { const s = WINGS_FORCE / sMag; sx *= s; sy *= s; sz *= s; }

    // Kamikazee (ดิ่งลงชัน)
    const rotX = player.getRotation().x;
    if (rotX > 45) player._wKami += (rotX - 45) / 45 * 0.01;
    else player._wKami *= 0.95;

    const hMag      = Math.sqrt(vel.x**2 + vel.z**2);
    const vertPitch = vel.y > 0 ? vel.y * 0.75 : vel.y * 0.4;

    player.applyKnockback(vel.x, vel.z, hMag, vertPitch - player._wKami);
    vel.x += sx; vel.y += sy; vel.z += sz;

    if (player.isOnGround) return "land";
    if (player.isSneaking) return "hover";
    return null;
}

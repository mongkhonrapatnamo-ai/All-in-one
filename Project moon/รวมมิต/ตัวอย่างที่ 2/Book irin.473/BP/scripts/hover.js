// hover.js — Hover physics สำหรับ Blessing of Life (Skill 2)
// ported จาก Equippable Wings hover.js (ไม่พึ่ง EW utilities)

import { system } from "@minecraft/server";

const HOVER_SPEED = 1.2;

/**
 * เรียกทุก tick ขณะ player มี tag "player.isHovering"
 * @returns {"land"|"fly"|"exit"|"hover"}
 *   "land"  → แตะพื้น, ให้ wingsReset + เริ่ม CD
 *   "fly"   → double-jump ใน hover → สลับกลับ isFlying
 *   "exit"  → double-sneak ใน hover → ออกมา idle (ยังมีปีก)
 *   "hover" → ต่อไป
 */
export function isHovering(player) {
    player.addEffect("slow_falling", 1, { showParticles: false });

    const vel = player.getVelocity();
    let yy = player._hoverY ?? 0;

    if (player.isJumping) {
        // Double-jump ใน hover → switch กลับไป fly (เหมือน EW)
        if (!player._hHasJumped &&
            player._hJumpTick !== undefined &&
            system.currentTick - player._hJumpTick < 5) {
            _clearHover(player);
            return "fly";
        }
        player._hJumpTick   = system.currentTick;
        player._hHasJumped  = true;
        player._hHasSneaked = false;
        yy = Math.min(yy + 0.02, 0.2);   // ลอยขึ้น

    } else if (player.isSneaking) {
        // Double-sneak ใน hover → exit hover กลับ idle (เหมือน EW)
        if (!player._hHasSneaked &&
            player._hSneakTick !== undefined &&
            system.currentTick - player._hSneakTick < 10) {
            _clearHover(player);
            try { player.removeEffect("levitation"); } catch (_) {}
            return "exit";
        }
        player._hSneakTick  = system.currentTick;
        player._hHasSneaked = true;
        player._hHasJumped  = false;
        yy = Math.max(yy - 0.01, -0.1);  // ลงช้าๆ

    } else {
        // idle ใน hover — ลอยนิ่ง
        player._hHasJumped  = false;
        player._hHasSneaked = false;
        yy *= 0.8;  // vertical decay
        player.addEffect("levitation", 20, { showParticles: false });
    }

    const mult = player.isSprinting ? 1.3 : 1;
    let mag = Math.min(Math.sqrt(vel.x ** 2 + vel.z ** 2), 0.2158 * mult);
    if (mag < 0.01) mag = 0;

    player.applyKnockback(vel.x, vel.z, mag * HOVER_SPEED * mult, yy);
    player._hoverY = yy;

    // ลงพื้น: isOnGround + vel.y == 0 (เหมือน EW)
    if (player.isOnGround && vel.y === 0) {
        _clearHover(player);
        return "land";
    }
    return "hover";
}

function _clearHover(player) {
    player._hoverY      = 0;
    player._hHasJumped  = false;
    player._hJumpTick   = undefined;
    player._hHasSneaked = false;
    player._hSneakTick  = undefined;
}

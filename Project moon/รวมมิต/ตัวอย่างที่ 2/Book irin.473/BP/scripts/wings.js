import { world, system } from "@minecraft/server";
import { isFlying }   from "./flight.js";
import { isHovering } from "./hover.js";

export const WINGS_MIN_HOLD = 2  * 20;
export const WINGS_DURATION = 30 * 60 * 20;

const TAG = "mb:wings_active";
const ANIM = "animation.wings.state";

export function wingsIsActive(player)   { return player.hasTag(TAG); }
export function wingsActivate(player)   { player.addTag(TAG); }
export function wingsDeactivate(player) { player.removeTag(TAG); }

export function wingsReset(player) {
    player.removeTag("player.isFlying");
    player.removeTag("player.isHovering");
    player.removeTag(TAG);
    player._wVel        = { x: 0, y: 0, z: 0 };
    player._wKami       = 0;
    player._wIsFolded   = 0;
    player._wFoldTick   = system.currentTick;
    player._wHasJumped  = false;
    player._wJumpTick   = undefined;
    player._wGroundPrev = true;
    player._wLeaveTick  = undefined;
    player._wLandTick   = undefined;
}

// ── ส่ง Molang variables ทุก tick ด้วย EW approach (return !tick = ไม่หยุด, ไม่มี cooldown) ──
function sendAnim(player, hasWings, isfly, ishover) {
    const tick = system.currentTick;
    try {
        player.playAnimation(ANIM, {
            stopExpression:
                `v.has_wings=${hasWings};v.is_flying=${isfly};v.is_hovering=${ishover};return !${tick};`
        });
    } catch (_) {}
}

export function startWingsTick(getState) {
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) {
            if (!player.isValid()) continue;

            // ── init properties ──
            if (player._wVel        === undefined) player._wVel        = { x: 0, y: 0, z: 0 };
            if (player._wKami       === undefined) player._wKami       = 0;
            if (player._wHasJumped  === undefined) player._wHasJumped  = false;
            if (player._wJumpTick   === undefined) player._wJumpTick   = undefined;
            if (player._wIsFolded   === undefined) player._wIsFolded   = 0;
            if (player._wFoldTick   === undefined) player._wFoldTick   = system.currentTick;
            if (player._wGroundPrev === undefined) player._wGroundPrev = player.isOnGround;
            if (player._wLeaveTick  === undefined) player._wLeaveTick  = undefined;
            if (player._wLandTick   === undefined) player._wLandTick   = undefined;

            const tick = system.currentTick;

            // ── ไม่มีปีกแอคทีฟ ──
            if (!wingsIsActive(player)) {
                if (player.hasTag("player.isFlying") || player.hasTag("player.isHovering")) {
                    wingsReset(player);
                }
                sendAnim(player, 0, 0, 0);
                continue;
            }

            // ── auto-ปิดหลัง 30 นาที ──
            const st = getState(player);
            if (tick - st.wOpenTick >= WINGS_DURATION && st.wOpenTick > 0) {
                wingsReset(player);
                st.cdI[1] = tick;
                sendAnim(player, 0, 0, 0);
                continue;
            }

            try {
                if (player.hasTag("player.isFlying")) {
                    sendAnim(player, 1, 1, 0);
                    const result = isFlying(player);
                    if (result === "land") {
                        wingsReset(player);
                        st.cdI[1] = tick;
                    } else if (result === "hover") {
                        player._wVel = { x: 0, y: 0, z: 0 };
                        player.removeTag("player.isFlying");
                        player.addTag("player.isHovering");
                    }

                } else if (player.hasTag("player.isHovering")) {
                    sendAnim(player, 1, 0, 1);
                    const result = isHovering(player);
                    if (result === "land") {
                        wingsReset(player);
                        st.cdI[1] = tick;
                    } else if (result === "fly") {
                        player.removeTag("player.isHovering");
                        player.addTag("player.isFlying");
                    } else if (result === "exit") {
                        player.removeTag("player.isHovering");
                    }

                } else {
                    // ── Idle: slow fall + double-jump detection ──
                    sendAnim(player, 1, 0, 0);
                    player.addEffect("slow_falling", 1, { showParticles: false });

                    const onGround  = player.isOnGround;
                    const wasGround = player._wGroundPrev;

                    // ── ตรวจ double-jump ด้วย ground transition ──
                    if (!onGround && wasGround) {
                        // เพิ่งออกจากพื้น
                        const prevLeave = player._wLeaveTick;
                        const lastLand  = player._wLandTick;
                        if (prevLeave !== undefined && lastLand !== undefined &&
                            lastLand > prevLeave && tick - lastLand < 10) {
                            // ลงพื้น → กระโดดอีกครั้งภายใน 10 tick → เริ่มบิน!
                            player.addTag("player.isFlying");
                            player._wLeaveTick = undefined;
                            player._wLandTick  = undefined;
                        } else {
                            player._wLeaveTick = tick;
                        }
                    }

                    if (onGround && !wasGround) {
                        // เพิ่งลงพื้น
                        player._wLandTick = tick;
                    }

                    // ── fallback: isJumping-based (เผื่อ Bedrock ส่ง isJumping ขณะอยู่กลางอากาศ) ──
                    if (player.isJumping) {
                        if (!player._wHasJumped && player._wJumpTick !== undefined &&
                            tick - player._wJumpTick < 20) {
                            if (!player.hasTag("player.isFlying")) {
                                player.addTag("player.isFlying");
                            }
                            player._wJumpTick  = undefined;
                            player._wHasJumped = false;
                        } else {
                            player._wJumpTick = tick;
                            player._wHasJumped = true;
                        }
                    } else {
                        player._wHasJumped = false;
                    }

                    player._wGroundPrev = onGround;
                }
            } catch (_) {}
        }
    }, 1);
}

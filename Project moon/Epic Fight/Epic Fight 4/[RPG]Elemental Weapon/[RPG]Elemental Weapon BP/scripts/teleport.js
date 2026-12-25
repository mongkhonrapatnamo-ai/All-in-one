import { system } from "@minecraft/server";

export const teleportPresets = {
	"tp:forward1": { forward: 1 },
	"tp:forward2": { forward: 2 },
	"tp:forward3": { forward: 3 },
	"tp:forward5": { forward: 5 },
	"tp:forward10": { forward: 10 },
	"tp:backward1": { forward: -1 },
	"tp:backward2": { forward: -2 },
	"tp:backward3": { forward: -3 },
	"tp:backward5": { forward: -5 },
	"tp:backward10": { forward: -10 },
	"tp:backward13": { forward: -13 },
	"tp:left1": { sideways: -1 },
	"tp:left2": { sideways: -2 },
	"tp:right1": { sideways: 1 },
	"tp:right2": { sideways: 2 },
	"tp:up1": { vertical: 1 },
	"tp:up2": { vertical: 2 },
	"tp:up5": { vertical: 5 },
	"tp:down1": { vertical: -1 },
	"tp:down2": { vertical: -2 },
	"tp:down5": { vertical: -5 }
};

function getHorizontalBasis(player) {
	const look = player.getViewDirection();
	const length = Math.hypot(look.x, look.z);

	if (length < 1e-6) {
		return { forwardX: 0, forwardZ: 1, rightX: -1, rightZ: 0 };
	}

	const forwardX = look.x / length;
	const forwardZ = look.z / length;

	return {
		forwardX,
		forwardZ,
		rightX: -forwardZ,
		rightZ: forwardX
	};
}

function teleportRelative(player, offset) {
	const { forwardX, forwardZ, rightX, rightZ } = getHorizontalBasis(player);
	const destination = {
		x: player.location.x + (forwardX * offset.forward) + (rightX * offset.sideways),
		y: player.location.y + offset.vertical,
		z: player.location.z + (forwardZ * offset.forward) + (rightZ * offset.sideways)
	};

	player.teleport(destination, {
		dimension: player.dimension,
		rotation: player.getRotation?.()
	});
}

system.afterEvents.scriptEventReceive.subscribe((event) => {
	const player = event.sourceEntity;
	if (!player || player.typeId !== "minecraft:player") return;

	const offset = teleportPresets[event.id];
	if (!offset) return;

	teleportRelative(player, {
		forward: offset.forward ?? 0,
		sideways: offset.sideways ?? 0,
		vertical: offset.vertical ?? 0
	});
});

export { teleportRelative };

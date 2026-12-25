import { system, world } from "@minecraft/server";

function isMobGriefingEnabled() {
	try {
		const gameRules = world.gameRules;
		return typeof gameRules?.mobGriefing === "boolean" ? gameRules.mobGriefing : true;
	} catch (error) {
		return true;
	}
}

/**
 * Membuat kawah ledakan berbentuk realistis (bowl-shaped) dengan radius yang dapat disesuaikan
 * @param {Vector3} center - Pusat lokasi kawah
 * @param {number} radius - Radius kawah (default: 5)
 * @param {number} depth - Kedalaman kawah (default: 3)
 */
function createCrater(center, radius = 5, depth = 3) {
	const dimension = world.getDimension("minecraft:overworld");

	if (!isMobGriefingEnabled()) {
		return;
	}
	
	if (!center || !center.x || center.y === undefined || !center.z) {
		console.warn("createCrater: Koordinat tidak valid");
		return;
	}

	// Loop melalui area kubik yang cukup untuk menjangkau crater
	const minX = Math.floor(center.x - radius);
	const maxX = Math.floor(center.x + radius);
	const minZ = Math.floor(center.z - radius);
	const maxZ = Math.floor(center.z + radius);
	const minY = Math.floor(center.y - depth);
	const maxY = Math.floor(center.y);

	for (let x = minX; x <= maxX; x++) {
		for (let z = minZ; z <= maxZ; z++) {
			for (let y = minY; y <= maxY; y++) {
				// Hitung jarak horizontal dari pusat
				const dx = x - center.x;
				const dz = z - center.z;
				const horizontalDistance = Math.sqrt(dx * dx + dz * dz);
				
				// Jika dalam radius horizontal, cek kedalaman
				if (horizontalDistance <= radius) {
					// Hitung kedalaman maksimal di posisi ini
					// Menggunakan rumus paraboloid: depth berkurang ke tepi
					// Maksimal di tengah, minimal di tepi
					const depthAtPosition = depth * (1 - (horizontalDistance / radius) ** 2);
					const verticalDistance = center.y - y;
					
					// Hapus blok jika dalam area crater
					if (verticalDistance >= 0 && verticalDistance <= depthAtPosition) {
						try {
							const block = dimension.getBlock({ x, y, z });
							if (!block) {
								continue;
							}

							// Lewati udara agar tidak kerja sia-sia dan mengurangi lag
							if (block.typeId === "minecraft:air" || block.typeId === "minecraft:cave_air" || block.typeId === "minecraft:void_air") {
								continue;
							}

							// Jangan hapus bedrock atau barrier
							if (!["minecraft:bedrock", "minecraft:barrier"].includes(block.typeId)) {
								block.setType("minecraft:air");
							}
						} catch (error) {
							// Abaikan error untuk blok yang tidak bisa diakses
						}
					}
				}
			}
		}
	}
}

/**
 * Membuat kawah dengan efek partikel tambahan
 * @param {Vector3} center - Pusat lokasi kawah
 * @param {number} radius - Radius kawah
 * @param {number} depth - Kedalaman kawah
 * @param {boolean} useParticles - Gunakan partikel effect (default: true)
 */
function createCraterWithEffect(center, radius = 5, depth = 3, useParticles = true) {
	createCrater(center, radius, depth);
	
	if (useParticles) {
		const dimension = world.getDimension("minecraft:overworld");
		try {
			// Tambahkan partikel explosion di lokasi
			dimension.spawnParticle("minecraft:explosion_particle", {
				x: center.x,
				y: center.y,
				z: center.z
			});
		} catch (error) {
			console.warn("Gagal spawn partikel:", error);
		}
	}
}

// Dengarkan script event untuk membuat kawah
system.afterEvents.scriptEventReceive.subscribe((event) => {
	const { id, message, sourceEntity } = event;
	
	if (id === "crater:create") {
		try {
			// Format: "crater:create x y z radius depth"
			const args = message ? message.split(" ") : [];
			
			let x, y, z, radius = 5, depth = 3;
			
			if (args.length >= 3) {
				x = parseFloat(args[0]);
				y = parseFloat(args[1]);
				z = parseFloat(args[2]);
				
				if (args.length >= 4) {
					radius = parseFloat(args[3]);
				}
				if (args.length >= 5) {
					depth = parseFloat(args[4]);
				}
				
				// Validasi input
				if (!isNaN(x) && !isNaN(y) && !isNaN(z) && radius > 0 && depth > 0) {
					createCraterWithEffect({ x, y, z }, radius, depth, true);
					console.log(`Kawah dibuat di (${x}, ${y}, ${z}) dengan radius ${radius} dan kedalaman ${depth}`);
				} else {
					console.warn("Parameter tidak valid. Format: x y z [radius] [depth]");
				}
			} else if (sourceEntity && sourceEntity.location) {
				// Jika pesan kosong, gunakan lokasi sumber entity
				const loc = sourceEntity.location;
				radius = args[0] ? parseFloat(args[0]) : 5;
				depth = args[1] ? parseFloat(args[1]) : 3;
				
				createCraterWithEffect(
					{ x: loc.x, y: loc.y - 1, z: loc.z },
					radius,
					depth,
					true
				);
				console.log(`Kawah dibuat di lokasi entity dengan radius ${radius} dan kedalaman ${depth}`);
			} else {
				console.warn("Gunakan format: crater:create x y z [radius] [depth]");
			}
		} catch (error) {
			console.error("Error membuat kawah:", error);
		}
	}
	
	// Alternatif script event dengan naming yang lebih fleksibel
	if (id.startsWith("crater:")) {
		const subcommand = id.substring(7);
		
		if (subcommand === "at_player" && sourceEntity) {
			const loc = sourceEntity.location;
			const args = message ? message.split(" ") : [];
			const radius = args[0] ? parseFloat(args[0]) : 5;
			const yOffset = args[1] ? parseFloat(args[1]) : -1;
			const depth = args[2] ? parseFloat(args[2]) : 3;
			const zArg = args[3] || "";
			const zOffset = zArg.startsWith("z=") ? parseFloat(zArg.slice(2)) : (zArg ? parseFloat(zArg) : 0);
			
			createCraterWithEffect(
				{ x: loc.x, y: loc.y + yOffset, z: loc.z + zOffset },
				radius,
				depth,
				true
			);
			console.log(`Kawah dibuat di lokasi player dengan radius ${radius}, kedalaman ${depth}, offset z ${zOffset}, offset y ${yOffset}`);
		}
	}
});

// Export fungsi untuk digunakan script lain jika diperlukan
export { createCrater, createCraterWithEffect };

/**
 * ================================================================================
 * CARA PAKAI SCRIPT EVENT
 * ================================================================================
 * 
 * 1. MEMBUAT KAWAH DI KOORDINAT SPESIFIK
 * ───────────────────────────────────────
 *    /scriptevent crater:create X Y Z RADIUS [DEPTH]
 *    
 *    Parameter:
 *    - X, Y, Z : Koordinat pusat kawah
 *    - RADIUS  : Ukuran radius (default: 5)
 *    - DEPTH   : Kedalaman (default: 3)
 *    
 *    Contoh:
 *    /scriptevent crater:create 100 64 200 8 5
 *    /scriptevent crater:create 50 70 100 10 8
 * 
 * 
 * 2. MEMBUAT KAWAH DI LOKASI PLAYER
 * ──────────────────────────────────
 *    /scriptevent crater:at_player RADIUS [Y_OFFSET] [DEPTH] [Z_OFFSET | z=OFFSET]
 *    
 *    Parameter:
 *    - RADIUS   : Ukuran kawah (default: 5)
 *    - Y_OFFSET : Offset vertikal dari player (default: -1)
 *                 Negatif = ke bawah, Positif = ke atas
 *    - DEPTH    : Kedalaman kawah (default: 3)
 *    - Z_OFFSET : Offset horizontal dari player pada sumbu Z (default: 0)
 *                 Bisa ditulis sebagai angka biasa atau `z=angka`
 *    
 *    Contoh:
 *    /scriptevent crater:at_player 10                    (radius 10, y-1, depth 3, z 0)
 *    /scriptevent crater:at_player 8 -3                  (radius 8, y-3, depth 3, z 0)
 *    /scriptevent crater:at_player 12 0 5 4              (radius 12, y+0, depth 5, z+4)
 *    /scriptevent crater:at_player 15 2 8 z=-6           (radius 15, y+2, depth 8, z-6)
 * 
 * 
 * 3. DI MCFUNCTION FILE
 * ────────────────────
 *    execute at @s run scriptevent crater:at_player 12
 *    execute at @s run scriptevent crater:at_player 10 -3 6
 *    execute at @e[type=player] run scriptevent crater:at_player 8 -5 4 z=2
 * 
 * ================================================================================
 */

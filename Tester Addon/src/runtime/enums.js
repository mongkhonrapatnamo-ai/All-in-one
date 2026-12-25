/** Enum values mirrored from @minecraft/server so addon code can compare against them. */

export const GameMode = Object.freeze({
  survival: 'survival',
  creative: 'creative',
  adventure: 'adventure',
  spectator: 'spectator',
  Survival: 'survival',
  Creative: 'creative',
  Adventure: 'adventure',
  Spectator: 'spectator',
});

export const Direction = Object.freeze({
  Down: 'Down', Up: 'Up', North: 'North', South: 'South', West: 'West', East: 'East',
});

export const EquipmentSlot = Object.freeze({
  Head: 'Head', Chest: 'Chest', Legs: 'Legs', Feet: 'Feet',
  Mainhand: 'Mainhand', Offhand: 'Offhand',
});

export const EntityComponentTypes = Object.freeze({
  AddRider: 'minecraft:addrider',
  Breathable: 'minecraft:breathable',
  CanClimb: 'minecraft:can_climb',
  Equippable: 'minecraft:equippable',
  FireImmune: 'minecraft:fire_immune',
  Health: 'minecraft:health',
  Inventory: 'minecraft:inventory',
  IsBaby: 'minecraft:is_baby',
  Movement: 'minecraft:movement',
  Projectile: 'minecraft:projectile',
  Rideable: 'minecraft:rideable',
  Scale: 'minecraft:scale',
  Tameable: 'minecraft:tameable',
  TypeFamily: 'minecraft:type_family',
  Variant: 'minecraft:variant',
});

export const ItemComponentTypes = Object.freeze({
  Cooldown: 'minecraft:cooldown',
  Durability: 'minecraft:durability',
  Enchantable: 'minecraft:enchantable',
  Food: 'minecraft:food',
});

export const BlockComponentTypes = Object.freeze({
  Inventory: 'minecraft:inventory',
  Piston: 'minecraft:piston',
  RecordPlayer: 'minecraft:record_player',
  Sign: 'minecraft:sign',
});

export const ItemLockMode = Object.freeze({ none: 'none', slot: 'slot', inventory: 'inventory' });

export const EntityDamageCause = Object.freeze({
  anvil: 'anvil', blockExplosion: 'blockExplosion', campfire: 'campfire', charging: 'charging',
  contact: 'contact', drowning: 'drowning', entityAttack: 'entityAttack', entityExplosion: 'entityExplosion',
  fall: 'fall', fallingBlock: 'fallingBlock', fire: 'fire', fireTick: 'fireTick', fireworks: 'fireworks',
  flyIntoWall: 'flyIntoWall', freezing: 'freezing', lava: 'lava', lightning: 'lightning', magic: 'magic',
  magma: 'magma', none: 'none', override: 'override', piston: 'piston', projectile: 'projectile',
  ramAttack: 'ramAttack', selfDestruct: 'selfDestruct', sonicBoom: 'sonicBoom', soulCampfire: 'soulCampfire',
  stalagmite: 'stalagmite', starve: 'starve', stalactite: 'stalactite', suffocation: 'suffocation',
  suicide: 'suicide', temperature: 'temperature', thorns: 'thorns', void: 'void', wither: 'wither',
});

export const DisplaySlotId = Object.freeze({ BelowName: 'BelowName', List: 'List', Sidebar: 'Sidebar' });
export const ObjectiveSortOrder = Object.freeze({ Ascending: 'Ascending', Descending: 'Descending' });
export const ScoreboardIdentityType = Object.freeze({ Entity: 'Entity', FakePlayer: 'FakePlayer', Player: 'Player' });

export const TimeOfDay = Object.freeze({
  Day: 1000, Noon: 6000, Sunset: 12000, Night: 13000, Midnight: 18000, Sunrise: 23000,
});

export const WeatherType = Object.freeze({ Clear: 'Clear', Rain: 'Rain', Thunder: 'Thunder' });

export const MoonPhase = Object.freeze({
  FullMoon: 0, WaningGibbous: 1, FirstQuarter: 2, WaningCrescent: 3,
  NewMoon: 4, WaxingCrescent: 5, LastQuarter: 6, WaxingGibbous: 7,
});

export const FormCancelationReason = Object.freeze({ UserBusy: 'UserBusy', UserClosed: 'UserClosed' });

export const InputPermissionCategory = Object.freeze({
  Camera: 'Camera', Movement: 'Movement', LateralMovement: 'LateralMovement', Sneak: 'Sneak',
  Jump: 'Jump', Mount: 'Mount', Dismount: 'Dismount', MoveForward: 'MoveForward',
  MoveBackward: 'MoveBackward', MoveLeft: 'MoveLeft', MoveRight: 'MoveRight',
});

export const EntityInitializationCause = Object.freeze({
  Born: 'Born', Event: 'Event', Loaded: 'Loaded', Spawned: 'Spawned', Transformed: 'Transformed',
});

export const BlockPistonState = Object.freeze({ Expanded: 'Expanded', Expanding: 'Expanding', Retracted: 'Retracted', Retracting: 'Retracting' });

export const SignSide = Object.freeze({ Back: 'Back', Front: 'Front' });

export const HudElement = Object.freeze({
  PaperDoll: 0, Armor: 1, ToolTips: 2, TouchControls: 3, Crosshair: 4, Hotbar: 5,
  Health: 6, ProgressBar: 7, Hunger: 8, AirBubbles: 9, HorseHealth: 10, StatusEffects: 11, ItemText: 12,
});
export const HudVisibility = Object.freeze({ Hide: 0, Reset: 1 });

export const GameRule = Object.freeze({
  CommandBlockOutput: 'commandBlockOutput',
  DoDayLightCycle: 'doDayLightCycle',
  DoEntityDrops: 'doEntityDrops',
  DoFireTick: 'doFireTick',
  DoImmediateRespawn: 'doImmediateRespawn',
  DoInsomnia: 'doInsomnia',
  DoMobLoot: 'doMobLoot',
  DoMobSpawning: 'doMobSpawning',
  DoTileDrops: 'doTileDrops',
  DoWeatherCycle: 'doWeatherCycle',
  DrowningDamage: 'drowningDamage',
  FallDamage: 'fallDamage',
  FireDamage: 'fireDamage',
  KeepInventory: 'keepInventory',
  Mobgriefing: 'mobGriefing',
  Pvp: 'pvp',
  RandomTickSpeed: 'randomTickSpeed',
  SendCommandFeedback: 'sendCommandFeedback',
  ShowCoordinates: 'showCoordinates',
  ShowDeathMessages: 'showDeathMessages',
  ShowTags: 'showTags',
  TntExplodes: 'tntExplodes',
});

export const system_ = null; // placeholder to keep module shape stable

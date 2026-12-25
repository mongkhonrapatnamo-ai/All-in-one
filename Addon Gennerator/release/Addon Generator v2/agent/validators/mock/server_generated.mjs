// สร้างจาก index.d.ts โดย knowledge/extract_api.py — อย่าแก้มือ
// enum ครบทุกตัว + class เปล่าให้ import ได้ (ตัวที่ต้องทำงานจริงเขียนเองใน server.mjs)

export const AimAssistTargetMode = Object.freeze({ "Angle": "Angle", "Distance": "Distance" });
export const BlockComponentTypes = Object.freeze({ "FluidContainer": "minecraft:fluid_container", "Inventory": "minecraft:inventory", "MapColor": "minecraft:map_color", "Movable": "minecraft:movable", "Piston": "minecraft:piston", "PrecipitationInteractions": "minecraft:precipitation_interactions", "RecordPlayer": "minecraft:record_player", "RedstoneProducer": "minecraft:redstone_producer", "Sign": "minecraft:sign" });
export const BlockPistonState = Object.freeze({ "Expanded": "Expanded", "Expanding": "Expanding", "Retracted": "Retracted", "Retracting": "Retracting" });
export const BlockVolumeIntersection = Object.freeze({ "Disjoint": 0, "Contains": 1, "Intersects": 2 });
export const BookErrorReason = Object.freeze({ "ExceedsMaxPageLength": "ExceedsMaxPageLength", "ExceedsMaxPages": "ExceedsMaxPages", "ExceedsTitleLength": "ExceedsTitleLength" });
export const ButtonState = Object.freeze({ "Pressed": "Pressed", "Released": "Released" });
export const CommandPermissionLevel = Object.freeze({ "Any": 0, "GameDirectors": 1, "Admin": 2, "Host": 3, "Owner": 4 });
export const ContainerRulesErrorReason = Object.freeze({ "BannedItem": "BannedItem", "NestedStorageItem": "NestedStorageItem", "NotAllowedItem": "NotAllowedItem", "OverWeightLimit": "OverWeightLimit", "ZeroWeightItem": "ZeroWeightItem" });
export const ControlScheme = Object.freeze({ "CameraRelative": "CameraRelative", "CameraRelativeStrafe": "CameraRelativeStrafe", "LockedPlayerRelativeStrafe": "LockedPlayerRelativeStrafe", "PlayerRelative": "PlayerRelative", "PlayerRelativeStrafe": "PlayerRelativeStrafe" });
export const CustomCommandErrorReason = Object.freeze({ "AlreadyRegistered": "AlreadyRegistered", "EnumDependencyMissing": "EnumDependencyMissing", "NamespaceMismatch": "NamespaceMismatch", "ParameterLimit": "ParameterLimit", "RegistryInvalid": "RegistryInvalid", "RegistryReadOnly": "RegistryReadOnly" });
export const CustomCommandParamType = Object.freeze({ "BlockType": "BlockType", "Boolean": "Boolean", "EntitySelector": "EntitySelector", "EntityType": "EntityType", "Enum": "Enum", "Float": "Float", "Integer": "Integer", "ItemType": "ItemType", "Location": "Location", "PlayerSelector": "PlayerSelector", "String": "String" });
export const CustomCommandSource = Object.freeze({ "Block": "Block", "Entity": "Entity", "NPCDialogue": "NPCDialogue", "Server": "Server" });
export const CustomCommandStatus = Object.freeze({ "Success": 0, "Failure": 1 });
export const CustomComponentNameErrorReason = Object.freeze({ "NoNamespace": 1, "DisallowedNamespace": 2 });
export const Difficulty = Object.freeze({ "Easy": "Easy", "Hard": "Hard", "Normal": "Normal", "Peaceful": "Peaceful" });
export const Direction = Object.freeze({ "Down": "Down", "East": "East", "North": "North", "South": "South", "Up": "Up", "West": "West" });
export const DisplaySlotId = Object.freeze({ "BelowName": "BelowName", "List": "List", "Sidebar": "Sidebar" });
export const DyeColor = Object.freeze({ "Black": "Black", "Blue": "Blue", "Brown": "Brown", "Cyan": "Cyan", "Gray": "Gray", "Green": "Green", "LightBlue": "LightBlue", "Lime": "Lime", "Magenta": "Magenta", "Orange": "Orange", "Pink": "Pink", "Purple": "Purple", "Red": "Red", "Silver": "Silver", "White": "White", "Yellow": "Yellow" });
export const EasingType = Object.freeze({ "InBack": "InBack", "InBounce": "InBounce", "InCirc": "InCirc", "InCubic": "InCubic", "InElastic": "InElastic", "InExpo": "InExpo", "InOutBack": "InOutBack", "InOutBounce": "InOutBounce", "InOutCirc": "InOutCirc", "InOutCubic": "InOutCubic", "InOutElastic": "InOutElastic", "InOutExpo": "InOutExpo", "InOutQuad": "InOutQuad", "InOutQuart": "InOutQuart", "InOutQuint": "InOutQuint", "InOutSine": "InOutSine", "InQuad": "InQuad", "InQuart": "InQuart", "InQuint": "InQuint", "InSine": "InSine", "Linear": "Linear", "OutBack": "OutBack", "OutBounce": "OutBounce", "OutCirc": "OutCirc", "OutCubic": "OutCubic", "OutElastic": "OutElastic", "OutExpo": "OutExpo", "OutQuad": "OutQuad", "OutQuart": "OutQuart", "OutQuint": "OutQuint", "OutSine": "OutSine", "Spring": "Spring" });
export const EnchantmentSlot = Object.freeze({ "ArmorFeet": "ArmorFeet", "ArmorHead": "ArmorHead", "ArmorLegs": "ArmorLegs", "ArmorTorso": "ArmorTorso", "Axe": "Axe", "Bow": "Bow", "CarrotStick": "CarrotStick", "CosmeticHead": "CosmeticHead", "Crossbow": "Crossbow", "Elytra": "Elytra", "FishingRod": "FishingRod", "Flintsteel": "Flintsteel", "Hoe": "Hoe", "MeleeSpear": "MeleeSpear", "Pickaxe": "Pickaxe", "Shears": "Shears", "Shield": "Shield", "Shovel": "Shovel", "Spear": "Spear", "Sword": "Sword" });
export const EntityAttachPoint = Object.freeze({ "Body": "Body", "BreathingPoint": "BreathingPoint", "DropAttachPoint": "DropAttachPoint", "ExplosionPoint": "ExplosionPoint", "Eyes": "Eyes", "Feet": "Feet", "Head": "Head", "Mouth": "Mouth", "WeaponAttachPoint": "WeaponAttachPoint" });
export const EntityComponentTypes = Object.freeze({ "AddRider": "minecraft:addrider", "Ageable": "minecraft:ageable", "Breathable": "minecraft:breathable", "CanClimb": "minecraft:can_climb", "CanFly": "minecraft:can_fly", "CanPowerJump": "minecraft:can_power_jump", "Color": "minecraft:color", "Color2": "minecraft:color2", "CursorInventory": "minecraft:cursor_inventory", "Equippable": "minecraft:equippable", "FireImmune": "minecraft:fire_immune", "FloatsInLiquid": "minecraft:floats_in_liquid", "FlyingSpeed": "minecraft:flying_speed", "FrictionModifier": "minecraft:friction_modifier", "Healable": "minecraft:healable", "Health": "minecraft:health", "Inventory": "minecraft:inventory", "IsBaby": "minecraft:is_baby", "IsCharged": "minecraft:is_charged", "IsChested": "minecraft:is_chested", "IsDyeable": "minecraft:is_dyeable", "IsHiddenWhenInvisible": "minecraft:is_hidden_when_invisible", "IsIgnited": "minecraft:is_ignited", "IsIllagerCaptain": "minecraft:is_illager_captain", "IsSaddled": "minecraft:is_saddled", "IsShaking": "minecraft:is_shaking", "IsSheared": "minecraft:is_sheared", "IsStackable": "minecraft:is_stackable", "IsStunned": "minecraft:is_stunned", "IsTamed": "minecraft:is_tamed", "Item": "minecraft:item", "LavaMovement": "minecraft:lava_movement", "Leashable": "minecraft:leashable", "MarkVariant": "minecraft:mark_variant", "Movement": "minecraft:movement", "MovementAmphibious": "minecraft:movement.amphibious", "MovementBasic": "minecraft:movement.basic", "MovementFly": "minecraft:movement.fly", "MovementGeneric": "minecraft:movement.generic", "MovementGlide": "minecraft:movement.glide", "MovementHover": "minecraft:movement.hover", "MovementJump": "minecraft:movement.jump", "MovementSkip": "minecraft:movement.skip", "MovementSway": "minecraft:movement.sway", "NavigationClimb": "minecraft:navigation.climb", "NavigationFloat": "minecraft:navigation.float", "NavigationFly": "minecraft:navigation.fly", "NavigationGeneric": "minecraft:navigation.generic", "NavigationHover": "minecraft:navigation.hover", "NavigationWalk": "minecraft:navigation.walk", "OnFire": "minecraft:onfire", "Exhaustion": "minecraft:player.exhaustion", "Hunger": "minecraft:player.hunger", "Saturation": "minecraft:player.saturation", "Projectile": "minecraft:projectile", "PushThrough": "minecraft:push_through", "Rideable": "minecraft:rideable", "Riding": "minecraft:riding", "Scale": "minecraft:scale", "SkinId": "minecraft:skin_id", "Strength": "minecraft:strength", "Tameable": "minecraft:tameable", "TameMount": "minecraft:tamemount", "TypeFamily": "minecraft:type_family", "UnderwaterMovement": "minecraft:underwater_movement", "Variant": "minecraft:variant", "WantsJockey": "minecraft:wants_jockey" });
export const EntityDamageCause = Object.freeze({ "anvil": "anvil", "blockExplosion": "blockExplosion", "campfire": "campfire", "charging": "charging", "contact": "contact", "drowning": "drowning", "entityAttack": "entityAttack", "entityExplosion": "entityExplosion", "fall": "fall", "fallingBlock": "fallingBlock", "fire": "fire", "fireTick": "fireTick", "fireworks": "fireworks", "flyIntoWall": "flyIntoWall", "freezing": "freezing", "lava": "lava", "lightning": "lightning", "maceSmash": "maceSmash", "magic": "magic", "magma": "magma", "none": "none", "override": "override", "piston": "piston", "projectile": "projectile", "ramAttack": "ramAttack", "selfDestruct": "selfDestruct", "sonicBoom": "sonicBoom", "soulCampfire": "soulCampfire", "stalactite": "stalactite", "stalagmite": "stalagmite", "starve": "starve", "suffocation": "suffocation", "temperature": "temperature", "thorns": "thorns", "wither": "wither" });
export const EntityHealCause = Object.freeze({ "Heal": "Heal", "Regeneration": "Regeneration", "SelfHeal": "SelfHeal" });
export const EntityInitializationCause = Object.freeze({ "Born": "Born", "Event": "Event", "Loaded": "Loaded", "Spawned": "Spawned", "Transformed": "Transformed" });
export const EntitySwingSource = Object.freeze({ "Attack": "Attack", "Build": "Build", "DropItem": "DropItem", "Event": "Event", "Interact": "Interact", "Mine": "Mine", "None": "None", "ThrowItem": "ThrowItem", "UseItem": "UseItem" });
export const EquipmentSlot = Object.freeze({ "Chest": "Chest", "Feet": "Feet", "Head": "Head", "Legs": "Legs", "Mainhand": "Mainhand", "Offhand": "Offhand" });
export const FluidType = Object.freeze({ "Lava": "Lava", "Potion": "Potion", "PowderSnow": "PowderSnow", "Water": "Water" });
export const GameMode = Object.freeze({ "Adventure": "Adventure", "Creative": "Creative", "Spectator": "Spectator", "Survival": "Survival" });
export const GameRule = Object.freeze({ "CommandBlockOutput": "commandBlockOutput", "CommandBlocksEnabled": "commandBlocksEnabled", "DoDayLightCycle": "doDayLightCycle", "DoEntityDrops": "doEntityDrops", "DoFireTick": "doFireTick", "DoImmediateRespawn": "doImmediateRespawn", "DoInsomnia": "doInsomnia", "DoLimitedCrafting": "doLimitedCrafting", "DoMobLoot": "doMobLoot", "DoMobSpawning": "doMobSpawning", "DoTileDrops": "doTileDrops", "DoWeatherCycle": "doWeatherCycle", "DrowningDamage": "drowningDamage", "FallDamage": "fallDamage", "FireDamage": "fireDamage", "FreezeDamage": "freezeDamage", "FunctionCommandLimit": "functionCommandLimit", "KeepInventory": "keepInventory", "MaxCommandChainLength": "maxCommandChainLength", "MobGriefing": "mobGriefing", "NaturalRegeneration": "naturalRegeneration", "PlayersSleepingPercentage": "playersSleepingPercentage", "ProjectilesCanBreakBlocks": "projectilesCanBreakBlocks", "Pvp": "pvp", "RandomTickSpeed": "randomTickSpeed", "RecipesUnlock": "recipesUnlock", "RespawnBlocksExplode": "respawnBlocksExplode", "SendCommandFeedback": "sendCommandFeedback", "ShowBorderEffect": "showBorderEffect", "ShowCoordinates": "showCoordinates", "ShowDaysPlayed": "showDaysPlayed", "ShowDeathMessages": "showDeathMessages", "ShowRecipeMessages": "showRecipeMessages", "ShowTags": "showTags", "SpawnRadius": "spawnRadius", "TntExplodes": "tntExplodes", "TntExplosionDropDecay": "tntExplosionDropDecay" });
export const GraphicsMode = Object.freeze({ "Deferred": "Deferred", "Fancy": "Fancy", "RayTraced": "RayTraced", "Simple": "Simple" });
export const HeldItemOption = Object.freeze({ "AnyItem": "AnyItem", "NoItem": "NoItem" });
export const HudElement = Object.freeze({ "PaperDoll": 0, "Armor": 1, "ToolTips": 2, "TouchControls": 3, "Crosshair": 4, "Hotbar": 5, "Health": 6, "ProgressBar": 7, "Hunger": 8, "AirBubbles": 9, "HorseHealth": 10, "StatusEffects": 11, "ItemText": 12 });
export const HudVisibility = Object.freeze({ "Hide": 0, "Reset": 1 });
export const InputButton = Object.freeze({ "Jump": "Jump", "Sneak": "Sneak" });
export const InputMode = Object.freeze({ "Gamepad": "Gamepad", "KeyboardAndMouse": "KeyboardAndMouse", "MotionController": "MotionController", "Touch": "Touch" });
export const InputPermissionCategory = Object.freeze({ "Camera": 1, "Movement": 2, "LateralMovement": 4, "Sneak": 5, "Jump": 6, "Mount": 7, "Dismount": 8, "MoveForward": 9, "MoveBackward": 10, "MoveLeft": 11, "MoveRight": 12 });
export const ItemComponentTypes = Object.freeze({ "Book": "minecraft:book", "Compostable": "minecraft:compostable", "Cooldown": "minecraft:cooldown", "Durability": "minecraft:durability", "Dyeable": "minecraft:dyeable", "Enchantable": "minecraft:enchantable", "Food": "minecraft:food", "Inventory": "minecraft:inventory", "Potion": "minecraft:potion" });
export const ItemLockMode = Object.freeze({ "inventory": "inventory", "none": "none", "slot": "slot" });
export const LiquidSettings = Object.freeze({ "ApplyWaterlogging": "ApplyWaterlogging", "IgnoreWaterlogging": "IgnoreWaterlogging" });
export const LiquidType = Object.freeze({ "Water": "Water" });
export const MemoryTier = Object.freeze({ "SuperLow": 0, "Low": 1, "Mid": 2, "High": 3, "SuperHigh": 4 });
export const MoonPhase = Object.freeze({ "FullMoon": 0, "WaningGibbous": 1, "FirstQuarter": 2, "WaningCrescent": 3, "NewMoon": 4, "WaxingCrescent": 5, "LastQuarter": 6, "WaxingGibbous": 7 });
export const MovementType = Object.freeze({ "Immovable": "Immovable", "Popped": "Popped", "Push": "Push", "PushPull": "PushPull" });
export const NamespaceNameErrorReason = Object.freeze({ "DisallowedNamespace": "DisallowedNamespace", "NoNamespace": "NoNamespace" });
export const ObjectiveSortOrder = Object.freeze({ "Ascending": 0, "Descending": 1 });
export const PaletteColor = Object.freeze({ "White": 0, "Orange": 1, "Magenta": 2, "LightBlue": 3, "Yellow": 4, "Lime": 5, "Pink": 6, "Gray": 7, "Silver": 8, "Cyan": 9, "Purple": 10, "Blue": 11, "Brown": 12, "Green": 13, "Red": 14, "Black": 15 });
export const PlatformType = Object.freeze({ "Console": "Console", "Desktop": "Desktop", "Mobile": "Mobile" });
export const PlayerInventoryType = Object.freeze({ "Hotbar": "Hotbar", "Inventory": "Inventory" });
export const PlayerPermissionLevel = Object.freeze({ "Visitor": 0, "Member": 1, "Operator": 2, "Custom": 3 });
export const ScoreboardIdentityType = Object.freeze({ "Entity": "Entity", "FakePlayer": "FakePlayer", "Player": "Player" });
export const ScriptEventSource = Object.freeze({ "Block": "Block", "Entity": "Entity", "NPCDialogue": "NPCDialogue", "Server": "Server" });
export const SignSide = Object.freeze({ "Back": "Back", "Front": "Front" });
export const StickyType = Object.freeze({ "None": "None", "Same": "Same" });
export const StructureAnimationMode = Object.freeze({ "Blocks": "Blocks", "Layers": "Layers", "None": "None" });
export const StructureMirrorAxis = Object.freeze({ "None": "None", "X": "X", "XZ": "XZ", "Z": "Z" });
export const StructureRotation = Object.freeze({ "None": "None", "Rotate180": "Rotate180", "Rotate270": "Rotate270", "Rotate90": "Rotate90" });
export const StructureSaveMode = Object.freeze({ "Memory": "Memory", "World": "World" });
export const TickingAreaErrorReason = Object.freeze({ "IdentifierAlreadyExists": "IdentifierAlreadyExists", "OverChunkLimit": "OverChunkLimit", "SideLengthExceeded": "SideLengthExceeded", "UnknownIdentifier": "UnknownIdentifier" });
export const TimeOfDay = Object.freeze({ "Day": 1000, "Noon": 6000, "Sunset": 12000, "Night": 13000, "Midnight": 18000, "Sunrise": 23000 });
export const TintMethod = Object.freeze({ "BirchFoliage": "BirchFoliage", "DefaultFoliage": "DefaultFoliage", "DryFoliage": "DryFoliage", "EvergreenFoliage": "EvergreenFoliage", "Grass": "Grass", "None": "None", "Water": "Water" });
export const WeatherType = Object.freeze({ "Clear": "Clear", "Rain": "Rain", "Thunder": "Thunder" });

export class AimAssistCategory { }
export class AimAssistCategorySettings { }
export class AimAssistPreset { }
export class AimAssistPresetSettings { }
export class AimAssistRegistry { }
export class BiomeType { }
export class BiomeTypes { }
export class Block { }
export class BlockComponent { }
export class BlockComponentBlockBreakEvent { }
export class BlockComponentEntityEvent { }
export class BlockComponentEntityFallOnEvent { }
export class BlockComponentOnPlaceEvent { }
export class BlockComponentPlayerBreakEvent { }
export class BlockComponentPlayerInteractEvent { }
export class BlockComponentPlayerPlaceBeforeEvent { }
export class BlockComponentRandomTickEvent { }
export class BlockComponentRedstoneUpdateEvent { }
export class BlockComponentRegistry { }
export class BlockComponentStepOffEvent { }
export class BlockComponentStepOnEvent { }
export class BlockComponentTickEvent { }
export class BlockCustomComponentAlreadyRegisteredError { }
export class BlockCustomComponentInstance { }
export class BlockCustomComponentReloadNewComponentError { }
export class BlockCustomComponentReloadNewEventError { }
export class BlockCustomComponentReloadVersionError { }
export class BlockEvent { }
export class BlockExplodeAfterEvent { }
export class BlockExplodeAfterEventSignal { }
export class BlockFluidContainerComponent { }
export class BlockInventoryComponent { }
export class BlockLocationIterator { }
export class BlockMapColorComponent { }
export class BlockMovableComponent { }
export class BlockPermutation { }
export class BlockPistonComponent { }
export class BlockPrecipitationInteractionsComponent { }
export class BlockRecordPlayerComponent { }
export class BlockRedstoneProducerComponent { }
export class BlockSignComponent { }
export class BlockStateType { }
export class BlockStates { }
export class BlockType { }
export class BlockTypes { }
export class BlockVolume { }
export class BlockVolumeBase { }
export class BookError { }
export class BookPageContentError { }
export class ButtonPushAfterEvent { }
export class ButtonPushAfterEventSignal { }
export class Camera { }
export class CatmullRomSpline { }
export class ClientSystemInfo { }
export class CommandError { }
export class CommandResult { }
export class Component { }
export class Container { }
export class ContainerRulesError { }
export class ContainerSlot { }
export class CustomCommandError { }
export class CustomCommandOrigin { }
export class CustomCommandRegistry { }
export class CustomComponentInvalidRegistryError { }
export class CustomComponentNameError { }
export class CustomComponentParameters { }
export class DamagedByEntityCondition { }
export class DataDrivenEntityTriggerAfterEvent { }
export class DataDrivenEntityTriggerAfterEventSignal { }
export class Dimension { }
export class DimensionType { }
export class DimensionTypes { }
export class Effect { }
export class EffectAddAfterEvent { }
export class EffectAddAfterEventSignal { }
export class EffectAddBeforeEvent { }
export class EffectAddBeforeEventSignal { }
export class EffectType { }
export class EffectTypes { }
export class EmptyLootItem { }
export class EnchantInfo { }
export class EnchantRandomEquipmentFunction { }
export class EnchantRandomlyFunction { }
export class EnchantWithLevelsFunction { }
export class EnchantmentLevelOutOfBoundsError { }
export class EnchantmentType { }
export class EnchantmentTypeNotCompatibleError { }
export class EnchantmentTypeUnknownIdError { }
export class EnchantmentTypes { }
export class Entity { }
export class EntityAddRiderComponent { }
export class EntityAgeableComponent { }
export class EntityAttributeComponent { }
export class EntityBaseMovementComponent { }
export class EntityBreathableComponent { }
export class EntityCanClimbComponent { }
export class EntityCanFlyComponent { }
export class EntityCanPowerJumpComponent { }
export class EntityColor2Component { }
export class EntityColorComponent { }
export class EntityComponent { }
export class EntityDefinitionFeedItem { }
export class EntityDieAfterEvent { }
export class EntityDieAfterEventSignal { }
export class EntityEquippableComponent { }
export class EntityExhaustionComponent { }
export class EntityFireImmuneComponent { }
export class EntityFloatsInLiquidComponent { }
export class EntityFlyingSpeedComponent { }
export class EntityFrictionModifierComponent { }
export class EntityHasMarkVariantCondition { }
export class EntityHasVariantCondition { }
export class EntityHealAfterEvent { }
export class EntityHealAfterEventSignal { }
export class EntityHealBeforeEvent { }
export class EntityHealBeforeEventSignal { }
export class EntityHealSource { }
export class EntityHealableComponent { }
export class EntityHealthChangedAfterEvent { }
export class EntityHealthChangedAfterEventSignal { }
export class EntityHealthComponent { }
export class EntityHitBlockAfterEvent { }
export class EntityHitBlockAfterEventSignal { }
export class EntityHitEntityAfterEvent { }
export class EntityHitEntityAfterEventSignal { }
export class EntityHungerComponent { }
export class EntityHurtAfterEvent { }
export class EntityHurtAfterEventSignal { }
export class EntityHurtBeforeEvent { }
export class EntityHurtBeforeEventSignal { }
export class EntityInventoryComponent { }
export class EntityIsBabyComponent { }
export class EntityIsChargedComponent { }
export class EntityIsChestedComponent { }
export class EntityIsDyeableComponent { }
export class EntityIsHiddenWhenInvisibleComponent { }
export class EntityIsIgnitedComponent { }
export class EntityIsIllagerCaptainComponent { }
export class EntityIsSaddledComponent { }
export class EntityIsShakingComponent { }
export class EntityIsShearedComponent { }
export class EntityIsStackableComponent { }
export class EntityIsStunnedComponent { }
export class EntityIsTamedComponent { }
export class EntityItemComponent { }
export class EntityItemDropAfterEvent { }
export class EntityItemDropAfterEventSignal { }
export class EntityItemPickupAfterEvent { }
export class EntityItemPickupAfterEventSignal { }
export class EntityItemPickupBeforeEvent { }
export class EntityItemPickupBeforeEventSignal { }
export class EntityKilledCondition { }
export class EntityLavaMovementComponent { }
export class EntityLeashableComponent { }
export class EntityLoadAfterEvent { }
export class EntityLoadAfterEventSignal { }
export class EntityMarkVariantComponent { }
export class EntityMovementAmphibiousComponent { }
export class EntityMovementBasicComponent { }
export class EntityMovementComponent { }
export class EntityMovementFlyComponent { }
export class EntityMovementGenericComponent { }
export class EntityMovementGlideComponent { }
export class EntityMovementHoverComponent { }
export class EntityMovementJumpComponent { }
export class EntityMovementSkipComponent { }
export class EntityMovementSwayComponent { }
export class EntityNavigationClimbComponent { }
export class EntityNavigationComponent { }
export class EntityNavigationFloatComponent { }
export class EntityNavigationFlyComponent { }
export class EntityNavigationGenericComponent { }
export class EntityNavigationHoverComponent { }
export class EntityNavigationWalkComponent { }
export class EntityOnFireComponent { }
export class EntityProjectileComponent { }
export class EntityPushThroughComponent { }
export class EntityRemoveAfterEvent { }
export class EntityRemoveAfterEventSignal { }
export class EntityRemoveBeforeEvent { }
export class EntityRemoveBeforeEventSignal { }
export class EntityRideableComponent { }
export class EntityRidingComponent { }
export class EntitySaturationComponent { }
export class EntityScaleComponent { }
export class EntitySkinIdComponent { }
export class EntitySpawnAfterEvent { }
export class EntitySpawnAfterEventSignal { }
export class EntitySpawnError { }
export class EntityStrengthComponent { }
export class EntityTameMountComponent { }
export class EntityTameableComponent { }
export class EntityType { }
export class EntityTypeFamilyComponent { }
export class EntityTypes { }
export class EntityUnderwaterMovementComponent { }
export class EntityVariantComponent { }
export class EntityWantsJockeyComponent { }
export class ExplorationMapFunction { }
export class ExplosionAfterEvent { }
export class ExplosionAfterEventSignal { }
export class ExplosionBeforeEvent { }
export class ExplosionBeforeEventSignal { }
export class ExplosionDecayFunction { }
export class FeedItem { }
export class FeedItemEffect { }
export class FillContainerFunction { }
export class FluidContainer { }
export class GameRuleChangeAfterEvent { }
export class GameRuleChangeAfterEventSignal { }
export class GameRules { }
export class InputInfo { }
export class InvalidBlockComponentError { }
export class InvalidContainerError { }
export class InvalidContainerSlotError { }
export class InvalidEntityComponentError { }
export class InvalidEntityError { }
export class InvalidItemStackError { }
export class InvalidIteratorError { }
export class InvalidPotionDeliveryTypeError { }
export class InvalidPotionEffectTypeError { }
export class InvalidStructureError { }
export class IsBabyCondition { }
export class ItemBookComponent { }
export class ItemCompleteUseAfterEvent { }
export class ItemCompleteUseAfterEventSignal { }
export class ItemCompleteUseEvent { }
export class ItemComponent { }
export class ItemComponentBeforeDurabilityDamageEvent { }
export class ItemComponentCompleteUseEvent { }
export class ItemComponentConsumeEvent { }
export class ItemComponentHitEntityEvent { }
export class ItemComponentMineBlockEvent { }
export class ItemComponentRegistry { }
export class ItemComponentUseEvent { }
export class ItemComponentUseOnEvent { }
export class ItemCompostableComponent { }
export class ItemCooldownComponent { }
export class ItemCustomComponentAlreadyRegisteredError { }
export class ItemCustomComponentInstance { }
export class ItemCustomComponentReloadNewComponentError { }
export class ItemCustomComponentReloadNewEventError { }
export class ItemCustomComponentReloadVersionError { }
export class ItemDurabilityComponent { }
export class ItemDyeableComponent { }
export class ItemEnchantableComponent { }
export class ItemFoodComponent { }
export class ItemInventoryComponent { }
export class ItemPotionComponent { }
export class ItemReleaseUseAfterEvent { }
export class ItemReleaseUseAfterEventSignal { }
export class ItemStack { }
export class ItemStartUseAfterEvent { }
export class ItemStartUseAfterEventSignal { }
export class ItemStartUseOnAfterEvent { }
export class ItemStartUseOnAfterEventSignal { }
export class ItemStopUseAfterEvent { }
export class ItemStopUseAfterEventSignal { }
export class ItemStopUseOnAfterEvent { }
export class ItemStopUseOnAfterEventSignal { }
export class ItemType { }
export class ItemTypes { }
export class ItemUseAfterEvent { }
export class ItemUseAfterEventSignal { }
export class ItemUseBeforeEvent { }
export class ItemUseBeforeEventSignal { }
export class ItemUseOnEvent { }
export class KilledByEntityCondition { }
export class KilledByPlayerCondition { }
export class KilledByPlayerOrPetsCondition { }
export class LeverActionAfterEvent { }
export class LeverActionAfterEventSignal { }
export class LinearSpline { }
export class ListBlockVolume { }
export class LocationInUnloadedChunkError { }
export class LocationOutOfWorldBoundariesError { }
export class LootItem { }
export class LootItemCondition { }
export class LootItemFunction { }
export class LootPool { }
export class LootPoolEntry { }
export class LootPoolTiers { }
export class LootTable { }
export class LootTableEntry { }
export class LootTableManager { }
export class LootTableReference { }
export class LootingEnchantFunction { }
export class MatchToolCondition { }
export class MolangVariableMap { }
export class NamespaceNameError { }
export class PassengerOfEntityCondition { }
export class PistonActivateAfterEvent { }
export class PistonActivateAfterEventSignal { }
export class PlaceJigsawError { }
export class Player { }
export class PlayerAimAssist { }
export class PlayerBreakBlockAfterEvent { }
export class PlayerBreakBlockAfterEventSignal { }
export class PlayerBreakBlockBeforeEvent { }
export class PlayerBreakBlockBeforeEventSignal { }
export class PlayerButtonInputAfterEvent { }
export class PlayerButtonInputAfterEventSignal { }
export class PlayerCursorInventoryComponent { }
export class PlayerDimensionChangeAfterEvent { }
export class PlayerDimensionChangeAfterEventSignal { }
export class PlayerEmoteAfterEvent { }
export class PlayerEmoteAfterEventSignal { }
export class PlayerGameModeChangeAfterEvent { }
export class PlayerGameModeChangeAfterEventSignal { }
export class PlayerGameModeChangeBeforeEvent { }
export class PlayerGameModeChangeBeforeEventSignal { }
export class PlayerHotbarSelectedSlotChangeAfterEvent { }
export class PlayerHotbarSelectedSlotChangeAfterEventSignal { }
export class PlayerInputModeChangeAfterEvent { }
export class PlayerInputModeChangeAfterEventSignal { }
export class PlayerInputPermissionCategoryChangeAfterEvent { }
export class PlayerInputPermissionCategoryChangeAfterEventSignal { }
export class PlayerInputPermissions { }
export class PlayerInteractWithBlockAfterEvent { }
export class PlayerInteractWithBlockAfterEventSignal { }
export class PlayerInteractWithBlockBeforeEvent { }
export class PlayerInteractWithBlockBeforeEventSignal { }
export class PlayerInteractWithEntityAfterEvent { }
export class PlayerInteractWithEntityAfterEventSignal { }
export class PlayerInteractWithEntityBeforeEvent { }
export class PlayerInteractWithEntityBeforeEventSignal { }
export class PlayerInventoryItemChangeAfterEvent { }
export class PlayerInventoryItemChangeAfterEventSignal { }
export class PlayerJoinAfterEvent { }
export class PlayerJoinAfterEventSignal { }
export class PlayerLeaveAfterEvent { }
export class PlayerLeaveAfterEventSignal { }
export class PlayerLeaveBeforeEvent { }
export class PlayerLeaveBeforeEventSignal { }
export class PlayerPlaceBlockAfterEvent { }
export class PlayerPlaceBlockAfterEventSignal { }
export class PlayerSpawnAfterEvent { }
export class PlayerSpawnAfterEventSignal { }
export class PlayerSwingStartAfterEvent { }
export class PlayerSwingStartAfterEventSignal { }
export class PotionDeliveryType { }
export class PotionEffectType { }
export class Potions { }
export class PressurePlatePopAfterEvent { }
export class PressurePlatePopAfterEventSignal { }
export class PressurePlatePushAfterEvent { }
export class PressurePlatePushAfterEventSignal { }
export class ProjectileHitBlockAfterEvent { }
export class ProjectileHitBlockAfterEventSignal { }
export class ProjectileHitEntityAfterEvent { }
export class ProjectileHitEntityAfterEventSignal { }
export class RandomAuxValueFunction { }
export class RandomBlockStateFunction { }
export class RandomChanceCondition { }
export class RandomChanceWithLootingCondition { }
export class RandomDifficultyChanceCondition { }
export class RandomDyeFunction { }
export class RandomRegionalDifficultyChanceCondition { }
export class RawMessageError { }
export class Scoreboard { }
export class ScoreboardIdentity { }
export class ScoreboardObjective { }
export class ScoreboardScoreInfo { }
export class ScreenDisplay { }
export class ScriptEventCommandMessageAfterEvent { }
export class ScriptEventCommandMessageAfterEventSignal { }
export class Seat { }
export class SetArmorTrimFunction { }
export class SetBannerDetailsFunction { }
export class SetBookContentsFunction { }
export class SetDataFromColorIndexFunction { }
export class SetItemCountFunction { }
export class SetItemDamageFunction { }
export class SetItemDataFunction { }
export class SetItemLoreFunction { }
export class SetItemNameFunction { }
export class SetOminousBottleFunction { }
export class SetPotionFunction { }
export class SetSpawnEggFunction { }
export class SetStewEffectFunction { }
export class ShutdownBeforeEventSignal { }
export class ShutdownEvent { }
export class SmeltItemFunction { }
export class SpecificEnchantFunction { }
export class StartupBeforeEventSignal { }
export class StartupEvent { }
export class Structure { }
export class StructureManager { }
export class System { }
export class SystemAfterEvents { }
export class SystemBeforeEvents { }
export class SystemInfo { }
export class TargetBlockHitAfterEvent { }
export class TargetBlockHitAfterEventSignal { }
export class TickingAreaError { }
export class TickingAreaManager { }
export class Trigger { }
export class TripWireTripAfterEvent { }
export class TripWireTripAfterEventSignal { }
export class UnloadedChunksError { }
export class WeatherChangeAfterEvent { }
export class WeatherChangeAfterEventSignal { }
export class WeatherChangeBeforeEvent { }
export class WeatherChangeBeforeEventSignal { }
export class World { }
export class WorldAfterEvents { }
export class WorldBeforeEvents { }
export class WorldLoadAfterEvent { }
export class WorldLoadAfterEventSignal { }
export const HudElementsCount = 13;
export const HudVisibilityCount = 2;
export const MoonPhaseCount = 8;
export const TicksPerDay = 24000;
export const TicksPerSecond = 20;

export const EVENTS_2X = {"world.afterEvents": ["blockExplode", "buttonPush", "dataDrivenEntityTrigger", "effectAdd", "entityDie", "entityHeal", "entityHealthChanged", "entityHitBlock", "entityHitEntity", "entityHurt", "entityItemDrop", "entityItemPickup", "entityLoad", "entityRemove", "entitySpawn", "explosion", "gameRuleChange", "itemCompleteUse", "itemReleaseUse", "itemStartUse", "itemStartUseOn", "itemStopUse", "itemStopUseOn", "itemUse", "leverAction", "pistonActivate", "playerBreakBlock", "playerButtonInput", "playerDimensionChange", "playerEmote", "playerGameModeChange", "playerHotbarSelectedSlotChange", "playerInputModeChange", "playerInputPermissionCategoryChange", "playerInteractWithBlock", "playerInteractWithEntity", "playerInventoryItemChange", "playerJoin", "playerLeave", "playerPlaceBlock", "playerSpawn", "playerSwingStart", "pressurePlatePop", "pressurePlatePush", "projectileHitBlock", "projectileHitEntity", "targetBlockHit", "tripWireTrip", "weatherChange", "worldLoad"], "world.beforeEvents": ["effectAdd", "entityHeal", "entityHurt", "entityItemPickup", "entityRemove", "explosion", "itemUse", "playerBreakBlock", "playerGameModeChange", "playerInteractWithBlock", "playerInteractWithEntity", "playerLeave", "weatherChange"], "system.beforeEvents": ["shutdown", "startup"], "system.afterEvents": ["scriptEventReceive"]};
export const METHODS = {"Entity": ["addEffect", "addItem", "addTag", "applyDamage", "applyImpulse", "applyKnockback", "clearDynamicProperties", "clearVelocity", "dimension", "extinguishFire", "getAABB", "getAllBlocksStandingOn", "getBlockFromViewDirection", "getBlockStandingOn", "getComponents", "getDynamicProperty", "getDynamicPropertyIds", "getDynamicPropertyTotalByteCount", "getEffect", "getEffects", "getEntitiesFromViewDirection", "getHeadLocation", "getProperty", "getRotation", "getTags", "getVelocity", "getViewDirection", "hasComponent", "hasTag", "id", "isClimbing", "isFalling", "isInWater", "isOnGround", "isSleeping", "isSneaking", "isSprinting", "isSwimming", "isValid", "kill", "localizationKey", "location", "lookAt", "matches", "nameTag", "playAnimation", "remove", "removeEffect", "removeTag", "resetProperty", "runCommand", "scoreboardIdentity", "setDynamicProperties", "setDynamicProperty", "setOnFire", "setProperty", "setRotation", "teleport", "triggerEvent", "tryTeleport", "typeId"], "Player": ["addExperience", "addLevels", "camera", "clearPropertyOverridesForEntity", "clientSystemInfo", "commandPermissionLevel", "getAimAssist", "getControlScheme", "getGameMode", "getItemCooldown", "getSpawnPoint", "getTotalXp", "graphicsMode", "inputInfo", "inputPermissions", "isEmoting", "isFlying", "isGliding", "isJumping", "level", "name", "onScreenDisplay", "playMusic", "playSound", "playerPermissionLevel", "queueMusic", "removePropertyOverrideForEntity", "resetLevel", "selectedSlotIndex", "sendMessage", "setControlScheme", "setGameMode", "setPropertyOverrideForEntity", "setSpawnPoint", "spawnParticle", "startItemCooldown", "stopMusic", "totalXpNeededForNextLevel", "xpEarnedAtCurrentLevel"], "Dimension": ["containsBiomes", "containsBlock", "createExplosion", "fillBlocks", "getBiome", "getBlock", "getBlockAbove", "getBlockBelow", "getBlockFromRay", "getBlocks", "getEntities", "getEntitiesAtBlockLocation", "getEntitiesFromRay", "getLightLevel", "getPlayers", "getSkyLightLevel", "getTopmostBlock", "heightRange", "id", "isChunkLoaded", "localizationKey", "placeFeature", "placeFeatureRule", "playSound", "runCommand", "setBlockPermutation", "setBlockType", "setWeather", "spawnEntity", "spawnItem", "spawnParticle"], "World": ["afterEvents", "beforeEvents", "clearDynamicProperties", "gameRules", "getAbsoluteTime", "getAimAssist", "getAllPlayers", "getDay", "getDefaultSpawnLocation", "getDifficulty", "getDimension", "getDynamicProperty", "getDynamicPropertyIds", "getDynamicPropertyTotalByteCount", "getEntity", "getLootTableManager", "getMoonPhase", "getPlayers", "getTimeOfDay", "isHardcore", "playMusic", "queueMusic", "scoreboard", "seed", "sendMessage", "setAbsoluteTime", "setDefaultSpawnLocation", "setDifficulty", "setDynamicProperties", "setDynamicProperty", "setTimeOfDay", "stopMusic", "structureManager", "tickingAreaManager"], "System": ["afterEvents", "beforeEvents", "clearJob", "clearRun", "currentTick", "isEditorWorld", "run", "runInterval", "runJob", "runTimeout", "sendScriptEvent", "serverSystemInfo", "waitTicks"], "ItemStack": ["amount", "clone", "getCanDestroy", "getCanPlaceOn", "getComponents", "getDynamicProperty", "getDynamicPropertyIds", "getDynamicPropertyTotalByteCount", "getLore", "getRawLore", "getTags", "hasComponent", "hasTag", "isStackable", "isStackableWith", "keepOnDeath", "localizationKey", "lockMode", "matches", "maxAmount", "nameTag", "setCanDestroy", "setCanPlaceOn", "setDynamicProperties", "setDynamicProperty", "setLore", "typeId", "weight"], "Block": ["above", "below", "bottomCenter", "canBeDestroyedByLiquidSpread", "canContainLiquid", "center", "dimension", "east", "getComponents", "getItemStack", "getLightLevel", "getRedstonePower", "getSkyLightLevel", "getTags", "hasComponent", "hasTag", "isAir", "isLiquid", "isLiquidBlocking", "isValid", "isWaterlogged", "liquidCanFlowFromDirection", "liquidSpreadCausesSpawn", "localizationKey", "location", "matches", "north", "offset", "permutation", "setPermutation", "setType", "setWaterlogged", "south", "typeId", "west", "x", "y", "z"], "ScreenDisplay": ["getHiddenHudElements", "hideAllExcept", "isForcedHidden", "isValid", "resetHudElementsVisibility", "setActionBar", "setHudVisibility", "setTitle", "updateSubtitle"], "Container": ["addItem", "clearAll", "containerRules", "contains", "emptySlotsCount", "find", "findLast", "firstEmptySlot", "firstItem", "getItem", "getSlot", "isValid", "moveItem", "setItem", "size", "swapItems", "transferItem", "weight"]};

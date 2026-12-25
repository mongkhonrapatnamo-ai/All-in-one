// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:item_1": {
      "name": "ดาบ ติดไฟ",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 4
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 0.8,
          "points": 10
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_2": {
      "name": "ดาบ ติดพิษ",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "poison",
          "target": "target",
          "seconds": 5,
          "level": 1,
          "particles": true
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_3": {
      "name": "ดาบ ทำให้ช้า",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "slowness",
          "target": "target",
          "seconds": 3,
          "level": 2
        },
        {
          "do": "particle",
          "id": "minecraft:snowflake_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 0.8,
          "points": 10
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_4": {
      "name": "ดาบ แช่แข็ง",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "slowness",
          "target": "target",
          "seconds": 2,
          "level": 7
        },
        {
          "do": "effect",
          "effect": "mining_fatigue",
          "target": "target",
          "seconds": 2,
          "level": 3
        },
        {
          "do": "particle",
          "id": "minecraft:snowflake_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 1,
          "points": 16
        },
        {
          "do": "sound",
          "id": "random.glass",
          "at": "target",
          "volume": 0.6
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_5": {
      "name": "ดาบ เหี่ยวเฉา (ดาเมจต่อเนื่อง)",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "wither",
          "target": "target",
          "seconds": 4,
          "level": 1,
          "particles": true
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_6": {
      "name": "ดาบ ทำให้ตาบอด",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "blindness",
          "target": "target",
          "seconds": 3
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_7": {
      "name": "ดาบ ทำให้อ่อนแอ",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "effect",
          "effect": "weakness",
          "target": "target",
          "seconds": 5,
          "level": 1
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_8": {
      "name": "ดาบ ฟ้าผ่า (สุ่ม)",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "chance",
          "percent": 30,
          "steps": [
            {
              "do": "lightning",
              "at": "target"
            }
          ]
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_9": {
      "name": "ดาบ ผลักกระเด็น",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "knockback",
          "target": "target",
          "strength": 1.5,
          "up": 0.4
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_10": {
      "name": "ดาบ ดีดลอยขึ้นฟ้า",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "launch",
          "target": "target",
          "up": 1
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_11": {
      "name": "ดาบ ดูดเลือด",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "heal",
          "target": "self",
          "amount": 2
        },
        {
          "do": "particle",
          "id": "minecraft:heart_particle",
          "at": "self"
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_12": {
      "name": "ดาบ ดาเมจเวทเพิ่ม",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "damage",
          "target": "target",
          "amount": 4,
          "cause": "magic"
        },
        {
          "do": "particle",
          "id": "minecraft:critical_hit_emitter",
          "at": "target"
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_13": {
      "name": "ดาบ ระเบิดตรงที่ฟัน (สุ่ม)",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "chance",
          "percent": 20,
          "steps": [
            {
              "do": "explosion",
              "at": "target",
              "power": 1.5
            }
          ]
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_14": {
      "name": "ของใส่ วิ่งเร็ว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "target": "self",
          "seconds": 2,
          "level": 2
        }
      ]
    },
    "mb:item_15": {
      "name": "ของใส่ กระโดดสูง",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "jump_boost",
          "target": "self",
          "seconds": 2,
          "level": 2
        }
      ]
    },
    "mb:item_16": {
      "name": "ของใส่ มองเห็นในที่มืด",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "night_vision",
          "target": "self",
          "seconds": 15,
          "level": 1
        }
      ]
    },
    "mb:item_17": {
      "name": "ของใส่ ทนดาเมจ",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "resistance",
          "target": "self",
          "seconds": 2,
          "level": 1
        }
      ]
    },
    "mb:item_18": {
      "name": "ของใส่ ฟื้นเลือดเรื่อย ๆ",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "regeneration",
          "target": "self",
          "seconds": 3,
          "level": 1
        }
      ]
    },
    "mb:item_19": {
      "name": "ของใส่ พลังโจมตี",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "strength",
          "target": "self",
          "seconds": 2,
          "level": 1
        }
      ]
    },
    "mb:item_20": {
      "name": "ของใส่ ขุดเร็ว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "haste",
          "target": "self",
          "seconds": 2,
          "level": 2
        }
      ]
    },
    "mb:item_21": {
      "name": "ของใส่ ตกช้า (ไม่เจ็บตอนตก)",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "slow_falling",
          "target": "self",
          "seconds": 2
        }
      ]
    },
    "mb:item_22": {
      "name": "ของใส่ หายใจใต้น้ำ",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "water_breathing",
          "target": "self",
          "seconds": 2
        }
      ]
    },
    "mb:item_23": {
      "name": "ของใส่ กันไฟ/ลาวา",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "fire_resistance",
          "target": "self",
          "seconds": 2
        }
      ]
    },
    "mb:item_24": {
      "name": "ของใส่ ล่องหน",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "invisibility",
          "target": "self",
          "seconds": 2
        }
      ]
    },
    "mb:item_25": {
      "name": "ของใส่ ออร่าทำดาเมจรอบตัว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "aoe",
          "center": "self",
          "radius": 3,
          "hit_players": false,
          "on_each": [
            {
              "do": "damage",
              "amount": 1,
              "cause": "magic"
            }
          ]
        }
      ]
    },
    "mb:item_26": {
      "name": "ของใส่ ฮีลเพื่อนรอบตัว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "heal",
          "target": "allies",
          "radius": 5,
          "amount": 1
        }
      ]
    },
    "mb:n": {
      "name": "ดาบ คอมโบ: ตีครบ N ทีแล้วแรงพิเศษ",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "counter",
          "name": "combo",
          "op": "add",
          "value": 1,
          "reset_after": 3,
          "show": true
        },
        {
          "do": "if",
          "check": "counter_at_least",
          "counter": "combo",
          "value": 3,
          "steps": [
            {
              "do": "damage",
              "target": "target",
              "amount": 8,
              "cause": "magic"
            },
            {
              "do": "particle",
              "id": "minecraft:critical_hit_emitter",
              "at": "target"
            },
            {
              "do": "sound",
              "id": "random.anvil_land",
              "volume": 0.5,
              "pitch": 1.6
            },
            {
              "do": "counter",
              "name": "combo",
              "op": "set",
              "value": 0
            }
          ]
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:item_28": {
      "name": "ของใส่ สะท้อนดาเมจใส่คนที่ตีเรา",
      "kind": "wearable",
      "on_hurt": [
        {
          "do": "damage",
          "target": "target",
          "amount": 3,
          "cause": "thorns"
        },
        {
          "do": "particle",
          "id": "minecraft:critical_hit_emitter",
          "at": "target"
        }
      ],
      "on_hurt_cooldown": 1
    },
    "mb:item_29": {
      "name": "ของใส่ กระโดดสองชั้น (กดกระโดดกลางอากาศ)",
      "kind": "wearable",
      "on_jump": [
        {
          "do": "if",
          "check": "in_air",
          "steps": [
            {
              "do": "if",
              "check": "counter_at_least",
              "counter": "air_jump",
              "value": 1,
              "steps": [],
              "else": [
                {
                  "do": "launch",
                  "target": "self",
                  "up": 0.9
                },
                {
                  "do": "particle",
                  "id": "minecraft:basic_smoke_particle",
                  "at": "self",
                  "pattern": "ring",
                  "radius": 0.8,
                  "points": 12
                },
                {
                  "do": "sound",
                  "id": "mob.bat.takeoff",
                  "volume": 0.6
                },
                {
                  "do": "counter",
                  "name": "air_jump",
                  "op": "set",
                  "value": 1,
                  "reset_after": 1.2
                }
              ]
            }
          ]
        }
      ],
      "on_jump_cooldown": 0
    },
    "mb:item_30": {
      "name": "ของใส่ ใกล้ตาย: ฮีล + ทนดาเมจ",
      "kind": "wearable",
      "low_hp": [
        {
          "do": "heal",
          "target": "self",
          "amount": 8
        },
        {
          "do": "effect",
          "effect": "resistance",
          "target": "self",
          "seconds": 5,
          "level": 3
        },
        {
          "do": "particle",
          "id": "minecraft:totem_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1.2
        },
        {
          "do": "sound",
          "id": "random.totem",
          "volume": 0.6
        }
      ],
      "low_hp_cooldown": 20,
      "low_hp_percent": 30
    },
    "mb:item_31": {
      "name": "หนังสือรวมสกิล",
      "kind": "skill",
      "skills": [
        "item_31_s1",
        "item_31_s2",
        "item_31_s3",
        "item_31_s4",
        "item_31_s5",
        "item_31_s6",
        "item_31_s7",
        "item_31_s8",
        "item_31_s9",
        "item_31_s10",
        "item_31_s11",
        "item_31_s12",
        "item_31_s13",
        "item_31_s14",
        "item_31_s15",
        "item_31_s16",
        "item_31_s17",
        "item_31_s18",
        "item_31_s19",
        "item_31_s20"
      ]
    },
    "mb:item_32": {
      "name": "ไม้เมนู",
      "kind": "menu",
      "menu": "item_32_menu"
    }
  },
  "skills": {
    "item_31_s1": {
      "name": "ฮีลตัวเอง",
      "color": "§c",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "heal",
          "target": "self",
          "amount": 8
        },
        {
          "do": "particle",
          "id": "minecraft:heart_particle",
          "at": "self",
          "pattern": "spiral",
          "radius": 0.8
        },
        {
          "do": "sound",
          "id": "random.levelup"
        }
      ]
    },
    "item_31_s2": {
      "name": "ฮีลทั้งทีมรอบตัว",
      "color": "§6",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "heal",
          "target": "allies",
          "radius": 8,
          "amount": 6
        },
        {
          "do": "particle",
          "id": "minecraft:heart_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 8,
          "points": 24
        },
        {
          "do": "sound",
          "id": "beacon.power"
        }
      ]
    },
    "item_31_s3": {
      "name": "วาร์ปไปข้างหน้า",
      "color": "§e",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1
        },
        {
          "do": "blink",
          "distance": 8
        },
        {
          "do": "sound",
          "id": "mob.endermen.portal"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1
        }
      ]
    },
    "item_31_s4": {
      "name": "พุ่งไปข้างหน้า",
      "color": "§a",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "dash",
          "strength": 2.5,
          "up": 0.2
        },
        {
          "do": "sound",
          "id": "mob.phantom.swoop"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_smoke_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 1
        }
      ]
    },
    "item_31_s5": {
      "name": "ยิงลูกไฟ",
      "color": "§b",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "mob.blaze.shoot"
        },
        {
          "do": "projectile",
          "speed": 1.4,
          "range": 20,
          "trail": "minecraft:basic_flame_particle",
          "on_hit": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "fire"
            },
            {
              "do": "fire",
              "seconds": 4
            }
          ],
          "on_end": [
            {
              "do": "particle",
              "id": "minecraft:large_explosion",
              "at": "pos"
            },
            {
              "do": "sound",
              "id": "random.explode",
              "at": "pos",
              "volume": 0.6
            }
          ]
        }
      ]
    },
    "item_31_s6": {
      "name": "ยิงลูกน้ำแข็ง",
      "color": "§9",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "random.glass"
        },
        {
          "do": "projectile",
          "speed": 1.3,
          "range": 18,
          "trail": "minecraft:snowflake_particle",
          "on_hit": [
            {
              "do": "damage",
              "amount": 6,
              "cause": "freezing"
            },
            {
              "do": "effect",
              "effect": "slowness",
              "target": "target",
              "seconds": 3,
              "level": 3
            }
          ]
        }
      ]
    },
    "item_31_s7": {
      "name": "ยิงทะลุหลายตัว",
      "color": "§d",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "item.trident.throw"
        },
        {
          "do": "projectile",
          "speed": 1.6,
          "range": 20,
          "pierce": true,
          "trail": "minecraft:endrod",
          "on_hit": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "magic"
            }
          ]
        }
      ]
    },
    "item_31_s8": {
      "name": "ฟ้าผ่าตรงที่เล็ง",
      "color": "§5",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "lightning",
          "at": "look",
          "range": 20
        },
        {
          "do": "damage",
          "target": "enemies",
          "center": "look",
          "range": 20,
          "radius": 3,
          "amount": 10,
          "cause": "lightning",
          "hit_players": false
        }
      ]
    },
    "item_31_s9": {
      "name": "คลื่นกระแทกรอบตัว",
      "color": "§c",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "mace.smash_ground"
        },
        {
          "do": "particle",
          "id": "minecraft:knockback_roar_particle",
          "at": "self"
        },
        {
          "do": "shake",
          "intensity": 0.3,
          "seconds": 0.5
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 5,
          "hit_players": false,
          "on_each": [
            {
              "do": "damage",
              "amount": 6
            },
            {
              "do": "knockback",
              "strength": 1.8,
              "up": 0.5
            }
          ]
        }
      ]
    },
    "item_31_s10": {
      "name": "ลำแสง",
      "color": "§6",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "mob.guardian.attack_loop"
        },
        {
          "do": "beam",
          "range": 14,
          "particle": "minecraft:endrod",
          "hit_players": false,
          "on_each": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "magic"
            }
          ]
        }
      ]
    },
    "item_31_s11": {
      "name": "หมอกพิษรอบตัว",
      "color": "§e",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "mob.evocation_illager.cast_spell"
        },
        {
          "do": "repeat",
          "times": 5,
          "interval": 20,
          "steps": [
            {
              "do": "particle",
              "id": "minecraft:witchspell_emitter",
              "at": "origin",
              "pattern": "ring",
              "radius": 5,
              "points": 16
            },
            {
              "do": "aoe",
              "center": "origin",
              "radius": 5,
              "hit_players": false,
              "on_each": [
                {
                  "do": "effect",
                  "effect": "poison",
                  "target": "target",
                  "seconds": 2,
                  "level": 1
                }
              ]
            }
          ]
        }
      ]
    },
    "item_31_s12": {
      "name": "พายุฟ้าผ่ารอบตัว",
      "color": "§a",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.7
        },
        {
          "do": "repeat",
          "times": 4,
          "interval": 15,
          "steps": [
            {
              "do": "aoe",
              "center": "origin",
              "radius": 8,
              "limit": 4,
              "hit_players": false,
              "on_each": [
                {
                  "do": "lightning",
                  "at": "target"
                },
                {
                  "do": "damage",
                  "amount": 5,
                  "cause": "lightning"
                }
              ]
            }
          ]
        }
      ]
    },
    "item_31_s13": {
      "name": "อุกกาบาตตรงที่เล็ง",
      "color": "§b",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "particle",
          "id": "minecraft:huge_explosion_emitter",
          "at": "look"
        },
        {
          "do": "sound",
          "id": "mob.enderdragon.growl",
          "volume": 0.6
        },
        {
          "do": "delay",
          "ticks": 20,
          "steps": [
            {
              "do": "explosion",
              "at": "look",
              "power": 2
            },
            {
              "do": "damage",
              "target": "enemies",
              "center": "look",
              "radius": 4,
              "amount": 14,
              "cause": "fire",
              "hit_players": false
            },
            {
              "do": "fire",
              "target": "enemies",
              "center": "look",
              "radius": 4,
              "seconds": 4
            }
          ]
        }
      ]
    },
    "item_31_s14": {
      "name": "กำแพงน้ำแข็ง",
      "color": "§9",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "place_blocks",
          "block": "minecraft:packed_ice",
          "shape": "wall",
          "at": "front",
          "distance": 3,
          "radius": 2,
          "seconds": 6
        },
        {
          "do": "sound",
          "id": "random.glass"
        }
      ]
    },
    "item_31_s15": {
      "name": "ขังศัตรูในกรง",
      "color": "§d",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "place_blocks",
          "block": "minecraft:glass",
          "shape": "cage",
          "at": "look",
          "radius": 2,
          "seconds": 5
        },
        {
          "do": "effect",
          "effect": "slowness",
          "target": "enemies",
          "center": "look",
          "radius": 2,
          "seconds": 5,
          "level": 4
        }
      ]
    },
    "item_31_s16": {
      "name": "เรียกหมาป่ามาช่วย",
      "color": "§5",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "summon",
          "entity": "minecraft:wolf",
          "count": 2,
          "seconds": 30
        },
        {
          "do": "sound",
          "id": "mob.wolf.bark"
        }
      ]
    },
    "item_31_s17": {
      "name": "บัฟพลังโจมตี",
      "color": "§c",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "effect",
          "effect": "strength",
          "target": "self",
          "seconds": 20,
          "level": 2,
          "particles": true
        },
        {
          "do": "sound",
          "id": "beacon.activate"
        }
      ]
    },
    "item_31_s18": {
      "name": "บัฟวิ่งเร็ว",
      "color": "§6",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "effect",
          "effect": "speed",
          "target": "self",
          "seconds": 20,
          "level": 2,
          "particles": true
        },
        {
          "do": "sound",
          "id": "beacon.activate"
        }
      ]
    },
    "item_31_s19": {
      "name": "โล่ดูดซับดาเมจ",
      "color": "§e",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "shield",
          "target": "self",
          "amount": 8,
          "seconds": 10
        },
        {
          "do": "particle",
          "id": "minecraft:totem_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1
        },
        {
          "do": "sound",
          "id": "item.shield.block"
        }
      ]
    },
    "item_31_s20": {
      "name": "ให้ไอเทม",
      "color": "§a",
      "cooldown": 1,
      "mana": 0,
      "steps": [
        {
          "do": "give_item",
          "item": "minecraft:apple",
          "count": 1
        },
        {
          "do": "sound",
          "id": "random.pop",
          "volume": 0.6
        }
      ]
    }
  },
  "menus": {
    "item_32_menu": {
      "title": "ไม้เมนู",
      "body": "",
      "buttons": [
        {
          "text": "ฮีล",
          "steps": [
            {
              "do": "heal",
              "target": "self",
              "amount": 8
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "spiral",
              "radius": 0.8
            },
            {
              "do": "sound",
              "id": "random.levelup"
            }
          ]
        },
        {
          "text": "วาร์ป",
          "steps": [
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 1
            },
            {
              "do": "blink",
              "distance": 8
            },
            {
              "do": "sound",
              "id": "mob.endermen.portal"
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 1
            }
          ]
        }
      ]
    }
  },
  "events": [
    {
      "when": "join",
      "steps": [
        {
          "do": "give_item",
          "item": "minecraft:apple",
          "count": 1
        },
        {
          "do": "sound",
          "id": "random.pop",
          "volume": 0.6
        }
      ]
    }
  ]
};

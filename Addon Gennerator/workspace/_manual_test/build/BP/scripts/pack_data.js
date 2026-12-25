// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:thunder_book": {
      "name": "§eหนังสือสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt",
        "storm",
        "judgement"
      ]
    },
    "mb:flame_sword": {
      "name": "ดาบเพลิง",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 3
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "at": "target"
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:wind_hat": {
      "name": "หมวกสายลม",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "seconds": 2,
          "level": 2
        }
      ]
    },
    "mb:emote_stick": {
      "name": "ไม้ท่าทาง",
      "kind": "menu",
      "menu": "emotes"
    }
  },
  "skills": {
    "bolt": {
      "name": "Lightning Bolt",
      "thai": "สายฟ้าฟาด",
      "color": "§c",
      "cooldown": 4,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.6
        },
        {
          "do": "projectile",
          "speed": 1.5,
          "range": 20,
          "trail": "minecraft:electric_spark_particle",
          "on_hit": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "lightning"
            },
            {
              "do": "lightning",
              "at": "target"
            }
          ]
        }
      ]
    },
    "storm": {
      "name": "Thunder Storm",
      "thai": "พายุสายฟ้า",
      "color": "§6",
      "cooldown": 10,
      "mana": 40,
      "steps": [
        {
          "do": "repeat",
          "times": 5,
          "interval": 10,
          "steps": [
            {
              "do": "aoe",
              "center": "origin",
              "radius": 6,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 3,
                  "cause": "magic"
                },
                {
                  "do": "effect",
                  "effect": "slowness",
                  "target": "target",
                  "seconds": 2
                }
              ]
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "origin",
              "pattern": "ring",
              "radius": 6
            }
          ]
        }
      ]
    },
    "judgement": {
      "name": "Judgement",
      "thai": "พิพากษา",
      "color": "§e",
      "cooldown": 20,
      "mana": 80,
      "steps": [
        {
          "do": "title",
          "text": "§e⚡ พิพากษา ⚡"
        },
        {
          "do": "shake",
          "intensity": 0.4,
          "seconds": 1
        },
        {
          "do": "place_blocks",
          "block": "minecraft:glass",
          "shape": "cage",
          "at": "look",
          "radius": 2,
          "seconds": 4
        },
        {
          "do": "delay",
          "ticks": 20,
          "steps": [
            {
              "do": "damage",
              "target": "enemies",
              "center": "look",
              "radius": 8,
              "amount": 15,
              "cause": "lightning"
            },
            {
              "do": "knockback",
              "target": "enemies",
              "center": "look",
              "radius": 8,
              "strength": 2,
              "from": "look"
            }
          ]
        }
      ]
    }
  },
  "menus": {
    "emotes": {
      "title": "ท่าทาง",
      "body": "",
      "buttons": [
        {
          "text": "โบกมือ",
          "steps": [
            {
              "do": "animation",
              "name": "animation.player.wave"
            }
          ]
        },
        {
          "text": "ฮีล",
          "steps": [
            {
              "do": "heal",
              "amount": 6
            },
            {
              "do": "sound",
              "id": "random.levelup"
            }
          ]
        }
      ]
    }
  }
};

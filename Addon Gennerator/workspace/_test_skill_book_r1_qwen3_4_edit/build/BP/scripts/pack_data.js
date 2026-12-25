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
      "name": "§bหนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "lightning_bolt",
        "storm_circle",
        "ultimate_strike",
        "blink"
      ]
    }
  },
  "skills": {
    "lightning_bolt": {
      "name": "Lightning Bolt",
      "thai": "สายฟ้าฟาด",
      "color": "§e",
      "cooldown": 4,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mob.blaze.shoot",
          "volume": 0.8,
          "pitch": 1.2
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "eyes",
          "pattern": "ring",
          "radius": 0.5,
          "points": 8
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 40,
          "radius": 1.5,
          "trail": "minecraft:electric_spark_particle",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 15,
              "cause": "lightning",
              "target": "target"
            },
            {
              "do": "lightning",
              "at": "target"
            },
            {
              "do": "sound",
              "id": "ambient.weather.thunder",
              "volume": 0.6,
              "pitch": 1.5
            }
          ]
        }
      ]
    },
    "storm_circle": {
      "name": "Storm Circle",
      "thai": "พายุสายฟ้า",
      "color": "§b",
      "cooldown": 10,
      "mana": 35,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 6,
          "points": 32
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 6,
          "limit": 32,
          "hit_players": true,
          "on_each": [
            {
              "do": "dot",
              "damage_per_second": 5,
              "seconds": 5,
              "target": "target",
              "cause": "lightning"
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "target",
              "pattern": "ring",
              "radius": 1,
              "points": 8
            }
          ]
        }
      ]
    },
    "ultimate_strike": {
      "name": "Ultimate Strike",
      "thai": "อัลติสายฟ้า",
      "color": "§d",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1.5,
          "pitch": 0.6
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 12,
          "points": 64
        },
        {
          "do": "delay",
          "ticks": 20,
          "steps": [
            {
              "do": "aoe",
              "center": "self",
              "radius": 12,
              "limit": 64,
              "hit_players": true,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 20,
                  "cause": "lightning",
                  "target": "target"
                },
                {
                  "do": "lightning",
                  "at": "target"
                },
                {
                  "do": "particle",
                  "id": "minecraft:huge_explosion_emitter",
                  "at": "target",
                  "pattern": "point",
                  "radius": 2,
                  "points": 1
                }
              ]
            }
          ]
        },
        {
          "do": "delay",
          "ticks": 40,
          "steps": [
            {
              "do": "sound",
              "id": "ambient.weather.lightning.impact",
              "volume": 2,
              "pitch": 1
            }
          ]
        }
      ]
    },
    "blink": {
      "name": "Blink",
      "thai": "วาร์ป",
      "color": "§a",
      "cooldown": 8,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal",
          "volume": 1,
          "pitch": 1.2
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 0.5,
          "points": 16
        },
        {
          "do": "blink",
          "distance": 10
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 0.5,
          "points": 16
        }
      ]
    }
  },
  "menus": {}
};

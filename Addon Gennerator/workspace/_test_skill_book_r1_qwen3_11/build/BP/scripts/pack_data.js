// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:thunder_spell_book": {
      "name": "§6หนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "thunder_bolt",
        "storm_circle",
        "ultimate_strike"
      ]
    }
  },
  "skills": {
    "thunder_bolt": {
      "name": "Thunder Bolt",
      "color": "§c",
      "cooldown": 3,
      "mana": 15,
      "steps": [
        {
          "do": "projectile",
          "speed": 2,
          "range": 30,
          "radius": 1.5,
          "trail": "minecraft:electric_spark_particle",
          "on_hit": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "lightning"
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "pos",
              "pattern": "ring",
              "radius": 2,
              "points": 16
            },
            {
              "do": "sound",
              "id": "ambient.weather.lightning.impact"
            }
          ]
        }
      ]
    },
    "storm_circle": {
      "name": "Storm Circle",
      "color": "§6",
      "cooldown": 10,
      "mana": 30,
      "steps": [
        {
          "do": "repeat",
          "times": 25,
          "interval": 20,
          "steps": [
            {
              "do": "aoe",
              "center": "self",
              "radius": 6,
              "limit": 32,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 5,
                  "cause": "lightning"
                },
                {
                  "do": "particle",
                  "id": "minecraft:electric_spark_particle",
                  "at": "target",
                  "pattern": "point",
                  "radius": 1,
                  "points": 8
                }
              ]
            }
          ]
        },
        {
          "do": "sound",
          "id": "ambient.weather.thunder"
        }
      ]
    },
    "ultimate_strike": {
      "name": "Ultimate Strike",
      "color": "§e",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "delay",
          "ticks": 20,
          "steps": [
            {
              "do": "aoe",
              "center": "self",
              "radius": 12,
              "limit": 64,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 20,
                  "cause": "lightning"
                },
                {
                  "do": "particle",
                  "id": "minecraft:electric_spark_particle",
                  "at": "target",
                  "pattern": "ring",
                  "radius": 2,
                  "points": 16
                }
              ]
            }
          ]
        },
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact"
        },
        {
          "do": "shake",
          "intensity": 0.5,
          "seconds": 1
        }
      ]
    }
  },
  "menus": {}
};

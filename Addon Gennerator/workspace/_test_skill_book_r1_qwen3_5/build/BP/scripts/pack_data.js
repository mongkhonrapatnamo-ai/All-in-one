// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 200,
    "regen": 5
  },
  "items": {
    "mb:thunder_skill_book": {
      "name": "§6หนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt_shot",
        "storm_burst",
        "ultimate_strike"
      ]
    }
  },
  "skills": {
    "bolt_shot": {
      "name": "สายฟ้าฟาด",
      "color": "§c",
      "cooldown": 4,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.8,
          "pitch": 1.2
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 1
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 30,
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
    "storm_burst": {
      "name": "พายุสายฟ้า",
      "color": "§6",
      "cooldown": 10,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 20
        },
        {
          "do": "dot",
          "damage_per_second": 5,
          "seconds": 5,
          "center": "self",
          "radius": 6,
          "cause": "lightning",
          "target": "enemies"
        }
      ]
    },
    "ultimate_strike": {
      "name": "อัลติเมตสายฟ้า",
      "color": "§e",
      "cooldown": 30,
      "mana": 100,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact",
          "volume": 1.5
        },
        {
          "do": "shake",
          "intensity": 0.8,
          "seconds": 1
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 12,
          "points": 40
        },
        {
          "do": "delay",
          "ticks": 10,
          "steps": [
            {
              "do": "aoe",
              "center": "origin",
              "radius": 12,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 20,
                  "cause": "lightning"
                },
                {
                  "do": "lightning",
                  "at": "target"
                }
              ]
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

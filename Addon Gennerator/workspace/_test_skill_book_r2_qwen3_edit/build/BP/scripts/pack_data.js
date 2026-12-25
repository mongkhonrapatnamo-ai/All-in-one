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
      "name": "§6หนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt_shoot",
        "storm_circle",
        "ultimate_strike",
        "blink_strike"
      ]
    }
  },
  "skills": {
    "bolt_shoot": {
      "name": "Lightning Bolt Shoot",
      "thai": "สายฟ้าฟาด",
      "color": "§e",
      "cooldown": 4,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mob.blaze.shoot",
          "at": "self",
          "volume": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "eyes",
          "pattern": "ring",
          "radius": 1,
          "points": 8
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 30,
          "radius": 0.5,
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
              "at": "target",
              "volume": 0.6
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "target",
              "pattern": "ring",
              "radius": 2,
              "points": 12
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
          "at": "self",
          "volume": 0.7
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 30
        },
        {
          "do": "dot",
          "damage_per_second": 5,
          "seconds": 5,
          "target": "enemies",
          "cause": "lightning",
          "radius": 6,
          "center": "self"
        }
      ]
    },
    "ultimate_strike": {
      "name": "Ultimate Strike",
      "thai": "อัลติสายฟ้า",
      "color": "§c",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact",
          "at": "self",
          "volume": 1
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 12,
          "points": 50
        },
        {
          "do": "aoe",
          "center": "origin",
          "radius": 12,
          "range": 32,
          "limit": 64,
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
              "do": "sound",
              "id": "ambient.weather.thunder",
              "at": "target",
              "volume": 0.8
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "target",
              "pattern": "ring",
              "radius": 3,
              "points": 15
            }
          ]
        }
      ]
    },
    "blink_strike": {
      "name": "Blink Strike",
      "thai": "วาร์ปสายฟ้า",
      "color": "§a",
      "cooldown": 8,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal",
          "at": "self",
          "volume": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 1,
          "points": 16
        },
        {
          "do": "blink",
          "distance": 10
        }
      ]
    }
  },
  "menus": {}
};

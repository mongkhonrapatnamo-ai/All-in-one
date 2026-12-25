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
        "bolt_shot",
        "storm_circle",
        "ultimate_strike"
      ]
    }
  },
  "skills": {
    "bolt_shot": {
      "name": "โหม่งสายฟ้า",
      "color": "§c",
      "cooldown": 3,
      "mana": 15,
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
          "pattern": "line",
          "points": 30
        },
        {
          "do": "projectile",
          "speed": 2.5,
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
    "storm_circle": {
      "name": "พายุสายฟ้า",
      "color": "§6",
      "cooldown": 12,
      "mana": 30,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.6,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "pattern": "ring",
          "points": 40
        },
        {
          "do": "aoe",
          "center": "self",
          "on_each": [
            {
              "do": "damage",
              "amount": 2,
              "cause": "lightning"
            },
            {
              "do": "dot",
              "damage_per_second": 1
            }
          ]
        }
      ]
    },
    "ultimate_strike": {
      "name": "ฟาดสายฟ้าอัลติ",
      "color": "§e",
      "cooldown": 30,
      "mana": 80,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1.5,
          "pitch": 1.5
        },
        {
          "do": "particle",
          "id": "minecraft:sonic_explosion",
          "pattern": "sphere",
          "points": 60
        },
        {
          "do": "aoe",
          "center": "self",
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
  },
  "menus": {}
};

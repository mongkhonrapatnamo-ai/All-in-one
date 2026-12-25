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
        "lightning_bolt",
        "storm_cloud",
        "ultimate_strike"
      ]
    }
  },
  "skills": {
    "lightning_bolt": {
      "name": "Lightning Bolt",
      "color": "§c",
      "cooldown": 4,
      "mana": 15,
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
          "pattern": "ring",
          "points": 16
        },
        {
          "do": "projectile",
          "speed": 2,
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
    "storm_cloud": {
      "name": "Storm Cloud",
      "color": "§6",
      "cooldown": 10,
      "mana": 30,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.6
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "pattern": "sphere",
          "points": 20
        },
        {
          "do": "aoe",
          "center": "self",
          "limit": 32,
          "on_each": [
            {
              "do": "dot",
              "damage_per_second": 5
            }
          ]
        }
      ]
    },
    "ultimate_strike": {
      "name": "Ultimate Strike",
      "color": "§e",
      "cooldown": 30,
      "mana": 50,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact",
          "volume": 1.5
        },
        {
          "do": "particle",
          "id": "minecraft:huge_explosion_emitter",
          "pattern": "sphere",
          "points": 32
        },
        {
          "do": "aoe",
          "center": "self",
          "limit": 32,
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

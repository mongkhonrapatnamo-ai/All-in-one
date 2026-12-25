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
      "name": "§6หนังสือสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt_strike",
        "storm_circle",
        "thunder_god"
      ]
    }
  },
  "skills": {
    "bolt_strike": {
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
          "at": "self",
          "pattern": "ring",
          "radius": 1,
          "points": 10
        },
        {
          "do": "projectile",
          "speed": 2.5,
          "range": 32,
          "radius": 0.5,
          "trail": "minecraft:electric_spark_particle",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 8,
              "cause": "lightning",
              "target": "target"
            },
            {
              "do": "lightning",
              "at": "target"
            },
            {
              "do": "sound",
              "id": "ambient.weather.lightning.impact",
              "at": "target",
              "volume": 0.6
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "target",
              "pattern": "ring",
              "radius": 2,
              "points": 15
            }
          ]
        }
      ]
    },
    "storm_circle": {
      "name": "Storm Circle",
      "color": "§6",
      "cooldown": 12,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.7
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 40
        },
        {
          "do": "dot",
          "damage_per_second": 5,
          "seconds": 5,
          "target": "enemies",
          "cause": "magic",
          "radius": 6,
          "center": "self"
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 6,
          "points": 30
        }
      ]
    },
    "thunder_god": {
      "name": "Thunder God's Wrath",
      "color": "§e",
      "cooldown": 30,
      "mana": 80,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1.5,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 12,
          "points": 60
        },
        {
          "do": "shake",
          "intensity": 0.5,
          "seconds": 1
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 12,
          "range": 32,
          "hit_players": true,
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
              "id": "ambient.weather.lightning.impact",
              "at": "target",
              "volume": 1
            },
            {
              "do": "particle",
              "id": "minecraft:huge_explosion_emitter",
              "at": "target"
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

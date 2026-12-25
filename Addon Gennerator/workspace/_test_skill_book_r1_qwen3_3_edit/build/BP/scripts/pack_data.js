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
        "blink_dash"
      ]
    }
  },
  "skills": {
    "bolt_shoot": {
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
          "do": "projectile",
          "speed": 2,
          "range": 32,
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
            }
          ]
        }
      ]
    },
    "storm_circle": {
      "name": "Storm Circle",
      "color": "§6",
      "cooldown": 12,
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
          "at": "self",
          "pattern": "ring",
          "radius": 6,
          "points": 20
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
      "color": "§e",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact",
          "volume": 1.5,
          "pitch": 0.8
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
          "ticks": 15,
          "steps": [
            {
              "do": "aoe",
              "center": "origin",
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
                }
              ]
            }
          ]
        },
        {
          "do": "delay",
          "ticks": 30,
          "steps": [
            {
              "do": "particle",
              "id": "minecraft:huge_explosion_emitter",
              "at": "self",
              "pattern": "sphere",
              "radius": 12
            }
          ]
        }
      ]
    },
    "blink_dash": {
      "name": "Blink Dash",
      "color": "§a",
      "cooldown": 8,
      "mana": 10,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal",
          "volume": 1,
          "pitch": 1.5
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 2,
          "points": 10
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

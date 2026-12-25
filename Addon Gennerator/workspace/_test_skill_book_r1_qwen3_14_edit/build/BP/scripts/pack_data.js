// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:lightning_spellbook": {
      "name": "§6หนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt_shoot",
        "storm_circle",
        "thunder_god",
        "lightning_blink"
      ]
    }
  },
  "skills": {
    "bolt_shoot": {
      "name": "ยิงสายฟ้า",
      "color": "§c",
      "cooldown": 4,
      "mana": 15,
      "steps": [
        {
          "do": "projectile",
          "speed": 2,
          "range": 32,
          "radius": 1.5,
          "pierce": false,
          "steer": 0,
          "gravity": 0.05,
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
              "at": "pos"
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
          "id": "ambient.weather.thunder"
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
          "do": "repeat",
          "times": 5,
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
                  "radius": 1
                }
              ]
            }
          ]
        }
      ]
    },
    "thunder_god": {
      "name": "อัลติสายฟ้า",
      "color": "§e",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.lightning.impact"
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
          "do": "delay",
          "ticks": 10,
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
                  "id": "minecraft:huge_explosion_emitter",
                  "at": "target",
                  "pattern": "point",
                  "radius": 2
                }
              ]
            }
          ]
        }
      ]
    },
    "lightning_blink": {
      "name": "วาร์ปสายฟ้า",
      "color": "§a",
      "cooldown": 8,
      "mana": 10,
      "steps": [
        {
          "do": "blink",
          "distance": 10
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 2,
          "points": 16
        },
        {
          "do": "sound",
          "id": "mob.endermen.portal"
        }
      ]
    }
  },
  "menus": {}
};

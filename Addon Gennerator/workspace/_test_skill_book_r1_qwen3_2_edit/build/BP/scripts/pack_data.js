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
        "storm_aura",
        "ultimate_strike",
        "blink_dash"
      ]
    }
  },
  "skills": {
    "bolt_shoot": {
      "name": "ยิงสายฟ้า",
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
          "at": "eyes",
          "pattern": "ring",
          "radius": 1
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 32,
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
              "volume": 0.6,
              "pitch": 1.5
            }
          ]
        }
      ]
    },
    "storm_aura": {
      "name": "พายุสายฟ้า",
      "color": "§6",
      "cooldown": 8,
      "mana": 30,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.7,
          "pitch": 1
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 6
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
              "range": 16,
              "hit_players": false,
              "limit": 32,
              "on_each": [
                {
                  "do": "damage",
                  "amount": 5,
                  "cause": "lightning",
                  "target": "target"
                },
                {
                  "do": "particle",
                  "id": "minecraft:electric_spark_particle",
                  "at": "target",
                  "pattern": "ring",
                  "radius": 1
                }
              ]
            }
          ]
        }
      ]
    },
    "ultimate_strike": {
      "name": "อัลติฟ้าผ่า",
      "color": "§e",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1.5,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:sonic_explosion",
          "at": "self",
          "pattern": "sphere",
          "radius": 12
        },
        {
          "do": "delay",
          "ticks": 40,
          "steps": [
            {
              "do": "aoe",
              "center": "self",
              "radius": 12,
              "range": 32,
              "hit_players": false,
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
                  "do": "particle",
                  "id": "minecraft:huge_explosion_emitter",
                  "at": "target",
                  "pattern": "point"
                }
              ]
            }
          ]
        }
      ]
    },
    "blink_dash": {
      "name": "วาร์ปไปหน้า",
      "color": "§a",
      "cooldown": 8,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal",
          "volume": 1,
          "pitch": 1
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 2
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

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 3
  },
  "items": {
    "mb:lightning_grimoire": {
      "name": "§6หนังสือเวทสายฟ้า",
      "kind": "skill",
      "skills": [
        "bolt_shot",
        "storm_circle",
        "thunder_ultimate",
        "teleport_bolt"
      ],
      "on_hit": [
        {
          "do": "chance",
          "percent": 50,
          "steps": [
            {
              "do": "lightning",
              "at": "target"
            }
          ]
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {
    "bolt_shot": {
      "name": "Bolt Shot",
      "color": "§c",
      "cooldown": 5,
      "mana": 20,
      "steps": [
        {
          "do": "projectile",
          "speed": 3,
          "range": 20,
          "radius": 1.2,
          "pierce": false,
          "steer": 0,
          "gravity": 0,
          "trail": "minecraft:electric_spark_particle",
          "hit_players": true,
          "on_hit": [
            {
              "do": "lightning",
              "at": "target"
            },
            {
              "do": "damage",
              "target": "target",
              "amount": 15,
              "cause": "lightning"
            }
          ]
        },
        {
          "do": "sound",
          "id": "mob.guardian.attack_loop"
        }
      ]
    },
    "storm_circle": {
      "name": "Storm Circle",
      "color": "§6",
      "cooldown": 5,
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
              "on_each": [
                {
                  "do": "damage",
                  "amount": 5,
                  "cause": "lightning"
                }
              ]
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 6
            }
          ]
        }
      ]
    },
    "thunder_ultimate": {
      "name": "Thunder Ultimate",
      "color": "§e",
      "cooldown": 30,
      "mana": 50,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder"
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 12
        },
        {
          "do": "delay",
          "ticks": 10,
          "steps": [
            {
              "do": "aoe",
              "center": "self",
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
        },
        {
          "do": "particle",
          "id": "minecraft:huge_explosion_emitter",
          "at": "self",
          "pattern": "sphere",
          "radius": 12
        }
      ]
    },
    "teleport_bolt": {
      "name": "Teleport Bolt",
      "color": "§b",
      "cooldown": 8,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 2
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "look",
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

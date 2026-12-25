// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:item_1": {
      "name": "ดาบแมวเพลิง",
      "kind": "weapon",
      "use": [
        {
          "do": "sound",
          "id": "mob.blaze.shoot"
        },
        {
          "do": "projectile",
          "speed": 1.4,
          "range": 20,
          "trail": "minecraft:basic_flame_particle",
          "on_hit": [
            {
              "do": "damage",
              "amount": 9,
              "cause": "fire"
            },
            {
              "do": "fire",
              "seconds": 4
            }
          ],
          "on_end": [
            {
              "do": "particle",
              "id": "minecraft:large_explosion",
              "at": "pos"
            },
            {
              "do": "sound",
              "id": "random.explode",
              "at": "pos",
              "volume": 0.6
            }
          ]
        }
      ],
      "on_hit": [
        {
          "do": "fire",
          "seconds": 5
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 0.8,
          "points": 10
        },
        {
          "do": "chance",
          "percent": 30,
          "steps": [
            {
              "do": "lightning",
              "at": "target"
            }
          ]
        }
      ],
      "use_cooldown": 3.0,
      "on_hit_cooldown": 0
    },
    "mb:item_2": {
      "name": "รองเท้าแมว",
      "kind": "skill",
      "skills": [
        "item_2_s1"
      ]
    }
  },
  "skills": {
    "item_2_s1": {
      "name": "พายุฟ้าผ่ารอบตัว",
      "color": "§c",
      "cooldown": 5,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.7
        },
        {
          "do": "repeat",
          "times": 4,
          "interval": 15,
          "steps": [
            {
              "do": "aoe",
              "center": "origin",
              "radius": 8,
              "limit": 4,
              "hit_players": false,
              "on_each": [
                {
                  "do": "lightning",
                  "at": "target"
                },
                {
                  "do": "damage",
                  "amount": 5,
                  "cause": "lightning"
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

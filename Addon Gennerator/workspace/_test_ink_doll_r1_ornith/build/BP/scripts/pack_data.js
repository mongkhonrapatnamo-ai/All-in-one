// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 3
  },
  "items": {
    "mb:ink_skill_doll": {
      "name": "§0ตุ๊กตาสกิลหมึก",
      "kind": "skill",
      "skills": [
        "ink_piercing",
        "ink_bomb"
      ]
    }
  },
  "skills": {
    "ink_piercing": {
      "name": "Ink Piercing",
      "color": "§c",
      "cooldown": 5,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike"
        },
        {
          "do": "projectile",
          "speed": 1.6,
          "range": 20,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "magic"
            }
          ]
        }
      ]
    },
    "ink_bomb": {
      "name": "Ink Bomb",
      "color": "§6",
      "cooldown": 10,
      "mana": 35,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast"
        },
        {
          "do": "particle",
          "id": "minecraft:knockback_roar_particle",
          "at": "self"
        },
        {
          "do": "shake",
          "intensity": 0.3,
          "seconds": 0.5
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 5,
          "hit_players": false,
          "on_each": [
            {
              "do": "damage",
              "amount": 6
            },
            {
              "do": "knockback",
              "strength": 1.8,
              "up": 0.5
            }
          ]
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 5,
          "on_each": [
            {
              "do": "effect",
              "effect": "blindness",
              "target": "target",
              "seconds": 4,
              "level": 1
            },
            {
              "do": "effect",
              "effect": "poison",
              "target": "target",
              "seconds": 5,
              "level": 1
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

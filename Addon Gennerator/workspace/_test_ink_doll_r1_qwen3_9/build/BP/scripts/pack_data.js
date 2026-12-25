// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:ink_skill_doll": {
      "name": "§0ตุ๊กตาสกิลหมึก",
      "kind": "skill",
      "skills": [
        "ink_piercing_shot",
        "ink_blast_aoe"
      ]
    }
  },
  "skills": {
    "ink_piercing_shot": {
      "name": "Ink Piercing Shot",
      "color": "§c",
      "cooldown": 4,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike"
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 30,
          "radius": 1,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "hit_players": false,
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "projectile"
            }
          ]
        }
      ]
    },
    "ink_blast_aoe": {
      "name": "Ink Blast AOE",
      "color": "§6",
      "cooldown": 10,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast"
        },
        {
          "do": "particle",
          "id": "minecraft:large_explosion",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 32
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 6,
          "on_each": [
            {
              "do": "damage",
              "amount": 4,
              "cause": "magic"
            },
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 5,
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 5,
              "level": 2,
              "target": "target"
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

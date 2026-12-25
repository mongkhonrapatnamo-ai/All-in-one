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
      "name": "§0ตุ๊กตาหมึกดำ",
      "kind": "skill",
      "skills": [
        "ink_shot",
        "ink_bomb"
      ]
    }
  },
  "skills": {
    "ink_shot": {
      "name": "Ink Shot",
      "color": "§c",
      "cooldown": 3,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike",
          "volume": 1,
          "pitch": 1
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 40,
          "radius": 1.5,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "magic"
            },
            {
              "do": "particle",
              "id": "minecraft:sculk_soul_particle",
              "at": "target",
              "pattern": "point",
              "radius": 2,
              "points": 8
            }
          ]
        }
      ]
    },
    "ink_bomb": {
      "name": "Ink Bomb",
      "color": "§6",
      "cooldown": 10,
      "mana": 30,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1.2,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:sculk_soul_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 40
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 6,
          "limit": 32,
          "on_each": [
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 5,
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 8,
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

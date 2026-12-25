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
      "name": "§3ตุ๊กตาสกิลหมึก",
      "kind": "skill",
      "skills": [
        "ink_piercing_shot",
        "ink_burst_aoe"
      ]
    }
  },
  "skills": {
    "ink_piercing_shot": {
      "name": "Ink Piercing Shot",
      "color": "§c",
      "cooldown": 3,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike",
          "volume": 1,
          "pitch": 1.2
        },
        {
          "do": "projectile",
          "speed": 1.8,
          "range": 40,
          "radius": 0.6,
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
              "id": "mb:ranka_shot",
              "at": "target",
              "pattern": "ring",
              "radius": 1.5,
              "points": 8
            }
          ]
        }
      ]
    },
    "ink_burst_aoe": {
      "name": "Ink Burst AOE",
      "color": "§6",
      "cooldown": 10,
      "mana": 45,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1.5,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "mb:ranka_shot",
          "at": "self",
          "pattern": "sphere",
          "radius": 6,
          "points": 32
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 6,
          "range": 16,
          "hit_players": true,
          "limit": 32,
          "on_each": [
            {
              "do": "damage",
              "amount": 5,
              "cause": "magic"
            },
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 4,
              "level": 1
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 3,
              "level": 2
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

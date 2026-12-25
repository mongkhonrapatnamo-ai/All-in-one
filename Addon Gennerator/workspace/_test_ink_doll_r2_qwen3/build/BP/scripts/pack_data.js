// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 3
  },
  "items": {
    "mb:ink_doll": {
      "name": "§3ตุ๊กตาสกิลหมึก",
      "kind": "skill",
      "skills": [
        "ink_shot",
        "ink_burst"
      ]
    }
  },
  "skills": {
    "ink_shot": {
      "name": "สกิลหมึกยิง",
      "color": "§c",
      "cooldown": 5,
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
          "range": 32,
          "radius": 0.5,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "projectile"
            },
            {
              "do": "particle",
              "id": "mb:ranka_shot",
              "at": "target",
              "pattern": "point",
              "radius": 2
            }
          ]
        }
      ]
    },
    "ink_burst": {
      "name": "สกิลหมึกระเบิด",
      "color": "§6",
      "cooldown": 12,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1,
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
          "target": "enemies",
          "on_each": [
            {
              "do": "damage",
              "amount": 8,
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
              "seconds": 3,
              "target": "target"
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

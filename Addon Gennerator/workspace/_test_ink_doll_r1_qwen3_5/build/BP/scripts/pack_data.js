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
        "ink_piercing",
        "ink_burst"
      ]
    }
  },
  "skills": {
    "ink_piercing": {
      "name": "Ink Piercing",
      "color": "§c",
      "cooldown": 6,
      "mana": 20,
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
    "ink_burst": {
      "name": "Ink Burst",
      "color": "§6",
      "cooldown": 12,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1,
          "pitch": 1
        },
        {
          "do": "aoe",
          "center": "self",
          "on_each": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "magic"
            },
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 5
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 5
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

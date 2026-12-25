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
      "name": "ยิงหมึกทะลุ",
      "color": "§c",
      "cooldown": 3,
      "mana": 20,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike",
          "at": "self",
          "volume": 1,
          "pitch": 1
        },
        {
          "do": "projectile",
          "speed": 2,
          "range": 30,
          "radius": 0.5,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "magic",
              "target": "target"
            },
            {
              "do": "particle",
              "id": "mb:ranka_shot",
              "at": "target",
              "pattern": "ring",
              "radius": 1,
              "points": 8
            }
          ]
        }
      ]
    },
    "ink_burst_aoe": {
      "name": "ระเบิดหมึกรอบตัว",
      "color": "§6",
      "cooldown": 10,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "at": "self",
          "volume": 1.5,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:totem_particle",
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
              "amount": 8,
              "cause": "magic",
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 5,
              "level": 1,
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

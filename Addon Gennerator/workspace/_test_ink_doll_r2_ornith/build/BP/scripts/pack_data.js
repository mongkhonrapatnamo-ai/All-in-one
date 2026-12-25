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
      "name": "ตุ๊กตาสกิลหมึก",
      "kind": "skill",
      "skills": [
        "ink_shot",
        "ink_bomb"
      ]
    }
  },
  "skills": {
    "ink_shot": {
      "name": "ยิงหมึกทะลุ",
      "color": "§c",
      "cooldown": 4,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike",
          "volume": 1.2,
          "pitch": 1
        },
        {
          "do": "projectile",
          "speed": 1.5,
          "range": 32,
          "radius": 1.2,
          "pierce": true,
          "gravity": 0,
          "trail": "mb:ranka_shot",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "projectile",
              "target": "target"
            },
            {
              "do": "particle",
              "id": "minecraft:water_splash_particle",
              "at": "target",
              "pattern": "point",
              "radius": 1.5,
              "points": 8
            }
          ]
        }
      ]
    },
    "ink_bomb": {
      "name": "ระเบิดหมึกรอบตัว",
      "color": "§6",
      "cooldown": 12,
      "mana": 40,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1.5,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:explosion_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 5,
          "points": 32
        },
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
              "amount": 8,
              "cause": "magic",
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "blindness",
              "seconds": 4,
              "level": 1,
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 5,
              "level": 1,
              "target": "target"
            }
          ]
        },
        {
          "do": "shake",
          "intensity": 0.4,
          "seconds": 0.8,
          "target": "self"
        },
        {
          "do": "title",
          "text": "§0ระเบิดหมึก!",
          "target": "self",
          "radius": 16
        }
      ]
    }
  },
  "menus": {}
};

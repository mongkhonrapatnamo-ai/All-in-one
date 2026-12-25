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
      "name": "Ink Piercing Shot",
      "color": "§c",
      "cooldown": 4,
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
          "range": 32,
          "radius": 0.5,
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
              "radius": 1,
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
      "mana": 35,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_blast",
          "volume": 1,
          "pitch": 0.8
        },
        {
          "do": "particle",
          "id": "minecraft:totem_particle",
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
              "seconds": 3,
              "target": "target"
            },
            {
              "do": "effect",
              "effect": "poison",
              "seconds": 4,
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

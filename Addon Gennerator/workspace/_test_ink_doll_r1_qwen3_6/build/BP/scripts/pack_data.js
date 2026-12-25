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
        "ink_burst_aoe"
      ]
    },
    "mb:mb_ring_texture": {
      "name": "§rTexture: mb_ring",
      "kind": "misc"
    }
  },
  "skills": {
    "ink_piercing_shot": {
      "name": "Ink Piercing Shot",
      "color": "§c",
      "cooldown": 4,
      "mana": 25,
      "steps": [
        {
          "do": "sound",
          "id": "mb.ink_strike",
          "volume": 1,
          "pitch": 1.2
        },
        {
          "do": "projectile",
          "speed": 2.5,
          "pierce": true,
          "trail": "mb:ranka_shot",
          "on_hit": [
            {
              "do": "damage",
              "amount": 10,
              "cause": "magic"
            }
          ]
        },
        {
          "do": "particle",
          "id": "mb:ranka_shot",
          "pattern": "ring",
          "points": 8
        }
      ]
    },
    "ink_burst_aoe": {
      "name": "Ink Burst AOE",
      "color": "§6",
      "cooldown": 15,
      "mana": 60,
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
          "pattern": "sphere",
          "points": 32
        },
        {
          "do": "aoe",
          "radius": 8,
          "on_each": [
            {
              "do": "damage",
              "amount": 6,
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
        },
        {
          "do": "shake",
          "intensity": 0.4
        }
      ]
    }
  },
  "menus": {}
};

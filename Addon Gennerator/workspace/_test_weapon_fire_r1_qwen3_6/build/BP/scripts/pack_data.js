// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:fire_sword": {
      "name": "§cดาบเพลิง",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 4,
          "at": "target"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "pattern": "sphere",
          "points": 20,
          "count": 20,
          "shape": "sphere",
          "menu": "fire_sword"
        },
        {
          "do": "sound",
          "id": "random.explode",
          "volume": 0.5,
          "pitch": 1.2
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:fire_sword_2": {
      "name": "§cดาบเพลิง",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 4,
          "at": "target"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "pattern": "sphere",
          "points": 20
        },
        {
          "do": "sound",
          "id": "random.explode",
          "volume": 0.5,
          "pitch": 1.2
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {},
  "menus": {}
};

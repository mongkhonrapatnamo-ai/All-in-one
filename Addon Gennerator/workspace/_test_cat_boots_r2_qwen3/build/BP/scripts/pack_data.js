// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:cat_shoes": {
      "name": "§eรองเท้าแมว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "seconds": 600,
          "level": 2,
          "target": "self"
        },
        {
          "do": "effect",
          "effect": "jump_boost",
          "seconds": 600,
          "level": 3,
          "target": "self"
        },
        {
          "do": "particle",
          "id": "minecraft:heart_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 1,
          "points": 8
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

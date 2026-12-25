// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:cat_shoes": {
      "name": "รองเท้าแมว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "target": "self",
          "seconds": 600,
          "level": 2
        },
        {
          "do": "effect",
          "effect": "jump_boost",
          "target": "self",
          "seconds": 600,
          "level": 2
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

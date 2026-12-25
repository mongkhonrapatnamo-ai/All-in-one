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
      "name": "§fรองเท้าม้าแมว",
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
          "level": 2,
          "target": "self"
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

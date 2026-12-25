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
      "name": "§dรองเท้าแมว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "seconds": 2,
          "level": 2,
          "particles": true
        },
        {
          "do": "effect",
          "effect": "jump_boost",
          "seconds": 2,
          "level": 1,
          "particles": true
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

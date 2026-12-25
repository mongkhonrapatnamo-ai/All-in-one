// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:cat_shoe": {
      "name": "รองเท้าแมว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "seconds": 30,
          "level": 2,
          "target": "self"
        },
        {
          "do": "effect",
          "effect": "jump_boost",
          "seconds": 30,
          "level": 2,
          "target": "self"
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

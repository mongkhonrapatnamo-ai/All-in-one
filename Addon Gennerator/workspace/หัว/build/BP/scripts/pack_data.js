// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:bunny_barbell": {
      "name": "§eดัมเบลกระต่าย",
      "kind": "weapon",
      "while_held": [
        {
          "do": "effect",
          "effect": "speed",
          "target": "self",
          "seconds": 2,
          "level": 3
        }
      ]
    }
  },
  "skills": {},
  "menus": {}
};

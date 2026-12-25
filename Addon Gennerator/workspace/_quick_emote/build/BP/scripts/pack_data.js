// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:item_1": {
      "name": "ไม้ท่าทาง",
      "kind": "menu",
      "menu": "item_1_menu"
    }
  },
  "skills": {},
  "menus": {
    "item_1_menu": {
      "title": "ไม้ท่าทาง",
      "body": "",
      "buttons": [
        {
          "text": "wave",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave"
            }
          ]
        },
        {
          "text": "bow",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow"
            }
          ]
        }
      ]
    }
  }
};

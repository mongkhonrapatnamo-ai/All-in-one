// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:gesture_staff": {
      "name": "§eไม้ท่าทาง",
      "kind": "menu",
      "menu": "gesture_menu"
    }
  },
  "skills": {},
  "menus": {
    "gesture_menu": {
      "title": "§eเลือกท่าทาง",
      "body": "",
      "buttons": [
        {
          "text": "§fโบกมือ (Wave)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave"
            },
            {
              "do": "sound",
              "id": "random.pop"
            }
          ]
        },
        {
          "text": "§fโค้งคำนับ (Bow)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow"
            },
            {
              "do": "sound",
              "id": "random.pop"
            }
          ]
        }
      ]
    }
  }
};

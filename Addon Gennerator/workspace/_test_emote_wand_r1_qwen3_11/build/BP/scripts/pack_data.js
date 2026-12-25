// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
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
      "title": "เลือกท่าทาง",
      "body": "",
      "buttons": [
        {
          "text": "โบกมือ (Wave)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "at": "self"
            }
          ]
        },
        {
          "text": "โค้งคำนับ (Bow)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "note.harp",
              "at": "self"
            }
          ]
        }
      ]
    }
  }
};

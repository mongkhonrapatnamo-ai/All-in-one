// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:gesture_stick": {
      "name": "§eไม้ท่าทาง",
      "kind": "menu",
      "menu": "gesture_menu"
    }
  },
  "skills": {},
  "menus": {
    "gesture_menu": {
      "title": "§bเลือกท่าทาง",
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
              "id": "random.levelup",
              "volume": 0.8,
              "pitch": 1.2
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
              "id": "note.harp",
              "volume": 0.8,
              "pitch": 1
            }
          ]
        }
      ]
    }
  }
};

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
      "title": "§lเลือกท่าทาง",
      "body": "",
      "buttons": [
        {
          "text": "§eโบกมือ (Wave)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.pop",
              "at": "self",
              "volume": 0.5,
              "pitch": 1.2
            }
          ]
        },
        {
          "text": "§bโค้งคำนับ (Bow)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "at": "self",
              "volume": 0.6,
              "pitch": 1
            }
          ]
        }
      ]
    }
  }
};

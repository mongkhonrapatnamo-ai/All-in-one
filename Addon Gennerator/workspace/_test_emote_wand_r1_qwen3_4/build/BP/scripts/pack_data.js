// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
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
          "text": "§eโบกมือ (Wave)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave"
            },
            {
              "do": "sound",
              "id": "random.click",
              "volume": 0.5,
              "pitch": 1.2
            }
          ]
        },
        {
          "text": "§eโค้งคำนับ (Bow)",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow"
            },
            {
              "do": "sound",
              "id": "random.click",
              "volume": 0.5,
              "pitch": 1.2
            }
          ]
        }
      ]
    }
  }
};

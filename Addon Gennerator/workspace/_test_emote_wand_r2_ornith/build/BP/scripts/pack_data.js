// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:emote_stick": {
      "name": "ไม้ท่าทาง",
      "kind": "menu",
      "menu": "emote_menu"
    }
  },
  "skills": {},
  "menus": {
    "emote_menu": {
      "title": "emote_menu",
      "body": "",
      "buttons": [
        {
          "text": "โบกมือ",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.wave",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.pop",
              "volume": 0.8
            }
          ]
        },
        {
          "text": "โค้งคำนับ",
          "steps": [
            {
              "do": "animation",
              "name": "animation.gen.bow",
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.pop",
              "volume": 0.8
            }
          ]
        }
      ]
    }
  }
};

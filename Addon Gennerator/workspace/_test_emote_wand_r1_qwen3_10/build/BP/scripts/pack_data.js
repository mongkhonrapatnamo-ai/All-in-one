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
      "skills": [
        "wave_emote",
        "bow_emote"
      ],
      "use": [
        {
          "do": "open_menu",
          "menu": "gesture_menu"
        },
        {
          "do": "sound",
          "id": "random.click"
        }
      ],
      "use_cooldown": 0.5,
      "menu": "gesture_menu"
    }
  },
  "skills": {
    "wave_emote": {
      "name": "Wave",
      "color": "§c",
      "cooldown": 2,
      "mana": 0,
      "steps": [
        {
          "do": "animation",
          "name": "animation.gen.wave"
        },
        {
          "do": "sound",
          "id": "random.orb"
        }
      ]
    },
    "bow_emote": {
      "name": "Bow",
      "color": "§6",
      "cooldown": 2,
      "mana": 0,
      "steps": [
        {
          "do": "animation",
          "name": "animation.gen.bow"
        },
        {
          "do": "sound",
          "id": "random.levelup"
        }
      ]
    }
  },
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
              "id": "random.orb"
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
              "id": "random.levelup"
            }
          ]
        }
      ]
    }
  }
};

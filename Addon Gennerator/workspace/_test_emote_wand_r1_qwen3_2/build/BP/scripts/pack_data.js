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
      "kind": "skill",
      "skills": [
        "gesture_wave",
        "gesture_bow"
      ]
    }
  },
  "skills": {
    "gesture_wave": {
      "name": "Wave Gesture",
      "color": "§c",
      "cooldown": 5,
      "mana": 0,
      "steps": [
        {
          "do": "animation",
          "name": "animation.gen.wave",
          "target": "self"
        },
        {
          "do": "sound",
          "id": "random.toast",
          "at": "self"
        }
      ]
    },
    "gesture_bow": {
      "name": "Bow Gesture",
      "color": "§6",
      "cooldown": 5,
      "mana": 0,
      "steps": [
        {
          "do": "animation",
          "name": "animation.gen.bow",
          "target": "self"
        },
        {
          "do": "sound",
          "id": "random.toast",
          "at": "self"
        }
      ]
    }
  },
  "menus": {}
};

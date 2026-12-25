// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:help_menu_staff": {
      "name": "ไม้เมนูช่วยเหลือ",
      "kind": "menu",
      "menu": "help_menu"
    }
  },
  "skills": {},
  "menus": {
    "help_menu": {
      "title": "help_menu",
      "body": "",
      "buttons": [
        {
          "text": "ฮีล 10",
          "steps": [
            {
              "do": "sound",
              "id": "random.toast",
              "volume": 0.8
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 1.5,
              "points": 20
            },
            {
              "do": "heal",
              "amount": 10,
              "target": "self"
            }
          ]
        },
        {
          "text": "วาร์ปไปข้างหน้า 8 บล็อก",
          "steps": [
            {
              "do": "sound",
              "id": "mob.endermen.portal",
              "volume": 0.7
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 1.2,
              "points": 24
            },
            {
              "do": "blink",
              "distance": 8
            }
          ]
        },
        {
          "text": "บัฟพลังโจมตี 30 วิ",
          "steps": [
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.9
            },
            {
              "do": "particle",
              "id": "minecraft:basic_crit_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 2,
              "points": 30
            },
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 30,
              "level": 1,
              "target": "self"
            }
          ]
        }
      ]
    }
  }
};

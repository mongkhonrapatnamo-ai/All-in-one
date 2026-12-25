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
              "do": "heal",
              "amount": 10,
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.levelup"
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "point",
              "radius": 1
            }
          ]
        },
        {
          "text": "วาร์ปไปข้างหน้า 8 บล็อก",
          "steps": [
            {
              "do": "blink",
              "distance": 8
            },
            {
              "do": "sound",
              "id": "mob.endermen.portal"
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "ring",
              "radius": 2
            }
          ]
        },
        {
          "text": "บัฟพลังโจมตี 30 วิ",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 30,
              "level": 2,
              "target": "self"
            },
            {
              "do": "sound",
              "id": "mob.blaze.shoot"
            },
            {
              "do": "particle",
              "id": "minecraft:basic_flame_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 2
            }
          ]
        }
      ]
    }
  }
};

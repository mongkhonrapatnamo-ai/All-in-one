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
      "name": "§bไม้เมนูช่วยเหลือ",
      "kind": "menu",
      "menu": "help_menu"
    }
  },
  "skills": {},
  "menus": {
    "help_menu": {
      "title": "§bเมนูช่วยเหลือ",
      "body": "",
      "buttons": [
        {
          "text": "§aฮีล 10",
          "steps": [
            {
              "do": "heal",
              "target": "self",
              "amount": 10
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "spiral",
              "radius": 0.8
            },
            {
              "do": "sound",
              "id": "random.levelup"
            }
          ]
        },
        {
          "text": "§bวาร์ปไปข้างหน้า 8 บล็อก",
          "steps": [
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 1
            },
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
              "pattern": "sphere",
              "radius": 1
            }
          ]
        },
        {
          "text": "§eบัฟพลังโจมตี 30 วิ",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "target": "self",
              "seconds": 30,
              "level": 2,
              "particles": true
            },
            {
              "do": "sound",
              "id": "beacon.activate"
            }
          ]
        }
      ]
    }
  }
};

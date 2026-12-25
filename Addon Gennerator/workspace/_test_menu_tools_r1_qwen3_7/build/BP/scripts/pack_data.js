// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:help_menu_stick": {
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
          "text": "§aฮีล 10 เลือด",
          "steps": [
            {
              "do": "heal",
              "amount": 20,
              "target": "self"
            },
            {
              "do": "effect",
              "effect": "regeneration",
              "seconds": 3,
              "level": 1
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.8
            }
          ]
        },
        {
          "text": "§eวาร์ปไปข้างหน้า 8 บล็อก",
          "steps": [
            {
              "do": "blink",
              "distance": 8
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "pattern": "ring",
              "points": 20
            },
            {
              "do": "sound",
              "id": "mob.endermen.portal",
              "volume": 0.6
            }
          ]
        },
        {
          "text": "§cบัฟพลังโจมตี (30 วิ)",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 30,
              "level": 1
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.8
            }
          ]
        }
      ]
    }
  }
};

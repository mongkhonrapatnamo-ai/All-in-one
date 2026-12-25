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
      "use": [
        {
          "do": "sound",
          "id": "random.orb"
        },
        {
          "do": "open_menu",
          "menu": "help_menu"
        }
      ],
      "use_cooldown": 1,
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
              "amount": 20
            },
            {
              "do": "sound",
              "id": "random.levelup"
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "ring",
              "radius": 2,
              "points": 10
            }
          ]
        },
        {
          "text": "§bวาร์ปไปข้างหน้า 8 บล็อก",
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
              "radius": 1,
              "points": 8
            }
          ]
        },
        {
          "text": "§cบัฟพลังโจมตี (strength) 30 วิ",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 600,
              "level": 1
            },
            {
              "do": "sound",
              "id": "random.levelup"
            },
            {
              "do": "particle",
              "id": "minecraft:note_particle",
              "at": "self",
              "pattern": "ring",
              "radius": 3,
              "points": 12
            }
          ]
        }
      ]
    }
  }
};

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
          "text": "§aฮีล 10",
          "steps": [
            {
              "do": "heal",
              "amount": 20,
              "target": "self"
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.8
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "pattern": "sphere",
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
              "id": "mob.endermen.portal",
              "volume": 0.6
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "pattern": "ring",
              "points": 12
            }
          ]
        },
        {
          "text": "§cบัฟพลังโจมตี 30 วิ",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 30,
              "level": 2,
              "particles": true
            },
            {
              "do": "sound",
              "id": "mob.warden.roar",
              "volume": 1
            },
            {
              "do": "particle",
              "id": "minecraft:critical_hit_emitter",
              "pattern": "sphere",
              "points": 15
            }
          ]
        }
      ]
    }
  }
};

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:help_stick": {
      "name": "§bไม้ค้ำช่วยเหลือ",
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
              "level": 1,
              "target": "self"
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle",
              "at": "self",
              "pattern": "sphere",
              "radius": 2,
              "points": 10
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.8
            }
          ]
        },
        {
          "text": "§eวาร์ปไปข้างหน้า",
          "steps": [
            {
              "do": "blink",
              "distance": 8
            },
            {
              "do": "particle",
              "id": "minecraft:basic_portal_particle",
              "at": "self",
              "pattern": "ring",
              "radius": 1,
              "points": 20
            },
            {
              "do": "sound",
              "id": "mob.endermen.portal",
              "volume": 0.5
            }
          ]
        },
        {
          "text": "§cบัฟพลังโจมตี",
          "steps": [
            {
              "do": "effect",
              "effect": "strength",
              "seconds": 30,
              "level": 1,
              "target": "self"
            },
            {
              "do": "particle",
              "id": "minecraft:critical_hit_emitter",
              "at": "self",
              "pattern": "sphere",
              "radius": 2.5,
              "points": 30
            },
            {
              "do": "sound",
              "id": "mob.blaze.shoot",
              "volume": 1.2
            }
          ]
        }
      ]
    }
  }
};

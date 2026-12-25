// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:cat_shoes": {
      "name": "§fรองเท้าแมว",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "speed",
          "target": "self",
          "seconds": 2,
          "level": 2
        },
        {
          "do": "effect",
          "effect": "jump_boost",
          "target": "self",
          "seconds": 2,
          "level": 2
        }
      ]
    },
    "mb:wardrobe": {
      "name": "§bตู้เสื้อผ้า",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {},
  "wardrobe": {
    "title": "§bตู้เสื้อผ้า",
    "categories": [
      {
        "id": "shoes",
        "name": "รองเท้า",
        "prop": "mb:wd_shoes",
        "options": [
          {
            "name": "รองเท้าแมว",
            "icon": "textures/mb/wd/wd_shoes_1_icon"
          }
        ]
      }
    ]
  }
};

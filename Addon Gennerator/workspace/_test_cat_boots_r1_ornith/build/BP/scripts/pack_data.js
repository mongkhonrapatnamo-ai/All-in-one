// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:cat_shoe": {
      "name": "รองเท้าแมว",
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
      "name": "รองเท้าแมว",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {},
  "wardrobe": {
    "title": "รองเท้าแมว",
    "categories": [
      {
        "id": "cat_shoe",
        "name": "รองเท้าแมว",
        "prop": "mb:wd_cat_shoe",
        "options": [
          {
            "name": "รองเท้าแมว",
            "icon": "textures/mb/wd/wd_cat_shoe_1_icon"
          }
        ]
      }
    ]
  }
};

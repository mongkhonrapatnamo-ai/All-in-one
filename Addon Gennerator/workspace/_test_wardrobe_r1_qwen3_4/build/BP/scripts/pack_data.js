// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:wardrobe_trigger": {
      "name": "§dเลือกทรงผม",
      "kind": "menu",
      "menu": "wardrobe_menu"
    },
    "mb:wardrobe": {
      "name": "§dทรงผมกระต่าย",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_menu": {
      "title": "§dทรงผมกระต่าย",
      "body": "",
      "buttons": [
        {
          "text": "§fผมกระต่ายปกติ",
          "steps": [
            {
              "do": "open_wardrobe"
            }
          ]
        },
        {
          "text": "§8ผมกระต่ายสีเข้ม",
          "steps": [
            {
              "do": "open_wardrobe"
            }
          ]
        }
      ]
    }
  },
  "wardrobe": {
    "title": "§dทรงผมกระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "§fทรงผม",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "§fผมกระต่ายปกติ",
            "icon": "textures/mb/wd/wd_bunny_hair_1_icon"
          },
          {
            "name": "§8ผมกระต่ายสีเข้ม",
            "icon": "textures/mb/wd/wd_bunny_hair_2_icon"
          }
        ]
      }
    ]
  }
};

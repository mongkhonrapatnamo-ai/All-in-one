// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:wardrobe_bunny": {
      "name": "§fตู้เสื้อผ้ากระต่าย",
      "kind": "menu",
      "menu": "wardrobe_bunny_menu"
    },
    "mb:wardrobe": {
      "name": "§fทรงผมกระต่าย",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_bunny_menu": {
      "title": "§fตู้เสื้อผ้ากระต่าย",
      "body": "",
      "buttons": [
        {
          "text": "ผมกระต่าย (ปกติ)",
          "steps": [
            {
              "do": "open_wardrobe"
            }
          ]
        },
        {
          "text": "ผมกระต่ายสีเข้ม",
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
    "title": "§fทรงผมกระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "ทรงผม",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "ผมกระต่าย (ปกติ)",
            "icon": "textures/mb/wd/wd_bunny_hair_1_icon"
          },
          {
            "name": "ผมกระต่ายสีเข้ม",
            "icon": "textures/mb/wd/wd_bunny_hair_2_icon"
          }
        ]
      }
    ]
  }
};

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:wardrobe_bunny": {
      "name": "ตู้เสื้อผ้า",
      "kind": "menu",
      "menu": "wardrobe_menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_menu": {
      "title": "wardrobe_menu",
      "body": "",
      "buttons": [
        {
          "text": "เปิดตู้เสื้อผ้า",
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
    "title": "ทรงผมกระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "ทรงผมกระต่าย",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "ผมกระต่าย",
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

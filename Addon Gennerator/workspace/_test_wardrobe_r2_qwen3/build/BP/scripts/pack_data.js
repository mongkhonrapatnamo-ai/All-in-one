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
      "name": "§dตู้เสื้อผ้ากระต่าย",
      "kind": "menu",
      "menu": "wardrobe_menu"
    },
    "mb:wardrobe": {
      "name": "§dตู้เสื้อผ้ากระต่าย",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_menu": {
      "title": "§dเลือกทรงผม",
      "body": "",
      "buttons": [
        {
          "text": "§eผมกระต่ายปกติ",
          "steps": [
            {
              "do": "open_wardrobe"
            }
          ]
        },
        {
          "text": "§cผมกระต่ายสีเข้ม",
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
    "title": "§dตู้เสื้อผ้ากระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "ทรงผมกระต่าย",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "§eผมกระต่ายปกติ",
            "icon": "textures/mb/wd/wd_bunny_hair_1_icon"
          },
          {
            "name": "§cผมกระต่ายสีเข้ม",
            "icon": "textures/mb/wd/wd_bunny_hair_2_icon"
          }
        ]
      }
    ]
  }
};

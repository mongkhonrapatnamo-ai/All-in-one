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
      "menu": "wardrobe_bunny_menu"
    },
    "mb:wardrobe": {
      "name": "§dทรงผมกระต่าย",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_bunny_menu": {
      "title": "§dทรงผมกระต่าย",
      "body": "",
      "buttons": [
        {
          "text": "§fผมกระต่ายปกติ",
          "steps": [
            {
              "do": "open_wardrobe"
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.5,
              "pitch": 1.2
            }
          ]
        },
        {
          "text": "§8ผมกระต่ายสีเข้ม",
          "steps": [
            {
              "do": "open_wardrobe"
            },
            {
              "do": "sound",
              "id": "random.levelup",
              "volume": 0.5,
              "pitch": 1.2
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

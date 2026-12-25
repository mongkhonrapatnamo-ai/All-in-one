// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:wardrobe_mirror": {
      "name": "§dกระจกแต่งตัว",
      "kind": "menu",
      "menu": "wardrobe_mirror_menu"
    },
    "mb:wardrobe": {
      "name": "§dตู้เสื้อผ้ากระต่าย",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_mirror_menu": {
      "title": "§dเลือกทรงผม",
      "body": "",
      "buttons": [
        {
          "text": "§fผมกระต่าย (ปกติ)",
          "steps": [
            {
              "do": "open_wardrobe",
              "option": "bunny_hair_normal"
            }
          ]
        },
        {
          "text": "§8ผมกระต่าย (สีเข้ม)",
          "steps": [
            {
              "do": "open_wardrobe",
              "option": "bunny_hair_dark"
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
        "name": "ทรงผม",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "ผมกระต่าย (ปกติ)",
            "icon": "textures/mb/wd/wd_bunny_hair_1_icon"
          },
          {
            "name": "ผมกระต่าย (สีเข้ม)",
            "icon": "textures/mb/wd/wd_bunny_hair_2_icon"
          }
        ]
      }
    ]
  }
};

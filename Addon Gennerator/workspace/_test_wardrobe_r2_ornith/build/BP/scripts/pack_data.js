// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:wardrobe_menu": {
      "name": "§dตู้เสื้อผ้า",
      "kind": "menu",
      "menu": "wardrobe_menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {
    "wardrobe_menu": {
      "title": "§dตู้เสื้อผ้า",
      "body": "§7เลือกทรงผมกระต่าย",
      "buttons": [
        {
          "text": "§7ปิด",
          "steps": []
        }
      ]
    }
  },
  "wardrobe": {
    "title": "§dทรงผมกระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "§fทรงผมกระต่าย",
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

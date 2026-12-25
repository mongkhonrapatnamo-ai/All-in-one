// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:wardrobe_key": {
      "name": "§dกุญแจตู้เสื้อผ้า",
      "kind": "menu",
      "use": [
        {
          "do": "open_wardrobe"
        }
      ],
      "use_cooldown": 0,
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {},
  "wardrobe": {
    "title": "§dทรงผมกระต่าย",
    "categories": [
      {
        "id": "bunny_hair",
        "name": "ทรงผม",
        "prop": "mb:wd_bunny_hair",
        "options": [
          {
            "name": "ผมกระต่ายปกติ",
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

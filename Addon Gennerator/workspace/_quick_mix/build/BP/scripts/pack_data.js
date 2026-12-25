// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:mysword": {
      "name": "Mysword",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 5
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 0.8,
          "points": 10
        }
      ],
      "on_hit_cooldown": 0
    },
    "mb:cat_shoe": {
      "name": "Cat Shoe",
      "kind": "wearable"
    }
  },
  "skills": {},
  "menus": {}
};

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 10,
    "regen": 0
  },
  "items": {
    "mb:fire_sword": {
      "name": "§cดาบเพลิง",
      "kind": "weapon",
      "on_hit": [
        {
          "do": "fire",
          "seconds": 4
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "pattern": "ring",
          "points": 12
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {},
  "menus": {}
};

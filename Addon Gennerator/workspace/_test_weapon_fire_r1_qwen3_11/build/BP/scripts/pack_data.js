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
          "seconds": 4,
          "target": "target"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "at": "target",
          "pattern": "point",
          "points": 10
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {},
  "menus": {}
};

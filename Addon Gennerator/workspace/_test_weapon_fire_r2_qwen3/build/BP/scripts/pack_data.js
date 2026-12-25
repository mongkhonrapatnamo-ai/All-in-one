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
          "radius": 0.5,
          "points": 10
        },
        {
          "do": "sound",
          "id": "fire.ignite",
          "at": "target",
          "volume": 0.8,
          "pitch": 1.2
        }
      ],
      "on_hit_cooldown": 0.5
    }
  },
  "skills": {},
  "menus": {}
};

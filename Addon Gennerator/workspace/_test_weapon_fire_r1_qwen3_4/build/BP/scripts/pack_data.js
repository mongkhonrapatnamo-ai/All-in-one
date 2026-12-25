// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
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
          "id": "minecraft:mobflame_emitter",
          "at": "target",
          "pattern": "point",
          "radius": 1.5,
          "points": 20
        },
        {
          "do": "sound",
          "id": "block.weeping_vines.hit",
          "at": "target",
          "volume": 0.8,
          "pitch": 1.2
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {},
  "menus": {}
};

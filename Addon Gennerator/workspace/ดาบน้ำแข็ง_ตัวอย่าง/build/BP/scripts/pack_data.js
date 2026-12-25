// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": false,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:ice_sword": {
      "name": "§bดาบน้ำแข็ง",
      "kind": "weapon",
      "skills": [
        "frost_wave"
      ],
      "on_hit": [
        {
          "do": "effect",
          "effect": "slowness",
          "target": "target",
          "seconds": 3,
          "level": 2
        },
        {
          "do": "particle",
          "id": "minecraft:snowflake_particle",
          "at": "target",
          "pattern": "sphere",
          "radius": 1
        }
      ],
      "on_hit_cooldown": 0
    }
  },
  "skills": {
    "frost_wave": {
      "name": "Frost Wave",
      "thai": "คลื่นน้ำแข็ง",
      "color": "§c",
      "cooldown": 6,
      "mana": 0,
      "steps": [
        {
          "do": "sound",
          "id": "random.glass"
        },
        {
          "do": "beam",
          "range": 10,
          "particle": "minecraft:snowflake_particle",
          "on_each": [
            {
              "do": "damage",
              "amount": 6,
              "cause": "freezing"
            },
            {
              "do": "effect",
              "effect": "slowness",
              "target": "target",
              "seconds": 4,
              "level": 3
            }
          ]
        }
      ]
    }
  },
  "menus": {}
};

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 3
  },
  "items": {
    "mb:skill_doll": {
      "name": "§dตุ๊กตาเวทมนตร์",
      "kind": "skill",
      "skills": [
        "lightning_bolt",
        "storm_dot",
        "ultimate_lightning",
        "blink"
      ]
    }
  },
  "skills": {
    "lightning_bolt": {
      "name": "Lightning Bolt",
      "color": "§c",
      "cooldown": 5,
      "mana": 25,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.8,
          "pitch": 1.2
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1.5,
          "points": 12
        },
        {
          "do": "projectile",
          "speed": 1.8,
          "range": 24,
          "radius": 1.5,
          "trail": "minecraft:electric_spark_particle",
          "hit_players": true,
          "on_hit": [
            {
              "do": "damage",
              "amount": 15,
              "cause": "lightning",
              "target": "target"
            },
            {
              "do": "lightning",
              "at": "target"
            },
            {
              "do": "sound",
              "id": "ambient.weather.lightning.impact",
              "volume": 0.7
            },
            {
              "do": "particle",
              "id": "minecraft:electric_spark_particle",
              "at": "target",
              "pattern": "sphere",
              "radius": 2.5,
              "points": 16
            }
          ]
        }
      ]
    },
    "storm_dot": {
      "name": "Storm",
      "color": "§6",
      "cooldown": 10,
      "mana": 30,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 0.9
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "ring",
          "radius": 3,
          "points": 20
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 6,
          "limit": 32,
          "hit_players": true,
          "on_each": [
            {
              "do": "dot",
              "damage_per_second": 5,
              "seconds": 5,
              "cause": "lightning",
              "target": "target"
            }
          ]
        }
      ]
    },
    "ultimate_lightning": {
      "name": "Ultimate Lightning",
      "color": "§e",
      "cooldown": 30,
      "mana": 60,
      "steps": [
        {
          "do": "sound",
          "id": "ambient.weather.thunder",
          "volume": 1
        },
        {
          "do": "particle",
          "id": "minecraft:electric_spark_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 4,
          "points": 32
        },
        {
          "do": "aoe",
          "center": "self",
          "radius": 12,
          "limit": 64,
          "hit_players": true,
          "on_each": [
            {
              "do": "damage",
              "amount": 20,
              "cause": "lightning",
              "target": "target"
            },
            {
              "do": "lightning",
              "at": "target"
            },
            {
              "do": "sound",
              "id": "ambient.weather.lightning.impact",
              "volume": 0.6
            }
          ]
        }
      ]
    },
    "blink": {
      "name": "Blink",
      "color": "§a",
      "cooldown": 8,
      "mana": 15,
      "steps": [
        {
          "do": "sound",
          "id": "mob.endermen.portal",
          "volume": 0.7
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1.5,
          "points": 16
        },
        {
          "do": "blink",
          "distance": 10
        },
        {
          "do": "particle",
          "id": "minecraft:basic_portal_particle",
          "at": "self",
          "pattern": "sphere",
          "radius": 1.5,
          "points": 16
        }
      ]
    }
  },
  "menus": {}
};

// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)
export const PACK = {
  "namespace": "mb",
  "mana": {
    "enabled": true,
    "max": 100,
    "regen": 2
  },
  "items": {
    "mb:test_blade": {
      "name": "Test Blade",
      "kind": "weapon",
      "use": [
        {
          "do": "sound",
          "id": "mob.blaze.shoot"
        },
        {
          "do": "particle",
          "id": "minecraft:basic_flame_particle",
          "pattern": "ring",
          "radius": 1.5
        },
        {
          "do": "projectile",
          "speed": 1.2,
          "range": 16,
          "trail": "minecraft:endrod",
          "on_hit": [
            {
              "do": "damage",
              "amount": 6
            },
            {
              "do": "effect",
              "effect": "slowness",
              "target": "target",
              "seconds": 3
            },
            {
              "do": "knockback",
              "target": "target"
            }
          ],
          "on_end": [
            {
              "do": "explosion",
              "at": "pos",
              "power": 1
            }
          ]
        },
        {
          "do": "shake"
        },
        {
          "do": "title",
          "text": "ยิง!"
        },
        {
          "do": "actionbar",
          "text": "ยิงแล้ว"
        },
        {
          "do": "message",
          "text": "ok"
        }
      ],
      "on_hit": [
        {
          "do": "counter",
          "name": "hits",
          "op": "add",
          "value": 1,
          "reset_after": 3,
          "show": true
        },
        {
          "do": "if",
          "check": "counter_at_least",
          "counter": "hits",
          "value": 2,
          "steps": [
            {
              "do": "dot",
              "damage_per_second": 1,
              "target": "target",
              "seconds": 2
            },
            {
              "do": "fire",
              "target": "target"
            },
            {
              "do": "launch",
              "target": "target"
            }
          ],
          "else": [
            {
              "do": "pull",
              "target": "target"
            }
          ]
        },
        {
          "do": "chance",
          "percent": 100,
          "steps": [
            {
              "do": "lightning",
              "at": "target"
            }
          ]
        }
      ],
      "charge": [
        {
          "do": "beam",
          "range": 12,
          "particle": "minecraft:endrod",
          "on_each": [
            {
              "do": "damage",
              "amount": 5
            }
          ]
        },
        {
          "do": "aoe",
          "radius": 5,
          "on_each": [
            {
              "do": "effect",
              "effect": "weakness",
              "target": "target",
              "seconds": 3
            }
          ]
        },
        {
          "do": "sequence",
          "gap": 0.25,
          "steps": [
            {
              "do": "particle",
              "id": "minecraft:endrod"
            },
            {
              "do": "particle",
              "id": "minecraft:heart_particle"
            }
          ]
        }
      ],
      "while_held": [
        {
          "do": "cooldown",
          "seconds": 2,
          "steps": [
            {
              "do": "mana",
              "amount": 5
            },
            {
              "do": "if",
              "check": "day",
              "steps": [
                {
                  "do": "effect",
                  "effect": "speed",
                  "seconds": 2
                }
              ]
            }
          ]
        }
      ],
      "on_kill": [
        {
          "do": "give_item",
          "item": "minecraft:diamond",
          "count": 2
        },
        {
          "do": "summon",
          "entity": "minecraft:wolf",
          "seconds": 5
        }
      ],
      "on_hurt": [
        {
          "do": "shield",
          "amount": 4
        },
        {
          "do": "damage",
          "target": "target",
          "amount": 2,
          "cause": "thorns"
        }
      ],
      "on_jump": [
        {
          "do": "dash",
          "strength": 1
        },
        {
          "do": "use_durability",
          "amount": 3
        }
      ],
      "on_sneak": [
        {
          "do": "blink",
          "distance": 4
        },
        {
          "do": "place_blocks",
          "block": "minecraft:glass",
          "shape": "wall"
        },
        {
          "do": "command",
          "command": "say sneak"
        }
      ],
      "low_hp": [
        {
          "do": "heal",
          "amount": 6
        },
        {
          "do": "fog",
          "id": "minecraft:fog_hell",
          "seconds": 2
        },
        {
          "do": "animation",
          "name": "animation.player.attack.positions"
        },
        {
          "do": "repeat",
          "times": 2,
          "interval": 10,
          "while_holding": true,
          "steps": [
            {
              "do": "effect",
              "effect": "regeneration",
              "seconds": 2
            }
          ]
        },
        {
          "do": "delay",
          "ticks": 10,
          "steps": [
            {
              "do": "effect",
              "effect": "resistance",
              "seconds": 2
            }
          ]
        },
        {
          "do": "cooldown",
          "seconds": 5,
          "steps": [
            {
              "do": "shield",
              "amount": 2
            }
          ]
        }
      ],
      "use_cooldown": 1,
      "on_hit_cooldown": 0,
      "charge_cooldown": 0,
      "on_kill_cooldown": 0,
      "on_hurt_cooldown": 1,
      "on_jump_cooldown": 0,
      "on_sneak_cooldown": 1,
      "low_hp_cooldown": 20,
      "low_hp_percent": 40,
      "charge_min": 0.2,
      "charge_full": 1
    },
    "mb:test_helmet": {
      "name": "Test Helmet",
      "kind": "wearable",
      "while_worn": [
        {
          "do": "effect",
          "effect": "night_vision",
          "seconds": 12
        }
      ]
    },
    "mb:item_3": {
      "name": "ตู้เสื้อผ้า",
      "kind": "menu",
      "wardrobe": true
    }
  },
  "skills": {},
  "menus": {},
  "wardrobe": {
    "title": "ตู้เสื้อผ้า",
    "categories": [
      {
        "id": "outfit",
        "name": "ชุด",
        "prop": "mb:wd_outfit",
        "options": [
          {
            "name": "Bunny Head",
            "icon": "textures/mb/wd/wd_outfit_1_icon"
          }
        ]
      }
    ]
  },
  "events": [
    {
      "when": "join",
      "steps": [
        {
          "do": "wardrobe_set",
          "category": "outfit",
          "option": 1
        },
        {
          "do": "open_wardrobe"
        }
      ]
    },
    {
      "when": "every",
      "steps": [
        {
          "do": "heal",
          "target": "allies",
          "radius": 5,
          "amount": 1
        }
      ],
      "seconds": 3
    }
  ],
  "sets": [
    {
      "name": "ชุดทดสอบ",
      "items": [
        "mb:test_blade",
        "mb:test_helmet"
      ],
      "steps": [
        {
          "do": "effect",
          "effect": "strength",
          "target": "self",
          "seconds": 2,
          "level": 1
        }
      ]
    }
  ]
};

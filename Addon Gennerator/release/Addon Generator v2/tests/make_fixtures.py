# -*- coding: utf-8 -*-
"""เตรียมไฟล์ทดสอบ — คัดลอก (อ่านอย่างเดียว) จากงานจริงใน Project moon มาไว้ใน tests/fixtures
ไม่ได้แก้อะไรใน Project moon

    python tests\\make_fixtures.py
"""
import json
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
PM = Path(r"E:\Project moon")
FX = Path(__file__).resolve().parent / "fixtures"

COPY = {
    "sword": [
        (PM / r"Addon general\mysword\RP\textures\items\mysword.png", "mysword_icon.png"),
        (PM / r"Addon general\mysword\RP\models\entity\mysword.geo.json", "mysword.geo.json"),
        (PM / r"Addon general\mysword\RP\textures\attachables\mysword.png", "mysword_texture.png"),
        (PM / r"Addon general\mysword\RP\animations\mysword.animation.json", "mysword.animation.json"),
    ],
    "catboot": [
        (PM / r"Addon general\Cat Boot\RP\textures\items\cat_shoe.png", "cat_shoe_icon.png"),
        (PM / r"Addon general\Cat Boot\RP\models\entity\cat_shoe.geo.json", "cat_shoe.geo.json"),
        (PM / r"Addon general\Cat Boot\RP\textures\attachables\cat_shoe.png", "cat_shoe_texture.png"),
    ],
    "ink": [
        (PM / r"Weapon\พลัง\Skill - Clothes\RP\sounds\bunny\ink_strike.ogg", "ink_strike.ogg"),
        (PM / r"Weapon\พลัง\Skill - Clothes\RP\sounds\bunny\ink_blast.ogg", "ink_blast.ogg"),
        (PM / r"Weapon\พลัง\Skill - Clothes\RP\particles\ranka_shot.particle.json", "ranka_shot.particle.json"),
        (PM / r"Weapon\พลัง\Skill - Clothes\RP\textures\particle\mb_ring.png", "mb_ring.png"),
    ],
    "wardrobe": [
        (PM / r"Addon general\Clothes\Clothes\RP\models\entity\head.geo.json", "bunny_head.geo.json"),
        (PM / r"Addon general\Clothes\Clothes\RP\textures\entity\head_skin\head.png", "bunny_head.png"),
        (PM / r"Addon general\Clothes\Clothes\RP\textures\ui\bunny\head.png", "bunny_head_icon.png"),
        (PM / r"Addon general\Clothes\Clothes\RP\textures\entity\head_skin\head.png", "bunny_head_dark.png"),
    ],
}

# อนิเมชันท่าทางผู้เล่นทำเองสั้น ๆ (bone ของผู้เล่น vanilla)
WAVE = {"format_version": "1.8.0", "animations": {"animation.gen.wave": {
    "animation_length": 1.5,
    "bones": {"rightArm": {"rotation": {"0.0": [0, 0, 0], "0.3": [0, 0, 150], "0.6": [0, 0, 120], "0.9": [0, 0, 150], "1.5": [0, 0, 0]}}}},
    "animation.gen.bow": {"animation_length": 1.0,
                          "bones": {"body": {"rotation": {"0.0": [0, 0, 0], "0.5": [30, 0, 0], "1.0": [0, 0, 0]}},
                                    "head": {"rotation": {"0.0": [0, 0, 0], "0.5": [20, 0, 0], "1.0": [0, 0, 0]}}}}}}


def main():
    for group, items in COPY.items():
        d = FX / group
        d.mkdir(parents=True, exist_ok=True)
        for src, name in items:
            shutil.copyfile(src, d / name)
            print(f"  {group}/{name}  ← {src.relative_to(PM)}")
    # ผมสีเข้ม = ภาพเดิมมืดลง (ให้ตู้เสื้อผ้ามี 2 แบบ)
    from PIL import Image, ImageEnhance
    p = FX / "wardrobe" / "bunny_head_dark.png"
    with Image.open(p) as im:
        ImageEnhance.Brightness(im.convert("RGBA")).enhance(0.45).save(p)
    d = FX / "emote"
    d.mkdir(parents=True, exist_ok=True)
    (d / "emotes.animation.json").write_text(json.dumps(WAVE, indent=2), encoding="utf-8")
    print("  emote/emotes.animation.json (ทำเอง)")


if __name__ == "__main__":
    main()

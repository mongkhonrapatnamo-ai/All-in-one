# -*- coding: utf-8 -*-
"""Copilot ในไฟล์ JSON: คำแนะนำต้องลงตำแหน่งที่ถูก + คีย์/ค่ามีจริงใน schema (ไม่ใช้ AI — ป้อนคำตอบของ AI เอง)

    python tests\\copilot_test.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core import assist, jsonnav  # noqa: E402

results = []


def check(name, got, want):
    ok = got == want
    results.append(ok)
    print(f"{'✓' if ok else '✗'} {name}" + ("" if ok else f"\n    ได้   {got!r}\n    ควรได้ {want!r}"))


ITEM = """{
  "format_version": "1.20.50",
  "minecraft:item": {
    "description": {
      "identifier": "tky:bunny_1",
      "menu_category": {
        "category": "equipment",
        "group": "@@"
      }
    },
    "components": {
      "minecraft:max_stack_size": 1,
      "minecraft:icon": "bunny_1",
      "minecraft:wearable": {
        "slot": "slot.armor.head"
      }
    }
  }
}
"""
PATH = "BP/items/bunny_1.json"


def run(doc: str, model_out: str) -> str:
    """doc มี | = เคอร์เซอร์"""
    prefix, suffix = doc.split("|", 1)
    jc = assist.json_context(PATH, prefix, suffix)
    return assist._trim_json(model_out, prefix, suffix, jc)


# ---- ตำแหน่งเคอร์เซอร์ ----
d = ITEM.replace("@@", "|")
pre, suf = d.split("|", 1)
c = jsonnav.cursor(pre, suf)
check("ในค่า group = in_string, path ถูก", (c["in_string"], c["in_key"], c["path"]),
      (True, False, ["minecraft:item", "description", "menu_category", "group"]))
check("คีย์พี่น้องเห็นทั้งก่อน/หลังเคอร์เซอร์",
      sorted(jsonnav.cursor(*ITEM.replace('"equipment",\n', '"equipment",\n        |\n').replace("@@", "").split("|", 1))["siblings"]),
      ["category", "group"])
check("คีย์ที่กำลังพิมพ์ไม่นับเป็นคีย์ซ้ำ",
      jsonnav.cursor(*ITEM.replace('"category"', '"cat|egory"').replace("@@", "").split("|", 1))["siblings"], ["group"])

# ---- ภาพ 3: เคอร์เซอร์อยู่ใน "group": "|" → ต้องได้แค่ตัวหนังสือในข้อความ ไม่ใช่ property ถัดไปในบรรทัดเดียวกัน ----
check("ในข้อความ: AI จะปิด \" แล้วขึ้น property ใหม่ → ไม่เสนอ", run(d, '",\n        "is_hidden_in_commands": false'), "")
check("ในข้อความ: ชื่อกลุ่มที่ถูก", run(d, 'minecraft:itemGroup.name.sword",'), "minecraft:itemGroup.name.sword")
check("ในข้อความ: ไม่มี namespace (ผิด pattern) → ไม่เสนอ", run(d, 'itemGroup.name.sword"'), "")

# ---- หลังค่า "group": ""| (ท้ายบรรทัด) → ,⏎ + property ถัดไป ย่อหน้าเดียวกัน ----
d2 = ITEM.replace('"group": "@@"', '"group": "minecraft:itemGroup.name.helmet"|')
want = ',\n        "is_hidden_in_commands": false'
check("หลังค่า: AI ใส่ , มาเอง", run(d2, ',\n        "is_hidden_in_commands": false\n      }'), want)
check("หลังค่า: AI ไม่ใส่ , → เติมให้", run(d2, '\n        "is_hidden_in_commands": false'), want)
check("หลังค่า: AI ย่อหน้าผิด → จัดให้", run(d2, ',\n  "is_hidden_in_commands": false'), want)
check("หลังค่า: คีย์ซ้ำ (category) → ไม่เสนอ", run(d2, ',\n        "category": "items"'), "")
check("หลังค่า: คีย์ไม่มีจริง → ไม่เสนอ", run(d2, ',\n        "foo": 1'), "")
check("หลังค่า: ค่าผิดชนิด → ไม่เสนอ", run(d2, ',\n        "is_hidden_in_commands": "yes"'), "")
check("หลังค่า: AI จะปิด } → ไม่เสนอ", run(d2, '\n      }\n    },'), "")

# ---- บรรทัดว่าง (กด Enter แล้ว) ----
d3 = ITEM.replace('        "group": "@@"\n', '        |\n')
check("บรรทัดว่างก่อน } → property ไม่มี ,", run(d3, '"is_hidden_in_commands": true\n      }'), '"is_hidden_in_commands": true')
d4 = ITEM.replace('        "category": "equipment",\n', '        |\n        "category": "equipment",\n').replace("@@", "")
check("บรรทัดว่างก่อนคีย์อื่น → เติม , ท้าย", run(d4, '"is_hidden_in_commands": true\n'), '"is_hidden_in_commands": true,')

# ---- คอมโพเนนต์ ----
d5 = ITEM.replace('      "minecraft:max_stack_size": 1,\n', '      "minecraft:max_stack_size": 1,\n      |\n').replace("@@", "x:y")
check("คอมโพเนนต์หลายบรรทัด ย่อหน้าถูก",
      run(d5, '"minecraft:durability": {\n        "max_durability": 100\n      },\n'),
      '"minecraft:durability": {\n        "max_durability": 100\n      },')
check("คอมโพเนนต์ค่าผิดชนิด → ไม่เสนอ", run(d5, '"minecraft:durability": 100,'), "")
check("คอมโพเนนต์ที่ไม่มีจริง → ไม่เสนอ", run(d5, '"minecraft:super_power": {},'), "")
check("คอมโพเนนต์ซ้ำ → ไม่เสนอ", run(d5, '"minecraft:icon": "x",'), "")

# ---- หลัง : ----
d6 = ITEM.replace('"minecraft:max_stack_size": 1,', '"minecraft:max_stack_size": |').replace("@@", "x:y")
check("หลัง : → ค่าเดียว + , (มีคีย์ต่อ)", run(d6, '16,\n      "minecraft:icon"'), "16,")
check("หลัง : ค่าผิดชนิด → ไม่เสนอ", run(d6, '"sixteen",'), "")

# ---- ท้ายบรรทัดหลัง { ----
d7 = ITEM.replace('"minecraft:wearable": {', '"minecraft:wearable": {|').replace("@@", "x:y")
check("หลัง { → ขึ้นบรรทัดใหม่ ย่อหน้าเข้าไปหนึ่งระดับ + ,", run(d7, '\n          "protection": 3,\n'), '\n        "protection": 3,')

# ---- กำลังพิมพ์ชื่อคีย์ ----
d8 = ITEM.replace('"group": "@@"', '"group": "x:y",\n        "is_hi|"')
check("ชื่อคีย์: เติมต่อแค่ในเครื่องหมาย \"", run(d8, 'dden_in_commands": false'), "dden_in_commands")
check("ชื่อคีย์: เดาคีย์ที่ไม่มีจริง → ไม่เสนอ", run(d8, 'ghlight": false'), "")

print(f"\nผ่าน {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)

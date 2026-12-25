# -*- coding: utf-8 -*-
"""ชุดทดสอบ AI — ให้สองโมเดลลองทำโจทย์จริงซ้ำ ๆ แล้วเช็คว่า "ถูก" ไม่ใช่แค่ "ไม่พัง"

แต่ละโจทย์ต้องผ่านทั้ง
  1) ตัวตรวจแพ็ก (schema ทางการ + กฎ + ตัวจำลองเกม) ไม่มี error
  2) ตรงกับที่โจทย์ขอ (มีไอเทม/สกิลครบ ใช้ไฟล์ถูก ตัวเลขตรง ผลในตัวจำลองออกจริง)

    python tests\\run_tests.py                     ทุกโจทย์ 1 รอบ (นักวางแผน/ผู้ตรวจ ตามค่าตั้ง)
    python tests\\run_tests.py --rounds 3          ซ้ำ 3 รอบ
    python tests\\run_tests.py --swap              สลับหน้าที่สองโมเดลด้วย (เทียบกัน)
    python tests\\run_tests.py --only weapon_fire,wardrobe
ผลอยู่ที่ tests/report.md และ tests/report.json (หน้าเว็บ 🧪 อ่านจากไฟล์นี้)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core import config  # noqa: E402
from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402

FX = ROOT / "tests" / "fixtures"


# ------------------------------------------------------------------ #
# ตัวช่วยเช็ค
# ------------------------------------------------------------------ #
def walk_steps(steps):
    for s in steps or []:
        yield s
        for v in s.values():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "do" in v[0]:
                yield from walk_steps(v)


def all_steps(spec):
    for it in spec.get("items", []):
        for k in ("use", "on_hit", "while_held", "while_worn"):
            yield from walk_steps(it.get(k))
    for sk in spec.get("skills", []):
        yield from walk_steps(sk.get("steps"))
    for m in spec.get("menus", []):
        for b in m.get("buttons", []):
            yield from walk_steps(b.get("steps"))


def has_do(steps_iter, do, **match):
    for s in steps_iter:
        if s.get("do") == do and all(s.get(k) == v for k, v in match.items()):
            return True
    return False


def items_of(spec, kind):
    return [i for i in spec.get("items", []) if i.get("kind") == kind]


def pt_skills_all(pt, key):
    return bool(pt) and all((d or {}).get(key, 0) > 0 for d in (pt.get("skills") or {}).values()) and bool(pt.get("skills"))


def pt_item(pt, part, key):
    return any(((d.get(part) or {}).get(key, 0) > 0) for d in ((pt or {}).get("items") or {}).values())


def file_exists(bdir, rel):
    return (bdir / rel).exists()


def glob_any(bdir, pattern):
    return any(bdir.glob(pattern))


# ------------------------------------------------------------------ #
# โจทย์ — เขียนแบบที่ผู้ใช้จะพิมพ์จริง
# ------------------------------------------------------------------ #
SCENARIOS = [
    {
        "id": "weapon_fire", "category": "weapon",
        "request": "ดาบเพลิง ดาเมจ 10 ฟันโดนแล้วศัตรูติดไฟ 4 วิ มีพาร์ติเคิลไฟตรงที่ฟัน ใช้โมเดล ไอคอน เท็กซ์เจอร์ และท่าถือตามไฟล์ที่ให้",
        "files": [("sword/mysword_icon.png", "icon", "ไอคอนดาบ"), ("sword/mysword.geo.json", "model", "โมเดลดาบ"),
                  ("sword/mysword_texture.png", "texture", "ลายของโมเดลดาบ"),
                  ("sword/mysword.animation.json", "animation", "ท่าถือดาบ บุคคลที่ 1 และ 3")],
        "checks": [
            ("มีอาวุธ 1 ชิ้น", lambda s, pt, b: len(items_of(s, "weapon")) >= 1),
            ("ชื่อใช้คำของผู้ใช้ (ดาบเพลิง)", lambda s, pt, b: any("ดาบเพลิง" in i.get("name", "") for i in s.get("items", []))),
            ("ดาเมจ 10", lambda s, pt, b: any(abs(i.get("damage", 0) - 10) < 0.01 for i in items_of(s, "weapon"))),
            ("ฟันแล้วติดไฟ (on_hit มี fire)", lambda s, pt, b: any(has_do(walk_steps(i.get("on_hit")), "fire") for i in s["items"])),
            ("ใช้ไฟล์โมเดล/ไอคอน/เท็กซ์เจอร์", lambda s, pt, b: any(i.get("model") == "mysword.geo.json" and i.get("icon") == "mysword_icon.png"
                                                             and i.get("texture") == "mysword_texture.png" for i in s["items"])),
            ("ผูกท่าถือจากไฟล์อนิเมชัน", lambda s, pt, b: any(set((i.get("animations") or {}).values()) & {"animation.mysword.hold_third_person", "animation.mysword.hold_first_person"} for i in s["items"])),
            ("มี attachable", lambda s, pt, b: glob_any(b, "RP/attachables/*.json")),
            ("ตัวจำลอง: ฟันแล้วไฟติดจริง", lambda s, pt, b: pt_item(pt, "on_hit", "fire")),
        ],
    },
    {
        "id": "skill_book", "category": "skill",
        "request": "หนังสือเวทสายฟ้า 3 สกิล ใช้มานา: สกิล1 ยิงลูกสายฟ้าไปข้างหน้าดาเมจ 8 ฟ้าผ่าตรงที่โดน, สกิล2 พายุสายฟ้ารอบตัวรัศมี 6 ทำดาเมจทุกวินาที 5 วิ, สกิล3 อัลติ ฟ้าผ่าศัตรูทุกตัวในรัศมี 12 ดาเมจ 20 คูลดาวน์ 30 วิ",
        "files": [],
        "checks": [
            ("ไอเทมสกิล 1 ชิ้น", lambda s, pt, b: len(items_of(s, "skill")) == 1),
            ("มี 3 สกิล", lambda s, pt, b: len(s.get("skills", [])) == 3),
            ("เปิดมานา", lambda s, pt, b: (s.get("mana") or {}).get("enabled") is True),
            ("สกิล1 เป็นลูกยิง", lambda s, pt, b: has_do(walk_steps(s["skills"][0]["steps"]), "projectile") if s.get("skills") else False),
            ("มีฟ้าผ่า", lambda s, pt, b: has_do(all_steps(s), "lightning")),
            ("อัลติคูลดาวน์ 30", lambda s, pt, b: any(abs(sk.get("cooldown", 0) - 30) < 0.01 for sk in s.get("skills", []))),
            ("ตัวจำลอง: ทุกสกิลทำดาเมจจริง", lambda s, pt, b: pt_skills_all(pt, "damage_total")),
        ],
    },
    {
        "id": "cat_boots", "category": "wearable",
        "request": "รองเท้าแมว ใส่ที่เท้า ใส่แล้ววิ่งเร็วขึ้นระดับ 2 และกระโดดสูงขึ้น ใช้โมเดลกับไอคอนที่ให้",
        "files": [("catboot/cat_shoe_icon.png", "icon", ""), ("catboot/cat_shoe.geo.json", "model", ""),
                  ("catboot/cat_shoe_texture.png", "texture", "")],
        "checks": [
            ("ของสวมใส่ที่เท้า", lambda s, pt, b: any(i.get("slot") == "feet" for i in items_of(s, "wearable"))),
            ("ชื่อใช้คำของผู้ใช้ (รองเท้าแมว)", lambda s, pt, b: any("รองเท้าแมว" in i.get("name", "") for i in s.get("items", []))),
            ("ใส่แล้ว speed", lambda s, pt, b: any(has_do(walk_steps(i.get("while_worn")), "effect", effect="speed") for i in s["items"])),
            ("ใส่แล้ว jump_boost", lambda s, pt, b: any(has_do(walk_steps(i.get("while_worn")), "effect", effect="jump_boost") for i in s["items"])),
            ("speed ระดับ 2", lambda s, pt, b: any(st.get("do") == "effect" and st.get("effect") == "speed" and st.get("level") == 2
                                               for i in s["items"] for st in walk_steps(i.get("while_worn")))),
            ("attachable แบบเกราะ", lambda s, pt, b: any("controller.render.armor" in f.read_text(encoding="utf-8") for f in b.glob("RP/attachables/*.json"))),
            ("ตัวจำลอง: ใส่แล้วได้เอฟเฟกต์", lambda s, pt, b: pt_item(pt, "while_worn", "effects")),
        ],
    },
    {
        "id": "menu_tools", "category": "menu",
        "request": "ไม้เมนูช่วยเหลือ กดแล้วเปิดเมนู 3 ปุ่ม: ฮีล 10, วาร์ปไปข้างหน้า 8 บล็อก, บัฟพลังโจมตี (strength) 30 วิ",
        "files": [],
        "checks": [
            ("ไอเทมเมนู", lambda s, pt, b: len(items_of(s, "menu")) >= 1),
            ("เมนู 3 ปุ่ม", lambda s, pt, b: any(len(m.get("buttons", [])) == 3 for m in s.get("menus", []))),
            ("มีฮีล", lambda s, pt, b: has_do(all_steps(s), "heal")),
            ("มีวาร์ป 8", lambda s, pt, b: has_do(all_steps(s), "blink", distance=8)),
            ("มี strength", lambda s, pt, b: has_do(all_steps(s), "effect", effect="strength")),
            ("ตัวจำลอง: ทุกปุ่มทำงาน", lambda s, pt, b: bool((pt or {}).get("menus")) and all(
                any(k in d for k in ("heals", "teleports", "effects")) for d in pt["menus"].values())),
        ],
    },
    {
        "id": "ink_doll", "category": "skill",
        "request": "ตุ๊กตาสกิลหมึก 2 สกิล: สกิล1 ยิงหมึกทะลุหลายตัว ดาเมจ 10 ใช้เสียง ink_strike และพาร์ติเคิล ranka_shot เป็นหางลูกยิง, สกิล2 ระเบิดหมึกรอบตัว ทำให้ศัตรูตาบอดกับติดพิษ ใช้เสียง ink_blast",
        "files": [("ink/ink_strike.ogg", "sound", "เสียงยิงหมึก"), ("ink/ink_blast.ogg", "sound", "เสียงระเบิดหมึก"),
                  ("ink/ranka_shot.particle.json", "particle", "หางของลูกหมึก"), ("ink/mb_ring.png", "particle_texture", "รูปของพาร์ติเคิล ranka_shot")],
        "checks": [
            ("2 สกิล", lambda s, pt, b: len(s.get("skills", [])) == 2),
            ("ใช้เสียง mb.ink_strike", lambda s, pt, b: has_do(all_steps(s), "sound", id="mb.ink_strike")),
            ("ใช้เสียง mb.ink_blast", lambda s, pt, b: has_do(all_steps(s), "sound", id="mb.ink_blast")),
            ("หางลูกยิงเป็น mb:ranka_shot", lambda s, pt, b: has_do(all_steps(s), "projectile", trail="mb:ranka_shot")),
            ("ลูกยิงทะลุ", lambda s, pt, b: has_do(all_steps(s), "projectile", pierce=True)),
            ("ตาบอด+พิษ", lambda s, pt, b: has_do(all_steps(s), "effect", effect="blindness") and has_do(all_steps(s), "effect", effect="poison")),
            ("ไฟล์เสียงลงแพ็ก", lambda s, pt, b: file_exists(b, "RP/sounds/mb/ink_strike.ogg") and file_exists(b, "RP/sounds/sound_definitions.json")),
            ("รูปพาร์ติเคิลลงแพ็ก", lambda s, pt, b: glob_any(b, "RP/textures/particle/mb/*.png")),
            ("ตัวจำลอง: ทุกสกิลโดนศัตรู", lambda s, pt, b: pt_skills_all(pt, "damage_calls") or all(
                any(k in d for k in ("damage_calls", "effects")) for d in ((pt or {}).get("skills") or {}).values())),
        ],
    },
    {
        "id": "emote_wand", "category": "animation",
        "request": "ไม้ท่าทาง กดแล้วเปิดเมนูเลือกท่า: โบกมือ (animation.gen.wave) กับ โค้งคำนับ (animation.gen.bow) ใช้ไฟล์อนิเมชันที่ให้",
        "files": [("emote/emotes.animation.json", "animation", "ท่าทางผู้เล่น โบกมือ + โค้ง")],
        "checks": [
            ("ใช้ animation.gen.wave", lambda s, pt, b: has_do(all_steps(s), "animation", name="animation.gen.wave")),
            ("ใช้ animation.gen.bow", lambda s, pt, b: has_do(all_steps(s), "animation", name="animation.gen.bow")),
            ("ไฟล์อนิเมชันลงแพ็ก", lambda s, pt, b: glob_any(b, "RP/animations/*.json")),
            ("ตัวจำลอง: เล่นท่าจริง", lambda s, pt, b: any((d.get("total") or {}).get("animations", 0) > 0 for d in ((pt or {}).get("items") or {}).values())),
        ],
    },
    {
        "id": "wardrobe", "category": "wardrobe",
        "request": "ตู้เสื้อผ้า มีหมวดทรงผม 2 แบบ: ผมกระต่าย (bunny_head) กับ ผมกระต่ายสีเข้ม (ใช้โมเดลเดียวกันแต่เท็กซ์เจอร์ bunny_head_dark) ใช้ไอคอน bunny_head_icon กับทั้งสองแบบ",
        "files": [("wardrobe/bunny_head.geo.json", "model", "โมเดลหัว/ทรงผม"), ("wardrobe/bunny_head.png", "texture", "ลายผมปกติ"),
                  ("wardrobe/bunny_head_dark.png", "texture", "ลายผมสีเข้ม"), ("wardrobe/bunny_head_icon.png", "icon", "รูปปุ่มในเมนูตู้")],
        "checks": [
            ("มีหมวดตู้เสื้อผ้า", lambda s, pt, b: len((s.get("wardrobe") or {}).get("categories", [])) >= 1),
            ("2 แบบ", lambda s, pt, b: any(len(c["options"]) == 2 for c in (s.get("wardrobe") or {}).get("categories", []))),
            ("ใช้เท็กซ์เจอร์สองแบบ", lambda s, pt, b: {o.get("texture") for c in (s.get("wardrobe") or {}).get("categories", []) for o in c["options"]}
                >= {"bunny_head.png", "bunny_head_dark.png"}),
            ("มีไอเทมเปิดตู้", lambda s, pt, b: any(i.get("wardrobe") for i in s.get("items", []))),
            ("สร้าง player.json + property", lambda s, pt, b: file_exists(b, "BP/entities/player.json") and
                "wd_" in (b / "BP/entities/player.json").read_text(encoding="utf-8")),
            ("render controller ตู้", lambda s, pt, b: glob_any(b, "RP/render_controllers/*wardrobe*.json")),
            ("ตัวจำลอง: เปิดตู้ได้", lambda s, pt, b: any((d.get("total") or {}).get("forms", 0) > 0 for d in ((pt or {}).get("items") or {}).values())),
        ],
    },
    {
        "id": "edit_book", "category": "skill", "edit_of": "skill_book",
        "request": "แก้: สกิล1 ดาเมจเป็น 15 และเพิ่มสกิลที่ 4 เป็นวาร์ปไปข้างหน้า 10 บล็อก คูลดาวน์ 8 วิ",
        "files": [],
        "checks": [
            ("มี 4 สกิล", lambda s, pt, b: len(s.get("skills", [])) == 4),
            ("สกิลเดิมยังอยู่ (ฟ้าผ่า)", lambda s, pt, b: has_do(all_steps(s), "lightning")),
            ("ดาเมจ 15 ในสกิล1", lambda s, pt, b: bool(s.get("skills")) and has_do(walk_steps(s["skills"][0]["steps"]), "damage", amount=15)),
            ("มีวาร์ป 10", lambda s, pt, b: has_do(all_steps(s), "blink", distance=10)),
            ("ไอเทมมี 4 สกิล", lambda s, pt, b: any(len(i.get("skills", [])) == 4 for i in s.get("items", []))),
        ],
    },
]


# ------------------------------------------------------------------ #
def run_one(sc, cfg, planner, reviewer, tag, projects):
    slug_name = f"_test_{sc['id']}_{tag}"
    t0 = time.time()
    if sc.get("edit_of"):
        base = projects.get(sc["edit_of"])
        if not base:
            return {"error": f"ต้องรัน {sc['edit_of']} ก่อน", "pass": False, "checks": []}
        p = Project.load(base)
        # ทำสำเนาโปรเจกต์ต้นทาง แล้วแก้บนสำเนา (ต้นฉบับจะได้ไว้ดูผล)
        dst = p.dir.parent / f"{p.dir.name}_edit"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(p.dir, dst)
        data = json.loads((dst / "project.json").read_text(encoding="utf-8"))
        data["slug"] = dst.name
        (dst / "project.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        p = Project.load(dst.name)
        res = Pipeline(p, cfg, planner=planner, reviewer=reviewer).run(sc["request"], edit=True)
    else:
        for old in config.WORKSPACE.glob(slug_name + "*"):
            for _ in range(5):            # Windows ล็อกไฟล์ที่เพิ่งเขียนชั่วครู่ (แอนตี้ไวรัส/ตัวทำดัชนี) → ลองซ้ำ
                shutil.rmtree(old, ignore_errors=True)
                if not old.exists():
                    break
                time.sleep(1)
        p = Project.create(slug_name, sc["category"])
        for rel, role, note in sc["files"]:
            e = p.import_path(FX / rel)[0]
            p.set_file(e["name"], role, note)
        res = Pipeline(p, cfg, planner=planner, reviewer=reviewer).run(sc["request"])
        projects[sc["id"]] = p.slug
    p.reload()
    spec = p.data.get("spec") or {}
    pt = p.data.get("playtest")
    checks = [{"name": "แพ็กผ่านตัวตรวจ (0 error)", "ok": bool(res.get("ok"))}]
    for name, fn in sc["checks"]:
        try:
            ok = bool(fn(spec, pt, p.build_dir)) if spec else False
        except Exception as e:
            ok = False
            name += f" (เช็คพัง: {e})"
        checks.append({"name": name, "ok": ok})
    st = res.get("stats") or {}
    return {"id": sc["id"], "request": sc["request"], "project": p.slug, "pass": all(c["ok"] for c in checks),
            "checks": checks, "seconds": round(time.time() - t0), "planner_calls": st.get("planner_calls", 0),
            "reviewer_calls": st.get("reviewer_calls", 0), "spec_errors": st.get("spec_errors", []),
            "review_rounds": st.get("review_rounds", 0), "presets_used": st.get("presets_used", 0),
            "error": res.get("error", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--swap", action="store_true", help="สลับหน้าที่ด้วย: นักวางแผน↔ผู้ตรวจ")
    ap.add_argument("--no-review", action="store_true")
    args = ap.parse_args()
    cfg = config.load()
    if args.no_review:
        cfg["review_rounds"] = 0
    pairs = [(cfg["planner"], cfg["reviewer"])]
    if args.swap:
        pairs.append((cfg["reviewer"], cfg["planner"]))
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    todo = [s for s in SCENARIOS if not only or s["id"] in only or (s.get("edit_of") in only and s["id"] in only)]
    runs = []
    for rnd in range(1, args.rounds + 1):
        for planner, reviewer in pairs:
            tag = f"r{rnd}_{planner.split(':')[0][:6]}"
            projects = {}
            for sc in todo:
                print(f"\n▶ รอบ {rnd} | 🧠 {planner} + 🔍 {reviewer} | โจทย์ {sc['id']}", flush=True)
                r = run_one(sc, cfg, planner, reviewer, tag, projects)
                r.update({"round": rnd, "planner": planner, "reviewer": reviewer})
                runs.append(r)
                mark = "ผ่าน ✓" if r["pass"] else "ไม่ผ่าน ✗"
                print(f"  → {mark} ({r.get('seconds')} วิ, ทางลัด {r.get('presets_used', 0)}) "
                      + " ".join(("✓" if c["ok"] else "✗") + c["name"] for c in r["checks"]), flush=True)
                write_report(runs)
    passed = sum(r["pass"] for r in runs)
    print(f"\nสรุป: ผ่าน {passed}/{len(runs)}")


def write_report(runs):
    passed = sum(r["pass"] for r in runs)
    rep = {"finished": time.strftime("%Y-%m-%d %H:%M"), "total": len(runs), "passed": passed, "runs": runs}
    (ROOT / "tests" / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# ผลทดสอบ AI ({rep['finished']})", "", f"ผ่าน **{passed}/{len(runs)}**", "",
             "| รอบ | นักวางแผน | ผู้ตรวจ | โจทย์ | ผล | เวลา | วางแผน/ตรวจ | ไม่ผ่านข้อ |", "|---|---|---|---|---|---|---|---|"]
    for r in runs:
        bad = ", ".join(c["name"] for c in r["checks"] if not c["ok"]) or "-"
        lines.append(f"| {r['round']} | {r['planner']} | {r['reviewer']} | {r['id']} | {'✅' if r['pass'] else '❌'} | {r['seconds']}s "
                     f"| {r['planner_calls']}/{r['reviewer_calls']} | {bad}{(' — ' + r['error'][:120]) if r.get('error') else ''} |")
    (ROOT / "tests" / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

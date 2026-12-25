# -*- coding: utf-8 -*-
"""
import_rig_anims.py — ดึงท่าที่ผู้ใช้ทำใน rig (.bbmodel ในโฟลเดอร์แพ็ก) เข้าไฟล์ .animation.json ของแพ็ก  (20 ต.ค. 2026)
  ผู้ใช้: "อนิเมชั่นบางส่วนที่ผมทำแล้วใน bbmodel มันไม่มาด้วยอะ เอามาให้หน่อย ของ glotic"
    (เซฟโปรเจกต์ใน Blockbench แล้ว แต่ไม่ได้ Save Animation ลงไฟล์ — ท่าใหม่เลยอยู่แค่ใน .bbmodel)
  แปลงคลิปด้วย bb_anim.clip_from_bb (ตรงกับที่ Blockbench export — เทียบแล้วทุกค่า)
  แทนเฉพาะข้อความของคลิปนั้นในไฟล์ (คลิปอื่นในไฟล์ไม่เปลี่ยนแม้แต่ตัวอักษร) / คีย์อื่นของคลิปในไฟล์ (anim_time_update ฯลฯ) เก็บไว้
  สำรองไฟล์ก่อนแก้ -> _backup/import_rig_anims_<เวลา>/

  python tools/import_rig_anims.py gothic-model.bbmodel                 = ดูว่าคลิปไหนใน rig ต่างจากไฟล์ (ไม่แก้)
  python tools/import_rig_anims.py gothic-model.bbmodel Run-Gothic ...  = ดูเฉพาะคลิปที่บอก
  เติม --apply = เขียนจริง
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import bb_anim  # noqa: E402
import bbjson  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
PACK = WORK / "EpicFight - YKatana - Scythe"
ANIM = PACK / "RP/animations"
PREFIX = "animation.player_Epic_Fight."


def _eq(a, b, tol=1e-4):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b))
    return a == b


def _norm_bone(v):
    """scale ค่าเดียว = [s, s, s] (Blockbench export แบบไหนก็ได้ ความหมายเท่ากัน)"""
    if not isinstance(v, dict):
        return v
    out = {}
    for k, x in v.items():
        out[k] = [x, x, x] if k == "scale" and isinstance(x, (int, float)) else x
    return out


def same_clip(a, b):
    ba, bb = a.get("bones", {}), b.get("bones", {})
    if set(ba) != set(bb) or not all(_eq(_norm_bone(ba[k]), _norm_bone(bb[k])) for k in ba):
        return False
    return _eq(float(a.get("animation_length") or 0), float(b.get("animation_length") or 0)) and a.get("loop") == b.get("loop")


def file_clips():
    out = {}
    for f in sorted(ANIM.rglob("*.json")):
        for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
            out.setdefault(k, []).append((f, c))
    return out


def span(text, key):
    """(a, b) ของ object คลิป "key": { ... } ในข้อความ (a = ตัว { / b = หลัง } ที่ปิด)"""
    tag = json.dumps(key, ensure_ascii=False) + ":"
    i = text.find(tag)
    if i < 0 or text.find(tag, i + 1) >= 0:
        raise SystemExit(f"✘ หา {key} ในไฟล์ไม่เจอ / เจอเกิน 1 ที่")
    a = text.index("{", i + len(tag))
    depth, j, ins, esc = 0, a, False, False
    while j < len(text):
        ch = text[j]
        if ins:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                ins = False
        elif ch == '"':
            ins = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return a, j + 1
        j += 1
    raise SystemExit(f"✘ {key}: วงเล็บไม่ปิด")


def merged(old, new):
    """คีย์ของคลิปเดิมในไฟล์ (ลำดับเดิม) + ค่า loop / animation_length / bones จาก rig"""
    out = {}
    for k in old:
        if k in ("loop", "animation_length", "bones"):
            if k in new:
                out[k] = new[k]
        else:
            out[k] = old[k]
    for k in ("loop", "animation_length", "bones"):
        if k in new and k not in out:
            out[k] = new[k]
    return out


def main(argv):
    apply = "--apply" in argv
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    rig = PACK / args[0]
    want = [PREFIX + n if not n.startswith("animation.") else n for n in args[1:]]
    anims = bb_anim.load(rig)
    have = file_clips()
    plan = []
    for name, a in anims.items():
        if want and name not in want:
            continue
        clip = bb_anim.clip_from_bb(a)
        hv = have.get(name)
        if not hv:
            print(f"  ไม่มีในไฟล์   {name[len(PREFIX):]}  (path ใน rig: {a.get('path')}) — ยังไม่รองรับคลิปใหม่ ข้าม")
            continue
        if len(hv) > 1:
            print(f"  ✘ {name}: มีหลายไฟล์ {[str(f.relative_to(PACK)) for f, _ in hv]} — ข้าม")
            continue
        f, old = hv[0]
        if same_clip(old, clip):
            print(f"  ตรงกันแล้ว    {name[len(PREFIX):]}")
            continue
        keys = sum(len(an.get("keyframes") or []) for an in (a.get("animators") or {}).values())
        print(f"  ต่าง          {name[len(PREFIX):]}  -> {f.relative_to(PACK).as_posix()}  (rig คีย์ {keys} / ยาว {a.get('length')})")
        plan.append((name, f, old, clip))
    for n in want:
        if n not in anims:
            print(f"  ✘ rig ไม่มีคลิป {n}")
    if not apply or not plan:
        if plan:
            print("(ดูอย่างเดียว — เติม --apply เพื่อเขียน)")
        return
    bk = WORK / "_backup" / f"import_rig_anims_{time.strftime('%Y%m%d-%H%M%S')}"
    by_file = {}
    for name, f, old, clip in plan:
        by_file.setdefault(f, []).append((name, old, clip))
    for f, items in by_file.items():
        raw = f.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        text = raw.replace("\r\n", "\n")
        before = jsonc.load(str(f))["animations"]
        for name, old, clip in items:
            a, b = span(text, name)
            line = text.rfind("\n", 0, a) + 1
            ind = len(text[line:a]) - len(text[line:a].lstrip("\t"))
            new = merged(old, clip)
            text = text[:a] + bbjson.dumps(new, ind) + text[b:]
        data = json.loads(text)["animations"]
        names = {n for n, _, _ in items}
        for k in before:
            if k not in names and json.dumps(before[k], sort_keys=True) != json.dumps(data.get(k), sort_keys=True):
                raise SystemExit(f"✘ {f.name}: คลิปอื่น ({k}) เปลี่ยน — ไม่เขียน")
        for name, old, clip in items:
            if not same_clip(data[name], clip):
                raise SystemExit(f"✘ {f.name}: {name} เขียนแล้วไม่ตรง rig — ไม่เขียน")
        dst = bk / f.relative_to(WORK)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
        f.write_bytes(text.replace("\n", nl).encode("utf-8"))
        print(f"เขียน {f.relative_to(PACK).as_posix()}: {', '.join(n[len(PREFIX):] for n in names)}")
    print(f"สำรองไฟล์เดิม: {bk}")


if __name__ == "__main__":
    main(sys.argv[1:])

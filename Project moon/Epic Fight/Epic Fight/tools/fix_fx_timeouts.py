# -*- coding: utf-8 -*-
r"""
fix_fx_timeouts.py — mb_fx: state fx_skill_N ออกเองตามเวลา (กันค้าง) ต้องไม่สั้นกว่าท่าสกิล  (23 ต.ค. 2026 20:10)
  ผู้ใช้: "ทำไมมีเสียงซ้อนกันอะ" + "กีต้านะ"
  สาเหตุ: state fx_skill_N ออกไป off เมื่อ q.life_time - v.mb_fx_st >= X แต่ off กลับเข้า fx_skill_N ทันทีถ้ายังอยู่ในสกิล
    -> X สั้นกว่าท่า = เล่นคลิปใหม่ (เสียงทั้งท่าดังซ้ำซ้อน) ทุก X วิ — กีตาร์ s2 (ท่า 5.45, X 2.15 = ดัง 3 รอบ) / s3 (4.45, X 2.65)
    X เป็นค่าเก่าตอนท่ายังสั้น ไม่ได้ตามตอนท่ายาวขึ้น / ตัวอื่นที่เจอด้วย: คาตานะ Yume s2 (2.35 / 2.25) s3 (5.83 / 5.65) /
    ธนู s2 (1.25 / 0.85 — particle ตอนยิงวิ 1.0 ไม่เคยถึง ไปออกหลังเข้าใหม่)
  แก้: X = ความยาวท่า (skill_len.js) + 0.15 เฉพาะตัวที่สั้นกว่าท่า (ตัวอื่นไม่แตะ)
  python tools/fix_fx_timeouts.py [แพ็ก] [--dry]      ไม่ใส่แพ็ก = แพ็กหลัก
"""
import glob
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402

WORK = TOOLS.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PACK = Path(args[0]) if args else _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
DRY = "--dry" in sys.argv
PAD = 0.15


def main():
    acs = glob.glob(str(PACK / "RP" / "animation_controllers" / "**" / "mb_fx.ac.json"), recursive=True)
    lens_f = glob.glob(str(PACK / "BP" / "scripts" / "**" / "skill_len.js"), recursive=True)
    if len(acs) != 1 or len(lens_f) != 1:
        raise SystemExit(f"✘ หา mb_fx.ac.json / skill_len.js ไม่เจอ (เจอ {len(acs)} / {len(lens_f)})")
    ac, lf = Path(acs[0]), Path(lens_f[0])
    lens = {int(k): float(v) for k, v in re.findall(r"(\d+)\s*:\s*([\d.]+)", lf.read_text(encoding="utf-8"))}
    raw = ac.read_bytes().decode("utf-8")
    st = jsonc.loads(raw)["animation_controllers"]["controller.animation.mb_fx"]["states"] if hasattr(jsonc, "loads") \
        else jsonc.load(str(ac))["animation_controllers"]["controller.animation.mb_fx"]["states"]
    text, fixed = raw, []
    for name in st:
        m = re.match(r"fx_skill_(\d+)$", name)
        if not m or int(m.group(1)) not in lens:
            continue
        n = int(m.group(1))
        pat = re.compile(r'("' + name + r'"\s*:\s*\{\s*"animations".*?v\.mb_fx_st\s*>=\s*)([\d.]+)', re.S)
        mm = pat.search(text)
        if not mm:
            continue
        cur, want = float(mm.group(2)), round(lens[n] + PAD, 3)
        if cur >= lens[n]:
            continue
        text = text[:mm.start(2)] + f"{want:g}" + text[mm.end(2):]
        fixed.append(f"skill {n}: {cur:g} -> {want:g} (ท่า {lens[n]:g})")
    if not fixed:
        print(f"{PACK.name}: state ทุกตัวยาวพอแล้ว")
        return
    jsonc.strip(text)
    import json
    json.loads(jsonc.strip(text))
    print(f"{PACK.name}: " + " / ".join(fixed))
    if DRY:
        return
    bk = WORK / "_backup" / f"fx_timeouts_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ac, bk / ac.name)
    ac.write_bytes(text.encode("utf-8"))
    print(f"  สำรอง {bk}")


if __name__ == "__main__":
    main()

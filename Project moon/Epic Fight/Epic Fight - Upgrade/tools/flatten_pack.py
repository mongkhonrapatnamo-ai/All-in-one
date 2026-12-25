# -*- coding: utf-8 -*-
"""
flatten_pack.py — สำเนาแพ็กแบบ "ไม่แยกโฟลเดอร์ย่อย" (ย้อน reorg_pack) ไว้ส่งต่อให้แพ็กที่ยังเป็นโครงเดิม  (21 ต.ค. 2026)
  ใช้กับ: ตู้เสื้อผ้า EpicFight-Wardrobe (โครงเดิม + โปรแกรมตู้เขียนไฟล์ตามที่เดิม) — merge_into_wardrobe รวม 3 ทางทีละ path
          ถ้าส่งแพ็กแยกโฟลเดอร์ไปตรง ๆ ทุกไฟล์ที่ย้าย = "ลบ + ไฟล์ใหม่" -> ไฟล์ที่ตู้แก้เองชนหมด
  ทำ: คัดลอก RP/BP ไป dst — ไฟล์ที่ reorg ย้าย (โฟลเดอร์ใน packpaths.SPLIT/<หมวดตามกฎ>/<ไฟล์>) กลับไปอยู่ชั้นเดิม
      path ลาย particle (textures/particle/<หมวด>/x) / เสียง (sounds/mb/<หมวด>/x) ในไฟล์ข้อความ -> แบบเดิม / import สคริปต์คำนวณใหม่
      ชื่อไฟล์ชนกันตอนรวมชั้น = หยุด / ต้นทางไม่ถูกแตะ
  python tools/flatten_pack.py <แพ็กต้นทาง> <ปลายทาง>   (ปลายทางต้องว่างหรือไม่มี)
"""
import os
import re
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as pp  # noqa: E402

TEXT_EXT = {".json", ".js", ".material", ".lang", ".txt"}


def flat_rel(side, rel):
    """path แบบแยกหมวด -> แบบเดิม (เฉพาะไฟล์ที่กฎ reorg จะย้ายไปหมวดนั้นจริง)"""
    for folder in pp.SPLIT.get(side, ()):
        pre = folder + "/"
        if rel.startswith(pre):
            rest = rel[len(pre):].split("/")
            if len(rest) == 2 and pp.category(side, folder, rest[1]) == rest[0]:
                return f"{folder}/{rest[1]}"
    return rel


def flatten(src, dst):
    src, dst = Path(src), Path(dst)
    if dst.exists() and any(dst.iterdir()):
        raise SystemExit(f"✘ ปลายทางมีของอยู่แล้ว: {dst}")
    seen = {}
    moved = 0
    for side in ("RP", "BP"):
        base = src / side
        for p in sorted(base.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            rel = p.relative_to(base).as_posix()
            new = flat_rel(side, rel)
            key = f"{side}/{new}".lower()
            if key in seen:
                raise SystemExit(f"✘ ชื่อชนตอนรวมชั้น: {side}/{rel} กับ {seen[key]}")
            seen[key] = f"{side}/{rel}"
            out = dst / side / new
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out)
            moved += new != rel
    # path ในเนื้อไฟล์
    tex_rx = re.compile(r"textures/particle/([A-Za-z0-9_]+)/([A-Za-z0-9_.\-]+)")
    snd_rx = re.compile(r"sounds/mb/([A-Za-z0-9_]+)/([A-Za-z0-9_.\-]+)")
    nref = 0
    for p in dst.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue

        def tex(m):
            return f"textures/particle/{m.group(2)}" if pp.category("RP", "textures/particle", m.group(2)) == m.group(1) else m.group(0)

        def snd(m):
            return f"sounds/mb/{m.group(2)}" if pp.category("RP", "sounds/mb", m.group(2)) == m.group(1) else m.group(0)
        t2 = snd_rx.sub(snd, tex_rx.sub(tex, text))
        if t2 != text:
            nref += 1
            p.write_bytes(t2.encode("utf-8"))
    # import สคริปต์ (ชื่อโมดูลไม่ซ้ำกัน -> คำนวณ path สัมพัทธ์ใหม่จากที่อยู่ใหม่)
    root = dst / "BP/scripts"
    where = {p.stem: p.parent for p in root.rglob("*.js")}
    rx = re.compile(r'''(\bfrom\s*|\bimport\s*)(["'])(\.{1,2}/[A-Za-z0-9_./]+?)\2''')
    nimp = 0
    for p in root.rglob("*.js"):
        text = p.read_text(encoding="utf-8")

        def sub(m):
            nonlocal nimp
            spec = m.group(3)
            name = spec.rstrip("/").split("/")[-1]
            name = name[:-3] if name.endswith(".js") else name
            tgt = where.get(name)
            if tgt is None:
                return m.group(0)
            new = os.path.relpath(tgt / name, p.parent).replace("\\", "/")
            if not new.startswith("."):
                new = "./" + new
            if spec.endswith(".js"):
                new += ".js"
            if new == spec:
                return m.group(0)
            nimp += 1
            return f"{m.group(1)}{m.group(2)}{new}{m.group(2)}"
        t2 = rx.sub(sub, text)
        if t2 != text:
            p.write_text(t2, encoding="utf-8", newline="")
    return moved, nref, nimp


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    moved, nref, nimp = flatten(argv[0], argv[1])
    print(f"รวมชั้น {moved} ไฟล์ / แก้ path ในไฟล์ {nref} / import {nimp} จุด -> {argv[1]}")


if __name__ == "__main__":
    main(sys.argv[1:])

# -*- coding: utf-8 -*-
"""
reorg_pack.py — ย้ายไฟล์ในแพ็กหลักเข้าโฟลเดอร์ย่อยตามอาวุธ (กฎใน tools/packpaths.py) + แก้ทุกที่ที่อ้างด้วย path  (20 ต.ค. 2026)
  ผู้ใช้: "แยกไฟล์แยกเป็นโฟลเดอร์ให้หน่อย แยกเป็นหมวดหมู่ไว้ทั้ง rp bp" (เลือก: แยกตามอาวุธ / ปิด Blockbench แล้ว)
  python tools/reorg_pack.py           ดูแผน (ไม่แก้อะไร)
  python tools/reorg_pack.py --apply   สำรอง RP / BP / rig ทั้งหมด -> ย้ายไฟล์ -> แก้ path ที่อ้าง:
     ลาย particle ("textures/particle/<ชื่อ>") ใน JSON ทุกไฟล์ของ RP / เสียง ("sounds/mb/<ชื่อ>") ใน sound_definitions.json /
     import ในสคริปต์ BP/scripts / path ท่าใน rig (*.bbmodel ในโฟลเดอร์แพ็ก — Save All เขียนลงที่ใหม่)
  รันซ้ำได้: ไฟล์ที่ tools รุ่นเก่าเขียนไว้ชั้นบนของโฟลเดอร์ที่แยก จะถูกย้ายเข้าหมวด + แก้ path ให้อีกรอบ (pack_mcaddon.py เรียกก่อนแพ็ก)
"""
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as pp  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
PACK = WORK / "EpicFight - YKatana - Scythe"
OWNER = {"skill_axe.js": "axe", "skill_dagger.js": "dagger", "skill_katana.js": "katana", "skill_spear.js": "spear",
         "skill_ykatana.js": "ykatana", "skill_guitar.js": "guitar", "skill_gothic.js": "gothic", "skill_shield.js": "shield",
         "bow.js": "bow", "lance_throw.js": "lance", "demon_spell.js": "demon_spell"}


def say(m):
    print(m)


def plan():
    moves = []
    for side, folders in pp.SPLIT.items():
        for folder in folders:
            d = PACK / side / folder
            if not d.is_dir():
                continue
            for f in sorted(d.iterdir()):
                if not f.is_file():
                    continue
                new = pp.cat_rel(side, f"{folder}/{f.name}")
                if new != f"{folder}/{f.name}":
                    moves.append((f, PACK / side / new))
    return moves


def read(p):
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig"), bom


def write(p, text, bom):
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))


def check_owners():
    """particle ที่สคริปต์ปล่อย: หมวดตามกฎ ต้องตรงกับเจ้าของ (สคริปต์อาวุธ) — ไม่ตรง = กฎผิด หยุดก่อน"""
    js = {p.name: p.read_text(encoding="utf-8") for p in (PACK / "BP/scripts").rglob("*.js")}
    bad = []
    for f in (PACK / "RP/particles").rglob("*.json"):
        try:
            ident = json.loads(re.sub(r"^\s*//.*$", "", read(f)[0], flags=re.M))["particle_effect"]["description"]["identifier"]
        except Exception:
            continue
        owners = {OWNER[n] for n, t in js.items() if n in OWNER and f'"{ident}"' in t}
        cat = pp.category("RP", "particles", f.name)
        if len(owners) == 1 and cat not in owners:
            bad.append(f"{f.name}: กฎ = {cat} แต่สคริปต์ที่ใช้ = {owners}")
    return bad


def fix_texture_refs():
    n, files, missing = 0, 0, set()
    rx = re.compile(r'"(textures/particle/[^"/]+)"')
    for p in (PACK / "RP").rglob("*.json"):
        text, bom = read(p)
        if "textures/particle/" not in text:
            continue
        cnt = [0]

        def sub(m):
            new = pp.ref_texture(m.group(1))
            if new != m.group(1):
                cnt[0] += 1
            return f'"{new}"'
        t2 = rx.sub(sub, text)
        for ref in re.findall(r'"(textures/particle/[^"]+)"', t2):
            if not any((PACK / "RP" / (ref + ext)).exists() for ext in (".png", ".tga")):
                missing.add(ref)
        if cnt[0]:
            write(p, t2, bom)
            n += cnt[0]
            files += 1
    return n, files, missing


def fix_sound_refs():
    p = PACK / "RP/sounds/sound_definitions.json"
    text, bom = read(p)
    cnt = [0]

    def sub(m):
        new = pp.ref_sound(m.group(1))
        if new != m.group(1):
            cnt[0] += 1
        return f'"{new}"'
    t2 = re.sub(r'"(sounds/mb/[^"/]+)"', sub, text)
    missing = [r for r in re.findall(r'"name"\s*:\s*"(sounds/mb/[^"]+)"', t2)
               if not any((PACK / "RP" / (r + e)).exists() for e in (".ogg", ".wav", ".fsb"))]
    if cnt[0]:
        write(p, t2, bom)
    return cnt[0], missing


def fix_imports():
    root = PACK / "BP/scripts"
    where = {p.stem: p.parent for p in root.rglob("*.js")}
    n = 0
    rx = re.compile(r'''(\bfrom\s*|\bimport\s*)(["'])(\.{1,2}/[A-Za-z0-9_./]+?)\2''')
    for p in root.rglob("*.js"):
        text, bom = read(p)

        def sub(m):
            nonlocal n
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
            n += 1
            return f"{m.group(1)}{m.group(2)}{new}{m.group(2)}"
        t2 = rx.sub(sub, text)
        if t2 != text:
            write(p, t2, bom)
    return n


def fix_rigs():
    out = []
    for rig in sorted(PACK.glob("*.bbmodel")):
        d = json.loads(rig.read_text(encoding="utf-8"))
        n = 0
        for a in d.get("animations") or []:
            path = a.get("path") or ""
            if path.startswith("RP/"):
                new = "RP/" + pp.cat_rel("RP", path[3:])
                if new != path:
                    a["path"] = new
                    n += 1
        if n:
            rig.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            out.append(f"{rig.name} {n}")
    return out


def normalize():
    """(pack_mcaddon.py เรียกก่อนแพ็ก) ไฟล์ที่ tools รุ่นเก่าเขียนไว้ชั้นบน -> ย้ายเข้าหมวด + แก้ path ที่อ้าง — ไม่มีอะไรต้องแก้ = ไม่แตะ"""
    moves = plan()
    out = []
    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            bk = WORK / "_backup" / f"reorg_stray_{time.strftime('%Y%m%d-%H%M%S')}" / dst.relative_to(PACK)
            bk.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, bk)                    # ของเดิมในหมวดเก็บไว้ ของที่ tool เพิ่งเขียน (ชั้นบน) ใหม่กว่า -> แทน
        src.replace(dst)
        out.append(dst.relative_to(PACK).as_posix())
    n_tex = fix_texture_refs()[0]
    n_snd = fix_sound_refs()[0]
    n_imp = fix_imports()
    rigs = fix_rigs()
    return out, n_tex, n_snd, n_imp, rigs


def main():
    apply = "--apply" in sys.argv
    moves = plan()
    bad = check_owners()
    if bad:
        raise SystemExit("✘ กฎหมวด particle ไม่ตรงกับสคริปต์ที่ใช้:\n  " + "\n  ".join(bad))
    by = {}
    for src, dst in moves:
        key = dst.parent.relative_to(PACK).as_posix()
        by[key] = by.get(key, 0) + 1
    say(f"ย้าย {len(moves)} ไฟล์ -> {len(by)} โฟลเดอร์")
    for k in sorted(by):
        say(f"  {k}: {by[k]}")
    clash = [(s, d) for s, d in moves if d.exists() and d.read_bytes() != s.read_bytes()]
    if clash:
        raise SystemExit("✘ ที่ปลายทางมีไฟล์ชื่อเดียวกันแต่เนื้อไม่เหมือน (ดูก่อน):\n  " + "\n  ".join(f"{s} -> {d}" for s, d in clash[:20]))
    if not apply:
        say("(ดูแผนอย่างเดียว — ย้ายจริง: --apply)")
        return
    if True:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        bk = WORK / "_backup" / f"reorg_{stamp}"
        if moves:
            bk.mkdir(parents=True, exist_ok=True)
            for side in ("RP", "BP"):
                shutil.copytree(PACK / side, bk / side)
            for rig in PACK.glob("*.bbmodel"):
                shutil.copy2(rig, bk / rig.name)
            say(f"สำรอง: {bk}")
        dup = []
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():                       # เนื้อเหมือนกัน (เช็กแล้ว) -> ของชั้นบนเก็บในสำรองแล้ว ลบทิ้งได้
                dup.append(src)
                src.unlink()
                continue
            src.replace(dst)
        say(f"ย้ายแล้ว {len(moves) - len(dup)} ไฟล์" + (f" (ซ้ำกับที่ย้ายไว้แล้ว {len(dup)})" if dup else ""))
        n, files, missing = fix_texture_refs()
        say(f"path ลาย particle: แก้ {n} จุดใน {files} ไฟล์" + (f" / ✘ หาไฟล์ไม่เจอ {sorted(missing)}" if missing else ""))
        n, miss = fix_sound_refs()
        say(f"path เสียง: แก้ {n} จุด" + (f" / ✘ หาไฟล์ไม่เจอ {miss}" if miss else ""))
        say(f"import สคริปต์: แก้ {fix_imports()} จุด")
        r = fix_rigs()
        say("rig: " + (" / ".join(r) if r else "path ท่าถูกอยู่แล้ว"))


if __name__ == "__main__":
    main()

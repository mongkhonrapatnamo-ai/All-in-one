# -*- coding: utf-8 -*-
"""สร้างชุดแยกเวอร์ชัน — พกไปลงเครื่องอื่นได้ทีละเวอร์ชัน (ดับเบิลคลิก install.bat ที่เดียวจบ)

    python agent\\release.py                    → release\\Addon Generator v1\\ + release\\Addon Generator v2\\
    python agent\\release.py v2                 → เฉพาะ v2
    python agent\\release.py --with-projects    → ก๊อปโปรเจกต์ใน workspace ที่ชื่อไม่ขึ้นต้น _ ไปด้วย
    python agent\\release.py --zip              → ทำ .zip ของแต่ละโฟลเดอร์ไว้ข้าง ๆ ด้วย
    python agent\\release.py --out=D:\\ที่อื่น   → เขียนที่อื่นแทน release\\
    python agent\\release.py --force            → สร้างทับแม้ในชุดเก่ามีงานที่ทำเพิ่มไว้ (โปรเจกต์ใหม่ / คลังพลัง)

ไม่ก๊อป: โฟลเดอร์ AI\\ (โมเดล ~55 GB — install.bat โหลดให้ หรือวาง AI\\ ไว้ในชุดเองก็ได้), __pycache__, log, รายงาน, โปรเจกต์ทดสอบ
ลบ/ทับเฉพาะโฟลเดอร์ที่มีไฟล์ป้าย .addon_generator_release (ที่ไฟล์นี้เขียน) — โฟลเดอร์ AI\\ ในชุดเก่าไม่ถูกลบ
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
AGENT = Path(__file__).resolve().parent
ROOT = AGENT.parent
KIT = AGENT / "release_kit"
MARK = ".addon_generator_release"
sys.path.insert(0, str(AGENT))

from core import config  # noqa: E402

AGENT_PARTS = ["core", "builders", "validators", "runtime", "templates", "knowledge", "server.py", "launcher.py"]
WEB_PARTS = {
    "v1": ["web/v1"],
    # v2 ฝังฟอร์มสร้างเร็วของ v1 ในแท็บ (/v1/?embed=quick) · Monaco = ตัวแก้โค้ด · three = สนามทดลอง 3 มิติ
    "v2": ["web/v2", "web/v1", "web/vendor/monaco", "web/vendor/three"],
}
TITLE = {"v1": "Addon Generator v1", "v2": "Addon Generator v2"}
SKIP_DIRS = {"__pycache__", ".trash", ".git", "node_modules"}
SKIP_SUFFIX = {".pyc", ".pyo", ".log"}
REQUIREMENTS = "jsonschema\npillow\n"


def _skip(p: Path) -> bool:
    return p.name in SKIP_DIRS if p.is_dir() else p.suffix.lower() in SKIP_SUFFIX


def _copy(src: Path, dst: Path) -> int:
    """ก๊อปไฟล์/โฟลเดอร์ (ข้าม cache/log) คืนจำนวนไฟล์"""
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return 1
    n = 0
    for p in sorted(src.iterdir()):
        if not _skip(p):
            n += _copy(p, dst / p.name)
    return n


def _rm(p: Path) -> None:
    def onerror(func, path, _exc):           # ไฟล์อ่านอย่างเดียว (เช่นจาก zip) → ปลดแล้วลบใหม่
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p, onerror=onerror)
    else:
        p.unlink()


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def _kit(name: str, ed: str, models: list[str], port: int) -> str:
    """ไฟล์ใน release_kit: แทน @@NAME@@ ฯลฯ · บรรทัดขึ้นต้น @v1 / @v2 = เฉพาะชุดนั้น"""
    text = (KIT / name).read_text(encoding="utf-8-sig")
    keep = []
    for line in text.splitlines():
        if line.startswith(("@v1 ", "@v2 ")) or line in ("@v1", "@v2"):
            if line[1:3] != ed:
                continue
            line = line[4:]
        keep.append(line)
    text = "\n".join(keep) + "\n"
    for k, v in {"NAME": TITLE[ed], "EDITION": ed, "PORT": str(port), "MODELS": ", ".join(models)}.items():
        text = text.replace(f"@@{k}@@", v)
    return text


def _write(p: Path, text: str, *, bom: bool = False, crlf: bool = False, ascii_only: bool = False) -> None:
    if ascii_only and not text.isascii():
        bad = sorted({c for c in text if not c.isascii()})
        raise SystemExit(f"✗ {p.name} ต้องเป็นตัวอักษรอังกฤษล้วน (cmd อ่านภาษาไทยในไฟล์ .bat เพี้ยน) — เจอ {''.join(bad)}")
    if crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8-sig" if bom else "utf-8"))


def _models(cfg: dict, ed: str) -> list[str]:
    keys = ["planner", "reviewer"] + (["assist_model", "chat_model", "edit_model"] if ed == "v2" else [])
    out = []
    for k in keys:
        if cfg.get(k) and cfg[k] not in out:
            out.append(cfg[k])
    return out


def _user_data(target: Path, mark: dict) -> list[str]:
    """งานที่ผู้ใช้ทำเพิ่มในชุดเก่า (จะหายถ้าสร้างทับ): โปรเจกต์ใหม่ · ไฟล์ .mcaddon ใน out · คลังพลังที่เปลี่ยน"""
    found = []
    shipped = set(mark.get("projects", []))
    ws = target / "workspace"
    for d in sorted(ws.iterdir()) if ws.is_dir() else []:
        if not d.name.startswith("_") and d.name not in shipped:
            found.append(f"workspace\\{d.name}")
    out = target / "out"
    for f in sorted(out.iterdir()) if out.is_dir() else []:
        if not f.name.startswith("_") and Path(f.name).stem not in shipped:
            found.append(f"out\\{f.name}")
    lib = target / "library" / "powers.json"
    if lib.is_file() and _sha(lib) != mark.get("library_sha"):
        found.append("library\\powers.json (คลังพลังของฉัน)")
    return found


def _clean(target: Path, force: bool) -> None:
    if not target.exists():
        return
    if not target.is_dir():
        raise SystemExit(f"✗ {target} เป็นไฟล์ ไม่ใช่โฟลเดอร์ — ไม่แตะ")
    mark_file = target / MARK
    if not mark_file.is_file():
        if any(target.iterdir()):
            raise SystemExit(f"✗ {target} มีอยู่แล้วและไม่ได้สร้างจากไฟล์นี้ (ไม่มีป้าย {MARK}) — ไม่ลบ ย้ายออกเองหรือใช้ --out=")
        return
    try:
        mark = json.loads(mark_file.read_text(encoding="utf-8"))
    except Exception:
        mark = {}
    user = _user_data(target, mark)
    if user and not force:
        raise SystemExit(f"✗ ใน {target} มีงานที่ทำเพิ่มไว้ (จะหายถ้าสร้างทับ):\n    " + "\n    ".join(user)
                         + "\n  ย้ายออกก่อน หรือรันใหม่พร้อม --force")
    for p in target.iterdir():
        if p.name == "AI":                    # โมเดลที่วางไว้เอง (ใหญ่มาก) — ไม่ลบ
            print(f"  · เก็บโฟลเดอร์ AI\\ เดิมไว้")
            continue
        _rm(p)


def _icon(dst: Path) -> bool:
    """ไอคอนของทางลัดบนเดสก์ท็อป (.ico) จากโลโก้ Moonveil Bunny — ไม่มี Pillow ก็ข้าม"""
    try:
        from PIL import Image
        img = Image.open(config.TEMPLATES / "pack_icon.png").convert("RGBA")
        img.save(dst, sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (16, 16)])
        return True
    except Exception as e:
        print(f"  ! ทำไอคอนไม่ได้ ({e}) — ทางลัดจะใช้ไอคอนธรรมดา")
        return False


def build(ed: str, out_dir: Path, cfg: dict, with_projects: bool, force: bool, make_zip: bool) -> Path:
    target = out_dir / TITLE[ed]
    print(f"\n▶ {TITLE[ed]}  →  {target}")
    _clean(target, force)
    target.mkdir(parents=True, exist_ok=True)
    n = 0
    for part in AGENT_PARTS:
        n += _copy(AGENT / part, target / "agent" / part)
    for part in WEB_PARTS[ed]:
        n += _copy(AGENT / part, target / "agent" / part)
    for f in sorted((ROOT / "tests").glob("*.py")):        # v1 มีแผงทดสอบ AI ที่รัน tests\run_tests.py
        n += _copy(f, target / "tests" / f.name)
    n += _copy(ROOT / "tests" / "fixtures", target / "tests" / "fixtures")
    n += _copy(ROOT / "library" / "powers.json", target / "library" / "powers.json")
    (target / "workspace").mkdir(exist_ok=True)
    (target / "out").mkdir(exist_ok=True)

    projects = []
    if with_projects:
        for d in sorted(config.WORKSPACE.iterdir()):
            if d.is_dir() and not d.name.startswith("_") and (d / "project.json").is_file():
                n += _copy(d, target / "workspace" / d.name)
                projects.append(d.name)
        print(f"  · โปรเจกต์: {', '.join(projects) or '(ไม่มี)'}")

    # ค่าตั้ง: ค่าที่ใช้อยู่ (ค่าเริ่ม + agent\config.json) + ชุดนี้
    ecfg = dict(cfg, edition=ed)
    (target / "agent" / "config.json").write_text(json.dumps(ecfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    models = _models(ecfg, ed)

    _write(target / "requirements.txt", REQUIREMENTS)
    _write(target / "start.bat", _kit("start.bat", ed, models, ecfg["port"]), crlf=True, ascii_only=True)
    _write(target / "install.bat", _kit("install.bat", ed, models, ecfg["port"]), crlf=True, ascii_only=True)
    # PowerShell 5.1 อ่าน .ps1 ที่ไม่มี BOM เป็น ANSI → ภาษาไทยเพี้ยน ต้องมี BOM
    _write(target / "install.ps1", _kit("install.ps1", ed, models, ecfg["port"]), bom=True, crlf=True)
    _write(target / "README.txt", _kit("README.txt", ed, models, ecfg["port"]), bom=True, crlf=True)
    _icon(target / "agent" / "app.ico")

    mark = {"edition": ed, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "projects": projects,
            "library_sha": _sha(target / "library" / "powers.json")}
    (target / MARK).write_text(json.dumps(mark, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    size = sum(f.stat().st_size for f in target.rglob("*") if f.is_file() and "AI" not in f.relative_to(target).parts[:1])
    print(f"  ✓ {n} ไฟล์ · {size / 1e6:.1f} MB · โมเดลที่ install.bat จะโหลด: {', '.join(models)}")

    if make_zip:
        z = out_dir / f"{TITLE[ed]}.zip"
        if z.exists():
            z.unlink()
        if (target / "AI").exists():
            print("  · zip ไม่รวมโฟลเดอร์ AI\\")
        import zipfile
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in sorted(target.rglob("*")):
                rel = f.relative_to(out_dir)
                if f.is_file() and rel.parts[1:2] != ("AI",):
                    zf.write(f, rel.as_posix())
        print(f"  ✓ {z.name} · {z.stat().st_size / 1e6:.1f} MB")
    return target



def main(argv: list[str]) -> None:
    eds = [a for a in argv if a in ("v1", "v2")] or ["v1", "v2"]
    out_dir = Path(next((a.split("=", 1)[1] for a in argv if a.startswith("--out=")), ROOT / "release")).resolve()
    if out_dir == ROOT or ROOT in out_dir.parents and out_dir.parts[len(ROOT.parts)] != "release":
        raise SystemExit(f"✗ --out ต้องอยู่นอกโปรเจกต์ หรือใต้ {ROOT / 'release'}")
    cfg = config.load()
    cfg["port"] = int(cfg.get("port") or 1560)
    print(f"สร้างชุดแยกเวอร์ชัน → {out_dir}")
    for ed in eds:
        build(ed, out_dir, cfg, "--with-projects" in argv, "--force" in argv, "--zip" in argv)
    print("\nเสร็จแล้ว — ก๊อปโฟลเดอร์ชุดที่ต้องการไปเครื่องอื่น แล้วดับเบิลคลิก install.bat")


if __name__ == "__main__":
    main(sys.argv[1:])

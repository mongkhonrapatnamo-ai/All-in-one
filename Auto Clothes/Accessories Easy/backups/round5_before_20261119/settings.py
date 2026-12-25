"""
settings.py — หน้า "ตั้งค่าแอดออน" ในเว็บ (ไม่ต้องเปิด CMD / แก้ไฟล์เอง)
================================================================
  [1] get_settings()      ค่าปัจจุบัน + ที่อยู่ที่หาเจออัตโนมัติ
  [2] apply_settings()    ตรวจค่าที่แก้ (ชื่อ, คำอธิบาย, ผู้สร้าง, namespace, path ต่าง ๆ) แล้วบันทึก
  [3] pick_folder()       เปิดหน้าต่าง "เลือกโฟลเดอร์" ของ Windows (แยกโปรเซส ไม่ทำให้เว็บค้าง)
  [4] ไอคอนแอดออน (หน้าปก) — เก็บที่ data/pack_icon.png (+ data/world_icon.jpeg สำหรับโลกทดสอบ)
"""
import base64
import re
import shutil
import subprocess
import sys
from pathlib import Path

from common import DATA, ROOT, fallback_icon, load_config, log, models_dir, output_dir, pack_icon_png, png_size, \
    save_config, write_bytes

# namespace ที่ห้ามใช้: ของเกม + ของเทมเพลตแอดออนตัวอย่าง (ssr_tk81 / ssrskin) — ชนกันแล้วอนิเมชั่น/โมเดลไม่ขึ้น
RESERVED_NS = {"minecraft", "ssr", "ssrskin", "ssrtk81", "geometry", "animation", "controller", "particle", "item",
               "block", "entity", "textures", "models", "render", "variable", "query", "math", "v", "q", "c"}
PACK_ICON = DATA / "pack_icon.png"
WORLD_ICON = DATA / "world_icon.jpeg"
WARDROBE_ICON = DATA / "wardrobe_icon.png"


# ─────────────────────────────────────────────────────────────
# [1] อ่านค่า
# ─────────────────────────────────────────────────────────────
def get_settings():
    import gametest
    conf = load_config()
    info = gametest.paths_info(conf)
    return {
        "addon_name": conf["addon_name"], "description": conf["description"], "author": conf["author"],
        "namespace": conf["namespace"], "models_folder": conf["models_folder"],
        "output_folder": conf["output_folder"], "minecraft_folder": conf["minecraft_folder"],
        "auto_build": conf["auto_build"], "keep_backups": conf["keep_backups"], "lock_code": conf.get("lock_code", False),
        "owner_lock": bool(conf.get("owner_lock", False)), "owner_names": conf.get("owner_names") or [],
        "resolved": {"program": str(ROOT), "models": str(models_dir(conf)), "output": str(output_dir(conf))},
        "detected_minecraft": info["com_mojang"], "worlds": info["worlds"],
        "custom_icon": PACK_ICON.exists(),
    }


# ─────────────────────────────────────────────────────────────
# [2] บันทึกค่า
# ─────────────────────────────────────────────────────────────
def _check_folder(value, label, must_exist=False):
    v = str(value or "").strip().strip('"')
    if not v:
        raise ValueError(f"{label}: ห้ามว่าง")
    if any(ch in v for ch in '<>|?*'):
        raise ValueError(f"{label}: มีตัวอักษรที่ใช้ในชื่อโฟลเดอร์ไม่ได้")
    p = Path(v) if Path(v).is_absolute() else ROOT / v
    rp = p.resolve()
    # ห้ามใช้โฟลเดอร์ของโปรแกรมเอง (ไม่งั้นไฟล์แอดออนจะไปปนกับ START.bat / app / backups)
    if rp == ROOT.resolve() or rp.parent == rp:
        raise ValueError(f"{label}: ใช้โฟลเดอร์ของโปรแกรม/ไดรฟ์ทั้งไดรฟ์ไม่ได้ — สร้างโฟลเดอร์ย่อยแทน เช่น {ROOT / 'output'}")
    for bad in ("app", "data", "backups", "logs", ".vscode"):
        b = (ROOT / bad).resolve()
        if rp == b or b in rp.parents:
            raise ValueError(f"{label}: โฟลเดอร์ {bad} เป็นของโปรแกรม ใช้ไม่ได้")
    if must_exist and not p.is_dir():
        raise ValueError(f"{label}: ไม่พบโฟลเดอร์ {p}")
    if p.exists() and not p.is_dir():
        raise ValueError(f"{label}: {p} เป็นไฟล์ ไม่ใช่โฟลเดอร์")
    # เก็บแบบสั้น (relative) ถ้าอยู่ในโฟลเดอร์โปรแกรม -> ย้ายโฟลเดอร์ AddonWeb ไปที่อื่นก็ยังใช้ได้
    try:
        return str(p.resolve().relative_to(ROOT.resolve())).replace("\\", "/") or "."
    except ValueError:
        return str(p.resolve())


def apply_settings(body):
    conf = load_config()
    ch = {}
    notes = []
    if "addon_name" in body:
        name = str(body["addon_name"]).strip()
        if not name or len(name) > 40 or any(ch_ in name for ch_ in '<>:"/\\|?*'):
            raise ValueError('ชื่อแอดออนต้องยาว 1-40 ตัว และห้ามมี < > : " / \\ | ? *')
        ch["addon_name"] = name
    if "description" in body:
        d = str(body["description"]).strip()
        if len(d) > 200 or "\n" in d:
            raise ValueError("คำอธิบายยาวได้ไม่เกิน 200 ตัว และอยู่บรรทัดเดียว")
        ch["description"] = d
    if "author" in body:
        a = str(body["author"]).strip()
        if len(a) > 40:
            raise ValueError("ชื่อผู้สร้างยาวได้ไม่เกิน 40 ตัว")
        ch["author"] = a
    if "namespace" in body:
        ns = str(body["namespace"]).strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,15}", ns) or ns == "minecraft":
            raise ValueError("namespace ใช้ a-z 0-9 _ ยาว 2-16 ตัว ขึ้นต้นด้วยตัวอักษร (ห้ามใช้ minecraft)")
        if ns in RESERVED_NS:
            raise ValueError(f"namespace '{ns}' ซ้ำกับของเกม/เทมเพลตแอดออน — ใช้ชื่อเฉพาะของคุณเอง "
                             f"(ซ้ำกับแอดออนอื่นในโลกเดียวกัน ผม/ตากระพริบ/โมเดลจะชนกันแล้วไม่ขึ้นหรือไม่ขยับ)")
        if ns != conf["namespace"]:
            notes.append(f"เปลี่ยน namespace -> ID ไอเทมทั้งหมดกลายเป็น {ns}:... (ของเดิมในโลกเก่าจะหาย)")
            old_prefix, new_prefix = conf["namespace"] + "_", ns + "_"
            for p in (DATA / "icons").glob(old_prefix + "*.png"):       # ย้ายไอคอนอัตโนมัติตาม
                target = p.with_name(new_prefix + p.name[len(old_prefix):])
                if not target.exists():
                    p.rename(target)
        ch["namespace"] = ns
    if "models_folder" in body:
        new = _check_folder(body["models_folder"], "โฟลเดอร์โมเดล")
        if new != conf["models_folder"]:
            old_dir = models_dir(conf)
            new_dir = Path(new) if Path(new).is_absolute() else ROOT / new
            new_dir.mkdir(parents=True, exist_ok=True)
            if body.get("copy_models") and old_dir.is_dir() and old_dir.resolve() != new_dir.resolve():
                shutil.copytree(old_dir, new_dir, dirs_exist_ok=True)
                notes.append(f"ก๊อปโมเดลเดิมไปที่ {new_dir} แล้ว (ของเดิมยังอยู่)")
        ch["models_folder"] = new
    if "output_folder" in body:
        new = _check_folder(body["output_folder"], "โฟลเดอร์แอดออนที่สร้าง")
        mdir = ch.get("models_folder", conf["models_folder"])
        mp = (Path(mdir) if Path(mdir).is_absolute() else ROOT / mdir).resolve()
        op = (Path(new) if Path(new).is_absolute() else ROOT / new).resolve()
        if op == mp or mp in op.parents or op in mp.parents:
            raise ValueError("โฟลเดอร์ output ต้องแยกกับโฟลเดอร์โมเดล (ห้ามซ้อนกัน)")
        (Path(new) if Path(new).is_absolute() else ROOT / new).mkdir(parents=True, exist_ok=True)
        ch["output_folder"] = new
    if "minecraft_folder" in body:
        v = str(body["minecraft_folder"] or "").strip().strip('"')
        if v:
            p = Path(v)
            if not p.is_dir():
                raise ValueError(f"ไม่พบโฟลเดอร์เกม {p}")
            if not any((p / s).is_dir() for s in ("minecraftWorlds", "behavior_packs",
                                                  "development_behavior_packs")):
                raise ValueError("โฟลเดอร์นี้ไม่ใช่ com.mojang ของ Minecraft (ไม่มี minecraftWorlds / behavior_packs)")
            v = str(p.resolve())
        ch["minecraft_folder"] = v
    if "auto_build" in body:
        ch["auto_build"] = bool(body["auto_build"])
    if "lock_code" in body:
        ch["lock_code"] = bool(body["lock_code"])
    if "owner_names" in body:                          # 🎮 ล็อกเจ้าของ: ชื่อผู้เล่น Xbox
        import ownerlock as OL
        warns = []
        ch["owner_names"] = OL.clean_names(body["owner_names"], warns, "ชื่อผู้เล่น Xbox")
        notes += warns
    if "owner_lock" in body:
        ch["owner_lock"] = bool(body["owner_lock"])
        names = ch.get("owner_names", conf.get("owner_names") or [])
        if ch["owner_lock"] and not names:
            raise ValueError("ติ๊กล็อกเจ้าของแล้ว ต้องใส่ชื่อผู้เล่น Xbox อย่างน้อย 1 ชื่อ")
    if "keep_backups" in body:
        try:
            k = int(body["keep_backups"])
        except (TypeError, ValueError):
            raise ValueError("จำนวน backup ต้องเป็นตัวเลข") from None
        if not 3 <= k <= 500:
            raise ValueError("เก็บ backup ได้ 3-500 ชุด")
        ch["keep_backups"] = k
    if ch:
        save_config(ch)
        log.info("บันทึกตั้งค่าจากเว็บ: %s", ", ".join(f"{k}={v}" for k, v in ch.items()))
    return notes


# ─────────────────────────────────────────────────────────────
# [3] หน้าต่างเลือกโฟลเดอร์ของ Windows
# ─────────────────────────────────────────────────────────────
_PICKER = r"""
import sys, tkinter, tkinter.filedialog
r = tkinter.Tk(); r.withdraw(); r.attributes('-topmost', True); r.update()
p = tkinter.filedialog.askdirectory(parent=r, title=sys.argv[1], initialdir=sys.argv[2] or None, mustexist=False)
sys.stdout.buffer.write((p or '').encode('utf-8'))
"""


def pick_folder(title, initial):
    init = str(initial or "")
    if init and not Path(init).is_absolute():
        init = str(ROOT / init)
    if init and not Path(init).is_dir():
        init = str(ROOT)
    try:
        r = subprocess.run([sys.executable, "-B", "-c", _PICKER, str(title or "เลือกโฟลเดอร์"), init],
                           capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        return None
    p = r.stdout.decode("utf-8", errors="replace").strip()
    return str(Path(p)) if p else None


# ─────────────────────────────────────────────────────────────
# [4] ไอคอนแอดออน
# ─────────────────────────────────────────────────────────────
def _decode(data):
    s = str(data or "")
    if "," in s:
        s = s.split(",", 1)[1]
    return base64.b64decode(s)


def save_pack_icon(png_data, jpg_data=None):
    raw = _decode(png_data)
    size = png_size(raw)
    if not size:
        raise ValueError("รูปไอคอนต้องเป็น PNG")
    if size[0] != size[1]:
        raise ValueError("ไอคอนแอดออนต้องเป็นสี่เหลี่ยมจัตุรัส")
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("รูปใหญ่เกินไป (สูงสุด 4MB)")
    write_bytes(PACK_ICON, raw)
    if jpg_data:
        j = _decode(jpg_data)
        if j[:3] == b"\xff\xd8\xff" and len(j) < 4 * 1024 * 1024:
            write_bytes(WORLD_ICON, j)
    log.info("บันทึกไอคอนแอดออนใหม่ (%dx%d)", *size)


def reset_pack_icon():
    for p in (PACK_ICON, WORLD_ICON):
        if p.exists():
            p.unlink()
    log.info("ไอคอนแอดออนกลับเป็นแบบเริ่มต้น")


def current_pack_icon():
    if PACK_ICON.exists():
        b = PACK_ICON.read_bytes()
        if png_size(b):
            return b
    return pack_icon_png()


# ไอคอนของไอเทม "ตู้เสื้อผ้า" ในช่องเก็บของ — เก็บที่ data/wardrobe_icon.png
def save_wardrobe_icon(png_data):
    raw = _decode(png_data)
    size = png_size(raw)
    if not size or size[0] != size[1] or len(raw) > 2 * 1024 * 1024:
        raise ValueError("ไอคอนตู้เสื้อผ้าต้องเป็น PNG สี่เหลี่ยมจัตุรัส ไม่เกิน 2MB")
    write_bytes(WARDROBE_ICON, raw)
    log.info("บันทึกไอคอนตู้เสื้อผ้าใหม่ (%dx%d)", *size)


def reset_wardrobe_icon():
    if WARDROBE_ICON.exists():
        WARDROBE_ICON.unlink()
    log.info("ไอคอนตู้เสื้อผ้ากลับเป็นแบบเริ่มต้น")


def current_wardrobe_icon():
    if WARDROBE_ICON.exists():
        b = WARDROBE_ICON.read_bytes()
        if png_size(b):
            return b
    return fallback_icon("wardrobe", (190, 30, 45))

"""
common.py — ของที่ทุกไฟล์ใช้ร่วมกัน
================================================================
  [1] ที่อยู่โฟลเดอร์ (ROOT, data, logs, backups, output)
  [2] ระบบ log  -> logs/addonweb.log (+ เก็บ 400 บรรทัดล่าสุดไว้โชว์ในเว็บ)
  [3] อ่าน/เขียน config.json
  [4] อ่าน JSON แบบมีคอมเมนต์ (// และ /* */) + ลูกน้ำเกินท้าย
  [5] เขียนไฟล์แบบปลอดภัย (เขียนไฟล์ชั่วคราวก่อนแล้วค่อยสลับ -> ไฟล์ไม่พังถ้าไฟดับกลางทาง)
  [6] อ่านขนาดรูป PNG / สร้างรูป PNG เล็ก ๆ (ไอคอน) โดยไม่ต้องลงไลบรารีเพิ่ม
ใช้แค่ Python มาตรฐาน ไม่ต้อง pip install อะไรเลย (กินแรมน้อย)
"""
import collections
import json
import logging
import logging.handlers
import os
import re
import struct
import threading
import zlib
from pathlib import Path

# ─────────────────────────────────────────────────────────────
# [1] ที่อยู่โฟลเดอร์
# ─────────────────────────────────────────────────────────────
APP = Path(__file__).resolve().parent                  # โค้ดโปรแกรม (app/)
BRAND = "Moonveil Bunny"                               # ชื่อแบรนด์ (เดิม Venom)
MODELS_DIRNAME = "Moonveil Bunny"                      # โฟลเดอร์โมเดลเริ่มต้น (เดิม venom — ย้ายชื่อให้เองตอนเปิดโปรแกรม)
# โฟลเดอร์งาน (config / Moonveil Bunny / output / data / backups) — ปกติ = โฟลเดอร์ AddonWeb
# เว็บสาธารณะ (public_server.py) เปิดโปรแกรมแยกให้แต่ละบัญชี ชี้ ADDONWEB_ROOT ไปที่ data/users/<id> ของคนนั้น
ROOT = Path(os.environ.get("ADDONWEB_ROOT") or APP.parent).resolve()
SANDBOX = os.environ.get("ADDONWEB_SANDBOX") == "1"   # โหมดบัญชีผู้ใช้: ห้ามคำสั่งที่แตะเครื่อง (เปิดเกม/โฟลเดอร์/VS Code)
DATA = ROOT / "data"                                   # ไฟล์สถานะของโปรแกรม (UUID, ไอคอนอัตโนมัติ, ผล build ล่าสุด)
LOGS = ROOT / "logs"
BACKUPS = ROOT / "backups"
CONFIG_FILE = ROOT / "config.json"

for _d in (DATA, LOGS, BACKUPS, DATA / "icons"):
    _d.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────────────────────────
# [2] ระบบ log
# ─────────────────────────────────────────────────────────────
RECENT_LOG = collections.deque(maxlen=400)   # บรรทัดล่าสุดสำหรับหน้าเว็บ (จำกัดจำนวน = ไม่กินแรม)


class _MemoryHandler(logging.Handler):
    def emit(self, record):
        try:
            RECENT_LOG.append(self.format(record))
        except Exception:
            pass


def _setup_log():
    log = logging.getLogger("addonweb")
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    # ไฟล์ log หมุนเวียน: เต็ม 512KB ขึ้นไฟล์ใหม่ เก็บไว้ 3 ไฟล์ (ไม่โตไม่จำกัด)
    fh = logging.handlers.RotatingFileHandler(LOGS / "addonweb.log", maxBytes=512 * 1024,
                                              backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    mh = _MemoryHandler()
    mh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    for h in (fh, mh, sh):
        log.addHandler(h)
    return log


log = _setup_log()

# ─────────────────────────────────────────────────────────────
# [3] config.json — ค่าตั้งของทั้งโปรแกรม (แก้ใน VS Code ได้)
# ─────────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "addon_name": "Moonveil Bunny",        # ชื่อแอดออนที่เห็นในเกม
    "namespace": "moonveil_bunny",         # คำนำหน้า ID ไอเทม เช่น moonveil_bunny:hat (ตัวเล็ก a-z 0-9 _ เท่านั้น)
    "author": "",
    "description": "Made with AddonWeb",
    "models_folder": MODELS_DIRNAME,       # โฟลเดอร์โมเดล (ใส่ที่อยู่เต็มก็ได้ เช่น D:\\Moonveil Bunny)
    "output_folder": "output",             # ที่เก็บแอดออนที่สร้างเสร็จ
    "port": 8780,                          # พอร์ตของเว็บ (http://127.0.0.1:8780)
    "open_browser": True,                  # เปิดเว็บให้อัตโนมัติตอนรัน
    "auto_build": True,                    # มีไฟล์ใหม่/แก้ไฟล์ -> สร้างแอดออนใหม่เอง
    "lock_code": True,                     # 🔒 ล็อกโค้ด: ล็อกทุก build เสมอ (บังคับ) สุ่มใหม่ทุกครั้ง แกะได้แค่ในเว็บ — ช่องนี้เหลือไว้ให้ไฟล์เก่าอ่านได้
    "owner_lock": False,                   # 🎮 ล็อกเจ้าของ: ทุกไอเทม + ตู้เสื้อผ้า ใส่ได้เฉพาะชื่อ Xbox ใน owner_names
    "owner_names": [],                     #    ชื่อผู้เล่น Xbox (gamertag) ของเจ้าของ
    "watch_seconds": 2,                   # เช็กไฟล์ทุกกี่วินาที (มาก = กินเครื่องน้อยลง)
    "keep_backups": 30,                    # เก็บ backup ล่าสุดไว้กี่ชุด
    "item_format_version": "1.21.120",     # format ไฟล์ไอเทม (ตรงกับตัวอย่างที่ใช้ได้ในเครื่องนี้)
    "min_engine_version": [1, 21, 100],
    "script_api_version": "2.7.0",         # @minecraft/server (ตัวอย่างเดิมในเครื่องนี้ใช้ 2.7.0 ได้)
    "install_dev_packs": False,            # true = ก๊อปไปโฟลเดอร์ development ของเกมด้วยทุกครั้งที่ build
    "minecraft_folder": ""                 # ว่าง = หาเอง (com.mojang)
}

_cfg_lock = threading.Lock()


def load_config():
    """อ่าน config.json — ถ้าไม่มี/ขาดบางช่อง จะเติมค่าเริ่มต้นแล้วเซฟกลับให้"""
    with _cfg_lock:
        cfg = dict(DEFAULT_CONFIG)
        changed = not CONFIG_FILE.exists()
        if CONFIG_FILE.exists():
            try:
                user = load_jsonc(CONFIG_FILE)
                if isinstance(user, dict):
                    cfg.update(user)
                    changed = any(k not in user for k in DEFAULT_CONFIG)
            except ValueError as e:
                log.error("config.json อ่านไม่ได้ (%s) -> ใช้ค่าเริ่มต้นชั่วคราว ไฟล์เดิมไม่ถูกแก้", e)
                return cfg
        # เปลี่ยนชื่อแบรนด์ Venom -> Moonveil Bunny: โฟลเดอร์โมเดล "venom" เดิม ย้ายชื่อให้ครั้งเดียว (ไฟล์ข้างในเหมือนเดิม)
        if str(cfg.get("models_folder")) == "venom":
            old, new = ROOT / "venom", ROOT / MODELS_DIRNAME
            try:
                if old.is_dir() and not new.exists():
                    old.rename(new)
                    log.info("เปลี่ยนชื่อโฟลเดอร์โมเดล venom -> %s", MODELS_DIRNAME)
                if new.is_dir() and not old.exists():
                    cfg["models_folder"] = MODELS_DIRNAME
                    changed = True
            except OSError as e:
                log.warning("เปลี่ยนชื่อโฟลเดอร์ venom ไม่ได้ (%s) — ใช้ชื่อเดิมไปก่อน", e)
        # ตรวจค่าที่สำคัญ กันพิมพ์ผิดแล้วแอดออนพัง
        ns = (re.sub(r"[^a-z0-9_]", "_", str(cfg.get("namespace") or "moonveil_bunny").lower()).strip("_")
              or "moonveil_bunny")
        if ns[0].isdigit():
            ns = "v" + ns
        cfg["namespace"] = ns
        try:
            cfg["port"] = int(cfg["port"])
        except (TypeError, ValueError):
            cfg["port"] = DEFAULT_CONFIG["port"]
        try:
            cfg["watch_seconds"] = max(1.0, float(cfg["watch_seconds"]))
        except (TypeError, ValueError):
            cfg["watch_seconds"] = 2.0
        try:
            cfg["keep_backups"] = max(3, int(cfg["keep_backups"]))
        except (TypeError, ValueError):
            cfg["keep_backups"] = 30
        mev = cfg.get("min_engine_version")
        if not (isinstance(mev, list) and len(mev) == 3 and all(isinstance(x, int) for x in mev)):
            cfg["min_engine_version"] = list(DEFAULT_CONFIG["min_engine_version"])
        cfg["addon_name"] = (str(cfg.get("addon_name") or "Moonveil Bunny").strip() or "Moonveil Bunny")
        # output / โมเดล ห้ามเป็นโฟลเดอร์โปรแกรมเอง (ไฟล์จะปนกับ START.bat) -> กลับเป็นค่าเริ่มต้น
        for key in ("output_folder", "models_folder"):
            p = Path(str(cfg.get(key) or "."))
            p = p if p.is_absolute() else ROOT / p
            try:
                same = p.resolve() == ROOT.resolve()
            except OSError:
                same = False
            if same:
                log.warning("%s ชี้ไปที่โฟลเดอร์โปรแกรมเอง -> เปลี่ยนกลับเป็น '%s'", key, DEFAULT_CONFIG[key])
                cfg[key] = DEFAULT_CONFIG[key]
                changed = True
        if changed:
            write_json(CONFIG_FILE, cfg)
        if SANDBOX:                       # บัญชีผู้ใช้บนเว็บสาธารณะ: โฟลเดอร์อยู่ในพื้นที่ของตัวเองเท่านั้น ไม่แตะเกมในเครื่อง
            cfg.update({"models_folder": MODELS_DIRNAME, "output_folder": "output", "install_dev_packs": False,
                        "open_browser": False, "minecraft_folder": ""})
        return cfg


def save_config(changes):
    """[หน้าตั้งค่าในเว็บ] บันทึกค่าที่แก้ลง config.json แล้วคืนค่าที่ตรวจแล้ว"""
    with _cfg_lock:
        cur = dict(DEFAULT_CONFIG)
        if CONFIG_FILE.exists():
            try:
                old = load_jsonc(CONFIG_FILE)
                if isinstance(old, dict):
                    cur.update(old)
            except ValueError:
                pass                     # ไฟล์เสีย -> เขียนใหม่จากค่าเริ่มต้น + ค่าที่แก้
        for k, v in changes.items():
            if k in DEFAULT_CONFIG:
                cur[k] = v
        write_json(CONFIG_FILE, cur)
    return load_config()


def models_dir(cfg):
    p = Path(cfg["models_folder"])
    return p if p.is_absolute() else ROOT / p


def output_dir(cfg):
    p = Path(cfg["output_folder"])
    return p if p.is_absolute() else ROOT / p


# ─────────────────────────────────────────────────────────────
# [4] JSON ที่มีคอมเมนต์ได้ (JSONC) — ใช้กับ *.item.json / config.json
# ─────────────────────────────────────────────────────────────
def strip_jsonc(text):
    """ลบคอมเมนต์ // และ /* */ กับลูกน้ำเกินท้าย โดยไม่แตะข้อความในเครื่องหมาย " "
    (เว้นบรรทัดไว้เท่าเดิม เวลา error เลขบรรทัดจะตรงกับใน VS Code)"""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
        elif c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            i += 2
        else:
            out.append(c)
            i += 1
    s = "".join(out)
    # ลูกน้ำเกินก่อน } หรือ ] (นอกข้อความ)
    res = []
    in_str = False
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if in_str:
            res.append(c)
            if c == "\\" and i + 1 < n:
                res.append(s[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
        elif c == ",":
            j = i + 1
            while j < n and s[j] in " \t\r\n":
                j += 1
            if j < n and s[j] in "}]":
                i += 1
                continue
        res.append(c)
        i += 1
    return "".join(res)


def load_jsonc(path):
    """อ่านไฟล์ JSON (มีคอมเมนต์ได้) -> dict  ถ้าผิด จะ raise ValueError พร้อมบอกบรรทัด"""
    raw = Path(path).read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    try:
        return json.loads(strip_jsonc(text))
    except json.JSONDecodeError as e:
        raise ValueError(f"{Path(path).name} บรรทัด {e.lineno} ตัวที่ {e.colno}: {e.msg}") from None


# ─────────────────────────────────────────────────────────────
# [5] เขียนไฟล์แบบปลอดภัย
# ─────────────────────────────────────────────────────────────
def write_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def write_text(path, text):
    write_bytes(path, text.encode("utf-8"))


def write_json(path, obj, compact=False):
    if compact:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(obj, ensure_ascii=False, indent=2)
    write_text(path, text + "\n")


def load_json_safe(path, default=None):
    try:
        return load_jsonc(path)
    except (OSError, ValueError):
        return default


# ─────────────────────────────────────────────────────────────
# [6] PNG
# ─────────────────────────────────────────────────────────────
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_size(path_or_bytes):
    """คืน (กว้าง, สูง) ของ PNG หรือ None ถ้าไม่ใช่ PNG"""
    try:
        if isinstance(path_or_bytes, (bytes, bytearray)):
            head = bytes(path_or_bytes[:32])
        else:
            with open(path_or_bytes, "rb") as f:
                head = f.read(32)
    except OSError:
        return None
    if len(head) < 24 or head[:8] != PNG_SIG or head[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", head[16:24])
    return (w, h) if w > 0 and h > 0 else None


def make_png(width, height, pixels):
    """pixels = list ของ (r,g,b,a) ยาว width*height -> bytes ของไฟล์ PNG"""
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows.extend(bytes(pixels[y * width + x]))

    def chunk(tag, body):
        c = struct.pack(">I", len(body)) + tag + body
        return c + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return PNG_SIG + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


def blank_texture():
    """รูปใส 1x1 — โมเดลที่ใช้สกินผู้เล่นล้วน ๆ (ไม่มีรูปของตัวเอง) ต้องมีรูปไว้ให้ attachable/ตู้เสื้อผ้าครบเฉย ๆ"""
    return make_png(1, 1, [(0, 0, 0, 0)])


# รูปไอคอนสำรอง 16x16 (ใช้ตอนยังไม่มีไอคอน) — '#' = สีหลัก, '+' = สีเข้ม
_ICON_ART = {
    "helmet": ["................", "................", "....########....", "...##########...", "..############..",
               "..############..", "..####++++####..", "..###+....+###..", "..###......###..", "..###......###..",
               "..###......###..", "................", "................", "................", "................",
               "................"],
    "chest": ["................", "..###......###..", ".#####....#####.", ".##############.", ".##############.",
              "..############..", "....########....", "....###++###....", "....########....", "....########....",
              "....########....", "....########....", "....########....", "................", "................",
              "................"],
    "legs": ["................", "...##########...", "...##########...", "...####++####...", "...####..####...",
             "...####..####...", "...####..####...", "...####..####...", "...####..####...", "...####..####...",
             "...####..####...", "...####..####...", "................", "................", "................",
             "................"],
    "boots": ["................", "................", "................", "................", "................",
              "..####....####..", "..####....####..", "..####....####..", "..####....####..", ".#####...#####..",
              "######..######..", "######..######..", "++++++..++++++..", "................", "................",
              "................"],
    "weapon": ["...............#", "..............##", ".............##.", "............##..", "...........##...",
               "..........##....", ".........##.....", "........##......", "...+...##.......", "....+.##........",
               ".....##.........", "....+.+.........", "...+...+........", "..++............", ".++.............",
               "+..............."],
    "wardrobe": ["................", ".##############.", ".#++++++##++++#.", ".#+....+##+...+#.", ".#+....+##+...+#.",
                 ".#+....+##+...+#.", ".#+...#+##+#..+#.", ".#+....+##+...+#.", ".#+....+##+...+#.", ".#+....+##+...+#.",
                 ".#++++++##++++#.", ".##############.", ".#............#.", ".#............#.", "................",
                 "................"],
    "shield": ["................", "..############..", "..############..", "..####++++####..", "..###+####+###..",
               "..###+####+###..", "..###+####+###..", "..####++++####..", "...##########...", "...##########...",
               "....########....", ".....######.....", "......####......", "................", "................",
               "................"],
}


def fallback_icon(kind, color=(140, 70, 200)):
    art = _ICON_ART.get(kind) or _ICON_ART["weapon"]
    dark = tuple(max(0, int(c * 0.55)) for c in color)
    px = []
    for row in art:
        row = (row + "." * 16)[:16]
        for ch in row:
            if ch == "#":
                px.append((*color, 255))
            elif ch == "+":
                px.append((*dark, 255))
            else:
                px.append((0, 0, 0, 0))
    return make_png(16, 16, px)


def pack_icon_png():
    """ไอคอนแพ็ก 64x64 (พื้นม่วงไล่สี + ตัว V)"""
    size = 64
    v_mask = set()
    for y in range(14, 50):
        t = (y - 14) / 36.0
        left = int(14 + t * 14)
        right = int(50 - t * 14)
        for w in range(5):
            v_mask.add((left + w, y))
            v_mask.add((right - w, y))
    px = []
    for y in range(size):
        for x in range(size):
            if (x, y) in v_mask:
                px.append((240, 240, 255, 255))
            else:
                k = (x + y) / (2 * size)
                px.append((int(60 + 80 * k), int(20 + 20 * k), int(110 + 90 * k), 255))
    return make_png(size, size, px)


def safe_name(text, fallback="item"):
    """ชื่อไฟล์ -> ID ที่ Minecraft รับได้ (a-z 0-9 _)"""
    s = re.sub(r"[^a-z0-9_]+", "_", str(text).lower()).strip("_")
    if not s:
        s = fallback
    if s[0].isdigit():
        s = "i_" + s
    return s

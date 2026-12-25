# -*- coding: utf-8 -*-
"""
Wardrobe Studio - โปรแกรมจัดตู้เสื้อผ้าอัตโนมัติ (Minecraft Bedrock)
====================================================================
ลากไฟล์ โมเดล (.geo.json) / สกิน (.png) / ไอคอน (.png) มาวาง
โปรแกรมจะจัดไฟล์เข้าที่ เขียนไฟล์แอดออนให้ครบ แล้วชุดนั้นจะโผล่ในตู้เสื้อผ้าในเกมทันที

รันด้วย
    python tools/wardrobe_studio.py
หรือดับเบิลคลิก  tools/เปิดโปรแกรม.bat  /  tools/START.vbs
"""

import os
import sys
import subprocess
from pathlib import Path

# ── ไม่ให้มีหน้าต่างดำโผล่ ───────────────────────────────────────────────────

_CREATE_NO_WINDOW = 0x08000000
_DETACHED_PROCESS = 0x00000008
_IS_WIN = os.name == "nt"

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _quiet(kw):
    if _IS_WIN:
        kw["creationflags"] = kw.get("creationflags", 0) | _CREATE_NO_WINDOW
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        kw.setdefault("startupinfo", si)
    return kw


def run_quiet(cmd, **kw):
    return subprocess.run(cmd, **_quiet(kw))


def popen_quiet(cmd, **kw):
    return subprocess.Popen(cmd, **_quiet(kw))


def _pythonw():
    if not _IS_WIN:
        return None
    exe = Path(sys.executable)
    if exe.name.lower().startswith("pythonw"):
        return exe
    for cand in (exe.with_name("pythonw.exe"), exe.parent / "Scripts" / "pythonw.exe"):
        if cand.exists():
            return cand
    return None


def _relaunch_windowless():
    """เปิดใหม่ด้วย pythonw.exe จะได้ไม่มีหน้าต่าง cmd ค้าง"""
    if not _IS_WIN or getattr(sys, "frozen", False):
        return
    if os.environ.get("WS_NO_RELAUNCH") == "1" or "--console" in sys.argv:
        return
    exe = Path(sys.executable)
    if exe.name.lower().startswith("pythonw"):
        return
    pyw = _pythonw()
    if pyw is None:
        return
    try:
        env = dict(os.environ)
        env["WS_NO_RELAUNCH"] = "1"
        popen_quiet([str(pyw), str(Path(__file__).resolve()), *sys.argv[1:]],
                    cwd=str(Path(__file__).resolve().parent), env=env,
                    creationflags=_DETACHED_PROCESS, close_fds=True)
    except Exception:
        return
    raise SystemExit(0)


_relaunch_windowless()


# ── ติดตั้งของที่ขาดให้อัตโนมัติ ─────────────────────────────────────────────

def _dep_splash(total):
    try:
        import tkinter as tk
        w = tk.Tk()
        w.title("Wardrobe Studio")
        w.geometry("420x130")
        w.resizable(False, False)
        w.configure(bg="#141019")
        try:
            w.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(w, text="Wardrobe Studio", bg="#141019", fg="#c58cf5",
                 font=("Segoe UI", 13, "bold")).pack(pady=(20, 2))
        tk.Label(w, text=f"กำลังติดตั้งส่วนเสริมที่จำเป็น {total} รายการ",
                 bg="#141019", fg="#8b8398", font=("Segoe UI", 9)).pack()
        lbl = tk.Label(w, text="...", bg="#141019", fg="#e6e0ef", font=("Consolas", 9))
        lbl.pack(pady=(8, 0))
        w.update()
        return w, lbl
    except Exception:
        return None, None


def _ensure_deps():
    required = [("PIL", "pillow"), ("customtkinter", "customtkinter"),
                ("tkinterdnd2", "tkinterdnd2")]
    missing = []
    for import_name, pip_name in required:
        try:
            __import__(import_name)
        except ImportError:
            missing.append((import_name, pip_name))
    if not missing:
        return
    windowless = _IS_WIN and Path(sys.executable).name.lower().startswith("pythonw")
    win, lbl = _dep_splash(len(missing)) if windowless else (None, None)

    def say(msg):
        if lbl is not None:
            try:
                lbl.config(text=msg)
                win.update()
                return
            except Exception:
                pass
        print(msg, flush=True)

    for import_name, pip_name in missing:
        say(f"pip install {pip_name} ...")
        run_quiet([sys.executable, "-m", "pip", "install", pip_name, "-q"],
                  capture_output=True)
    if win is not None:
        try:
            win.destroy()
        except Exception:
            pass


_ensure_deps()

import json          # noqa: E402
import shutil        # noqa: E402
import threading     # noqa: E402
import traceback     # noqa: E402
import webbrowser    # noqa: E402
import zipfile       # noqa: E402
from datetime import datetime          # noqa: E402
from queue import Queue, Empty         # noqa: E402

import tkinter as tk                   # noqa: E402
from tkinter import filedialog, messagebox   # noqa: E402
import customtkinter as ctk            # noqa: E402
from PIL import Image                  # noqa: E402

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

import geo_render as gr                # noqa: E402
from wardrobe_core import (            # noqa: E402
    AddonPaths, BuildResult, Builder, KIND_OVERLAY, KIND_SKIN, SLOT_IDS,
    SLOT_LABEL, WardrobeData, import_icon, import_model, import_texture,
    prune_unused_assets, read_geometry_ids, slugify, strip_mc, unique_slug,
    classify_files, data_path_for, PLAYER_SKIN, PLAYER_SKIN_LABEL, new_addon_uuids, jload, jdump,
    KIND_MODE, MODE_ARMS, arms_category_data,
)
import wardrobe_attach as wattach       # noqa: E402
import wardrobe_play as wplay           # noqa: E402

DATA_FILE = None   # กำหนดหลังจากรู้โฟลเดอร์แอดออน (อยู่ใน <addon>/wardrobe.json)
ATTACH_NONE = "— ไม่เชื่อม (ลอยอิสระ) —"
ROOT_CONFIG = TOOLS_DIR.parent / "config.json"   # ใช้ร่วมกับโหมดเว็บ


def load_root_config():
    try:
        return jload(ROOT_CONFIG)
    except Exception:
        return {}


def save_root_config(cfg):
    try:
        jdump(ROOT_CONFIG, cfg)
    except Exception:
        pass

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── สี ───────────────────────────────────────────────────────────────────────

C = {
    "bg":      "#0f0c14",
    "panel":   "#181320",
    "panel2":  "#211a2c",
    "panel3":  "#2b2138",
    "accent":  "#a855f7",
    "accent2":  "#22c55e",
    "danger":  "#ef4444",
    "warn":    "#f59e0b",
    "text":    "#ece7f2",
    "muted":   "#8b8398",
    "border":  "#33294a",
    "log_bg":  "#0a0810",
    "ok":      "#4ade80",
    "err":     "#f87171",
    "info":    "#c084fc",
}

FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"

# โค้ดสีของ Minecraft ที่ใช้บ่อย
MC_COLORS = [
    ("ขาว §f", "§f"), ("เทาอ่อน §7", "§7"), ("เทาเข้ม §8", "§8"), ("ดำ §0", "§0"),
    ("แดง §4", "§4"), ("แดงอ่อน §c", "§c"), ("ส้ม §6", "§6"), ("เหลือง §e", "§e"),
    ("เขียว §2", "§2"), ("เขียวอ่อน §a", "§a"), ("ฟ้า §b", "§b"), ("น้ำเงิน §9", "§9"),
    ("ม่วง §5", "§5"), ("ชมพู §d", "§d"),
]
MC_COLOR_BY_LABEL = dict(MC_COLORS)

IMAGE_EXT = {".png", ".tga", ".jpg", ".jpeg", ".webp", ".bmp"}


# ── ตัวช่วยสร้างวิดเจ็ต ──────────────────────────────────────────────────────

def btn(parent, text, cmd, color=None, width=0, height=32, size=11, text_color="white", **kw):
    return ctk.CTkButton(
        parent, text=text, command=cmd,
        fg_color=color or C["panel3"], hover_color=C["accent"],
        text_color=text_color, corner_radius=8,
        font=ctk.CTkFont(FONT_UI, size, "bold"),
        width=width, height=height, **kw)


def label(parent, text, size=11, color=None, bold=False, **kw):
    return ctk.CTkLabel(parent, text=text, text_color=color or C["text"],
                        font=ctk.CTkFont(FONT_UI, size, "bold" if bold else "normal"),
                        **kw)


def card(parent, **kw):
    kw.setdefault("fg_color", C["panel"])
    kw.setdefault("corner_radius", 12)
    kw.setdefault("border_width", 1)
    kw.setdefault("border_color", C["border"])
    return ctk.CTkFrame(parent, **kw)


# tkinter จะลืมรูปที่ python เก็บไว้ไม่พอ แล้วพังเป็น "image pyimageN doesn't exist"
# เลยต้องกันไม่ให้ถูกเก็บกวาดจนกว่าจะปิดโปรแกรม
_IMG_KEEP = []
_BLANK = {}


def to_ctk_image(pil_img, size):
    img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
    _IMG_KEEP.append(img)
    if len(_IMG_KEEP) > 600:
        del _IMG_KEEP[:200]
    return img


def blank_image(size):
    """รูปโปร่งใสไว้ใส่แทน None (CTkLabel ไม่ชอบให้ล้างรูปเป็น None)"""
    key = tuple(size)
    if key not in _BLANK:
        _BLANK[key] = ctk.CTkImage(
            light_image=Image.new("RGBA", key, (0, 0, 0, 0)),
            dark_image=Image.new("RGBA", key, (0, 0, 0, 0)), size=key)
    return _BLANK[key]


def fit_thumb(pil_img, box):
    img = pil_img.copy()
    img.thumbnail(box, Image.LANCZOS)
    return img


def checker(size, light=(46, 38, 60), dark=(35, 29, 47), step=8):
    """พื้นหลังลายตารางหมากรุก - ไว้ดูส่วนโปร่งใสของ texture"""
    tile = Image.new("RGBA", (step * 2, step * 2), light + (255,))
    dark_cell = Image.new("RGBA", (step, step), dark + (255,))
    tile.paste(dark_cell, (step, 0))
    tile.paste(dark_cell, (0, step))
    img = Image.new("RGBA", size, light + (255,))
    for y in range(0, size[1], step * 2):
        for x in range(0, size[0], step * 2):
            img.paste(tile, (x, y))
    return img


# ── หน้าต่างพรีวิวโมเดล 3 มิติ ───────────────────────────────────────────────

class ModelView(ctk.CTkFrame):
    """แสดงโมเดล + สกิน หมุนได้ด้วยเมาส์ ซูมด้วยลูกกลิ้ง"""

    def __init__(self, parent, width=320, height=340, **kw):
        super().__init__(parent, fg_color=C["panel2"], corner_radius=12, **kw)
        self.w, self.h = width, height
        self.canvas = ctk.CTkCanvas(self, width=width, height=height,
                                    bg=C["panel2"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.model = None
        self.texture = None
        self.extra = []
        self.flat_image = None      # โหมดโชว์รูปแบน (texture / icon)
        self.yaw = 26.0
        self.pitch = -12.0
        self.zoom = 1.0
        self._drag = None
        self._photo = None
        self._job = None
        self._token = 0
        self._queue = Queue()
        self._checker = None
        self._msg = "ยังไม่มีอะไรให้ดู"

        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._motion)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<Double-Button-1>", lambda e: self.reset_view())
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Configure>", self._resize)
        self.after(120, self._poll)

    # -- ข้อมูลที่จะแสดง ------------------------------------------------------

    def show_model(self, model, texture, extra=None, message=None):
        self.flat_image = None
        self.model = model
        self.texture = texture
        self.extra = extra or []
        self._msg = message or "ยังไม่มีอะไรให้ดู"
        self.render()

    def show_image(self, pil_img, message=None):
        self.flat_image = pil_img
        self.model = None
        self._msg = message or "ยังไม่มีอะไรให้ดู"
        self.render()

    def clear(self, message="ยังไม่มีอะไรให้ดู"):
        self.model = None
        self.flat_image = None
        self._msg = message
        self.render()

    def reset_view(self):
        self.yaw, self.pitch, self.zoom = 26.0, -12.0, 1.0
        self.render()

    # -- เมาส์ ---------------------------------------------------------------

    def _press(self, e):
        self._drag = (e.x, e.y, self.yaw, self.pitch)

    def _motion(self, e):
        if not self._drag:
            return
        x0, y0, yaw0, pitch0 = self._drag
        self.yaw = yaw0 + (e.x - x0) * 0.6
        self.pitch = max(-89, min(89, pitch0 - (e.y - y0) * 0.5))
        self.render(fast=True)

    def _release(self, _e):
        self._drag = None
        self.render()

    def _wheel(self, e):
        self.zoom = max(0.35, min(4.0, self.zoom * (1.12 if e.delta > 0 else 0.89)))
        self.render(fast=True)
        self._schedule()

    def _resize(self, e):
        if abs(e.width - self.w) > 4 or abs(e.height - self.h) > 4:
            self.w, self.h = max(80, e.width), max(80, e.height)
            self._checker = None
            self._schedule()

    def _schedule(self, delay=180):
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        self._job = self.after(delay, self.render)

    # -- วาด -----------------------------------------------------------------

    def render(self, fast=False):
        if self.flat_image is not None:
            self._draw_flat()
            return
        if self.model is None:
            self._draw_message()
            return
        if fast:
            img = gr.render(self.model, self.texture, size=(self.w, self.h),
                            yaw=self.yaw, pitch=self.pitch, zoom=self.zoom,
                            bg=(0, 0, 0, 0), quality=0.45, supersample=1,
                            extra=self.extra)
            self._paint(img)
            self._schedule()
            return

        self._token += 1
        token = self._token
        args = dict(size=(self.w, self.h), yaw=self.yaw, pitch=self.pitch,
                    zoom=self.zoom, bg=(0, 0, 0, 0), quality=1.25, supersample=2,
                    extra=list(self.extra))
        model, texture = self.model, self.texture

        def work():
            try:
                img = gr.render(model, texture, **args)
                self._queue.put((token, img))
            except Exception:
                self._queue.put((token, None))

        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                token, img = self._queue.get_nowait()
                if token == self._token and img is not None:
                    self._paint(img)
        except Empty:
            pass
        self.after(60, self._poll)

    def _bgimg(self):
        if self._checker is None or self._checker.size != (self.w, self.h):
            self._checker = checker((self.w, self.h))
        return self._checker.copy()

    def _paint(self, img):
        from PIL import ImageTk
        base = self._bgimg()
        base.alpha_composite(img.convert("RGBA"))
        self._photo = ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(self.w // 2, self.h // 2, image=self._photo)

    def _draw_flat(self):
        from PIL import ImageTk
        base = self._bgimg()
        img = self.flat_image.convert("RGBA")
        scale = min((self.w - 20) / img.width, (self.h - 20) / img.height)
        if scale > 1:
            scale = max(1, int(scale))
            img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        elif scale < 1:
            img = img.resize((max(1, int(img.width * scale)),
                              max(1, int(img.height * scale))), Image.LANCZOS)
        base.alpha_composite(img, ((self.w - img.width) // 2, (self.h - img.height) // 2))
        self._photo = ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(self.w // 2, self.h // 2, image=self._photo)

    def _draw_message(self):
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, self.w, self.h, fill=C["panel2"], outline="")
        self.canvas.create_text(self.w // 2, self.h // 2, text=self._msg,
                                fill=C["muted"], font=(FONT_UI, 11))

    def snapshot(self, size=128):
        """เรนเดอร์มุมที่เห็นอยู่เป็นไอคอนพื้นโปร่ง"""
        if self.model is None:
            return None
        img = gr.render(self.model, self.texture, size=(size, size), yaw=self.yaw,
                        pitch=self.pitch, zoom=self.zoom, bg=(0, 0, 0, 0),
                        quality=1.6, supersample=3, extra=self.extra)
        return img.crop(img.getbbox() or (0, 0, size, size))


# ── ช่องวางไฟล์ ─────────────────────────────────────────────────────────────

class AssetSlot(ctk.CTkFrame):
    """การ์ดหนึ่งใบ = ไฟล์หนึ่งชิ้น (โมเดล / สกิน / ไอคอน)"""

    def __init__(self, parent, app, key, title, hint, exts, icon="",):
        super().__init__(parent, fg_color=C["panel2"], corner_radius=10,
                         border_width=1, border_color=C["border"])
        self.app = app
        self.key = key
        self.exts = exts
        self.path = None
        self.rp_path = None       # ถ้าเลือกจากของที่มีอยู่แล้วในแอดออน

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(8, 0))
        label(head, f"{icon} {title}", size=12, bold=True).pack(side="left")
        self.status = label(head, "ว่าง", size=10, color=C["muted"])
        self.status.pack(side="right")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=6)
        self.thumb = ctk.CTkLabel(body, text="＋", width=54, height=54,
                                  fg_color=C["panel3"], corner_radius=8,
                                  text_color=C["muted"],
                                  font=ctk.CTkFont(FONT_UI, 18, "bold"))
        self.thumb.pack(side="left")
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.name = label(right, hint, size=10, color=C["muted"], anchor="w",
                          justify="left", wraplength=210)
        self.name.pack(fill="x", anchor="w")
        row = ctk.CTkFrame(right, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        btn(row, "เลือกไฟล์", self.browse, height=26, size=10,
            color=C["panel3"]).pack(side="left")
        btn(row, "ล้าง", self.clear, height=26, size=10, width=44,
            color=C["panel3"]).pack(side="left", padx=6)

        self._thumb_img = None
        app.register_drop(self, lambda files: app.take_files(files, prefer=self.key))
        for w in (self.thumb, self.name):
            try:
                w.bind("<Button-1>", lambda _e: self.browse())
            except Exception:
                pass

    # -- ตั้งค่า -------------------------------------------------------------

    def browse(self):
        types = [("ไฟล์ที่รองรับ", " ".join("*" + e for e in self.exts)), ("ทุกไฟล์", "*.*")]
        p = filedialog.askopenfilename(title="เลือกไฟล์", filetypes=types)
        if p:
            self.set_path(p)
            self.app.refresh_preview()

    def set_path(self, path, rp_path=None):
        self.path = Path(path) if path else None
        self.rp_path = rp_path
        self._update()

    def clear(self):
        self.path = None
        self.rp_path = None
        self._update()
        self.app.refresh_preview()

    def _update(self):
        if self.path is None:
            self.status.configure(text="ว่าง", text_color=C["muted"])
            self.name.configure(text="ลากไฟล์มาวาง หรือกดเลือกไฟล์", text_color=C["muted"])
            self.thumb.configure(image=blank_image((54, 54)), text="＋")
            self._thumb_img = None
            return
        self.status.configure(text="พร้อม", text_color=C["ok"])
        self.name.configure(text=self.path.name, text_color=C["text"])
        if self.path.suffix.lower() in IMAGE_EXT:
            try:
                with Image.open(self.path) as im:
                    thumb = fit_thumb(im.convert("RGBA"), (54, 54))
                bg = checker((54, 54), step=6)
                bg.alpha_composite(thumb, ((54 - thumb.width) // 2,
                                           (54 - thumb.height) // 2))
                self._thumb_img = to_ctk_image(bg, (54, 54))
                self.thumb.configure(image=self._thumb_img, text="")
            except Exception:
                self.thumb.configure(image=blank_image((54, 54)), text="?")
        else:
            self.thumb.configure(image=blank_image((54, 54)), text="◼")


# ── โปรแกรมหลัก ─────────────────────────────────────────────────────────────

class App:
    def __init__(self):
        self.addon_dir = self._find_addon()
        global DATA_FILE
        DATA_FILE = DATA_FILE or data_path_for(self.addon_dir)
        self.w = WardrobeData.load(DATA_FILE)
        self.paths = AddonPaths(self.addon_dir)
        # โมเดลที่ยังไม่รู้ว่าเกาะกระดูกไหน - อ่านจากไฟล์มาเติมให้ (ไม่เปิด «แทนที่» ให้เอง)
        if wattach.fill_missing_attach(self.paths, self.w):
            self.w.save()
        self._model_cache = {}
        self._img_cache = {}
        self._thumbs = []
        self._bind_vars = {}
        self.sel_category = self.w.categories[0]["id"] if self.w.categories else None
        self.sel_option = None
        self.sel_model = None

        self.dnd = None
        self.root = ctk.CTk()
        try:
            # โหลด tkdnd เข้า interpreter เดิม (อย่าเรียก Tk.__init__ ซ้ำ เดี๋ยวรูปหาย)
            from tkinterdnd2 import TkinterDnD, DND_FILES
            TkinterDnD._require(self.root)
            self.dnd = DND_FILES
        except Exception:
            self.dnd = None

        self.root.title("Wardrobe Studio - ตู้เสื้อผ้าอัตโนมัติ")
        self.root.geometry("1280x820")
        self.root.minsize(1080, 700)
        self.root.configure(fg_color=C["bg"])

        self._build()
        self._clean_tmp()
        self.log(f"โฟลเดอร์แอดออน: {self.addon_dir}", "info")
        self.log(f"ข้อมูลตู้เสื้อผ้า: {DATA_FILE}", "info")
        if self.dnd is None:
            self.log("ลากไฟล์มาวางไม่ได้ (ไม่มี tkinterdnd2) - ใช้ปุ่มเลือกไฟล์แทนได้", "warn")
        self.refresh_all()

    # -- ที่อยู่ไฟล์ ---------------------------------------------------------

    @staticmethod
    def _clean_tmp():
        """ล้างไอคอนชั่วคราวที่ค้างจากรอบก่อน"""
        tmp = TOOLS_DIR / "_icon_tmp"
        if not tmp.exists():
            return
        for f in tmp.glob("*.png"):
            try:
                f.unlink()
            except Exception:
                pass

    @staticmethod
    def _find_addon():
        for c in (TOOLS_DIR.parent / "Clothes", TOOLS_DIR / "Clothes", TOOLS_DIR.parent):
            if (c / "BP" / "manifest.json").exists() and (c / "RP" / "manifest.json").exists():
                return c.resolve()
        return (TOOLS_DIR.parent / "Clothes").resolve()

    # ── โครงหน้าต่าง ────────────────────────────────────────────────────────

    def _build(self):
        root = self.root
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=1)

        # แถบหัว
        head = ctk.CTkFrame(root, fg_color=C["panel"], corner_radius=0, height=62)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_propagate(False)
        left = ctk.CTkFrame(head, fg_color="transparent")
        left.pack(side="left", padx=18, pady=8)
        label(left, "👗  Wardrobe Studio", size=17, bold=True,
              color=C["accent"]).pack(anchor="w")
        self.head_sub = label(left, "", size=10, color=C["muted"])
        self.head_sub.pack(anchor="w")

        right = ctk.CTkFrame(head, fg_color="transparent")
        right.pack(side="right", padx=14)
        btn(right, "💾  บันทึก & สร้างแอดออน", self.do_build_button, color=C["accent2"],
            height=36, size=12).pack(side="right", padx=4)
        btn(right, "📂  เปิดโฟลเดอร์", self.open_folder, height=36).pack(side="right", padx=4)

        # แท็บ
        self.tabs = ctk.CTkTabview(
            root, fg_color=C["bg"], corner_radius=10,
            segmented_button_fg_color=C["panel"],
            segmented_button_selected_color=C["accent"],
            segmented_button_selected_hover_color=C["accent"],
            segmented_button_unselected_color=C["panel"],
            text_color=C["text"],
            segmented_button_font=ctk.CTkFont(FONT_UI, 12, "bold"))
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=12, pady=(8, 0))
        for name in ("➕ เพิ่มชุด", "👚 ตู้เสื้อผ้า", "🔗 โมเดล & สกิน", "🛠 สร้าง / ส่งออก"):
            self.tabs.add(name)
        self._tab_add(self.tabs.tab("➕ เพิ่มชุด"))
        self._tab_wardrobe(self.tabs.tab("👚 ตู้เสื้อผ้า"))
        self._tab_models(self.tabs.tab("🔗 โมเดล & สกิน"))
        self._tab_build(self.tabs.tab("🛠 สร้าง / ส่งออก"))

        # แถบล่าง (log)
        bottom = ctk.CTkFrame(root, fg_color=C["panel"], corner_radius=0, height=132)
        bottom.grid(row=2, column=0, sticky="ew", padx=0, pady=(8, 0))
        bottom.grid_propagate(False)
        bar = ctk.CTkFrame(bottom, fg_color="transparent")
        bar.pack(fill="x", padx=14, pady=(6, 0))
        label(bar, "บันทึกการทำงาน", size=10, color=C["muted"]).pack(side="left")
        self.status = label(bar, "พร้อม", size=10, color=C["ok"])
        self.status.pack(side="right")
        self.logbox = ctk.CTkTextbox(bottom, fg_color=C["log_bg"], text_color=C["text"],
                                     font=ctk.CTkFont(FONT_MONO, 11), height=96,
                                     border_width=0)
        self.logbox.pack(fill="both", expand=True, padx=14, pady=(2, 8))
        self.logbox.configure(state="disabled")

    # ── แท็บ 1: เพิ่มชุด ────────────────────────────────────────────────────

    def _tab_add(self, tab):
        tab.grid_columnconfigure(0, weight=0, minsize=330)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_columnconfigure(2, weight=0, minsize=360)
        tab.grid_rowconfigure(0, weight=1)

        # --- คอลัมน์ซ้าย: ช่องวางไฟล์ ---
        left = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=6)

        drop = ctk.CTkFrame(left, fg_color=C["panel2"], corner_radius=12,
                            border_width=2, border_color=C["accent"], height=104)
        drop.pack(fill="x", pady=(0, 10))
        drop.pack_propagate(False)
        label(drop, "⬇  ลากไฟล์ทั้งชุดมาวางตรงนี้", size=13, bold=True,
              color=C["accent"]).pack(pady=(20, 2))
        label(drop, ".geo.json = โมเดล   |   .png = สกิน / ไอคอน\n"
                    "วางทีเดียวหลายไฟล์ได้ โปรแกรมจะแยกให้เอง",
              size=10, color=C["muted"]).pack()
        self.register_drop(drop, self.take_files)
        for child in drop.winfo_children():
            self.register_drop(child, self.take_files)

        self.slots = {}
        for key, title, hint, exts, icon in (
            ("model", "โมเดล (Model)", "ไฟล์ .geo.json - ถ้าชุดนี้เป็นสกินล้วนไม่ต้องใส่ก็ได้",
             (".json",), "◼"),
            ("texture", "สกิน (Texture)", "ไฟล์ .png ที่แปะบนโมเดล / บนตัวผู้เล่น",
             tuple(IMAGE_EXT), "🎨"),
            ("icon", "ไอคอน (Icon)", "รูปเล็กที่โชว์ในเมนู - เว้นไว้ให้สร้างอัตโนมัติได้",
             tuple(IMAGE_EXT), "🖼"),
        ):
            slot = AssetSlot(left, self, key, title, hint, exts, icon)
            slot.pack(fill="x", pady=5)
            self.slots[key] = slot
            if key == "texture":
                self.player_skin_var = tk.BooleanVar(value=False)
                ctk.CTkCheckBox(
                    left, text=f"ใช้{PLAYER_SKIN_LABEL}แทน (ไม่ต้องใส่ไฟล์สกิน)",
                    variable=self.player_skin_var, command=self._on_player_skin,
                    fg_color=C["accent"], hover_color=C["accent"], text_color=C["text"],
                    font=ctk.CTkFont(FONT_UI, 10), checkbox_width=17, checkbox_height=17,
                ).pack(anchor="w", padx=6, pady=(0, 4))

        note = card(left)
        note.pack(fill="x", pady=(10, 0))
        label(note, "ℹ  โมเดลบางตัวใช้ได้กับ texture บางอันเท่านั้น\n"
                    "ตั้งค่าคู่ที่ใช้ด้วยกันได้ที่แท็บ «โมเดล & สกิน»\n"
                    "ถ้าล็อกไว้ โปรแกรมจะไม่ยอมให้จับคู่ผิด",
              size=10, color=C["muted"], justify="left").pack(padx=12, pady=10, anchor="w")

        # --- คอลัมน์กลาง: ฟอร์ม ---
        mid = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        mid.grid(row=0, column=1, sticky="nsew", padx=10, pady=6)

        box = card(mid)
        box.pack(fill="x")
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)

        label(inner, "หมวดที่จะเก็บชุดนี้", size=11, bold=True).pack(anchor="w")
        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x", pady=(4, 12))
        self.cat_menu = ctk.CTkOptionMenu(
            row, values=["-"], command=self._on_pick_category,
            fg_color=C["panel3"], button_color=C["panel3"],
            button_hover_color=C["accent"], text_color=C["text"],
            font=ctk.CTkFont(FONT_UI, 11), dropdown_font=ctk.CTkFont(FONT_UI, 11),
            width=250)
        self.cat_menu.pack(side="left")
        btn(row, "＋ หมวดใหม่", self.new_category, height=28, size=10).pack(side="left", padx=6)
        self.cat_info = label(inner, "", size=10, color=C["muted"], justify="left")
        self.cat_info.pack(anchor="w", pady=(0, 12))

        label(inner, "ชื่อชุด (โชว์ในเมนูในเกม)", size=11, bold=True).pack(anchor="w")
        self.name_entry = ctk.CTkEntry(
            inner, placeholder_text="เช่น  ชุดเมด (Maid Dress)", height=34,
            fg_color=C["panel3"], border_color=C["border"], text_color=C["text"],
            font=ctk.CTkFont(FONT_UI, 12))
        self.name_entry.pack(fill="x", pady=(4, 10))
        self.name_entry.bind("<KeyRelease>", lambda _e: self._update_name_preview())

        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x")
        label(row, "สีชื่อ", size=11, bold=True).pack(side="left", padx=(0, 8))
        self.color_menu = ctk.CTkOptionMenu(
            row, values=[c[0] for c in MC_COLORS], command=lambda _v: self._update_name_preview(),
            fg_color=C["panel3"], button_color=C["panel3"],
            button_hover_color=C["accent"], text_color=C["text"],
            font=ctk.CTkFont(FONT_UI, 11), dropdown_font=ctk.CTkFont(FONT_UI, 11), width=140)
        self.color_menu.set("ม่วง §5")
        self.color_menu.pack(side="left")
        self.bold_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(row, text="ตัวหนา", variable=self.bold_var,
                        command=self._update_name_preview, fg_color=C["accent"],
                        hover_color=C["accent"], text_color=C["text"],
                        font=ctk.CTkFont(FONT_UI, 11), checkbox_width=18,
                        checkbox_height=18).pack(side="left", padx=12)
        self.name_preview = label(inner, "", size=11, color=C["muted"])
        self.name_preview.pack(anchor="w", pady=(8, 0))

        # เลือกจากของที่มีอยู่แล้ว
        lib = card(mid)
        lib.pack(fill="x", pady=10)
        li = ctk.CTkFrame(lib, fg_color="transparent")
        li.pack(fill="x", padx=16, pady=14)
        label(li, "หรือหยิบจากที่เคยใส่ไว้แล้ว", size=11, bold=True).pack(anchor="w")
        r1 = ctk.CTkFrame(li, fg_color="transparent")
        r1.pack(fill="x", pady=(6, 4))
        label(r1, "โมเดล", size=10, color=C["muted"], width=48, anchor="w").pack(side="left")
        self.lib_model = ctk.CTkOptionMenu(
            r1, values=["- ไม่ใช้ -"], command=self._pick_lib_model,
            fg_color=C["panel3"], button_color=C["panel3"], button_hover_color=C["accent"],
            text_color=C["text"], font=ctk.CTkFont(FONT_UI, 10),
            dropdown_font=ctk.CTkFont(FONT_UI, 10), width=300)
        self.lib_model.pack(side="left", fill="x", expand=True)
        r2 = ctk.CTkFrame(li, fg_color="transparent")
        r2.pack(fill="x", pady=4)
        label(r2, "สกิน", size=10, color=C["muted"], width=48, anchor="w").pack(side="left")
        self.lib_texture = ctk.CTkOptionMenu(
            r2, values=["- ไม่ใช้ -"], command=self._pick_lib_texture,
            fg_color=C["panel3"], button_color=C["panel3"], button_hover_color=C["accent"],
            text_color=C["text"], font=ctk.CTkFont(FONT_UI, 10),
            dropdown_font=ctk.CTkFont(FONT_UI, 10), width=300)
        self.lib_texture.pack(side="left", fill="x", expand=True)
        self.pair_note = label(li, "", size=10, color=C["warn"], justify="left",
                               wraplength=380)
        self.pair_note.pack(anchor="w", pady=(8, 0))

        act = ctk.CTkFrame(mid, fg_color="transparent")
        act.pack(fill="x", pady=(6, 0))
        btn(act, "✨  เพิ่มเข้าตู้เสื้อผ้า", self.add_outfit, color=C["accent"],
            height=44, size=14).pack(fill="x")
        btn(act, "ล้างช่องทั้งหมด", self.clear_form, height=30, size=10).pack(
            fill="x", pady=(6, 0))

        # --- คอลัมน์ขวา: พรีวิว ---
        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=2, sticky="nsew", pady=6)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        head = ctk.CTkFrame(right, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        label(head, "ตัวอย่าง", size=12, bold=True).pack(side="left")
        self.view_mode = ctk.CTkSegmentedButton(
            head, values=["3D", "สกิน", "ไอคอน"], command=lambda _v: self.refresh_preview(),
            fg_color=C["panel"], selected_color=C["accent"],
            selected_hover_color=C["accent"], unselected_color=C["panel2"],
            text_color=C["text"], font=ctk.CTkFont(FONT_UI, 10))
        self.view_mode.set("3D")
        self.view_mode.pack(side="right")

        self.preview = ModelView(right, width=352, height=392)
        self.preview.grid(row=1, column=0, sticky="nsew")

        tools = ctk.CTkFrame(right, fg_color="transparent")
        tools.grid(row=2, column=0, sticky="ew", pady=6)
        btn(tools, "🎯 ใช้มุมนี้ทำไอคอน", self.snapshot_icon, height=30,
            size=10).pack(side="left", fill="x", expand=True)
        btn(tools, "↺ มุมเริ่มต้น", lambda: self.preview.reset_view(), height=30,
            size=10, width=90).pack(side="left", padx=(6, 0))

        foot = ctk.CTkFrame(right, fg_color="transparent")
        foot.grid(row=3, column=0, sticky="ew", pady=(0, 4))
        self.mannequin_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(foot, text="โชว์ตัวผู้เล่นเทียบขนาด", variable=self.mannequin_var,
                        command=self.refresh_preview, fg_color=C["accent"],
                        hover_color=C["accent"], text_color=C["muted"],
                        font=ctk.CTkFont(FONT_UI, 10), checkbox_width=16,
                        checkbox_height=16).pack(side="left")
        label(foot, "ลากเมาส์ = หมุน | ลูกกลิ้ง = ซูม", size=9,
              color=C["muted"]).pack(side="right")

    # ── แท็บ 2: ตู้เสื้อผ้า ─────────────────────────────────────────────────

    def _tab_wardrobe(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=0, minsize=380)
        tab.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(tab, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=6)
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.ward_title = label(bar, "ชุดทั้งหมดในตู้", size=13, bold=True)
        self.ward_title.pack(side="left")
        btn(bar, "＋ หมวดใหม่", self.new_category, height=28, size=10).pack(side="right")

        self.ward_list = ctk.CTkScrollableFrame(left, fg_color=C["panel"],
                                                corner_radius=12)
        self.ward_list.grid(row=1, column=0, sticky="nsew")

        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=6, padx=(0, 6))
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        label(right, "รายละเอียดชุดที่เลือก", size=12, bold=True).grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        self.detail_view = ModelView(right, width=360, height=330)
        self.detail_view.grid(row=1, column=0, sticky="nsew")

        info = card(right)
        info.grid(row=2, column=0, sticky="ew", pady=8)
        self.detail_text = label(info, "ยังไม่ได้เลือกชุด", size=10, color=C["muted"],
                                 justify="left", wraplength=330)
        self.detail_text.pack(padx=14, pady=12, anchor="w")

        acts = ctk.CTkFrame(right, fg_color="transparent")
        acts.grid(row=3, column=0, sticky="ew")
        btn(acts, "▲", lambda: self.move_option(-1), height=30, width=44,
            size=11).pack(side="left")
        btn(acts, "▼", lambda: self.move_option(1), height=30, width=44,
            size=11).pack(side="left", padx=4)
        btn(acts, "✎ เปลี่ยนชื่อ", self.rename_option, height=30, size=10).pack(
            side="left", padx=4)
        btn(acts, "🗑 ลบชุดนี้", self.delete_option, height=30, size=10,
            color=C["danger"]).pack(side="right")

    # ── แท็บ 3: โมเดล & สกิน ───────────────────────────────────────────────

    def _tab_models(self, tab):
        tab.grid_columnconfigure(0, weight=1, minsize=380)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        label(tab, "โมเดลที่มีในแอดออน", size=13, bold=True).grid(
            row=0, column=0, sticky="w", pady=(6, 6))
        label(tab, "texture ที่จับคู่กับโมเดลนี้ได้", size=13, bold=True).grid(
            row=0, column=1, sticky="w", padx=(12, 0), pady=(6, 6))

        self.model_list = ctk.CTkScrollableFrame(tab, fg_color=C["panel"], corner_radius=12)
        self.model_list.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))

        right = ctk.CTkFrame(tab, fg_color=C["panel"], corner_radius=12)
        right.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=(0, 6))
        right.grid_rowconfigure(5, weight=1)
        right.grid_columnconfigure(0, weight=1)

        # -- เชื่อมกับส่วนของร่างกาย + แทนที่ --
        att = ctk.CTkFrame(right, fg_color=C["panel2"], corner_radius=10)
        att.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        label(att, "เชื่อมกับส่วนของร่างกาย", size=12, bold=True).pack(anchor="w", padx=12, pady=(10, 2))
        self.attach_detect = label(att, "เลือกโมเดลทางซ้ายก่อน", size=10, color=C["muted"],
                                   justify="left", wraplength=360)
        self.attach_detect.pack(anchor="w", padx=12, pady=(0, 6))
        rowf = ctk.CTkFrame(att, fg_color="transparent")
        rowf.pack(fill="x", padx=12)
        label(rowf, "เกาะกับ", size=10, color=C["muted"]).pack(side="left", padx=(0, 8))
        self.attach_var = tk.StringVar(value=ATTACH_NONE)
        self.attach_menu = ctk.CTkOptionMenu(
            rowf, variable=self.attach_var, values=[ATTACH_NONE] + [p["label"] for p in wattach.PARTS],
            fg_color=C["panel3"], button_color=C["accent"], button_hover_color=C["accent"],
            font=ctk.CTkFont(FONT_UI, 11), command=lambda _v: self._on_attach_part())
        self.attach_menu.pack(side="left", fill="x", expand=True)
        rowr = ctk.CTkFrame(att, fg_color="transparent")
        rowr.pack(fill="x", padx=12, pady=(6, 0))
        label(rowr, "เป็น", size=10, color=C["muted"]).pack(side="left", padx=(0, 8))
        self.role_var = tk.StringVar(value=wattach.ROLES[-1]["label"])
        self.role_menu = ctk.CTkOptionMenu(
            rowr, variable=self.role_var, values=[r["label"] for r in wattach.ROLES],
            fg_color=C["panel3"], button_color=C["accent"], button_hover_color=C["accent"],
            font=ctk.CTkFont(FONT_UI, 11))
        self.role_menu.pack(side="left", fill="x", expand=True)
        label(att, "ชิ้นหลัก = โมเดลหัว/ทรงตัว ซ่อนส่วนเดิมของผู้เล่น + ซ่อนชิ้นหลักของหมวดอื่นที่ส่วนเดียวกัน\n"
                   "ของตกแต่ง = ที่คาดผม/หมวก ซ้อนทับเสมอ ไม่ซ่อนอะไร ไม่โดนใครซ่อน",
              size=9, color=C["muted"], justify="left", wraplength=360).pack(anchor="w", padx=12, pady=(4, 2))
        self.slim_var = tk.BooleanVar(value=False)
        self.slim_check = ctk.CTkCheckBox(
            att, text="💪 ทำรุ่นแขนเล็ก (Slim 3px) ให้โมเดลนี้", variable=self.slim_var,
            command=self.save_slim, fg_color=C["accent"], hover_color=C["accent"],
            text_color=C["text"], font=ctk.CTkFont(FONT_UI, 11),
            checkbox_width=18, checkbox_height=18)
        self.slim_check.pack(anchor="w", padx=12, pady=(4, 4))
        self.attach_btn = btn(att, "💾  บันทึกการเชื่อม", self.save_attach,
                              color=C["accent2"], height=32, size=11)
        self.attach_btn.pack(fill="x", padx=12, pady=(2, 6))
        self.attach_info = label(att, "", size=9, color=C["muted"], justify="left", wraplength=360)
        self.attach_info.pack(anchor="w", padx=12, pady=(0, 10))

        arms = ctk.CTkFrame(right, fg_color=C["panel2"], corner_radius=10)
        arms.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        label(arms, "โหมดแขน (แขนเล็ก / แขนใหญ่)", size=12, bold=True).pack(anchor="w", padx=12, pady=(10, 2))
        label(arms, "มายคราฟมีตัวผู้เล่น 2 ทรง (แขน 4px / 3px) เกมสลับให้เองเฉพาะตัวผู้เล่น\n"
                    "แพ็คอ่านไม่ได้ว่าผู้เล่นใช้ทรงไหน - เลยทำเป็นตัวเลือกในเมนูให้กดเอง",
              size=9, color=C["muted"], justify="left", wraplength=360).pack(anchor="w", padx=12)
        self.arms_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(arms, text="เปิดโหมดแขนในเมนูตู้เสื้อผ้า", variable=self.arms_var,
                        command=self.save_arms, fg_color=C["accent"], hover_color=C["accent"],
                        text_color=C["text"], font=ctk.CTkFont(FONT_UI, 11),
                        checkbox_width=18, checkbox_height=18).pack(anchor="w", padx=12, pady=(6, 10))

        self.bind_title = label(right, "เลือกโมเดลทางซ้ายก่อน", size=12, bold=True)
        self.bind_title.grid(row=2, column=0, sticky="w", padx=14, pady=(12, 2))

        self.lock_var = tk.BooleanVar(value=False)
        self.lock_check = ctk.CTkCheckBox(
            right, text="ล็อก - ให้ใช้ได้เฉพาะ texture ที่ติ๊กไว้เท่านั้น",
            variable=self.lock_var, command=self.save_binding,
            fg_color=C["accent"], hover_color=C["accent"], text_color=C["text"],
            font=ctk.CTkFont(FONT_UI, 11), checkbox_width=18, checkbox_height=18)
        self.lock_check.grid(row=3, column=0, sticky="w", padx=14, pady=(4, 8))

        self.bind_list = ctk.CTkScrollableFrame(right, fg_color=C["panel2"],
                                                corner_radius=10)
        self.bind_list.grid(row=5, column=0, sticky="nsew", padx=12, pady=(0, 12))

    # ── แท็บ 4: สร้าง / ส่งออก ──────────────────────────────────────────────

    def _tab_build(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        left = card(tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=8)
        inner = ctk.CTkFrame(left, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=16)
        label(inner, "สร้างไฟล์แอดออน", size=13, bold=True).pack(anchor="w", pady=(0, 8))
        label(inner, "ทุกครั้งที่เพิ่ม/ลบชุด โปรแกรมจะสร้างไฟล์ให้ใหม่อัตโนมัติอยู่แล้ว\n"
                     "ปุ่มพวกนี้ไว้ใช้ตอนอยากสั่งเอง",
              size=10, color=C["muted"], justify="left").pack(anchor="w", pady=(0, 12))
        btn(inner, "🔨  สร้างไฟล์แอดออนใหม่ทั้งหมด", self.do_build, color=C["accent2"],
            height=40, size=12).pack(fill="x", pady=4)
        btn(inner, "🔍  ตรวจสอบอย่างเดียว (ไม่เขียนไฟล์)", self.do_check,
            height=34, size=11).pack(fill="x", pady=4)
        btn(inner, "🧹  ลบไฟล์ที่ไม่มีชุดไหนใช้แล้ว", self.do_prune,
            height=34, size=11).pack(fill="x", pady=4)
        btn(inner, "🎲  สุ่ม UUID ใหม่ให้แพ็ค (ก่อน import เข้าโลกใหม่)", self.do_new_uuid,
            height=34, size=11).pack(fill="x", pady=4)
        btn(inner, "📄  เปิด wardrobe.json", lambda: self._open(DATA_FILE),
            height=34, size=11).pack(fill="x", pady=4)

        right = card(tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=8)
        inner = ctk.CTkFrame(right, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=16)
        label(inner, "เอาไปใช้ในเกม", size=13, bold=True).pack(anchor="w", pady=(0, 8))
        label(inner, "ส่งออกเป็น .mcaddon ไว้แจก หรือก๊อปเข้าเกมตรง ๆ เพื่อลองเล่น",
              size=10, color=C["muted"], justify="left").pack(anchor="w", pady=(0, 12))
        btn(inner, "📦  ส่งออกเป็น .mcaddon", self.export_mcaddon, color=C["accent"],
            height=40, size=12).pack(fill="x", pady=4)
        btn(inner, "🎮  ติดตั้งลงเกม (development packs)", self.install_to_game,
            height=34, size=11).pack(fill="x", pady=4)
        btn(inner, "📂  เปิดโฟลเดอร์แอดออน", self.open_folder,
            height=34, size=11).pack(fill="x", pady=4)

        label(inner, "", size=4).pack()
        label(inner, "เข้าเกมอัตโนมัติ (Auto Addon Injector)", size=13, bold=True).pack(anchor="w", pady=(10, 4))
        label(inner, "แพ็คตู้เสื้อผ้าเป็น .mcaddon → ยัดเข้าโลกของ Injector → เปิด Minecraft ให้เลย",
              size=10, color=C["muted"], justify="left", wraplength=380).pack(anchor="w", pady=(0, 6))
        self.inj_info = label(inner, "กำลังตรวจ…", size=9, color=C["muted"],
                              justify="left", wraplength=380)
        self.inj_info.pack(anchor="w", pady=(0, 6))
        self.inj_entry = ctk.CTkEntry(
            inner, placeholder_text="เว้นว่าง = ให้โปรแกรมหา auto_addon_injector.py เอง",
            fg_color=C["panel2"], border_color=C["border"], text_color=C["text"],
            font=ctk.CTkFont(FONT_MONO, 10), height=30)
        self.inj_entry.pack(fill="x", pady=2)
        self.autoplay_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(inner, text="กดปุ่ม «บันทึก & สร้างแอดออน» ด้านบนแล้วเข้าเกมเลย",
                        variable=self.autoplay_var, command=self.save_play_config,
                        fg_color=C["accent"], hover_color=C["accent"], text_color=C["text"],
                        font=ctk.CTkFont(FONT_UI, 11), checkbox_width=18,
                        checkbox_height=18).pack(anchor="w", pady=(6, 2))
        self.closemc_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(inner, text="ปิด Minecraft ก่อนเข้าโลกใหม่ (แนะนำ)",
                        variable=self.closemc_var, command=self.save_play_config,
                        fg_color=C["accent"], hover_color=C["accent"], text_color=C["text"],
                        font=ctk.CTkFont(FONT_UI, 11), checkbox_width=18,
                        checkbox_height=18).pack(anchor="w", pady=(0, 6))
        btn(inner, "💾  บันทึกการตั้งค่าเข้าเกม", self.save_play_config,
            height=30, size=11).pack(fill="x", pady=2)
        self.btn_play = btn(inner, "🎮  แพ็ค & เข้าเกมเลย", self.do_play,
                            color=C["accent2"], height=38, size=12)
        self.btn_play.pack(fill="x", pady=4)

        stats = card(tab)
        stats.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 8))
        self.stats_text = label(stats, "", size=11, color=C["text"], justify="left")
        self.stats_text.pack(padx=16, pady=14, anchor="w")

    # ── ระบบลากไฟล์มาวาง ────────────────────────────────────────────────────

    def register_drop(self, widget, callback):
        if self.dnd is None:
            return
        try:
            widget.drop_target_register(self.dnd)
            widget.dnd_bind("<<Drop>>", lambda e: callback(self._split(e.data)))
        except Exception:
            pass

    def _split(self, data):
        try:
            return [Path(p) for p in self.root.tk.splitlist(data)]
        except Exception:
            return [Path(data.strip("{}"))]

    def take_files(self, files, prefer=None):
        """แยกไฟล์ที่วางเข้ามาว่าอันไหนเป็นโมเดล / สกิน / ไอคอน (ใช้ตัวแยกกลางใน wardrobe_core)"""
        flat = [Path(f) for f in files]
        got = []
        pairs = classify_files(flat, prefer=prefer,
                               texture_filled=self.slots["texture"].path is not None)
        for path, kind in pairs:
            self.slots[kind].set_path(path)
            got.append({"model": "โมเดล", "texture": "สกิน", "icon": "ไอคอน"}[kind]
                       + f" ← {path.name}")
            if kind in ("model", "texture"):
                self._auto_name_from(path)

        if got:
            self._auto_switch_category()
            self._sync_pairing()
            self.refresh_preview()
            self.log("รับไฟล์: " + ", ".join(got), "ok")
        elif flat:
            self.log("ไม่รู้จักไฟล์ที่วางมา (รับเฉพาะ .geo.json และรูปภาพ)", "warn")

    def _auto_switch_category(self):
        """มีโมเดลมาด้วยแต่หมวดที่เลือกเป็นแบบสกินล้วน - ย้ายไปหมวดที่ใส่โมเดลได้ให้เลย"""
        if self.slots["model"].path is None:
            return
        cat = self.w.category(self.sel_category)
        if cat is None or cat["kind"] == KIND_OVERLAY:
            return
        target = next((c for c in self.w.categories if c["kind"] == KIND_OVERLAY), None)
        if target is None:
            return
        self.sel_category = target["id"]
        labels = self._cat_labels()
        idx = self.w.category_index(target["id"])
        if 0 <= idx < len(labels):
            self.cat_menu.set(labels[idx])
        self._update_cat_info()
        self.log(f"ไฟล์นี้มีโมเดลด้วย เลยย้ายไปหมวด «{strip_mc(target['name'])}» ให้ "
                 "(เปลี่ยนเองได้ที่ช่องหมวด)", "info")

    def _auto_name_from(self, path):
        if self.name_entry.get().strip():
            return
        stem = path.name
        for suffix in (".geo.json", ".png", ".tga", ".jpg", ".jpeg", ".webp", ".bmp"):
            if stem.lower().endswith(suffix):
                stem = stem[: -len(suffix)]
                break
        self.name_entry.insert(0, stem.replace("_", " ").strip().title())
        self._update_name_preview()

    # ── ฟอร์มเพิ่มชุด ───────────────────────────────────────────────────────

    def _prefix(self):
        code = MC_COLOR_BY_LABEL.get(self.color_menu.get(), "§f")
        return code + ("§l" if self.bold_var.get() else "")

    def _update_name_preview(self):
        raw = self.name_entry.get().strip()
        self.name_preview.configure(
            text=f"ในเกมจะขึ้นว่า:  {raw or '(ยังไม่ได้ใส่ชื่อ)'}"
                 f"    ·    เก็บจริงเป็น  {self._prefix()}{raw}")

    def _on_pick_category(self, value):
        cid = self._cat_id_from_label(value)
        if cid:
            self.sel_category = cid
            self.sel_option = None
        self._update_cat_info()
        self._refresh_library()
        self.refresh_preview()

    def _cat_labels(self):
        out = []
        for cat in self.w.categories:
            kind = "สกิน" if cat["kind"] == KIND_SKIN else "โมเดล"
            out.append(f"{strip_mc(cat['name'])}  ·  {kind} · {len(cat['options'])} ชุด")
        return out or ["- ยังไม่มีหมวด -"]

    def _cat_id_from_label(self, labeltext):
        for cat, lab in zip(self.w.categories, self._cat_labels()):
            if lab == labeltext:
                return cat["id"]
        return None

    def _update_cat_info(self):
        cat = self.w.category(self.sel_category)
        if cat is None:
            self.cat_info.configure(text="ยังไม่มีหมวด - กด «＋ หมวดใหม่» ก่อนนะคะ",
                                    text_color=C["muted"])
            return
        if cat["kind"] == KIND_SKIN:
            msg = ("หมวดแบบ «สกิน» = เปลี่ยนลายบนตัวผู้เล่นเลย ไม่ต้องมีโมเดล\n"
                   f"ใช้ช่อง {SLOT_LABEL[cat['slot']]}")
            color = C["muted"]
            if self.slots["model"].path is not None:
                msg = ("⚠ ตอนนี้มีโมเดลอยู่ในช่อง แต่หมวดนี้เป็นแบบ «สกิน» ที่ไม่ใช้โมเดล\n"
                       "ถ้าเพิ่มตรงนี้ โมเดลจะถูกทิ้ง เหลือแต่ลายแปะบนตัวผู้เล่น\n"
                       "→ ย้ายไปหมวดแบบ «โมเดลซ้อน» เช่น ทรงผม หรือสร้างหมวดใหม่")
                color = C["warn"]
        else:
            msg = ("หมวดแบบ «โมเดลซ้อน» = โมเดลชิ้นใหม่ทับบนตัวผู้เล่น ต้องมีทั้งโมเดลและ texture\n"
                   f"ใช้ช่อง {SLOT_LABEL[cat['slot']]}")
            color = C["muted"]
        self.cat_info.configure(text=msg, text_color=color)

    def _on_player_skin(self):
        """ติ๊กใช้สกินผู้เล่น = โมเดลจะถูกแปะด้วยสกินที่ผู้เล่นใส่อยู่ในเกม ไม่ต้องมีไฟล์ png"""
        slot = self.slots["texture"]
        if self.player_skin_var.get():
            slot.set_path(None)
            slot.status.configure(text="ใช้สกินผู้เล่น", text_color=C["ok"])
            slot.name.configure(text=f"{PLAYER_SKIN_LABEL} - โมเดลจะใช้ลายสกินที่ผู้เล่นใส่อยู่",
                                text_color=C["text"])
            self.log(f"ชุดนี้จะใช้{PLAYER_SKIN_LABEL} - ใช้ได้กับหมวดแบบโมเดลซ้อนเท่านั้น", "info")
        else:
            slot._update()
        self.refresh_preview()

    def clear_form(self):
        self.player_skin_var.set(False)
        for slot in self.slots.values():
            slot.set_path(None)
        self.name_entry.delete(0, "end")
        self._update_name_preview()
        self.pair_note.configure(text="")
        self.refresh_preview()

    # -- คลังของที่มีอยู่แล้ว -------------------------------------------------

    def _refresh_library(self):
        models = ["- ไม่ใช้ -"] + sorted(self.w.models.keys())
        self.lib_model.configure(values=models)
        if self.lib_model.get() not in models:
            self.lib_model.set("- ไม่ใช้ -")
        self.lib_texture.configure(values=self._texture_choices())

    def _texture_choices(self):
        geo = self._current_geometry()
        allowed = self.w.allowed_textures(geo) if geo else None
        if allowed:
            return ["- ไม่ใช้ -"] + sorted(allowed)
        known = set(self.w.textures) | set(self.w.used_textures())
        return ["- ไม่ใช้ -"] + sorted(known)

    def _pick_lib_model(self, value):
        if value == "- ไม่ใช้ -":
            self.slots["model"].set_path(None)
        else:
            entry = self.w.models.get(value) or {}
            f = self.paths.rp / entry.get("file", "")
            self.slots["model"].set_path(f if f.exists() else None, rp_path=value)
            self._auto_switch_category()
        self._sync_pairing()
        self._update_cat_info()
        self.refresh_preview()

    def _pick_lib_texture(self, value):
        if value == "- ไม่ใช้ -":
            self.slots["texture"].set_path(None)
        else:
            f = self.paths.rp / (value + ".png")
            self.slots["texture"].set_path(f if f.exists() else None, rp_path=value)
        self.refresh_preview()

    def _current_geometry(self):
        """geometry id ของโมเดลที่เลือกอยู่ (จากไฟล์ที่วาง หรือจากคลัง)"""
        slot = self.slots["model"]
        if slot.rp_path:
            return slot.rp_path
        if slot.path and slot.path.exists():
            try:
                ids = read_geometry_ids(slot.path)
                return ids[0] if ids else None
            except Exception:
                return None
        return None

    def _sync_pairing(self):
        """บอกผู้ใช้ว่าโมเดลนี้ถูกล็อกให้ใช้กับ texture ไหนบ้าง"""
        geo = self._current_geometry()
        self.lib_texture.configure(values=self._texture_choices())
        if not geo:
            self.pair_note.configure(text="")
            return
        allowed = self.w.allowed_textures(geo)
        if allowed is None:
            self.pair_note.configure(
                text=f"โมเดล {geo} ยังไม่ได้ล็อกคู่ - ใช้กับ texture ไหนก็ได้", )
            return
        names = "\n".join("   • " + a for a in allowed) or "   (ยังไม่ได้เลือกไว้เลย)"
        self.pair_note.configure(
            text=f"⚠ โมเดล {geo} ถูกล็อกให้ใช้ได้เฉพาะ:\n{names}")
        if allowed and self.slots["texture"].path is None:
            first = self.paths.rp / (allowed[0] + ".png")
            if first.exists():
                self.slots["texture"].set_path(first, rp_path=allowed[0])
                self.lib_texture.set(allowed[0])

    # ── พรีวิว ──────────────────────────────────────────────────────────────

    def _load_model_file(self, path):
        key = (str(path), Path(path).stat().st_mtime if Path(path).exists() else 0)
        if key not in self._model_cache:
            self._model_cache.clear()
            self._model_cache[key] = gr.load_model(path)
        return self._model_cache[key]

    def _load_image(self, path):
        path = Path(path)
        if not path.exists():
            return None
        key = (str(path), path.stat().st_mtime)
        if key not in self._img_cache:
            if len(self._img_cache) > 24:
                self._img_cache.clear()
            with Image.open(path) as im:
                self._img_cache[key] = im.convert("RGBA")
        return self._img_cache[key]

    def _mannequin(self):
        """ตัวผู้เล่นสีเทาไว้เทียบขนาด/ตำแหน่งของโมเดลที่ซ้อนบนตัว"""
        if not getattr(self, "mannequin_var", None) or not self.mannequin_var.get():
            return []
        return [(gr.builtin_humanoid(), None)]

    def refresh_preview(self):
        self._update_cat_info()      # ช่องไฟล์เปลี่ยน คำเตือนหมวดต้องเปลี่ยนตาม
        mode = self.view_mode.get()
        tex_path = self.slots["texture"].path
        icon_path = self.slots["icon"].path
        model_path = self.slots["model"].path

        if mode == "ไอคอน":
            img = self._load_image(icon_path) if icon_path else None
            if img is None:
                self.preview.clear("ยังไม่มีไอคอน\n(กด «ใช้มุมนี้ทำไอคอน» ให้สร้างจากโมเดลได้)")
            else:
                self.preview.show_image(img)
            return
        if mode == "สกิน":
            if self.player_skin_var.get():
                self.preview.clear(f"{PLAYER_SKIN_LABEL}\n(ในเกมจะใช้ลายสกินที่ผู้เล่นใส่อยู่ตอนนั้น)")
                return
            img = self._load_image(tex_path) if tex_path else None
            if img is None:
                self.preview.clear("ยังไม่ได้ใส่ไฟล์สกิน")
            else:
                self.preview.show_image(img)
            return

        use_player = self.player_skin_var.get()
        texture = self._load_image(tex_path) if (tex_path and not use_player) else None
        if use_player and not model_path:
            self.preview.clear(f"ใส่โมเดลด้วยนะคะ\nโมเดลจะถูกแปะด้วย{PLAYER_SKIN_LABEL}")
            return
        try:
            if model_path and Path(model_path).exists():
                model = self._load_model_file(model_path)
                if model.empty:
                    self.preview.clear(
                        "โมเดลนี้ไม่มีรูปทรงที่วาดได้\n(ไฟล์อาจเป็นโมเดลเปล่า หรือใช้รูปแบบที่ยังไม่รองรับ)")
                    return
                self.preview.show_model(model, texture, extra=self._mannequin())
            elif texture is not None:
                # ชุดที่เป็นสกินล้วน - ลองใส่บนตัวผู้เล่นมาตรฐาน
                self.preview.show_model(gr.builtin_humanoid(), texture)
            else:
                self.preview.clear("ลากโมเดลหรือสกินมาวางเพื่อดูตัวอย่าง")
        except Exception as err:
            self.preview.clear(f"เปิดโมเดลไม่ได้:\n{err}")
            self.log(f"อ่านโมเดลไม่สำเร็จ: {err}", "err")

    def snapshot_icon(self):
        if self.preview.model is None:
            self.log("ยังไม่มีโมเดล/สกินให้ถ่ายรูป", "warn")
            return
        try:
            img = self.preview.snapshot(160)
        except Exception as err:
            self.log(f"สร้างไอคอนไม่สำเร็จ: {err}", "err")
            return
        if img is None:
            return
        tmp = TOOLS_DIR / "_icon_tmp"
        tmp.mkdir(exist_ok=True)
        name = slugify(self.name_entry.get(), "icon")
        out = tmp / f"{name}_{datetime.now().strftime('%H%M%S')}.png"
        img.save(out)
        self.slots["icon"].set_path(out)
        self.view_mode.set("ไอคอน")
        self.refresh_preview()
        self.log(f"สร้างไอคอนจากมุมที่เห็นแล้ว ({img.width}x{img.height})", "ok")

    # ── เพิ่มชุดเข้าตู้ ─────────────────────────────────────────────────────

    def add_outfit(self):
        cat = self.w.category(self.sel_category)
        if cat is None:
            messagebox.showwarning("ยังไม่มีหมวด", "สร้างหมวดก่อนนะคะ (ปุ่ม ＋ หมวดใหม่)")
            return
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("ยังไม่ได้ตั้งชื่อ", "ใส่ชื่อชุดก่อนนะคะ")
            return
        tex_slot = self.slots["texture"]
        use_player = self.player_skin_var.get()
        if tex_slot.path is None and not use_player:
            if self.slots["model"].path is None:
                messagebox.showwarning("ยังไม่มีสกิน", "ชุดหนึ่งชุดต้องมีไฟล์ texture (.png)")
                return
            # มีโมเดลแต่ไม่มี png = เกือบแน่ว่าจะให้ใช้สกินผู้เล่น เสนอให้เลย
            if not messagebox.askyesno(
                    "ไม่มีไฟล์สกิน",
                    f"โมเดล {self.slots['model'].path.name} ยังไม่มีไฟล์สกิน (.png)\n\n"
                    f"ให้โมเดลนี้ใช้{PLAYER_SKIN_LABEL}เลยไหม?\n"
                    "(โมเดลจะถูกแปะด้วยลายสกินที่ผู้เล่นใส่อยู่ในเกม เหมาะกับหน้าอก/ตัว/แขน)"):
                return
            self.player_skin_var.set(True)
            self._on_player_skin()
            use_player = True
        if use_player and cat["kind"] == KIND_SKIN:
            cat = self._resolve_model_in_skin_category(cat)
            if cat is None:
                return
        model_slot = self.slots["model"]
        if cat["kind"] == KIND_OVERLAY and model_slot.path is None:
            messagebox.showwarning(
                "ยังไม่มีโมเดล",
                f"หมวด «{strip_mc(cat['name'])}» เป็นแบบโมเดลซ้อน ต้องมีไฟล์ .geo.json ด้วย")
            return

        # มีโมเดลอยู่ แต่หมวดที่เลือกไม่ใช้โมเดล - ห้ามทิ้งเงียบ ๆ ต้องถามก่อน
        if cat["kind"] == KIND_SKIN and model_slot.path is not None:
            cat = self._resolve_model_in_skin_category(cat)
            if cat is None:
                return

        try:
            self._do_add(cat, name)
        except Exception as err:
            self.log("เพิ่มชุดไม่สำเร็จ: " + str(err), "err")
            self.log(traceback.format_exc().strip().splitlines()[-1], "err")
            messagebox.showerror("เพิ่มชุดไม่สำเร็จ", str(err))

    def _resolve_model_in_skin_category(self, cat):
        """เลือกโมเดลมาแล้วแต่หมวดเป็นแบบสกิน - ถามว่าจะย้ายหมวด หรือทิ้งโมเดล

        คืนหมวดที่จะใช้จริง หรือ None ถ้าผู้ใช้ยกเลิก
        """
        if not cat["options"]:
            if messagebox.askyesno(
                    "หมวดนี้เป็นแบบ «เปลี่ยนลายทั้งตัว»",
                    f"หมวด «{strip_mc(cat['name'])}» ถูกสร้างเป็นแบบ «เปลี่ยนลายทั้งตัว» (รับแค่ไฟล์ png)\n"
                    "แต่ชุดนี้ใช้โมเดล 3D\n\n"
                    f"หมวดนี้ยังว่าง เปลี่ยนให้เป็นแบบ «โมเดล 3D» เลยไหม?"):
                self.w.set_category_kind(cat["id"], KIND_OVERLAY)
                self.w.save()
                self.log(f"เปลี่ยนหมวด «{strip_mc(cat['name'])}» เป็นแบบโมเดล 3D แล้ว", "ok")
                self.refresh_all()
                return cat
        targets = [c for c in self.w.categories if c["kind"] == KIND_OVERLAY]
        if not targets:
            messagebox.showwarning(
                "หมวดนี้ใส่โมเดลไม่ได้",
                f"หมวด «{strip_mc(cat['name'])}» เป็นแบบสกิน ใช้ได้แค่ไฟล์ .png\n\n"
                "ชุดที่มีโมเดล 3 มิติต้องอยู่ในหมวดแบบ «โมเดลซ้อนบนตัว»\n"
                "กด «＋ หมวดใหม่» สร้างหมวดแบบโมเดลซ้อนก่อนนะคะ")
            return None

        target = targets[0]
        answer = messagebox.askyesnocancel(
            "หมวดนี้ไม่ใช้โมเดล",
            f"หมวด «{strip_mc(cat['name'])}» เป็นแบบ «สกิน» คือเปลี่ยนลายบนตัวผู้เล่นเฉย ๆ\n"
            f"ถ้าเพิ่มตรงนี้ โมเดล {self.slots['model'].path.name} จะถูกทิ้ง\n"
            f"เหลือแต่ลายไปแปะบนตัวคน (มักออกมาเละ)\n\n"
            f"ใช่   = ย้ายไปหมวด «{strip_mc(target['name'])}» แล้วเพิ่มพร้อมโมเดล  (แนะนำ)\n"
            f"ไม่ใช่ = เพิ่มแบบสกินล้วน ทิ้งโมเดลจริง ๆ\n"
            f"ยกเลิก = ยังไม่เพิ่ม")
        if answer is None:
            return None
        if answer:
            self.sel_category = target["id"]
            labels = self._cat_labels()
            idx = self.w.category_index(target["id"])
            if 0 <= idx < len(labels):
                self.cat_menu.set(labels[idx])
            self._update_cat_info()
            self.log(f"ย้ายไปเพิ่มในหมวด «{strip_mc(target['name'])}» เพื่อให้ใช้โมเดลได้", "info")
            return target
        self.slots["model"].set_path(None)
        self.log("เพิ่มแบบสกินล้วน (ทิ้งโมเดลตามที่เลือก)", "warn")
        return cat

    def _do_add(self, cat, name):
        display = self._prefix() + name
        base = slugify(name, cat["id"])
        oid = unique_slug(base, self.w.option_ids())

        # โมเดล
        geometry = None
        if cat["kind"] == KIND_OVERLAY:
            slot = self.slots["model"]
            if slot.rp_path:
                geometry = slot.rp_path
            else:
                rp_file, ids = import_model(self.paths, slot.path, oid, registry=self.w.models)
                geometry = ids[0]
                if len(ids) > 1:
                    self.log(f"ไฟล์โมเดลมี {len(ids)} geometry - เลือกอันแรก: {geometry}", "warn")
                self.w.register_model(geometry, rp_file)
                self.w.own(rp_file)
                self.log(f"คัดลอกโมเดล → RP/{rp_file}", "ok")

        # texture
        slot = self.slots["texture"]
        if self.player_skin_var.get():
            texture = PLAYER_SKIN
        elif slot.rp_path:
            texture = slot.rp_path
        else:
            folder = f"{cat['id']}_skin"
            texture = import_texture(self.paths, slot.path, folder, oid)
            self.w.register_texture(texture, "entity", str(slot.path))
            self.w.own(texture + ".png")
            self.log(f"คัดลอกสกิน → RP/{texture}.png", "ok")

        if geometry and not self.w.texture_allowed(geometry, texture):
            allowed = ", ".join(self.w.allowed_textures(geometry) or [])
            raise ValueError(
                f"โมเดล {geometry} ถูกล็อกให้ใช้ได้เฉพาะ: {allowed}\n"
                f"แต่กำลังจับคู่กับ {texture}")
        if geometry and texture != PLAYER_SKIN:
            self.w.register_model(geometry, self.w.models[geometry]["file"], [texture])
        if geometry:
            found = wattach.autodetect_new_model(self.paths, self.w, geometry)
            if found:
                self.log(found + " — เปิด/ปิด «แทนที่ส่วนนั้น» ได้ที่แท็บ «โมเดล & สกิน»", "info")
            elif not (self.w.models.get(geometry) or {}).get("attach"):
                self.log(f"{geometry}: ไฟล์โมเดลไม่ได้บอกว่าเกาะกระดูกไหน "
                         "— ไปเลือกส่วนของร่างกายให้ที่แท็บ «โมเดล & สกิน»", "warn")

        # ไอคอน
        slot = self.slots["icon"]
        if slot.path is not None:
            icon = import_icon(self.paths, slot.path, oid)
            self.w.own(icon + ".png")
            self.log(f"คัดลอกไอคอน → RP/{icon}.png", "ok")
        else:
            icon = self._auto_icon(oid, geometry, texture)

        self.w.add_option(cat["id"], display, texture, geometry, icon, option_id=oid)
        self.w.save()
        self.log(f"เพิ่ม «{name}» เข้าหมวด {strip_mc(cat['name'])} แล้ว", "ok")
        self.do_build(quiet=True)
        self.clear_form()
        self.sel_option = oid
        self.refresh_all()

    def _auto_icon(self, oid, geometry, texture):
        """ไม่ได้ใส่ไอคอนมา - เรนเดอร์จากโมเดล/สกินให้เลย"""
        try:
            if geometry:
                model = self._load_model_file(self.paths.rp / self.w.models[geometry]["file"])
            else:
                model = gr.builtin_humanoid()
            if model.empty:
                self.log("โมเดลนี้วาดตัวอย่างไม่ได้ เลยสร้างไอคอนอัตโนมัติให้ไม่ได้ "
                         "- ใส่ไฟล์ไอคอนเองได้เลย", "warn")
                return ""
            tex_img = None if texture == PLAYER_SKIN else \
                self._load_image(self.paths.rp / (texture + ".png"))
            img = gr.render_icon(model, tex_img, size=160)
            dst = self.paths.rp / f"textures/ui/bunny/{oid}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            img.save(dst)
            self.w.own(f"textures/ui/bunny/{oid}.png")
            self.log(f"สร้างไอคอนอัตโนมัติ → RP/textures/ui/bunny/{oid}.png", "ok")
            return f"textures/ui/bunny/{oid}"
        except Exception as err:
            self.log(f"สร้างไอคอนอัตโนมัติไม่สำเร็จ ({err}) - จะใช้ไอคอนของหมวดแทน", "warn")
            return ""

    # ── หมวด ────────────────────────────────────────────────────────────────

    def new_category(self):
        dlg = CategoryDialog(self.root, self.w)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        name, kind, slot = dlg.result
        cat = self.w.add_category(name, kind, slot)
        self.w.save()
        self.sel_category = cat["id"]
        self.log(f"สร้างหมวดใหม่ «{strip_mc(name)}» ({SLOT_LABEL[cat['slot']]})", "ok")
        self.do_build(quiet=True)
        self.refresh_all()

    def delete_category(self, cid):
        cat = self.w.category(cid)
        if cat is None:
            return
        if not messagebox.askyesno(
                "ลบหมวด",
                f"ลบหมวด «{strip_mc(cat['name'])}» และชุดข้างในทั้ง {len(cat['options'])} ชุด?\n"
                "(ไฟล์รูปยังอยู่ ลบทีหลังได้ที่ปุ่ม «ลบไฟล์ที่ไม่มีชุดไหนใช้»)"):
            return
        self.w.remove_category(cid)
        self.w.save()
        if self.sel_category == cid:
            self.sel_category = self.w.categories[0]["id"] if self.w.categories else None
        self.log(f"ลบหมวด {strip_mc(cat['name'])} แล้ว", "ok")
        self.do_build(quiet=True)
        self.refresh_all()

    # ── ชุดในตู้ ────────────────────────────────────────────────────────────

    def select_option(self, cid, oid):
        self.sel_category = cid
        self.sel_option = oid
        self.refresh_wardrobe()
        self._show_detail()

    def _show_detail(self):
        cat = self.w.category(self.sel_category)
        opt = None
        if cat:
            opt = next((o for o in cat["options"] if o["id"] == self.sel_option), None)
        if opt is None:
            self.detail_view.clear("เลือกชุดจากรายการทางซ้าย")
            self.detail_text.configure(text="ยังไม่ได้เลือกชุด")
            return
        texture = None if opt["texture"] == PLAYER_SKIN else \
            self._load_image(self.paths.rp / (opt["texture"] + ".png"))
        try:
            if opt.get("model"):
                entry = self.w.models.get(opt["model"], {})
                model = self._load_model_file(self.paths.rp / entry.get("file", ""))
                self.detail_view.show_model(model, texture, extra=self._mannequin())
            else:
                self.detail_view.show_model(gr.builtin_humanoid(), texture)
        except Exception as err:
            self.detail_view.clear(f"เปิดโมเดลไม่ได้: {err}")
        index = cat["options"].index(opt) + 1
        self.detail_text.configure(text=(
            f"ชื่อในเกม : {strip_mc(opt['name'])}\n"
            f"หมวด      : {strip_mc(cat['name'])}\n"
            f"ค่าในเกม  : {cat['slot']} = {index}\n"
            f"สกิน      : {PLAYER_SKIN_LABEL if opt['texture'] == PLAYER_SKIN else opt['texture']}\n"
            f"โมเดล     : {opt.get('model') or '- ใช้ตัวผู้เล่น -'}\n"
            f"ไอคอน     : {opt.get('icon') or '- ใช้ของหมวด -'}"))

    def move_option(self, delta):
        if not self.sel_option:
            return
        if self.w.move_option(self.sel_category, self.sel_option, delta):
            self.w.save()
            self.do_build(quiet=True)
            self.refresh_all()

    def _prompt(self, title, prompt, initial="", note=""):
        dlg = TextPrompt(self.root, title, prompt, initial, note)
        self.root.wait_window(dlg)
        return dlg.result

    def rename_category(self, cid):
        cat = self.w.category(cid)
        if cat is None:
            return
        new = self._prompt("เปลี่ยนชื่อหมวด", "ชื่อหมวดที่จะโชว์ในเมนู", cat["name"],
                           "ใส่โค้ดสีเองได้ เช่น §0§lไดโนเสาร์ (Dinosaur)")
        if not new or new == cat["name"]:
            return
        cat["name"] = new
        self.w.save()
        self.log(f"เปลี่ยนชื่อหมวดเป็น «{strip_mc(new)}» แล้ว", "ok")
        self.do_build(quiet=True)
        self.refresh_all()

    def rename_option(self):
        cat = self.w.category(self.sel_category)
        opt = next((o for o in cat["options"] if o["id"] == self.sel_option), None) if cat else None
        if opt is None:
            return
        new = self._prompt("เปลี่ยนชื่อชุด", "ชื่อชุดที่จะโชว์ในเมนู", opt["name"],
                           "ใส่โค้ดสีเองได้ เช่น §5§lชุดเมด (Maid Dress)")
        if not new or new == opt["name"]:
            return
        opt["name"] = new
        self.w.save()
        self.do_build(quiet=True)
        self.refresh_all()

    def delete_option(self):
        cat = self.w.category(self.sel_category)
        opt = next((o for o in cat["options"] if o["id"] == self.sel_option), None) if cat else None
        if opt is None:
            return
        if not messagebox.askyesno("ลบชุด", f"ลบ «{strip_mc(opt['name'])}» ออกจากตู้?"):
            return
        self.w.remove_option(self.sel_category, self.sel_option)
        self.w.save()
        self.sel_option = None
        self.log(f"ลบชุด {strip_mc(opt['name'])} แล้ว", "ok")
        self.do_build(quiet=True)
        self.refresh_all()

    # ── ผูกโมเดลกับ texture ─────────────────────────────────────────────────

    def select_model(self, geometry):
        self.sel_model = geometry
        self.refresh_models()
        self.refresh_attach()

    def save_binding(self):
        if not self.sel_model:
            return
        entry = self.w.models.setdefault(self.sel_model, {"file": "", "textures": []})
        entry["textures"] = [t for t, var in self._bind_vars.items() if var.get()]
        entry["locked"] = bool(self.lock_var.get())
        self.w.save()
        state = "ล็อก" if entry["locked"] else "ไม่ล็อก"
        self.log(f"บันทึกคู่ของ {self.sel_model} ({state}, {len(entry['textures'])} texture)", "ok")
        self._sync_pairing()

    # ── สร้าง / ส่งออก ──────────────────────────────────────────────────────

    def do_build_button(self):
        """ปุ่มเขียวด้านบน - ครบวงจร: บันทึก → สร้างไฟล์ → แพ็ค → ยัดเข้าโลก → เปิดเกม

        ถ้าปิด «เข้าเกมอัตโนมัติ» หรือหา injector ไม่เจอ จะทำแค่สร้างไฟล์เหมือนเดิม
        """
        if bool(self.autoplay_var.get()) and (getattr(self, "_inj", None) or {}).get("ok"):
            return self.do_play()
        return self.do_build()

    def do_build(self, quiet=False):
        try:
            res = Builder(self.addon_dir, self.w).build()
        except Exception as err:
            self.log("สร้างไฟล์ไม่สำเร็จ: " + str(err), "err")
            self.status.configure(text="ผิดพลาด", text_color=C["err"])
            if not quiet:
                messagebox.showerror("สร้างไฟล์ไม่สำเร็จ", str(err))
            return None
        self._report(res, quiet)
        self.refresh_stats()
        if not quiet:            # กดปุ่มเอง - ต้องเห็นผลชัด ๆ ไม่ใช่เงียบ ๆ
            if res.errors:
                messagebox.showerror("สร้างไฟล์ไม่สำเร็จ", "\n".join("✗ " + e for e in res.errors))
            else:
                body = "\n".join(["✓ " + f for f in res.written]
                                 + ["› " + n for n in getattr(res, "notes", [])]
                                 + ["! " + wv for wv in res.warnings])
                messagebox.showinfo("สร้างไฟล์แอดออนเรียบร้อย",
                                    res.summary() + ("\n\n" + body if body else ""))
        return res

    # ── เข้าเกมอัตโนมัติ ────────────────────────────────────────────────────

    def refresh_injector(self):
        cfg = load_root_config()
        self.autoplay_var.set(bool(cfg.get("auto_play", True)))
        self.closemc_var.set(bool(cfg.get("close_mc", False)))
        if not self.inj_entry.get():
            self.inj_entry.insert(0, cfg.get("injector") or "")
        found = wplay.find_injector(cfg, TOOLS_DIR.parent)
        info = wplay.injector_info(found) if found else {"ok": False,
                                                         "error": "หา auto_addon_injector.py ไม่เจอ"}
        self._inj = info
        if info.get("ok"):
            size = f"  ({info['mcworld_size'] // 1024} KB)" if info["mcworld_ok"] else \
                   "  — ยังไม่มี จะถูกสร้างตอนแพ็คครั้งแรก"
            text = (f"✓ {info['path']}\n   โลก : {info['world']}"
                    + ("" if info["world_ok"] else "   ⚠ ไม่มี level.dat")
                    + f"\n   ไฟล์โลกที่จะเปิด : {info['mcworld']}{size}")
        else:
            text = "⚠ " + info.get("error", "?")
        self.inj_info.configure(text=text)
        self.btn_play.configure(state="normal" if info.get("ok") else "disabled")

    def save_play_config(self):
        cfg = load_root_config()
        cfg["injector"] = self.inj_entry.get().strip()
        cfg["auto_play"] = bool(self.autoplay_var.get())
        cfg["close_mc"] = bool(self.closemc_var.get())
        save_root_config(cfg)
        self.log("บันทึกการตั้งค่าเข้าเกมแล้ว", "ok")
        self.refresh_injector()

    def do_play(self, build_first=True):
        """แพ็ค .mcaddon → ยัดเข้าโลก → เปิดเกม"""
        if build_first:
            res = self.do_build(quiet=True)
            if res is None or res.errors:
                messagebox.showerror("ยังเข้าเกมไม่ได้",
                                     "สร้างไฟล์แอดออนไม่ผ่าน - แก้ข้อผิดพลาดก่อน\n\n"
                                     + "\n".join("✗ " + e for e in (res.errors if res else [])))
                return
        info = getattr(self, "_inj", None) or {}
        if not info.get("ok"):
            self.refresh_injector()
            info = getattr(self, "_inj", None) or {}
        if not info.get("ok"):
            messagebox.showerror("ยังเข้าเกมอัตโนมัติไม่ได้",
                                 info.get("error", "หา auto_addon_injector.py ไม่เจอ")
                                 + "\n\nตั้ง path เองได้ในช่องด้านล่าง")
            return
        self.status.configure(text="กำลังแพ็ค & เข้าเกม…", text_color=C["warn"])
        self.root.update_idletasks()
        out = wplay.pack_and_play(self.addon_dir, info["path"], play=True,
                                  close_mc=bool(self.closemc_var.get()),
                                  log=lambda kind, msg: self.log(msg, kind))
        self.refresh_injector()
        if out.get("ok"):
            self.status.configure(text="เข้าเกมแล้ว", text_color=C["ok"])
            messagebox.showinfo("แพ็ค & เข้าเกมเรียบร้อย",
                                f"📦 {out.get('mcaddon', '')}\n🌍 {out.get('mcworld', '')}\n\n"
                                "เปิด Minecraft ให้แล้ว - ในเกมเลือกโลกที่เพิ่ง import เข้ามาได้เลย")
        else:
            self.status.configure(text="เข้าเกมไม่สำเร็จ", text_color=C["err"])
            messagebox.showerror("เข้าเกมไม่สำเร็จ", out.get("error", "?"))

    def do_new_uuid(self):
        """สุ่ม UUID ใหม่ + บวกเวอร์ชัน - ใช้ตอนจะ import แพ็คเข้าโลกใหม่"""
        before = {}
        for pack in ("BP", "RP"):
            mp = self.addon_dir / pack / "manifest.json"
            if not mp.exists():
                messagebox.showerror("สุ่ม UUID ไม่ได้", f"ไม่เจอ {pack}/manifest.json")
                return
            head = jload(mp).get("header", {})
            before[pack] = (head.get("uuid", ""), head.get("version", []))
        now = "\n".join(f"{p}: {u}  v{'.'.join(str(x) for x in v)}" for p, (u, v) in before.items())
        if not messagebox.askyesno(
                "สุ่ม UUID ใหม่ให้แพ็ค",
                f"ตอนนี้:\n{now}\n\n"
                "สุ่มใหม่แล้วเกมจะมองว่าเป็นแพ็คคนละตัวกับของเดิม\n"
                "(โลกที่ใส่แพ็คเก่าไว้จะหาแพ็คไม่เจอ)\n"
                "จะบวกเลขเวอร์ชันให้ด้วย +0.0.1\n\nสุ่มใหม่เลยไหม?"):
            return
        try:
            bp_uuid, rp_uuid = new_addon_uuids(self.addon_dir)
            bumped = []
            for pack in ("BP", "RP"):
                mp = self.addon_dir / pack / "manifest.json"
                m = jload(mp)
                ver = m.get("header", {}).get("version")
                if isinstance(ver, list) and len(ver) == 3 and all(isinstance(x, int) for x in ver):
                    ver[2] += 1
                    m["header"]["version"] = ver
                    for mod in m.get("modules", []):
                        if mod.get("version") == list(before[pack][1]):
                            mod["version"] = list(ver)
                    jdump(mp, m)
                    bumped.append(f"{pack} {'.'.join(str(x) for x in ver)}")
        except Exception as err:
            self.log("สุ่ม UUID ไม่สำเร็จ: " + str(err), "err")
            messagebox.showerror("สุ่ม UUID ไม่ได้", str(err))
            return
        self.log(f"สุ่ม UUID ใหม่แล้ว - BP {bp_uuid} / RP {rp_uuid}", "ok")
        if bumped:
            self.log("บวกเวอร์ชันเป็น " + ", ".join(bumped), "ok")
        messagebox.showinfo("สุ่ม UUID ใหม่แล้ว",
                            f"BP: {bp_uuid}\nRP: {rp_uuid}"
                            + ("\n\nเวอร์ชันใหม่: " + ", ".join(bumped) if bumped else ""))

    def do_check(self):
        res = BuildResult()
        Builder(self.addon_dir, self.w).validate(res)
        self._report(res, quiet=False, verb="ตรวจสอบ")
        if res.ok and not res.warnings:
            messagebox.showinfo("ตรวจสอบแล้ว", "เรียบร้อยดี ไม่มีปัญหาค่ะ")

    def _report(self, res, quiet=False, verb="สร้างไฟล์"):
        for line in res.errors:
            self.log("✗ " + line, "err")
        for line in getattr(res, "notes", []):
            self.log("› " + line, "info")
        for line in res.warnings:
            self.log("! " + line, "warn")
        if res.errors:
            self.status.configure(text=f"{verb}ไม่ผ่าน ({len(res.errors)})", text_color=C["err"])
        else:
            if not quiet:
                for line in res.written:
                    self.log("เขียน " + line, "ok")
            self.log(f"{verb}เรียบร้อย - {res.summary()}", "ok")
            self.status.configure(text="เรียบร้อย", text_color=C["ok"])

    def do_prune(self):
        removed = prune_unused_assets(self.paths, self.w, dry_run=True)
        if not removed:
            messagebox.showinfo("ไม่มีอะไรต้องลบ", "ไฟล์ทุกอันมีชุดใช้อยู่ค่ะ")
            return
        preview = "\n".join(removed[:25]) + ("\n..." if len(removed) > 25 else "")
        if not messagebox.askyesno("ลบไฟล์ที่ไม่ได้ใช้",
                                   f"จะลบ {len(removed)} ไฟล์ต่อไปนี้:\n\n{preview}"):
            return
        prune_unused_assets(self.paths, self.w, dry_run=False)
        self.w.save()
        self.log(f"ลบไฟล์ที่ไม่ได้ใช้ {len(removed)} ไฟล์", "ok")
        self.refresh_all()

    def export_mcaddon(self):
        res = self.do_build(quiet=True)
        if res is not None and not res.ok:
            messagebox.showerror("ยังส่งออกไม่ได้", "แก้ข้อผิดพลาดในบันทึกด้านล่างก่อนนะคะ")
            return
        default = f"{self.addon_dir.name}.mcaddon"
        out = filedialog.asksaveasfilename(
            title="บันทึกเป็น .mcaddon", defaultextension=".mcaddon",
            initialfile=default, initialdir=str(self.addon_dir.parent),
            filetypes=[("Minecraft Addon", "*.mcaddon")])
        if not out:
            return
        try:
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for pack in ("BP", "RP"):
                    base = self.addon_dir / pack
                    for f in base.rglob("*"):
                        if f.is_file():
                            z.write(f, f"{self.addon_dir.name}_{pack}/{f.relative_to(base)}")
            self.log(f"ส่งออกแล้ว: {out}", "ok")
            messagebox.showinfo("ส่งออกเรียบร้อย", out)
        except Exception as err:
            self.log("ส่งออกไม่สำเร็จ: " + str(err), "err")

    def _com_mojang(self):
        local = os.environ.get("LOCALAPPDATA", "")
        if not local:
            return None
        for pkg in ("Microsoft.MinecraftUWP_8wekyb3d8bbwe",
                    "Microsoft.MinecraftWindowsBeta_8wekyb3d8bbwe"):
            p = Path(local) / "Packages" / pkg / "LocalState" / "games" / "com.mojang"
            if p.exists():
                return p
        return None

    def install_to_game(self):
        res = self.do_build(quiet=True)
        if res is not None and not res.ok:
            messagebox.showerror("ยังติดตั้งไม่ได้", "แก้ข้อผิดพลาดในบันทึกด้านล่างก่อนนะคะ")
            return
        com = self._com_mojang()
        if com is None:
            messagebox.showwarning("หาเกมไม่เจอ",
                                   "ไม่เจอโฟลเดอร์ com.mojang ของ Minecraft Bedrock\n"
                                   "ใช้ปุ่มส่งออก .mcaddon แล้วดับเบิลคลิกติดตั้งแทนได้ค่ะ")
            return
        targets = [(self.addon_dir / "BP", com / "development_behavior_packs" /
                    f"{self.addon_dir.name}_BP"),
                   (self.addon_dir / "RP", com / "development_resource_packs" /
                    f"{self.addon_dir.name}_RP")]
        msg = "จะคัดลอกทับโฟลเดอร์นี้ในเกม:\n\n" + "\n".join(str(t) for _s, t in targets)
        if not messagebox.askyesno("ติดตั้งลงเกม", msg + "\n\nดำเนินการต่อไหม?"):
            return
        try:
            for src, dst in targets:
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
                self.log(f"ติดตั้ง → {dst}", "ok")
            messagebox.showinfo("ติดตั้งแล้ว",
                                "เปิดเกมแล้วเลือกแพ็คในโลกได้เลย\n"
                                "(ถ้าเกมเปิดอยู่ ต้องออกจากโลกแล้วเข้าใหม่)")
        except Exception as err:
            self.log("ติดตั้งไม่สำเร็จ: " + str(err), "err")
            messagebox.showerror("ติดตั้งไม่สำเร็จ", str(err))

    def open_folder(self):
        self._open(self.addon_dir)

    @staticmethod
    def _open(path):
        try:
            if _IS_WIN:
                os.startfile(str(path))       # noqa: S606
            else:
                webbrowser.open(f"file://{path}")
        except Exception:
            pass

    # ── รีเฟรชหน้าจอ ────────────────────────────────────────────────────────

    def refresh_all(self):
        labels = self._cat_labels()
        self.cat_menu.configure(values=labels)
        if self.sel_category:
            idx = self.w.category_index(self.sel_category)
            if 0 <= idx < len(labels):
                self.cat_menu.set(labels[idx])
        elif labels:
            self.cat_menu.set(labels[0])
        self._update_cat_info()
        self._refresh_library()
        self.refresh_wardrobe()
        self.refresh_models()
        self.refresh_attach()
        self.refresh_injector()
        self.refresh_stats()
        self._show_detail()
        self.refresh_preview()
        total = sum(len(c["options"]) for c in self.w.categories)
        self.head_sub.configure(
            text=f"{self.addon_dir}   |   {len(self.w.categories)} หมวด · {total} ชุด")

    def refresh_wardrobe(self):
        for child in self.ward_list.winfo_children():
            child.destroy()
        self._thumbs = []
        total = sum(len(c["options"]) for c in self.w.categories)
        self.ward_title.configure(text=f"ชุดทั้งหมดในตู้  ({total} ชุด)")

        if not self.w.categories:
            label(self.ward_list, "ยังไม่มีหมวดเลย - กด «＋ หมวดใหม่» เพื่อเริ่ม",
                  color=C["muted"]).pack(pady=30)
            return

        for cat in self.w.categories:
            head = ctk.CTkFrame(self.ward_list, fg_color=C["panel2"], corner_radius=8)
            head.pack(fill="x", padx=8, pady=(10, 2))
            kind = "สกิน" if cat["kind"] == KIND_SKIN else "โมเดลซ้อน"
            label(head, f"{strip_mc(cat['name'])}", size=12, bold=True).pack(
                side="left", padx=12, pady=8)
            label(head, f"{kind} · {SLOT_LABEL[cat['slot']]} · {len(cat['options'])} ชุด",
                  size=10, color=C["muted"]).pack(side="left", padx=6)
            btn(head, "🗑", lambda c=cat["id"]: self.delete_category(c), width=32,
                height=24, size=10, color=C["panel3"]).pack(side="right", padx=(4, 8))
            btn(head, "✎", lambda c=cat["id"]: self.rename_category(c), width=32,
                height=24, size=10, color=C["panel3"]).pack(side="right")

            if not cat["options"]:
                label(self.ward_list, "   (ยังไม่มีชุดในหมวดนี้)", size=10,
                      color=C["muted"]).pack(anchor="w", padx=22, pady=(2, 4))
                continue

            for i, opt in enumerate(cat["options"], start=1):
                self._option_row(cat, opt, i)

    def _option_row(self, cat, opt, index):
        selected = (self.sel_category == cat["id"] and self.sel_option == opt["id"])
        row = ctk.CTkFrame(self.ward_list,
                           fg_color=C["panel3"] if selected else C["panel2"],
                           corner_radius=8, border_width=1,
                           border_color=C["accent"] if selected else C["panel2"])
        row.pack(fill="x", padx=14, pady=2)

        icon_path = self.paths.rp / ((opt.get("icon") or "") + ".png")
        thumb = None
        if opt.get("icon") and icon_path.exists():
            try:
                img = fit_thumb(self._load_image(icon_path), (40, 40))
                bg = checker((40, 40), step=5)
                bg.alpha_composite(img, ((40 - img.width) // 2, (40 - img.height) // 2))
                thumb = to_ctk_image(bg, (40, 40))
                self._thumbs.append(thumb)
            except Exception:
                thumb = None
        lbl = ctk.CTkLabel(row, text="" if thumb else "?", image=thumb, width=40, height=40,
                           fg_color=C["panel"], corner_radius=6, text_color=C["muted"])
        lbl.pack(side="left", padx=8, pady=6)

        box = ctk.CTkFrame(row, fg_color="transparent")
        box.pack(side="left", fill="x", expand=True)
        label(box, f"{index}. {strip_mc(opt['name'])}", size=11, bold=True,
              anchor="w").pack(fill="x", anchor="w")
        sub = opt.get("model") or "ใช้ตัวผู้เล่น (สกินล้วน)"
        tex_label = PLAYER_SKIN_LABEL if opt["texture"] == PLAYER_SKIN else opt["texture"].split("/")[-1]
        label(box, f"{tex_label}  ·  {sub}", size=9,
              color=C["muted"], anchor="w").pack(fill="x", anchor="w")

        for widget in (row, lbl, box) + tuple(box.winfo_children()):
            widget.bind("<Button-1>",
                        lambda _e, c=cat["id"], o=opt["id"]: self.select_option(c, o))

    def refresh_models(self):
        for child in self.model_list.winfo_children():
            child.destroy()
        used = self.w.used_models()
        if not self.w.models:
            label(self.model_list, "ยังไม่มีโมเดลในแอดออน\nเพิ่มชุดที่มีไฟล์ .geo.json ก่อนนะคะ",
                  color=C["muted"], justify="center").pack(pady=30)
        for geo in sorted(self.w.models):
            entry = self.w.models[geo]
            selected = geo == self.sel_model
            row = ctk.CTkFrame(self.model_list,
                               fg_color=C["panel3"] if selected else C["panel2"],
                               corner_radius=8, border_width=1,
                               border_color=C["accent"] if selected else C["panel2"])
            row.pack(fill="x", padx=8, pady=3)
            box = ctk.CTkFrame(row, fg_color="transparent")
            box.pack(fill="x", padx=12, pady=8)
            lock = "🔒 ล็อกคู่ไว้" if entry.get("locked") else "🔓 ใช้ได้ทุก texture"
            if entry.get("attach"):
                att = wattach.PART_BY_ID[entry["attach"]]["label"]
                att += ("  ·  ชิ้นหลัก (แทนที่)" if wattach.role_of(entry) == "main"
                        else "  ·  ของตกแต่ง")
            else:
                att = "⚠ ยังไม่ได้เลือกส่วนของร่างกาย"
            if entry.get("slim"):
                att += "  ·  💪 มีรุ่นแขนเล็ก"
            label(box, geo, size=11, bold=True, anchor="w").pack(fill="x", anchor="w")
            label(box, f"{entry.get('file', '?')}\n{lock}  ·  ใช้อยู่ {len(used.get(geo, []))} ชุด"
                       f"\nเกาะ: {att}",
                  size=9, color=C["muted"], anchor="w", justify="left").pack(fill="x", anchor="w")
            for widget in (row, box) + tuple(box.winfo_children()):
                widget.bind("<Button-1>", lambda _e, g=geo: self.select_model(g))

        for child in self.bind_list.winfo_children():
            child.destroy()
        self._bind_vars = {}
        if not self.sel_model:
            self.bind_title.configure(text="เลือกโมเดลทางซ้ายก่อน")
            self.lock_check.configure(state="disabled")
            return
        self.lock_check.configure(state="normal")
        entry = self.w.models.get(self.sel_model, {})
        self.bind_title.configure(text=self.sel_model)
        self.lock_var.set(bool(entry.get("locked")))

        known = sorted(set(self.w.textures) | set(self.w.used_textures()) |
                       set(entry.get("textures", [])))
        if not known:
            label(self.bind_list, "ยังไม่มี texture ในแอดออน", color=C["muted"]).pack(pady=20)
        for tex in known:
            var = tk.BooleanVar(value=tex in entry.get("textures", []))
            self._bind_vars[tex] = var
            ctk.CTkCheckBox(self.bind_list, text=tex, variable=var,
                            command=self.save_binding, fg_color=C["accent"],
                            hover_color=C["accent"], text_color=C["text"],
                            font=ctk.CTkFont(FONT_UI, 10), checkbox_width=17,
                            checkbox_height=17).pack(anchor="w", padx=10, pady=3)

    # ── เชื่อมโมเดลกับส่วนของร่างกาย ────────────────────────────────────────

    @staticmethod
    def _part_of_label(text):
        return next((p["id"] for p in wattach.PARTS if p["label"] == text), "")

    def _on_attach_part(self):
        part = self._part_of_label(self.attach_var.get())
        if not part or part in wattach.NO_HIDE_PARTS:
            self.role_var.set(wattach.ROLES[-1]["label"])
            self.role_menu.configure(state="disabled")
        else:
            self.role_menu.configure(state="normal")

    def refresh_attach(self):
        state = "normal" if self.sel_model else "disabled"
        self.attach_menu.configure(state=state)
        self.attach_btn.configure(state=state)
        self.role_menu.configure(state=state)
        self.arms_var.set(bool(self._arms_cat()))
        entry = (self.w.models or {}).get(self.sel_model or "") or {}
        self.slim_var.set(bool(entry.get("slim")))
        if not self.sel_model:
            self.attach_var.set(ATTACH_NONE)
            self.role_var.set(wattach.ROLES[-1]["label"])
            self.slim_check.configure(state="disabled")
            self.attach_detect.configure(text="เลือกโมเดลทางซ้ายก่อน")
            self.attach_info.configure(text="")
            return
        info = wattach.model_info(self.paths, self.w, self.sel_model)
        part = info["attach"] or info["detected"] or ""
        self.attach_var.set(wattach.PART_BY_ID[part]["label"] if part else ATTACH_NONE)
        self.role_var.set(wattach.ROLE_BY_ID[info["role"]]["label"])
        has_arms = self._model_has_arms(self.sel_model)
        self.slim_check.configure(state="normal" if (has_arms or entry.get("slim")) else "disabled")
        if info["error"]:
            detect = "⚠ " + info["error"]
        elif info["detected"]:
            detect = (f"ไฟล์นี้บอกว่าเกาะ «{wattach.PART_BY_ID[info['detected']]['label']}» "
                      f"— {info['detected_detail']}")
        else:
            detect = ("⚠ ไฟล์นี้ไม่ได้บอกว่าเกาะกระดูกไหน — เลือกส่วนของร่างกายเอง "
                      "แล้วโปรแกรมจะสานโครงกระดูกให้")
        self.attach_detect.configure(text=detect)
        src = {"file": "ไฟล์โมเดลบอกไว้เอง", "auto": "ดูจากกระดูกในไฟล์",
               "manual": "เราสานโครงให้"}.get(info["attach_source"], "")
        lines = [f"ตั้งไว้: {wattach.PART_BY_ID[info['attach']]['label']}" + (f" ({src})" if src else "")
                 if info["attach"] else "ยังไม่ได้ตั้งค่า"]
        if info["woven"]:
            lines.append("ไฟล์โมเดลถูกสานโครงแล้ว (ต้นฉบับอยู่ที่ " + wattach.SRC_DIR + "/)")
        if info["loose"]:
            lines.append("⚠ กระดูกที่ยังไม่เกาะอะไร: " + ", ".join(info["loose"]))
        slim = entry.get("slim") or {}
        if slim:
            lines.append("รุ่นแขนเล็ก: RP/" + slim.get("file", "")
                         + ("  (สร้างอัตโนมัติ)" if slim.get("auto") else ""))
        elif has_arms:
            lines.append("โมเดลนี้มีเมชอยู่บนแขน - ทำรุ่นแขนเล็กได้")
        if info["bones"]:
            lines.append("กระดูกที่มีเมช: " + ", ".join(info["bones"]))
        self.attach_info.configure(text="\n".join(lines))
        self._on_attach_part()

    def _arms_cat(self):
        return next((c for c in self.w.categories
                     if c.get("kind") == KIND_MODE and c.get("mode") == MODE_ARMS), None)

    def _model_has_arms(self, geometry):
        entry = (self.w.models or {}).get(geometry or "") or {}
        path = self.paths.rp / entry.get("file", "")
        if not entry.get("file") or not path.exists():
            return False
        try:
            return wattach.has_arms(wattach.bones_of(
                wattach.geo_block(wattach.load_geo(path), geometry)))
        except Exception:
            return False

    def save_slim(self):
        """สร้าง/ลบโมเดลรุ่นแขนเล็กของโมเดลที่เลือกอยู่"""
        if not self.sel_model:
            return
        try:
            if self.slim_var.get():
                res = wattach.make_slim(self.paths, self.w, self.sel_model)
                self.w.own(res["file"])
                self.log(f"สร้างรุ่นแขนเล็ก → RP/{res['file']} ({res['geometry']}) "
                         f"แก้กระดูก {', '.join(res['bones'])}", "ok")
            else:
                wattach.drop_slim(self.paths, self.w, self.sel_model)
                self.log("ลบรุ่นแขนเล็กแล้ว", "ok")
        except Exception as err:
            self.slim_var.set(not self.slim_var.get())
            messagebox.showerror("ทำรุ่นแขนเล็กไม่ได้", str(err))
            return
        self.w.save()
        self.do_build(quiet=True)
        self.refresh_all()

    def save_arms(self):
        """เปิด/ปิดหมวดโหมดแขนในเมนูตู้เสื้อผ้า"""
        cats = self.w.data["categories"]
        cur = self._arms_cat()
        if self.arms_var.get() and not cur:
            cat = arms_category_data(unique_slug("arms", {c["id"] for c in cats}))
            cat["slot"] = self.w.free_slot() or SLOT_IDS[-1]
            cats.append(cat)
            self.log(f"เปิดโหมดแขนแล้ว (ช่อง {SLOT_LABEL[cat['slot']]})", "ok")
        elif not self.arms_var.get() and cur:
            cats.remove(cur)
            self.log("ปิดโหมดแขนแล้ว", "ok")
        else:
            return
        self.w.save()
        self.do_build(quiet=True)
        self.refresh_all()

    def save_attach(self):
        if not self.sel_model:
            return
        part = self._part_of_label(self.attach_var.get())
        role = next((r["id"] for r in wattach.ROLES if r["label"] == self.role_var.get()),
                    wattach.DEFAULT_ROLE)
        try:
            msg = wattach.apply_attach(self.paths, self.w, self.sel_model, part, role)
        except Exception as err:
            messagebox.showerror("บันทึกไม่ได้", str(err))
            return
        self.w.save()
        self.log(msg, "ok")
        self.do_build(quiet=True)
        self.refresh_all()

    def refresh_stats(self):
        lines = [f"โฟลเดอร์แอดออน : {self.addon_dir}",
                 f"ไฟล์ข้อมูล      : {DATA_FILE}", ""]
        for cat in self.w.categories:
            kind = "สกิน" if cat["kind"] == KIND_SKIN else "โมเดลซ้อน"
            lines.append(f"  • {strip_mc(cat['name'])}  -  {kind}, "
                         f"{SLOT_LABEL[cat['slot']]}, {len(cat['options'])} ชุด")
        used_slots = self.w.used_slots()
        free = [s for s in SLOT_IDS if s not in used_slots]
        note = ", ".join(free) if free else "ไม่เหลือแล้ว (หมวดใหม่จะไปแชร์ช่องเดิม ระบบคำนวณให้เอง)"
        lines.append("")
        lines.append("ช่องที่ยังว่าง : " + note)
        self.stats_text.configure(text="\n".join(lines))

    # ── log ─────────────────────────────────────────────────────────────────

    def log(self, message, kind="info"):
        colors = {"ok": C["ok"], "err": C["err"], "warn": C["warn"], "info": C["info"]}
        stamp = datetime.now().strftime("%H:%M:%S")
        self.logbox.configure(state="normal")
        self.logbox.insert("end", f"[{stamp}] {message}\n")
        self.logbox.tag_add(kind, "end-2l linestart", "end-2l lineend")
        self.logbox.tag_config(kind, foreground=colors.get(kind, C["text"]))
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def run(self):
        self.root.mainloop()


# ── กล่องสร้างหมวดใหม่ ──────────────────────────────────────────────────────

class TextPrompt(ctk.CTkToplevel):
    """กล่องกรอกข้อความที่ใส่ค่าเดิมมาให้แก้ได้ (CTkInputDialog ใส่ค่าเริ่มต้นไม่ได้)"""

    def __init__(self, parent, title, prompt, initial="", note=""):
        super().__init__(parent, fg_color=C["bg"])
        self.title(title)
        self.geometry("480x230")
        self.resizable(False, False)
        self.result = None

        label(self, title, size=14, bold=True, color=C["accent"]).pack(pady=(18, 4))
        label(self, prompt, size=11, color=C["text"]).pack()
        if note:
            label(self, note, size=9, color=C["muted"], justify="center").pack(pady=(4, 0))

        self.entry = ctk.CTkEntry(self, height=36, fg_color=C["panel3"],
                                  border_color=C["border"], text_color=C["text"],
                                  font=ctk.CTkFont(FONT_UI, 12))
        self.entry.pack(fill="x", padx=24, pady=14)
        self.entry.insert(0, initial)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 16))
        btn(row, "ยกเลิก", self.destroy, height=34).pack(side="left", expand=True,
                                                         fill="x", padx=(0, 6))
        btn(row, "ตกลง", self._ok, color=C["accent"], height=34).pack(
            side="left", expand=True, fill="x", padx=(6, 0))
        self.bind("<Return>", lambda _e: self._ok())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(120, self._grab)

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
            self.entry.focus_set()
            self.entry.select_range(0, "end")
        except Exception:
            pass

    def _ok(self):
        text = self.entry.get().strip()
        if text:
            self.result = text
        self.destroy()


class CategoryDialog(ctk.CTkToplevel):
    def __init__(self, parent, wardrobe):
        super().__init__(parent, fg_color=C["bg"])
        self.title("สร้างหมวดใหม่")
        self.geometry("460x400")
        self.resizable(False, False)
        self.result = None
        self.w = wardrobe

        label(self, "สร้างหมวดใหม่", size=15, bold=True, color=C["accent"]).pack(
            pady=(18, 4))
        label(self, "หมวดคือกลุ่มของชุด เช่น ชุด / ทรงผม / ปีก",
              size=10, color=C["muted"]).pack()

        body = ctk.CTkFrame(self, fg_color=C["panel"], corner_radius=12)
        body.pack(fill="both", expand=True, padx=18, pady=14)

        label(body, "ชื่อหมวด", size=11, bold=True).pack(anchor="w", padx=16, pady=(14, 2))
        self.name = ctk.CTkEntry(body, placeholder_text="เช่น  §0§lปีก (Wings)", height=32,
                                 fg_color=C["panel3"], border_color=C["border"],
                                 font=ctk.CTkFont(FONT_UI, 12))
        self.name.pack(fill="x", padx=16)

        label(body, "ชนิดของหมวด", size=11, bold=True).pack(anchor="w", padx=16, pady=(14, 2))
        self.kind = ctk.CTkSegmentedButton(
            body, values=["โมเดล 3D", "เปลี่ยนลายทั้งตัว"],
            fg_color=C["panel2"], selected_color=C["accent"],
            selected_hover_color=C["accent"], unselected_color=C["panel3"],
            font=ctk.CTkFont(FONT_UI, 11), command=self._on_kind)
        self.kind.set("โมเดล 3D")
        self.kind.pack(fill="x", padx=16)
        self.kind_note = label(body, "", size=10, color=C["muted"], justify="left",
                               wraplength=380)
        self.kind_note.pack(anchor="w", padx=16, pady=(6, 0))

        label(body, "ช่องเก็บค่าในเกม", size=11, bold=True).pack(anchor="w", padx=16,
                                                                 pady=(12, 2))
        values = ["เลือกให้อัตโนมัติ"] + [SLOT_LABEL[s] for s in SLOT_IDS]
        self.slot = ctk.CTkOptionMenu(body, values=values, fg_color=C["panel3"],
                                      button_color=C["panel3"],
                                      button_hover_color=C["accent"],
                                      font=ctk.CTkFont(FONT_UI, 11),
                                      dropdown_font=ctk.CTkFont(FONT_UI, 11))
        self.slot.pack(fill="x", padx=16)
        label(body, "เกมมีช่องเก็บค่าให้ 3 ช่อง ถ้าใช้ครบแล้วหมวดใหม่จะไปแชร์ช่องเดิม\n"
                    "ระบบคำนวณให้เองอัตโนมัติ ไม่ต้องตั้งค่าอะไรเพิ่ม",
              size=9, color=C["muted"], justify="left").pack(anchor="w", padx=16, pady=(6, 12))

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 16))
        btn(row, "ยกเลิก", self.destroy, height=36).pack(side="left", expand=True,
                                                         fill="x", padx=(0, 6))
        btn(row, "สร้างหมวด", self._ok, color=C["accent"], height=36).pack(
            side="left", expand=True, fill="x", padx=(6, 0))

        self._on_kind(self.kind.get())
        self.after(120, self._grab)

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
            self.name.focus_set()
        except Exception:
            pass

    def _on_kind(self, value):
        if value == "เปลี่ยนลายทั้งตัว":
            self.kind_note.configure(
                text="ไฟล์ png สกินทั้งตัว ไม่มีโมเดล (มีได้หมวดเดียวในแอดออน)")
        else:
            self.kind_note.configure(
                text="ชิ้นส่วน 3D ซ้อนบนตัวผู้เล่น (ผม / หน้าอก / ปีก) มี .geo.json\n"
                     "ใช้ไฟล์สกิน หรือติ๊กใช้สกินผู้เล่นก็ได้ — ถ้ามี .geo.json เลือกอันนี้เสมอ")

    def _ok(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showwarning("ยังไม่ได้ตั้งชื่อ", "ใส่ชื่อหมวดก่อนนะคะ", parent=self)
            return
        kind = KIND_SKIN if self.kind.get() == "เปลี่ยนลายทั้งตัว" else KIND_OVERLAY
        if kind == KIND_SKIN and any(c["kind"] == KIND_SKIN for c in self.w.categories):
            messagebox.showwarning("มีหมวดแบบนี้อยู่แล้ว",
                                   "หมวดแบบ «เปลี่ยนลายทั้งตัว» มีได้หมวดเดียวค่ะ",
                                   parent=self)
            return
        picked = self.slot.get()
        slot = None
        for s in SLOT_IDS:
            if SLOT_LABEL[s] == picked:
                slot = s
        if slot is None:
            slot = self.w.free_slot() or SLOT_IDS[0]
        self.result = (name, kind, slot)
        self.destroy()


def main():
    try:
        App().run()
    except Exception:
        err = traceback.format_exc()
        try:
            import tkinter.messagebox as mb
            mb.showerror("Wardrobe Studio ผิดพลาด", err[-1500:])
        except Exception:
            print(err)
        raise


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""ตู้เสื้อผ้า - ตัวจัดการชุด (Wardrobe Manager)

ลากไฟล์ สกิน / โมเดล / ไอคอน มาวาง แล้วกดเพิ่ม ระบบจะจัดเข้าแอดออนให้ครบทุกอย่าง
  - ก๊อปไฟล์ไปวางในตำแหน่งที่ถูกต้อง
  - ลงทะเบียนใน tools/wardrobe.json
  - รัน build.py สร้าง player.json / player.entity.json / render controller / cosmetics.js
  - สร้างรูปตัวอย่างให้ถ้าไม่ได้ใส่ไอคอนมา

เปิดโปรแกรม: ดับเบิลคลิก START.vbs  (หรือ python WardrobeManager.py)
"""
import io, json, os, re, shutil, subprocess, sys, traceback

import tkinter as tk
from tkinter import filedialog, messagebox

try:
    import customtkinter as ctk
except ImportError:
    ctk = None
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    TkinterDnD = None
try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None

ROOT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(ROOT, "tools")
CFG = os.path.join(TOOLS, "wardrobe.json")
PACK = next((os.path.join(ROOT, d) for d in sorted(os.listdir(ROOT))
             if os.path.isdir(os.path.join(ROOT, d, "BP"))), None)
RP = os.path.join(PACK, "RP") if PACK else None

BG, CARD, FG, DIM = "#0d1117", "#161b22", "#e6edf3", "#8b949e"
OK, WARN, ERR, ACCENT = "#5aac44", "#d29922", "#f38ba8", "#00d4ff"

CATS = [("clothes", "ชุด (Outfit)", "สกินทั้งตัว - ไม่ต้องมีโมเดล"),
        ("head", "ทรงผม (Hairstyle)", "โมเดลสวมทับ - ต้องมีโมเดล"),
        ("band", "เครื่องประดับ (Accessory)", "โมเดลสวมทับ - ต้องมีโมเดล")]
COLORS = [("ขาว", "§f"), ("เหลือง", "§e"), ("ชมพู", "§d"), ("ม่วง", "§5"),
          ("ฟ้า", "§b"), ("เขียว", "§a"), ("แดง", "§c"), ("ดำ", "§0"), ("เทา", "§8")]


def load_cfg():
    return json.loads(re.sub(r"^\s*//.*$", "", io.open(CFG, encoding="utf-8-sig").read(), flags=re.M))


def save_cfg(cfg):
    json.dump(cfg, io.open(CFG, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def geo_ids(path):
    """อ่าน identifier ของ geometry จากไฟล์ .geo.json"""
    try:
        d = json.loads(re.sub(r"^\s*//.*$", "", io.open(path, encoding="utf-8-sig").read(), flags=re.M))
        return [g["description"]["identifier"] for g in d["minecraft:geometry"]]
    except Exception:
        return []


def slug(s):
    s = re.sub(r"[^\w]+", "_", s.strip(), flags=re.U).strip("_").lower()
    return s or "item"


class App:
    def __init__(self):
        base = TkinterDnD.Tk() if TkinterDnD else tk.Tk()
        self.root = base
        base.title("ตู้เสื้อผ้า - Wardrobe Manager")
        base.geometry("980x720")
        base.configure(bg=BG)
        self.drop = {"skin": None, "model": None, "icon": None}
        self.preview_refs = []
        self.build_ui()
        self.refresh_list()

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        r = self.root
        tk.Label(r, text="ตู้เสื้อผ้า  ·  Wardrobe Manager", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(pady=(14, 2))
        tk.Label(r, text="ลากไฟล์มาวางในช่อง แล้วกดเพิ่มเข้าตู้ — ระบบจัดเข้าแอดออนให้ทั้งหมด",
                 bg=BG, fg=DIM, font=("Segoe UI", 10)).pack()

        body = tk.Frame(r, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(body, bg=BG, width=330)
        right.pack(side="right", fill="y", padx=(14, 0))
        right.pack_propagate(False)

        # ---- โซนวางไฟล์ ----
        zones = tk.Frame(left, bg=BG)
        zones.pack(fill="x")
        self.zone_w = {}
        for key, title, hint in [("skin", "สกิน / เท็กซ์เจอร์", ".png  (จำเป็น)"),
                                 ("model", "โมเดล", ".geo.json  (เฉพาะของสวมทับ)"),
                                 ("icon", "ไอคอนในเมนู", ".png  (ไม่ใส่ก็ได้)")]:
            f = tk.Frame(zones, bg=CARD, highlightbackground="#30363d", highlightthickness=1)
            f.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(f, text=title, bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(pady=(8, 0))
            tk.Label(f, text=hint, bg=CARD, fg=DIM, font=("Segoe UI", 8)).pack()
            img = tk.Label(f, bg=CARD, width=13, height=6, text="วางที่นี่", fg=DIM)
            img.pack(pady=6)
            name = tk.Label(f, text="- ว่าง -", bg=CARD, fg=DIM, font=("Segoe UI", 8),
                            wraplength=190, justify="center")
            name.pack(pady=(0, 6))
            tk.Button(f, text="เลือกไฟล์...", command=lambda k=key: self.pick(k),
                      bg="#21262d", fg=FG, relief="flat", font=("Segoe UI", 8)).pack(pady=(0, 8))
            self.zone_w[key] = (img, name)
            if TkinterDnD:
                for w in (f, img, name):
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<Drop>>", lambda e, k=key: self.on_drop(k, e))

        # ---- ฟอร์ม ----
        form = tk.Frame(left, bg=CARD, highlightbackground="#30363d", highlightthickness=1)
        form.pack(fill="x", pady=12)
        grid = tk.Frame(form, bg=CARD)
        grid.pack(fill="x", padx=14, pady=12)

        def lab(t, row):
            tk.Label(grid, text=t, bg=CARD, fg=DIM, font=("Segoe UI", 9)).grid(
                row=row, column=0, sticky="w", pady=4)

        lab("หมวด", 0)
        self.cat = tk.StringVar(value=CATS[0][0])
        cf = tk.Frame(grid, bg=CARD)
        cf.grid(row=0, column=1, sticky="w")
        for cid, label, hint in CATS:
            tk.Radiobutton(cf, text=label, value=cid, variable=self.cat, bg=CARD, fg=FG,
                           selectcolor=BG, activebackground=CARD, activeforeground=ACCENT,
                           font=("Segoe UI", 9), command=self.on_cat).pack(side="left", padx=(0, 10))
        self.cat_hint = tk.Label(grid, text=CATS[0][2], bg=CARD, fg=WARN, font=("Segoe UI", 8))
        self.cat_hint.grid(row=1, column=1, sticky="w")

        lab("ชื่อไทย", 2)
        self.th = tk.Entry(grid, bg="#0d1117", fg=FG, insertbackground=FG, relief="flat", width=44)
        self.th.grid(row=2, column=1, sticky="w", pady=4)

        lab("ชื่ออังกฤษ", 3)
        self.en = tk.Entry(grid, bg="#0d1117", fg=FG, insertbackground=FG, relief="flat", width=44)
        self.en.grid(row=3, column=1, sticky="w", pady=4)

        lab("สีชื่อ", 4)
        self.color = tk.StringVar(value="§f")
        colf = tk.Frame(grid, bg=CARD)
        colf.grid(row=4, column=1, sticky="w")
        for name, code in COLORS:
            tk.Radiobutton(colf, text=name, value=code, variable=self.color, bg=CARD, fg=FG,
                           selectcolor=BG, activebackground=CARD, font=("Segoe UI", 8)).pack(side="left")

        tk.Button(form, text="➕  เพิ่มเข้าตู้เสื้อผ้า", command=self.add_item, bg=OK, fg="white",
                  relief="flat", font=("Segoe UI", 11, "bold"), pady=8).pack(fill="x", padx=14, pady=(0, 12))

        # ---- log ----
        self.log = tk.Text(left, height=9, bg="#010409", fg=DIM, relief="flat",
                           font=("Consolas", 9), wrap="word")
        self.log.pack(fill="both", expand=True)
        self.say("พร้อมใช้งาน — แพ็ค: %s" % (os.path.basename(PACK) if PACK else "ไม่พบ!"))

        # ---- รายการที่มีอยู่ ----
        tk.Label(right, text="ในตู้ตอนนี้", bg=BG, fg=FG,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.listbox = tk.Listbox(right, bg=CARD, fg=FG, relief="flat", selectbackground="#1f6feb",
                                  font=("Segoe UI", 9), activestyle="none")
        self.listbox.pack(fill="both", expand=True, pady=8)
        bf = tk.Frame(right, bg=BG)
        bf.pack(fill="x")
        tk.Button(bf, text="ลบที่เลือก", command=self.remove_item, bg="#6e2130", fg="white",
                  relief="flat", font=("Segoe UI", 9)).pack(side="left", expand=True, fill="x", padx=2)
        tk.Button(bf, text="สร้างใหม่ทั้งหมด", command=lambda: self.run_build(True), bg="#21262d",
                  fg=FG, relief="flat", font=("Segoe UI", 9)).pack(side="left", expand=True, fill="x", padx=2)

    # --------------------------------------------------------------- helpers
    def say(self, msg, color=None):
        self.log.insert("end", msg + "\n")
        self.log.see("end")

    def on_cat(self):
        self.cat_hint.config(text=next(h for c, _, h in CATS if c == self.cat.get()))

    def pick(self, key):
        ft = [("Geometry", "*.geo.json")] if key == "model" else [("รูปภาพ", "*.png")]
        p = filedialog.askopenfilename(filetypes=ft + [("ทุกไฟล์", "*.*")])
        if p:
            self.set_file(key, p)

    def on_drop(self, key, event):
        raw = event.data.strip()
        paths = re.findall(r"\{([^}]*)\}", raw) or raw.split()
        if paths:
            self.set_file(key, paths[0])

    def set_file(self, key, path):
        path = path.strip("{}").strip()
        if not os.path.isfile(path):
            return
        low = path.lower()
        if key == "model" and not low.endswith(".json"):
            return self.say("โมเดลต้องเป็นไฟล์ .geo.json")
        if key in ("skin", "icon") and not low.endswith(".png"):
            return self.say("ไฟล์นี้ต้องเป็น .png")
        self.drop[key] = path
        img, name = self.zone_w[key]
        name.config(text=os.path.basename(path), fg=OK)
        if key == "model":
            ids = geo_ids(path)
            img.config(text="\n".join(ids) or "อ่าน id ไม่ได้", fg=ACCENT, image="",
                       font=("Consolas", 7), wraplength=150)
            self.say("โมเดล: %s  →  %s" % (os.path.basename(path), ", ".join(ids) or "?"))
        elif Image:
            try:
                im = Image.open(path).convert("RGBA")
                im.thumbnail((110, 110), Image.NEAREST)
                ph = ImageTk.PhotoImage(im)
                self.preview_refs.append(ph)
                img.config(image=ph, text="")
            except Exception as e:
                self.say("เปิดรูปไม่ได้: %s" % e)
        if not self.th.get() and key == "skin":
            self.th.insert(0, os.path.splitext(os.path.basename(path))[0])

    # ------------------------------------------------------------------ add
    def add_item(self):
        try:
            self._add()
        except Exception:
            self.say(traceback.format_exc())
            messagebox.showerror("ผิดพลาด", traceback.format_exc(limit=2))

    def _add(self):
        cid = self.cat.get()
        th, en = self.th.get().strip(), self.en.get().strip()
        if not self.drop["skin"]:
            return messagebox.showwarning("ยังไม่ครบ", "ต้องมีไฟล์สกิน/เท็กซ์เจอร์ (.png)")
        if not th:
            return messagebox.showwarning("ยังไม่ครบ", "ใส่ชื่อไทยด้วย")
        need_model = cid in ("head", "band")
        if need_model and not self.drop["model"]:
            return messagebox.showwarning("ยังไม่ครบ", "หมวดนี้เป็นของสวมทับ ต้องมีไฟล์โมเดล .geo.json")

        cfg = load_cfg()
        cat = next(c for c in cfg["categories"] if c["id"] == cid)
        value = max([it["value"] for it in cat["items"]] + [0]) + 1
        key = "%s%d" % (cid, value)

        # --- ก๊อปเท็กซ์เจอร์ ---
        sub = "skins" if not need_model else "models"
        tex_rel = "textures/entity/%s/%s" % (sub, key)
        dst = os.path.join(RP, tex_rel + ".png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(self.drop["skin"], dst)
        self.say("เท็กซ์เจอร์ → RP/%s.png" % tex_rel)

        # --- ก๊อปโมเดล + อ่าน identifier ---
        geometry = None
        if self.drop["model"]:
            ids = geo_ids(self.drop["model"])
            if not ids:
                return messagebox.showerror("โมเดลผิด", "อ่าน identifier จากไฟล์โมเดลไม่ได้")
            geometry = ids[0]
            mdst = os.path.join(RP, "models/entity", "%s.geo.json" % key)
            os.makedirs(os.path.dirname(mdst), exist_ok=True)
            shutil.copyfile(self.drop["model"], mdst)
            self.say("โมเดล → RP/models/entity/%s.geo.json  (%s)" % (key, geometry))

        # --- ไอคอน ---
        icon_rel = "textures/ui/bunny/%s" % key
        idst = os.path.join(RP, icon_rel + ".png")
        os.makedirs(os.path.dirname(idst), exist_ok=True)
        if self.drop["icon"]:
            shutil.copyfile(self.drop["icon"], idst)
            self.say("ไอคอน → RP/%s.png" % icon_rel)
        elif Image:
            im = Image.open(self.drop["skin"]).convert("RGBA")
            if not need_model:                       # สกินผู้เล่น -> ครอปหน้าอก
                k = im.size[0] / 64.0
                im = im.crop((int(20 * k), int(20 * k), int(28 * k), int(32 * k)))
            else:
                b = im.getbbox()
                if b:
                    im = im.crop(b)
                s = max(im.size)
                cv = Image.new("RGBA", (s, s), (0, 0, 0, 0))
                cv.paste(im, ((s - im.size[0]) // 2, (s - im.size[1]) // 2))
                im = cv
            im.resize((64, 64), Image.NEAREST).save(idst)
            self.say("ไอคอน: สร้างให้อัตโนมัติจากเท็กซ์เจอร์")

        # --- ลงทะเบียน ---
        label = "%s%s%s" % (self.color.get(), th, (" (%s)" % en) if en else "")
        cat["items"].append({"value": value, "name": label, "texture": tex_rel,
                             "geometry": geometry, "icon": icon_rel})
        if cat.get("icon", "").endswith("/none") or not cat.get("icon"):
            cat["icon"] = icon_rel               # หมวดยังไม่มีไอคอน เอาอันแรกไปใช้
        save_cfg(cfg)
        self.say("ลงทะเบียน: %s  value=%d" % (label, value))

        if self.run_build():
            for k in self.drop:
                self.drop[k] = None
                img, name = self.zone_w[k]
                img.config(image="", text="วางที่นี่", fg=DIM, font=("Segoe UI", 9))
                name.config(text="- ว่าง -", fg=DIM)
            self.th.delete(0, "end")
            self.en.delete(0, "end")
            self.refresh_list()

    # --------------------------------------------------------------- remove
    def remove_item(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        cid, value = self.index[sel[0]]
        cfg = load_cfg()
        cat = next(c for c in cfg["categories"] if c["id"] == cid)
        cat["items"] = [it for it in cat["items"] if it["value"] != value]
        save_cfg(cfg)
        self.say("ลบ %s value=%d ออกจากทะเบียนแล้ว (ไฟล์ยังอยู่)" % (cid, value))
        self.run_build()
        self.refresh_list()

    # ---------------------------------------------------------------- build
    def run_build(self, verbose=False):
        try:
            sys.path.insert(0, TOOLS)
            import build
            import importlib
            importlib.reload(build)
            ok, msg = build.build(verbose=False)
            if ok:
                self.say("สร้างแอดออนเสร็จ: " + " | ".join(msg))
            else:
                self.say("ทะเบียนมีปัญหา:")
                for m in msg:
                    self.say("   - " + m)
                messagebox.showerror("สร้างไม่สำเร็จ", "\n".join(msg))
            return ok
        except Exception:
            self.say(traceback.format_exc())
            return False

    def refresh_list(self):
        self.listbox.delete(0, "end")
        self.index = []
        cfg = load_cfg()
        for c in cfg["categories"]:
            self.listbox.insert("end", "── %s ──" % re.sub(r"§.", "", c["name"]))
            self.index.append((c["id"], -1))
            for it in c["items"]:
                mark = "▣" if it.get("geometry") else "▤"
                self.listbox.insert("end", "  %s %d. %s" % (mark, it["value"], re.sub(r"§.", "", it["name"])))
                self.index.append((c["id"], it["value"]))


if __name__ == "__main__":
    if not PACK:
        print("หาโฟลเดอร์แพ็คไม่เจอ")
        sys.exit(1)
    App().root.mainloop()

# -*- coding: utf-8 -*-
"""
Wardrobe Studio - โหมดเว็บ
==========================
เปิดเซิร์ฟเวอร์เล็ก ๆ ในเครื่อง (ไม่ต้องต่อเน็ต) แล้วเปิดหน้าเว็บให้ใช้แทนโปรแกรมเดสก์ท็อป
ใช้ข้อมูลชุดเดียวกัน (<addon>/wardrobe.json) สลับใช้กับโหมดเดสก์ท็อปได้ตลอด

    python tools/wardrobe_web.py                 เปิดที่พอร์ตว่างตัวแรกตั้งแต่ 8765 แล้วเปิดเบราว์เซอร์ให้
    python tools/wardrobe_web.py --port 9000
    python tools/wardrobe_web.py --no-browser
    python tools/wardrobe_web.py --addon PATH    เริ่มที่โฟลเดอร์แอดออนนี้
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import mimetypes
import os
import re
import shutil
import socket
import sys
import threading
import time
import traceback
import uuid
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
WEB_DIR = TOOLS_DIR / "web"
INBOX_DIR = TOOLS_DIR / "_inbox"
CONFIG_FILE = ROOT_DIR / "config.json"
sys.path.insert(0, str(TOOLS_DIR))

from PIL import Image  # noqa: E402

import geo_render as gr  # noqa: E402
from wardrobe_core import (  # noqa: E402
    AddonPaths, BuildResult, Builder, KIND_OVERLAY, KIND_SKIN, SLOT_IDS, SLOT_LABEL,
    WardrobeData, classify_files, data_path_for, default_data, export_mcaddon,
    find_com_mojang, import_icon, import_model, import_texture, install_targets,
    install_to_game, is_addon_dir, jdump, jload, new_addon_uuids, prune_unused_assets,
    forget_missing_owned, TRASH_DIR,
    read_geometry_ids, scan_addons, scan_assets, slugify, strip_mc, unique_slug,
    IMAGE_EXT, image_size, PLAYER_SKIN, PLAYER_SKIN_LABEL,
    inspect_player_files, sync_vanilla, vanilla_info, scan_world_packs,
    PLAYER_OUTFIT, PLAYER_OUTFIT_LABEL, clean_owners, owner_key, OWNER_ADMIN_TAG,
    ARMS_GEO, ARMS_LABEL,
)
import host_mode  # noqa: E402
import game_launch  # noqa: E402
import epicfight_link  # noqa: E402
import companion_mode  # noqa: E402  (24 ก.ย.) โหมดแอดออนเดียว
import zipfile  # noqa: E402,F811

DEFAULT_CONFIG = {
    "roots": [str(ROOT_DIR)],                       # ที่หาโฟลเดอร์แอดออนให้เลือก
    "library_roots": [str(ROOT_DIR)],               # ที่หาโมเดล/รูปมาใช้ (อ่านอย่างเดียว)
    "last_workspace": "",
    "port": 8765,
}


# ── config ──────────────────────────────────────────────────────────────────

def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            cfg.update(jload(CONFIG_FILE))
        except Exception:
            pass
    return cfg


def save_config(cfg):
    try:
        jdump(CONFIG_FILE, cfg)
    except Exception:
        pass


# (25 ก.ย.) นำเข้าโฟลเดอร์ชื่อ Xbox: ชื่อโฟลเดอร์ย่อยที่เป็น "หมวดสกินทั้งตัว" / ชื่อที่รู้ว่าเป็นหมวด
#   (ใช้ตัดสินว่าโฟลเดอร์ที่ลากมาคือ "คนหนึ่งคน" หรือ "โฟลเดอร์รวมหลายคน")
SKIN_FOLDER_WORDS = {"skin", "skins", "สกิน", "outfit", "outfits", "ชุด", "ชุดสกิน"}
# อกมาตรฐาน (ก๊อปจาก Downloads\New folder (8)\chest.geo.json) — ใช้สร้างชุดอกให้คนที่ docx บอกว่าเอาอก
CHEST_TEMPLATE = TOOLS_DIR / "templates" / "chest.geo.json"
# (4 ต.ค.) อกเลือกได้หลายแบบ — ผู้ใช้: "ทำให้โมเดลนี้เป็นตัวเลือกเสริมในการใช้อก ให้เลือกแล้วเขียนชื่อ xbox ว่าของใครที่ใส่
#   ให้ใช้งานได้ใน epicfight แล้วก็กับธรรมดา" (โมเดล Downloads\kl_kloy_Body2.geo (1).json -> templates/chest_kloy.geo.json
#   เปลี่ยนแค่ identifier จาก geometry.unknown)
#   แต่ละแบบ = ชุดเดียวในหมวด «อก» ล็อกให้ชื่อ Xbox ที่ใส่ (owners หลายคน) / ลายตามชุดในตู้ + สกินผู้เล่น
#   geometry = id ในไฟล์แม่แบบ (import_model เติม _<slug> ถ้า id ชน -> เทียบด้วย startswith)
CHEST_STYLES = [
    {"id": "std", "label": "อกมาตรฐาน", "name": "อก", "file": CHEST_TEMPLATE, "geometry": "geometry.mb_chest"},
    {"id": "kloy", "label": "อกแบบ 2 (kl_kloy Body2)", "name": "อก แบบ 2",
     "file": TOOLS_DIR / "templates" / "chest_kloy.geo.json", "geometry": "geometry.wd_chest_kloy"},
]
CHEST_CAT_NAMES = ("อก", "หน้าอก", "Chest")
CATEGORY_FOLDER_WORDS = SKIN_FOLDER_WORDS | {
    "head", "heads", "hair", "hairs", "hat", "hats", "accessories", "accessory", "acc", "ear", "ears",
    "tail", "tails", "wing", "wings", "face", "body", "chest", "model", "models", "cosmetic", "cosmetics",
    "หัว", "ผม", "หมวก", "หาง", "หู", "ปีก", "อก", "หน้า", "เครื่องประดับ", "โมเดล",
}


def chest_style(sid):
    return next((s for s in CHEST_STYLES if s["id"] == (sid or "std")), None)


def chest_style_of(model):
    """geometry ของชุด -> id แบบอก / None (ไม่ใช่อก) — โมเดลอื่นที่ชื่อมี chest = อกมาตรฐาน (แบบเดิม)"""
    m = str(model or "")
    for s in CHEST_STYLES[1:]:
        if m.startswith(s["geometry"]):
            return s["id"]
    if m.startswith(CHEST_STYLES[0]["geometry"]) or "chest" in m.lower():
        return "std"
    return None


def find_chest(w, style="std"):
    """ชุดอกของแบบนั้นในตู้ -> (หมวด, ชุด) / (None, None)
    อกมาตรฐาน: ชุดที่โมเดลชื่อมี chest ก่อน ไม่มีก็ชุดแรกในหมวดชื่อ «อก» ที่ไม่ใช่อกแบบอื่น (แบบเดิม)"""
    for cat in w.categories:
        if cat["kind"] != KIND_OVERLAY:
            continue
        for opt in cat["options"]:
            if chest_style_of(opt.get("model")) == style:
                return cat, opt
    if style == "std":
        for cat in w.categories:
            if cat["kind"] == KIND_OVERLAY and strip_mc(cat["name"]).strip() in CHEST_CAT_NAMES:
                for opt in cat["options"]:
                    if opt.get("armor") is False:
                        continue        # (16 ต.ค.) ชุดอื่นที่ลากเข้ามาในหมวดอก (ไม่ใช่อก)
                    if opt.get("chest") and chest_style_of(opt.get("model")) is None:
                        continue        # (8 ต.ค.) อกที่ผู้ใช้ระบุเอง = แบบของตัวเอง (user_chest_styles) ไม่ใช่อกมาตรฐาน
                    if chest_style_of(opt.get("model")) in (None, "std"):
                        return cat, opt
    return None, None


def user_chest_styles(w):
    """(8 ต.ค.) อกที่ผู้ใช้ระบุเอง (ติ๊ก «นี่คืออก» หรือโมเดลอื่นในหมวดอก) ที่ไม่ใช่แบบในโปรแกรม
    -> แบบอกเพิ่มในหน้าต่าง «🫁 อก + ชื่อ Xbox» (id = opt:<หมวด>:<ชุด>)"""
    out = []
    for cat in w.categories:
        if cat["kind"] != KIND_OVERLAY:
            continue
        for opt in cat["options"]:
            # ติ๊ก «นี่คืออก» แล้ว + ไม่ใช่แบบในโปรแกรม (มาตรฐาน / แบบ 2 มีแถวของตัวเองแล้ว)
            #   โมเดลอื่นที่อยู่ในหมวดอกแต่ไม่ได้ติ๊ก = อกมาตรฐานแบบเดิม (find_chest) — เกราะนูนตามอกได้เหมือนกัน
            if not opt.get("chest") or chest_style_of(opt.get("model")) is not None:
                continue
            out.append({"id": f"opt:{cat['id']}:{opt['id']}", "label": f"อก «{strip_mc(opt['name'])}»",
                        "name": strip_mc(opt["name"]), "file": None, "geometry": opt.get("model"),
                        "cat": cat, "opt": opt})
    return out


def all_chest_styles(w):
    return list(CHEST_STYLES) + user_chest_styles(w)


def chest_overview(w, rp=None):
    """แบบอกทั้งหมด + ใครใส่แบบไหนอยู่ (ไว้โชว์ในหน้าเว็บ) — rp = โฟลเดอร์ RP (รูปตัวอย่างของอกที่ผู้ใช้ระบุเอง)"""
    out = []
    for s in CHEST_STYLES:
        cat, opt = find_chest(w, s["id"])
        out.append({"id": s["id"], "label": s["label"], "path": str(s["file"]), "ready": s["file"].exists(),
                    "category": cat["id"] if cat else "", "option": opt["id"] if opt else "",
                    "owners": list(opt.get("owners") or []) if opt else [],
                    "public": bool(opt) and not opt.get("owners")})
    for s in user_chest_styles(w):     # (8 ต.ค.) อกที่ผู้ใช้ระบุเอง
        cat, opt = s["cat"], s["opt"]
        f = (w.models.get(opt.get("model")) or {}).get("file")
        out.append({"id": s["id"], "label": s["label"], "path": str(Path(rp) / f) if rp and f else "", "ready": True, "user": True,
                    "category": cat["id"], "option": opt["id"], "owners": list(opt.get("owners") or []),
                    "public": not opt.get("owners")})
    return out


# ── workspace = แอดออนที่กำลังแก้อยู่ ────────────────────────────────────────

class Workspace:
    def __init__(self, addon_dir):
        self.addon_dir = Path(addon_dir).resolve()
        self.paths = AddonPaths(self.addon_dir)
        self.data_file = data_path_for(self.addon_dir)
        fresh = not self.data_file.exists()
        self.w = WardrobeData.load(self.data_file)
        self.import_summary = None
        if fresh and companion_mode.is_single(self.paths):
            # (24 ก.ย.) Epic Fight ที่มีช่องเสียบตู้ (wardrobe_protocol.json) = โหมดแอดออนเดียว
            #   ไม่ใช้โหมดแทรก (โหมดแทรกเขียนแทรกลงไฟล์ผู้เล่นของ Epic Fight)
            self.w.data["companion"] = {"epicfight": str(self.addon_dir), "single": True}
            self.w.save()
        elif fresh:
            # เปิดครั้งแรก: ถ้าแอดออนมีระบบผู้เล่นของตัวเอง (เช่น Epic Fight) เข้าโหมดแทรก
            # แล้วดึงตู้เสื้อผ้าเดิมของเขามาเป็นข้อมูลเริ่มต้น
            info = host_mode.detect_host(self.addon_dir)
            if info:
                self.w.data["host"] = {"enabled": True, "reasons": info["reasons"]}
                self.import_summary = host_mode.import_host_wardrobe(self.addon_dir, self.w)
                self.w.save()

    def reload(self):
        self.w = WardrobeData.load(self.data_file)

    def build(self, quiet=False):
        return Builder(self.addon_dir, self.w).build()

    def validate(self):
        res = BuildResult()
        Builder(self.addon_dir, self.w).validate(res)
        return res

    def unused_count(self):
        """ไฟล์ในโฟลเดอร์นี้ที่ไม่มีชุดไหนใช้แล้ว (ไว้ขึ้นเลขบนปุ่ม 🧹)"""
        try:
            return len(prune_unused_assets(self.paths, self.w, dry_run=True))
        except Exception:
            return 0

    def state(self):
        val = self.validate()
        slots = {}
        for slot in SLOT_IDS:
            cats = self.w.slot_categories(slot)
            slots[slot] = {"label": SLOT_LABEL[slot], "categories": [c["id"] for c in cats],
                           "total": self.w.slot_total(slot)}
        return {
            "workspace": {"path": str(self.addon_dir), "name": self.addon_dir.name,
                          "data_file": str(self.data_file)},
            "data": self.w.data,
            "slots": slots,
            "validation": {"errors": val.errors, "warnings": val.warnings},
            "player_skin": PLAYER_SKIN,
            "player_outfit": PLAYER_OUTFIT,
            "host": self.w.host,
            "companion": self.w.data.get("companion"),
            "used_textures": {k: len(v) for k, v in self.w.used_textures().items()},
            "used_models": {k: len(v) for k, v in self.w.used_models().items()},
            # (3 ต.ค.) 🔗 เชื่อมกับส่วนไหนของตัว — รายการส่วน + build แบบนี้ใช้ค่าที่เลือกไหม (โหมดแทรกไม่ได้แขวนบนโครง)
            "attach_parts": [{"id": k, "label": lab} for k, lab in companion_mode.PARTS],
            "attach_applies": bool(companion_mode.is_single(self.paths, self.w.data.get("companion")) or not self.w.host),
            # (4 ต.ค.) 🫁 แบบอกที่เลือกได้ + ใครใส่แบบไหน
            "chest_styles": chest_overview(self.w, self.paths.rp),
            "unused_files": self.unused_count(),
            "trash_dir": str(TRASH_DIR / self.addon_dir.name),
        }


# ── ไฟล์ที่วางเข้ามารอใช้ (inbox) ────────────────────────────────────────────

class Inbox:
    def __init__(self):
        INBOX_DIR.mkdir(exist_ok=True)
        self.items = {}
        self.clean_old()

    def clean_old(self, max_age=6 * 3600):
        now = time.time()
        for f in INBOX_DIR.glob("*"):
            try:
                if now - f.stat().st_mtime > max_age:
                    f.unlink()
            except Exception:
                pass

    def add_bytes(self, name, data, source=""):
        sid = uuid.uuid4().hex[:10]
        safe = Path(name).name or "file"
        path = INBOX_DIR / f"{sid}_{safe}"
        path.write_bytes(data)
        return self._register(sid, path, safe, source)

    def add_path(self, src, source=""):
        src = Path(src)
        sid = uuid.uuid4().hex[:10]
        path = INBOX_DIR / f"{sid}_{src.name}"
        shutil.copy2(src, path)
        return self._register(sid, path, src.name, source or str(src))

    def _register(self, sid, path, name, source):
        info = {"id": sid, "name": name, "path": str(path), "source": source, "size": path.stat().st_size}
        suffix = path.suffix.lower()
        if suffix == ".bbmodel":
            # (25 ก.ย.) โปรเจกต์ Blockbench: แปลงเป็น .geo.json + รูปที่ฝังอยู่ เก็บเป็นไฟล์ลูกใน inbox
            info["type"] = "bbmodel"
            try:
                import model_tools
                stem = Path(name).stem
                ident = "geometry.bb_" + slugify(stem, "model") + "_" + sid[:6]
                conv = model_tools.convert_bbmodel(path.read_bytes(), identifier=ident)
                geo = self.add_bytes(f"{stem}.geo.json",
                                     json.dumps(conv["geometry"], ensure_ascii=False).encode("utf-8"),
                                     source=f"bbmodel:{source or name}")
                texs, labels = [], []
                for i, (label, img) in enumerate(conv["textures"]):
                    buf = io.BytesIO()
                    img.save(buf, "PNG")
                    tname = f"{stem}.png" if len(conv["textures"]) == 1 else f"{stem}__{i + 1}.png"
                    texs.append(self.add_bytes(tname, buf.getvalue(), source=f"bbmodel:{source or name}")["id"])
                    labels.append(Path(str(label)).stem)
                info["bb"] = {"model": geo["id"], "textures": texs, "labels": labels,
                              "variants": conv["variants"], "warnings": conv["warnings"],
                              "names": [Path(str(label)).name for label in labels]}
            except Exception as err:
                info["bb_error"] = str(err)
            self.items[sid] = info
            return info
        if suffix == ".docx":
            info["type"] = "doc"
            try:
                import model_tools
                doc = model_tools.read_profile_docx(path.read_bytes())
                doc.pop("lines", None)
                info["doc"] = doc
            except Exception as err:
                info["doc_error"] = str(err)
            self.items[sid] = info
            return info
        if suffix in (".zip", ".mcaddon", ".mcpack", ".mcworld", ".rar", ".7z"):
            info["type"] = "archive"            # แอดออน/ไฟล์บีบอัดในโฟลเดอร์ของผู้เล่น = แยกไว้ทำทีหลัง
            self.items[sid] = info
            return info
        if suffix == ".json":
            try:
                info["geometries"] = read_geometry_ids(path)
            except Exception:
                info["geometries"] = []
            info["type"] = "model" if info["geometries"] else "json"
        elif suffix in IMAGE_EXT:
            info["type"] = "image"
            info["image_size"] = list(image_size(path))
        else:
            info["type"] = "other"
        self.items[sid] = info
        return info

    def get(self, sid):
        return self.items.get(sid)

    def path(self, sid):
        item = self.items.get(sid)
        return Path(item["path"]) if item else None

    def drop(self, sid):
        item = self.items.pop(sid, None)
        if item:
            try:
                Path(item["path"]).unlink()
            except Exception:
                pass


# ── ตัวจัดการรวม (state ของเซิร์ฟเวอร์) ─────────────────────────────────────

class Studio:
    def __init__(self, addon_dir=None):
        self.lock = threading.RLock()
        self.cfg = load_config()
        self.inbox = Inbox()
        self._model_cache = {}
        # (8 ต.ค.) เปิดครั้งแรก/ย้ายเครื่อง (ไม่มี config หรือ path เก่าไม่มีแล้ว) -> ตู้ Epic Fight ก่อน ไม่มีค่อย Clothes
        first = next((d for d in (ROOT_DIR / "EpicFight-Wardrobe", ROOT_DIR / "Clothes") if is_addon_dir(d)),
                     ROOT_DIR / "Clothes")
        start = addon_dir or self.cfg.get("last_workspace") or first
        if not is_addon_dir(start):
            start = first
        self.ws = Workspace(start)
        self._remember(self.ws.addon_dir)

    def _remember(self, addon_dir):
        self.cfg["last_workspace"] = str(addon_dir)
        save_config(self.cfg)

    # -- โลกทดสอบ / เข้าเกม (tools/game_launch.py) ---------------------------

    def game(self):
        return game_launch.game_cfg(self.cfg)

    # -- Epic Fight: ต้นฉบับ (อ่านอย่างเดียว) -> มิเรอร์ใน Auto Clothes ------

    def is_single(self):
        return companion_mode.is_single(self.ws.paths, self.ws.w.data.get("companion"))

    def epicfight_source(self):
        """โฟลเดอร์โปรเจกต์ Epic Fight ต้นฉบับที่โหมดคู่ชี้ไว้ (หรือ None)

        (24 ก.ย.) โหมดแอดออนเดียว: Epic Fight คือโฟลเดอร์ตู้นี้เอง -> ไม่มีต้นฉบับแยก
        ห้ามมิเรอร์ (ไม่งั้นได้สำเนาตัวเองมาลง Auto Clothes/EpicFight แล้วถูกยัดเข้าโลกซ้ำ = pack uuid ซ้ำ)
        """
        if self.is_single():
            return None
        comp = self.ws.w.data.get("companion") or {}
        src = comp.get("epicfight")
        return str(Path(src)) if src and Path(src).exists() else None

    def epicfight_sync(self, log=None):
        """ดึงต้นฉบับลงมิเรอร์ E:\\Auto Clothes\\EpicFight - คืน path ของมิเรอร์ (None ถ้าทำไม่ได้)"""
        src = self.epicfight_source()
        if not src:
            return None
        try:
            info = epicfight_link.sync(src, log=lambda m: log.append(self.log_line("info", m)) if log else None)
            return info["mirror"]
        except Exception as err:
            if log is not None:
                log.append(self.log_line("err", f"มิเรอร์ Epic Fight ไม่สำเร็จ: {err}"))
            return None

    def epicfight_status(self):
        st = epicfight_link.status(self.epicfight_source())
        single = self.is_single()
        st["companion"] = bool(self.ws.w.data.get("companion")) and not single
        st["single"] = single
        return st

    def game_addons(self, log=None):
        """แอดออนที่จะยัดเข้าโลก เรียงตามลำดับ "บนสุดก่อน": ตู้เสื้อผ้า > Epic Fight (มิเรอร์) > extra_addons

        Epic Fight ใช้ "มิเรอร์" ใน Auto Clothes เสมอ ไม่ใช่โปรเจกต์ต้นฉบับ -
        เพราะ game_launch.bump_versions() เขียน manifest.json ของทุกแพ็กที่ส่งเข้าไป
        """
        dirs = [str(self.ws.addon_dir)]
        mirror = self.epicfight_sync(log)
        if mirror:
            dirs.append(mirror)
        for x in self.game().get("extra_addons", []):
            if x and Path(x).exists() and x not in dirs:
                dirs.append(x)
        return dirs

    def game_status(self):
        g = self.game()
        mc = Path(g["map_dir"]) / "World.mcworld"
        addons = [str(self.ws.addon_dir)]
        st = self.epicfight_status()
        if st["companion"] and st["source_ok"]:
            addons.append(st["mirror"])
        addons += [x for x in g.get("extra_addons", []) if x and Path(x).exists() and x not in addons]
        return {"config": g, "addons": addons, "minecraft_running": bool(game_launch.minecraft_running()),
                "mcworld": str(mc) if mc.exists() else None,
                "epicfight": st,
                "template_ok": (Path(g["world_template"]) / "level.dat").exists()
                               or game_launch.DEFAULT_TEMPLATE_SRC.exists()}

    def game_prepare(self, log):
        """build -> ยัดเข้าโลก -> export .mcworld (ไม่เปิดเกม)  คืน (ok, path)"""
        res = self.ws.build()
        log.extend(self._report(res))
        if not res.ok:
            return False, None
        try:
            out = game_launch.prepare_world(self.game_addons(log), self.game(), log=lambda m: log.append(self.log_line("info", m)))
        except Exception as err:
            log.append(self.log_line("err", f"ยัดเข้าโลกไม่สำเร็จ: {err}"))
            return False, None
        return True, out

    def after_build(self, res, log):
        """build เสร็จ + เปิดอัตโนมัติไว้ -> ยัดเข้าโลก + export ให้เลย"""
        if not res.ok or not self.game().get("auto_inject"):
            return
        try:
            game_launch.prepare_world(self.game_addons(log), self.game(), log=lambda m: log.append(self.log_line("info", m)))
            log.append(self.log_line("ok", "อัตโนมัติ: ยัดเข้าโลกทดสอบ + export World.mcworld แล้ว"))
        except Exception as err:
            log.append(self.log_line("err", f"อัตโนมัติ: ยัดเข้าโลกไม่สำเร็จ: {err}"))

    # -- helpers -------------------------------------------------------------

    def log_line(self, kind, msg):
        return {"t": datetime.now().strftime("%H:%M:%S"), "kind": kind, "msg": msg}

    def load_model(self, path):
        path = Path(path)
        key = (str(path), path.stat().st_mtime)
        if key not in self._model_cache:
            if len(self._model_cache) > 12:
                self._model_cache.clear()
            self._model_cache[key] = gr.load_model(path)
        return self._model_cache[key]

    # -- workspace -----------------------------------------------------------

    def workspaces(self):
        roots = list(self.cfg.get("roots") or [])
        found = scan_addons(roots)
        cur = str(self.ws.addon_dir)
        # มิเรอร์ Epic Fight ไม่ใช่โปรเจกต์ตู้เสื้อผ้า - ซ่อนไว้ ไม่งั้นเผลอเปิดแล้วเขียนทับ
        mirror = str(epicfight_link.MIRROR_DIR).lower()
        found = [a for a in found if a["path"].lower() != mirror or a["path"].lower() == cur.lower()]
        template = str(ROOT_DIR / "Clothes").lower()
        for a in found:
            a["is_template"] = a["path"].lower() == template
            a["is_current"] = a["path"].lower() == cur.lower()
            a["unused"] = self._unused_of(a)
        if not any(a["is_current"] for a in found):
            found.insert(0, {"path": cur, "name": self.ws.addon_dir.name,
                             "has_data": self.ws.data_file.exists(), "root": "",
                             "is_template": cur.lower() == template, "is_current": True})
        return {"current": cur, "list": found, "roots": roots}

    def _unused_of(self, entry):
        """นับไฟล์ค้างของแต่ละโปรเจกต์ ไว้โชว์ในช่องเลือก - จะได้รู้ว่าของเก่าอยู่โฟลเดอร์ไหน"""
        if entry.get("is_current"):
            return self.ws.unused_count()
        if not entry.get("has_data"):
            return 0        # ยังไม่เคยใช้กับ Wardrobe Studio - ห้ามไปสร้าง wardrobe.json ให้
        try:
            p = Path(entry["path"])
            w = WardrobeData.load(data_path_for(p))
            return len(prune_unused_assets(AddonPaths(p), w, dry_run=True))
        except Exception:
            return 0

    def switch_workspace(self, path, create=False):
        path = Path(path).expanduser()
        if not is_addon_dir(path):
            raise ValueError("โฟลเดอร์นี้ไม่ใช่แอดออน (ต้องมี BP/manifest.json และ RP/manifest.json)")
        if not data_path_for(path).exists() and not create:
            info = host_mode.detect_host(path)
            return {"ok": False, "needs": "create_data", "path": str(path.resolve()),
                    "host": info}
        with self.lock:
            self.ws = Workspace(path)
            self._model_cache.clear()
            self._remember(self.ws.addon_dir)
        log = [self.log_line("info", f"เปลี่ยนมาทำงานกับ {self.ws.addon_dir}")]
        if self.ws.w.host:
            log.append(self.log_line("warn", "แอดออนนี้มีระบบผู้เล่นของตัวเอง → โหมดแทรก (host): "
                                             + "; ".join(self.ws.w.host.get("reasons", []))))
        if self.ws.import_summary:
            s = self.ws.import_summary
            log.append(self.log_line("ok", f"นำเข้าตู้เสื้อผ้าเดิม {s['categories']} หมวด {s['options']} ชุด"))
            log.extend(self.log_line("warn", x) for x in s.get("warnings", []))
            res = self.ws.build()
            log.extend(self._report(res))
        return {"ok": True, "state": self.ws.state(), "log": log}

    def new_workspace(self, parent, name):
        """สร้างโปรเจกต์ตู้เสื้อผ้าใหม่ จากแม่แบบ (แอดออนเปล่าใน Auto Clothes)"""
        template = ROOT_DIR / "Clothes"
        if not is_addon_dir(template):
            raise ValueError("หาแม่แบบ Clothes/ ไม่เจอ")
        parent = Path(parent).expanduser()
        target = parent / slugify(name, "wardrobe").title().replace("_", " ")
        target = parent / (name.strip() or target.name)
        if target.exists():
            raise ValueError(f"มีโฟลเดอร์ {target} อยู่แล้ว")
        shutil.copytree(template / "BP", target / "BP")
        shutil.copytree(template / "RP", target / "RP")
        # เอาชุดของแม่แบบออก ให้เริ่มจากตู้เปล่า
        for sub in ("RP/models/entity", "RP/textures/entity"):
            d = target / sub
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True, exist_ok=True)
        for f in (target / "RP/textures/ui/bunny").glob("*.png"):
            if f.name != "none.png":
                f.unlink()
        new_addon_uuids(target)
        for pack, suffix in (("BP", "BP"), ("RP", "RP")):
            mp = target / pack / "manifest.json"
            m = jload(mp)
            m["header"]["name"] = f"{target.name} {suffix}"
            jdump(mp, m)
        WardrobeData(data_path_for(target), default_data()).save()
        Builder(target, WardrobeData.load(data_path_for(target))).build()
        return self.switch_workspace(target, create=True)

    # -- เพิ่มชุด ------------------------------------------------------------

    def add_outfit(self, req, build=True, log=None):
        ws = self.ws
        w = ws.w
        log = log if log is not None else []
        if req.get("chest"):
            # (8 ต.ค.) ติ๊ก «🫁 นี่คืออก» -> เข้าหมวดอกให้เอง (ยังไม่มีก็สร้าง) + ตอน build ได้เกราะนูนครอบอก (chest_armor.py)
            cat = next((c for c in w.categories if c["kind"] == KIND_OVERLAY
                        and strip_mc(c["name"]).strip() in CHEST_CAT_NAMES), None)
            if cat is None:
                cat = w.add_category("อก", KIND_OVERLAY)
                log.append(self.log_line("ok", "สร้างหมวดใหม่ «อก» (โมเดล 3D)"))
        else:
            cat = w.category(req.get("category"))
        if cat is None:
            raise ValueError("ยังไม่ได้เลือกหมวด")
        name = (req.get("name") or "").strip()
        if not name:
            raise ValueError("ใส่ชื่อชุดก่อนนะคะ")
        model = req.get("model") or None
        texture = req.get("texture") or None
        icon = req.get("icon") or None
        if not texture:
            raise ValueError("ชุดหนึ่งชุดต้องมีไฟล์ texture (.png) หรือติ๊ก «ใช้สกินของผู้เล่นในเกม»")
        if (texture.get("player") or texture.get("outfit")) and cat["kind"] != KIND_OVERLAY:
            raise ValueError(f"«{PLAYER_SKIN_LABEL}» ใช้ได้เฉพาะหมวดแบบโมเดล 3D "
                             f"(หมวด «{strip_mc(cat['name'])}» เป็นแบบเปลี่ยนลายทั้งตัว ต้องใส่ไฟล์ png)")

        # มีโมเดลแต่หมวดเป็นสกิน - ห้ามทิ้งเงียบ ๆ ให้หน้าเว็บถามก่อน
        if cat["kind"] == KIND_SKIN and model and not req.get("force_skin"):
            target = next((c for c in w.categories if c["kind"] == KIND_OVERLAY), None)
            return {"ok": False, "needs": "skin_model_conflict",
                    "category": cat["id"], "category_name": strip_mc(cat["name"]),
                    "empty": not cat["options"],
                    "suggest": target["id"] if target else None,
                    "suggest_name": strip_mc(target["name"]) if target else None}
        if cat["kind"] == KIND_OVERLAY and not model:
            raise ValueError(f"หมวด «{strip_mc(cat['name'])}» เป็นแบบโมเดลซ้อน ต้องมีไฟล์ .geo.json ด้วย")
        if cat["kind"] == KIND_SKIN:
            model = None

        prefix = (req.get("color") or "") + ("§l" if req.get("bold") else "")
        display = prefix + name
        owners = clean_owners(req.get("owners"))
        # ชุดที่ล็อกเฉพาะคน: ใส่ชื่อเจ้าของหน้าไอดี/ชื่อไฟล์ (สกินชื่อ "1" ของหลายคนจะได้ไม่ปนกัน)
        base = f"{owners[0]}_{name}" if owners else name
        oid = unique_slug(slugify(base, cat["id"]), w.option_ids())

        geometry = None
        if model:
            if model.get("geometry") and model["geometry"] in w.models:
                geometry = model["geometry"]
            elif model.get("staged"):
                src = self.inbox.path(model["staged"])
                if not src or not src.exists():
                    raise ValueError("ไฟล์โมเดลที่วางไว้หายไป ลองวางใหม่อีกครั้ง")
                if not req.get("keep_staged") and self._headlike(cat):
                    src = self._head_only_file(src, log) or src       # (25 ก.ย.) หมวดหัว: โมเดลทั้งตัว -> เหลือแค่หัว
                rp_file, ids = import_model(ws.paths, src, oid, registry=w.models)
                geometry = ids[0]
                if len(ids) > 1:
                    log.append(self.log_line("warn", f"ไฟล์โมเดลมี {len(ids)} geometry - ใช้อันแรก: {geometry}"))
                if geometry in w.models and w.models[geometry]["file"] == rp_file:
                    log.append(self.log_line("info", f"โมเดล {geometry} มีอยู่แล้ว - ใช้ไฟล์เดิมร่วมกัน"))
                else:
                    w.register_model(geometry, rp_file)
                    w.own(rp_file)
                    log.append(self.log_line("ok", f"คัดลอกโมเดล → RP/{rp_file}  ({geometry})"))
            else:
                raise ValueError("ข้อมูลโมเดลไม่ถูกต้อง")

        if texture.get("outfit"):
            tex = PLAYER_OUTFIT
            log.append(self.log_line("info", f"ชุดนี้ใช้ {PLAYER_OUTFIT_LABEL}"))
        elif texture.get("player"):
            tex = PLAYER_SKIN
            log.append(self.log_line("info", f"ชุดนี้ใช้ {PLAYER_SKIN_LABEL} - ไม่ต้องมีไฟล์ png"))
        elif texture.get("rp"):
            tex = texture["rp"]
            if not ws.paths.exists_texture(tex):
                raise ValueError(f"หา texture ไม่เจอ: {tex}")
        elif texture.get("staged"):
            src = self.inbox.path(texture["staged"])
            if not src or not src.exists():
                raise ValueError("ไฟล์สกินที่วางไว้หายไป ลองวางใหม่อีกครั้ง")
            tex = import_texture(ws.paths, src, f"{cat['id']}_skin", oid)
            w.register_texture(tex, "entity", self.inbox.get(texture["staged"]).get("source", ""))
            w.own(tex + ".png")
            log.append(self.log_line("ok", f"คัดลอกสกิน → RP/{tex}.png"))
        else:
            raise ValueError("ข้อมูลสกินไม่ถูกต้อง")

        if geometry and not w.texture_allowed(geometry, tex):
            allowed = ", ".join(w.allowed_textures(geometry) or [])
            raise ValueError(f"โมเดล {geometry} ถูกล็อกให้ใช้ได้เฉพาะ: {allowed}\nแต่กำลังจับคู่กับ {tex}")
        if geometry and tex not in (PLAYER_SKIN, PLAYER_OUTFIT):
            w.register_model(geometry, w.models[geometry]["file"], [tex])

        icon_rp = ""
        if icon and icon.get("staged"):
            src = self.inbox.path(icon["staged"])
            if src and src.exists():
                icon_rp = import_icon(ws.paths, src, oid)
                w.own(icon_rp + ".png")
                log.append(self.log_line("ok", f"คัดลอกไอคอน → RP/{icon_rp}.png"))
        elif icon and icon.get("png"):
            raw = base64.b64decode(icon["png"].split(",")[-1])
            im = Image.open(io.BytesIO(raw)).convert("RGBA")
            im = im.crop(im.getbbox() or (0, 0, im.width, im.height))
            if max(im.size) > 256:
                im.thumbnail((256, 256), Image.LANCZOS)
            dst = ws.paths.rp / f"textures/ui/bunny/{oid}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst)
            icon_rp = f"textures/ui/bunny/{oid}"
            w.own(icon_rp + ".png")
            log.append(self.log_line("ok", f"บันทึกไอคอนจากมุมที่เลือก → RP/{icon_rp}.png"))
        if not icon_rp:
            icon_rp = self._auto_icon(oid, geometry, tex, log)

        opt = w.add_option(cat["id"], display, tex, geometry, icon_rp, option_id=oid, owners=owners)
        if req.get("chest"):
            opt["chest"] = True
            log.append(self.log_line("info", f"«{name}» = อก: ใส่เกราะอกของเกมแล้วเกราะจะนูนครอบอกให้เอง"))
        if geometry and cat["kind"] == KIND_OVERLAY:
            # (3 ต.ค.) 🔗 เชื่อมกับส่วนไหน — ฟอร์มเลือก "ทั้งชิ้น" ได้ (ว่าง = อัตโนมัติ ไม่แตะค่าเดิมของโมเดลที่ใช้ร่วม)
            part = req.get("attach") or ""
            if part and part != "auto":
                w.set_attach(geometry, part)
            for line in attach_summary(ws, geometry):
                log.append(self.log_line("info", f"«{name}» {line}"))
        if cat["kind"] == KIND_SKIN:
            # (29 ก.ย.) แขนใหญ่/แขนเล็ก ตรวจจากรูปเอง (เปลี่ยนได้ที่ปุ่ม 💪 แขน)
            arms = self._detect_arms(ws.paths.rp / f"{tex}.png")
            if arms:
                w.set_arms(cat["id"], opt["id"], arms)
                log.append(self.log_line("info", f"«{name}»: {ARMS_LABEL[arms]} (ตรวจจากรูป — เปลี่ยนได้ที่ปุ่ม 💪 แขน)"))
        w.save()
        log.append(self.log_line("ok", f"เพิ่ม «{name}» เข้าหมวด {strip_mc(cat['name'])} แล้ว"
                                 + (f" — 👤 ล็อกให้ {', '.join(owners)}" if owners else "")))
        for key in ("model", "texture", "icon"):
            obj = req.get(key) or {}
            if obj.get("staged") and not req.get("keep_staged"):
                self.inbox.drop(obj["staged"])
        if not build:
            return {"ok": True, "option": oid, "category": cat["id"]}
        res = ws.build()
        log.extend(self._report(res))
        return {"ok": True, "option": oid, "category": cat["id"], "state": ws.state(), "log": log}

    def _auto_icon(self, oid, geometry, texture, log):
        ws = self.ws
        try:
            if geometry:
                model = self.load_model(ws.paths.rp / ws.w.models[geometry]["file"])
            else:
                model = gr.builtin_humanoid()
            if model.empty:
                log.append(self.log_line("warn", "โมเดลนี้วาดไม่ได้ เลยสร้างไอคอนอัตโนมัติให้ไม่ได้ - ใส่ไอคอนเองได้"))
                return ""
            if texture in (PLAYER_SKIN, PLAYER_OUTFIT):
                img = gr.render_icon(model, None, size=160)
            else:
                with Image.open(ws.paths.rp / (texture + ".png")) as tex:
                    img = gr.render_icon(model, tex.convert("RGBA"), size=160)
            dst = ws.paths.rp / f"textures/ui/bunny/{oid}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            img.save(dst)
            ws.w.own(f"textures/ui/bunny/{oid}.png")
            log.append(self.log_line("ok", f"สร้างไอคอนอัตโนมัติ → RP/textures/ui/bunny/{oid}.png"))
            return f"textures/ui/bunny/{oid}"
        except Exception as err:
            log.append(self.log_line("warn", f"สร้างไอคอนอัตโนมัติไม่สำเร็จ ({err}) - จะใช้ไอคอนของหมวดแทน"))
            return ""

    def _report(self, res, verb="สร้างไฟล์"):
        log = [self.log_line("err", "✗ " + e) for e in res.errors]
        log += [self.log_line("warn", "! " + wv) for wv in res.warnings]
        if res.errors:
            log.append(self.log_line("err", f"{verb}ไม่ผ่าน ({len(res.errors)} ข้อ)"))
        else:
            log.append(self.log_line("ok", f"{verb}เรียบร้อย - {res.summary()}"))
        return log

    # -- แก้ไขทั่วไป: ทำแล้ว save + build + ส่ง state กลับ ----------------------

    def mutate(self, fn, verb="บันทึก", autoclean=False):
        """autoclean=True (ใช้ตอนลบชุด/ลบหมวด): ลบไฟล์ที่ตู้ก๊อปเข้ามาเองแล้วไม่มีใครใช้ต่อทันที
        ไม่แตะไฟล์ที่มากับแอดออนเดิม (ของพวกนั้นกวาดด้วยปุ่ม 🧹 ที่ถามก่อนลบ)"""
        with self.lock:
            log = []
            msg = fn(self.ws.w, log)
            if msg:
                log.append(self.log_line("ok", msg))
            self.ws.w.save()
            res = self.ws.build()
            if autoclean:
                if res.ok:
                    removed = prune_unused_assets(self.ws.paths, self.ws.w, dry_run=False, owned_only=True)
                    if removed:
                        log.append(self.log_line("ok", f"ย้ายไฟล์ที่ไม่มีชุดไหนใช้แล้วไปถังขยะ {len(removed)} ไฟล์"))
                        for r in removed:
                            log.append(self.log_line("info", "  ลบ RP/" + r))
                else:
                    log.append(self.log_line("warn", "build ไม่ผ่าน — ยังไม่ลบไฟล์ของชุดนั้น (แก้ปัญหาแล้วกด 🧹 ทีหลัง)"))
            self.ws.w.save()   # build จด owned_files ของไฟล์ที่มันสร้างเอง (โหมดคู่) - ต้องเซฟตาม
            log.extend(self._report(res))
            self.after_build(res, log)
            return {"ok": True, "state": self.ws.state(), "log": log}

    # -- render fallback -----------------------------------------------------

    def render_png(self, req):
        model = None
        model_ref = req.get("model") or {}
        if model_ref.get("staged"):
            p = self.inbox.path(model_ref["staged"])
            model = self.load_model(p) if p else None
        elif model_ref.get("geometry"):
            entry = self.ws.w.models.get(model_ref["geometry"])
            if entry:
                model = self.load_model(self.ws.paths.rp / entry["file"])
        elif model_ref.get("path"):
            model = self.load_model(model_ref["path"])
        tex = None
        tex_ref = req.get("texture") or {}
        tex_path = None
        if tex_ref.get("player") or tex_ref.get("outfit") or tex_ref.get("rp") in (PLAYER_SKIN, PLAYER_OUTFIT):
            tex_path = None
        elif tex_ref.get("staged"):
            tex_path = self.inbox.path(tex_ref["staged"])
        elif tex_ref.get("rp"):
            tex_path = self.ws.paths.rp / (tex_ref["rp"] + ".png")
        elif tex_ref.get("path"):
            tex_path = Path(tex_ref["path"])
        if tex_path and Path(tex_path).exists():
            with Image.open(tex_path) as im:
                tex = im.convert("RGBA")
        if model is None:
            model = gr.builtin_humanoid()
        extra = [(gr.builtin_humanoid(), None)] if req.get("mannequin") and model_ref else None
        size = int(req.get("size") or 320)
        img = gr.render(model, tex, size=(size, size), yaw=float(req.get("yaw", 26)),
                        pitch=float(req.get("pitch", -12)), zoom=float(req.get("zoom", 1)),
                        bg=(0, 0, 0, 0), quality=1.3, supersample=2, extra=extra)
        if req.get("crop"):
            img = img.crop(img.getbbox() or (0, 0, size, size))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()


    # -- นำเข้าทีละหลายชุด (zip / โฟลเดอร์) --------------------------------------

    # -- (25 ก.ย.) นำเข้าโฟลเดอร์ชื่อ Xbox: ชุดล็อกให้เฉพาะคนนั้น ------------------
    #   <ชื่อ Xbox>/รูป.png                         -> สกินทั้งตัว (หมวดสกินของตู้)
    #   <ชื่อ Xbox>/<หมวด>/โมเดล.geo.json + รูป.png   -> โมเดลในหมวดชื่อเดียวกับโฟลเดอร์ (head / accessories ...)
    #   <ชื่อ Xbox>/<หมวด>/<โฟลเดอร์ชุด>/...          -> โฟลเดอร์ละชุด
    #   ลากโฟลเดอร์ที่มีหลายชื่อ Xbox อยู่ข้างใน (เช่น Clothes/) มาทีเดียวก็ได้

    def _owner_plan(self, files, natural):
        dirs = {}

        def node(d):
            return dirs.setdefault(d, {"files": [], "subdirs": []})

        for f in files:
            parts = f["rel"].split("/")
            for i in range(len(parts) - 1):
                parent, child = "/".join(parts[:i]), "/".join(parts[:i + 1])
                if child not in node(parent)["subdirs"]:
                    node(parent)["subdirs"].append(child)
                node(child)
            node("/".join(parts[:-1]))["files"].append(f)

        base = lambda d: d.rsplit("/", 1)[-1]
        is_model = lambda f: f["info"]["type"] == "model"
        is_image = lambda f: f["info"]["type"] == "image"
        under = lambda d: [f for f in files if f["rel"].startswith(d + "/")]

        def is_owner(d):
            n = dirs[d]
            if any(is_image(f) for f in n["files"]):
                return True                                  # สกินวางตรง ๆ = โฟลเดอร์ของคน
            if any(any(is_model(f) for f in dirs[c]["files"]) for c in n["subdirs"]):
                return True                                  # ลูกมีโมเดลตรง ๆ = ลูกคือหมวด
            return bool(n["subdirs"]) and all(slugify(base(c), "") in CATEGORY_FOLDER_WORDS
                                              or base(c).lower() in CATEGORY_FOLDER_WORDS
                                              for c in n["subdirs"])

        owners, notes = [], []
        for top in sorted(dirs[""]["subdirs"], key=natural):
            if is_owner(top):
                owners.append(top)
            else:                                            # โฟลเดอร์รวม -> ลูกแต่ละตัวคือคนหนึ่งคน
                owners += sorted(dirs[top]["subdirs"], key=natural)
                if dirs[top]["files"]:
                    notes.append(f"ข้ามไฟล์ที่วางนอกโฟลเดอร์ชื่อ Xbox ใน {top}/ ({len(dirs[top]['files'])} ไฟล์)")
        if dirs[""]["files"]:
            notes.append(f"ข้ามไฟล์ที่ไม่ได้อยู่ในโฟลเดอร์ชื่อ Xbox ({len(dirs[''].get('files', []))} ไฟล์)")

        w = self.ws.w

        def match_category(name, kind):
            if kind == KIND_SKIN:
                c = next((c for c in w.categories if c["kind"] == KIND_SKIN), None)
                return c["id"] if c else ""
            key = slugify(name, "")
            for c in w.categories:
                if c["kind"] == KIND_OVERLAY and key and key in (c["id"], slugify(strip_mc(c["name"]), "")):
                    return c["id"]
            return ""

        plan = []

        def add(owner, cat_name, kind, **item):
            cat_name = cat_name[:1].upper() + cat_name[1:]
            item.update({"owner": owner, "cat_name": cat_name, "kind": kind,
                         "category": match_category(cat_name, kind), "icon": item.get("icon")})
            plan.append(item)

        def pair_group(owner, cat_name, group):
            """โมเดล + รูปในโฟลเดอร์เดียวกัน: ชื่อตรงกันก่อน / โมเดลเดียวเอารูปใหญ่สุด / เหลือรูปเล็ก = ไอคอน"""
            g_models = sorted([f for f in group if is_model(f)], key=lambda x: natural(x["rel"]))
            g_images = [f for f in group if is_image(f)]
            used = set()
            for m in g_models:
                stem = m["name"].replace(".geo.json", "").replace(".json", "")
                cands = [f for f in g_images if f["id"] not in used]
                same = [f for f in cands if Path(f["name"]).stem.lower() == stem.lower()]
                pick = same[0] if same else None
                if pick is None and len(g_models) == 1 and cands:
                    pick = max(cands, key=lambda f: (f["info"].get("image_size") or [0, 0])[0]
                               * (f["info"].get("image_size") or [0, 0])[1])
                icon = None
                if pick is not None:
                    used.add(pick["id"])
                    small = [f for f in cands if f["id"] != pick["id"]
                             and max(f["info"].get("image_size") or [0, 0]) <= 256]
                    if small and len(g_models) == 1:
                        icon = small[0]["id"]
                        used.add(icon)
                add(owner, cat_name, KIND_OVERLAY, name=stem, model=m["id"],
                    texture=pick["id"] if pick else None, icon=icon,
                    tex_mode="file" if pick else "outfit", src=m["rel"])
            left = [f for f in g_images if f["id"] not in used]
            if left and g_models:
                notes.append(f"{owner}: ไม่ได้ใช้รูป {', '.join(f['name'] for f in left)} (จับคู่โมเดลไม่ได้)")
            elif left:
                notes.append(f"{owner}/{cat_name}: มีแต่รูปไม่มีโมเดล — ข้าม {len(left)} รูป "
                             f"(สกินทั้งตัวให้วางตรง ๆ ในโฟลเดอร์ชื่อ Xbox หรือในโฟลเดอร์ skin)")

        for od in owners:
            owner = base(od)
            n_skin = 0

            def add_skin(f, cat_name="Skin"):
                nonlocal n_skin
                n_skin += 1
                add(owner, cat_name, KIND_SKIN, name=f"สกิน {n_skin}", model=None, texture=f["id"],
                    icon=None, tex_mode="file", src=f["rel"], skin_only=True)

            direct = dirs[od]["files"]
            d_models = [f for f in direct if is_model(f)]
            d_images = [f for f in direct if is_image(f)]
            if d_models:
                stems = {m["name"].replace(".geo.json", "").replace(".json", "").lower() for m in d_models}
                pair_group(owner, "Models", d_models + [f for f in d_images if Path(f["name"]).stem.lower() in stems])
                d_images = [f for f in d_images if Path(f["name"]).stem.lower() not in stems]
            for f in sorted(d_images, key=lambda x: natural(x["rel"])):
                add_skin(f)
            for cd in sorted(dirs[od]["subdirs"], key=natural):
                cat_name = base(cd)
                inside = under(cd)
                if slugify(cat_name, "") in SKIN_FOLDER_WORDS or cat_name.lower() in SKIN_FOLDER_WORDS:
                    for f in sorted([f for f in inside if is_image(f)], key=lambda x: natural(x["rel"])):
                        add_skin(f, cat_name)
                    continue
                groups = {}
                for f in inside:
                    groups.setdefault(f["rel"].rsplit("/", 1)[0], []).append(f)
                for g in sorted(groups, key=natural):
                    pair_group(owner, cat_name, groups[g])

        # หมวดใหม่ที่ต้องสร้าง + เช็กที่ว่างของ Epic Fight (โมเดลซ้อนได้ 3 หมวด หมวดละ 32 / สกิน 32)
        new_cats = sorted({(p["kind"], p["cat_name"]) for p in plan if not p["category"]}, key=lambda x: x[1])
        if w.data.get("companion"):
            over = {c["id"] for c in w.categories if c["kind"] == KIND_OVERLAY and c["options"]}
            over |= {p["category"] for p in plan if p["kind"] == KIND_OVERLAY and p["category"]}
            n_over = len(over) + len({n for k, n in new_cats if k == KIND_OVERLAY})
            if n_over > 3:
                notes.append(f"⚠ Epic Fight มีหมวดโมเดล 3D ได้ 3 หมวด — ถ้าเพิ่มแบบนี้จะมี {n_over} หมวด "
                             f"(build ไม่ผ่าน) ให้เลือกใส่หมวดที่มีอยู่แล้วแทนในช่อง «หมวด»")
            count = {}
            for p in plan:
                count[p["category"] or p["cat_name"]] = count.get(p["category"] or p["cat_name"], 0) + 1
            for key, n in count.items():
                cat = w.category(key)
                total = n + (len(cat["options"]) if cat else 0)
                if total > 32:
                    notes.append(f"⚠ หมวด {strip_mc(cat['name']) if cat else key} จะมี {total} ชุด เกิน 32 ที่ Epic Fight เปิดช่องไว้")
        return {"mode": "owners", "items": plan, "notes": notes,
                "owners": [base(o) for o in owners],
                "new_categories": [{"kind": k, "name": n} for k, n in new_cats],
                "counts": {"models": sum(1 for f in files if is_model(f)),
                           "images": sum(1 for f in files if is_image(f))}}

    def _expand_bbmodels(self, files):
        """.bbmodel -> ไฟล์ลูก (โมเดล + รูป) ในโฟลเดอร์เดียวกัน ให้ตัววางแผนแบบเดิมใช้ได้"""
        out = []
        for f in files:
            bb = f["info"].get("bb") if f["info"]["type"] == "bbmodel" else None
            if not bb:
                out.append(f)
                continue
            folder = f["rel"].rsplit("/", 1)[0] + "/" if "/" in f["rel"] else ""
            for sid in [bb["model"]] + bb["textures"]:
                info = self.inbox.get(sid)
                if info:
                    out.append({"id": sid, "rel": folder + info["name"], "name": info["name"], "info": info})
        return out

    def _best_pairing(self, models, images):
        """จับคู่โมเดลกับรูป (จำนวนเท่ากัน) ให้คะแนน uv_fit รวมสูงสุด — คืนรายการรูปเรียงตามโมเดล"""
        import itertools
        import model_tools
        from companion_mode import _geometry_blocks, load_json_tolerant
        score = []
        for m in models:
            try:
                blk = _geometry_blocks(load_json_tolerant(m["info"]["path"]))[0]
            except Exception:
                blk = None
            row = []
            for img in images:
                try:
                    with Image.open(img["info"]["path"]) as im:
                        row.append(model_tools.uv_fit(blk, im) if blk else 0.0)
                except Exception:
                    row.append(0.0)
            score.append(row)
        n = len(models)
        if n <= 6:
            best = max(itertools.permutations(range(n)), key=lambda p: sum(score[i][p[i]] for i in range(n)))
        else:
            best, taken = [], set()
            for i in range(n):
                j = max((j for j in range(n) if j not in taken), key=lambda j: score[i][j])
                best.append(j)
                taken.add(j)
        return [images[j] for j in best]

    def _chest_target(self, style="std"):
        """ชุด "อก" ของแบบนั้นที่มีอยู่ในตู้ -> (หมวด, ชุด) หรือ (None, None)  (ดู find_chest)"""
        return find_chest(self.ws.w, style)

    def assign_chest(self, w, style, owners, log, exclusive=True):
        """(4 ต.ค.) ใส่ชื่อ Xbox เข้าอกแบบนั้น (ยังไม่มีชุด = สร้างจากแม่แบบ) คืน list ข้อความ
        exclusive = เอาชื่อนี้ออกจากอกแบบอื่น (คนหนึ่งใส่แบบเดียว) — อกแบบอื่นที่ไม่เหลือใครเลย = ลบชุดนั้น
        (ปล่อยไว้ไม่ได้: owners ว่าง = ทุกคนเห็น) / อกที่เปิดให้ทุกคน (ไม่ได้ล็อก) ไม่แตะ"""
        s = next((x for x in all_chest_styles(w) if x["id"] == (style or "std")), None)
        if s is None:
            raise ValueError(f"ไม่รู้จักแบบอก «{style}»")
        owners = clean_owners(owners)
        if not owners:
            raise ValueError("ใส่ชื่อ Xbox ของคนที่จะใส่อกนี้ก่อน")
        keys = {owner_key(o) for o in owners}
        msgs = []
        def found(st):
            return (st["cat"], st["opt"]) if st.get("opt") else find_chest(w, st["id"])
        if found(s)[1] is None and not (s["file"] and s["file"].exists()):
            raise ValueError(f"ไม่เจอไฟล์แม่แบบ {s['file']}")      # เช็กก่อนแก้อะไร (ไม่ให้ค้างครึ่งทาง)
        if exclusive:
            for other in all_chest_styles(w):
                if other["id"] == s["id"]:
                    continue
                cat, opt = found(other)
                if not opt or not opt.get("owners"):
                    continue
                keep = [o for o in opt["owners"] if owner_key(o) not in keys]
                if len(keep) == len(opt["owners"]):
                    continue
                gone = [o for o in opt["owners"] if owner_key(o) in keys]
                if keep:
                    w.set_owners(cat["id"], opt["id"], keep)
                    msgs.append(f"ย้าย {', '.join(gone)} ออกจาก{other['label']}")
                else:
                    w.remove_option(cat["id"], opt["id"])
                    msgs.append(f"ย้าย {', '.join(gone)} ออกจาก{other['label']} — ไม่เหลือใครใส่ ลบชุด «{strip_mc(opt['name'])}»")
        cat, opt = found(s)
        if opt and not opt.get("owners"):
            msgs.append(f"{s['label']} («{strip_mc(opt['name'])}») เปิดให้ทุกคนใส่ได้อยู่แล้ว — ไม่ได้ล็อกเพิ่ม "
                        f"(อยากให้เฉพาะคน: ปุ่ม 👤 เจ้าของ ที่ชุดนั้น)")
        elif opt:
            w.set_owners(cat["id"], opt["id"], (opt.get("owners") or []) + owners)
            msgs.append(f"🫁 {s['label']}: เพิ่ม {', '.join(owners)} (ใส่ได้ {len(opt['owners'])} คน)")
        else:
            if not s["file"].exists():
                raise ValueError(f"ไม่เจอไฟล์แม่แบบ {s['file']}")
            cat, opt = self._create_chest(w, owners, log, s["id"])
            if not opt:
                raise ValueError(f"สร้างชุด{s['label']}ไม่ได้ (ดูในบันทึก)")
            msgs.append(f"🫁 สร้างชุด «{strip_mc(opt['name'])}» ({s['label']}) ในหมวด «{strip_mc(cat['name'])}» ให้ {', '.join(owners)}")
        return msgs

    def _profile_plan(self, files, natural):
        """(25 ก.ย.) โฟลเดอร์ผู้เล่นแบบ "N) ชื่อ discord" + ไฟล์ .docx (ชื่อ Xbox / ชื่อตัวโรล / เอาอกไหม)

        ทุกอย่างในโฟลเดอร์ = หัว (หมวด Head) ล็อกให้ชื่อ Xbox ใน docx:
          - .bbmodel / .json ที่มีรูปคู่  -> โมเดลหัว (โมเดลที่ทำมาทั้งตัว = ตัดเหลือแค่หัว)
          - .bbmodel ที่มีหลายรูปแต่โมเดลเดียว -> ชุดละลาย / .json + หลายรูป -> ชุดละรูป
          - png ที่มีลายแค่หัว (ไม่มีโมเดล) -> หัวมาตรฐาน (ซ้อนบนหัวจริง ไม่ซ่อนสกินผู้เล่น/สกินตู้)
          - png สกินเต็มตัว -> หมวดสกิน
          - docx บอก "ต้องการหน้าอก" -> ใส่ชื่อเข้าชุดอกที่มีอยู่
          - มีไฟล์แอดออน (.zip/.mcaddon) -> แยกไว้ทำทีหลัง ไม่นำเข้า
        """
        import model_tools
        w = self.ws.w
        notes, plan, aside = [], [], []
        is_type = lambda f, t: f["info"]["type"] == t
        dirname = lambda rel: rel.rsplit("/", 1)[0] if "/" in rel else ""
        owner_dirs = sorted({dirname(f["rel"]) for f in files if is_type(f, "doc")}, key=natural)

        def owner_of(rel):
            best = None
            for d in owner_dirs:
                if (d == "" or rel.startswith(d + "/")) and (best is None or len(d) > len(best)):
                    best = d
            return best

        groups = {d: [] for d in owner_dirs}
        outside = []
        for f in files:
            o = owner_of(f["rel"])
            (groups[o] if o is not None else outside).append(f)
        if outside:
            notes.append(f"ข้าม {len(outside)} ไฟล์ที่ไม่ได้อยู่ในโฟลเดอร์ที่มี .docx")

        def match(name, kind):
            if kind == KIND_SKIN:
                c = next((c for c in w.categories if c["kind"] == KIND_SKIN), None)
                return c["id"] if c else ""
            key = slugify(name, "")
            for c in w.categories:
                if c["kind"] == KIND_OVERLAY and key in (c["id"], slugify(strip_mc(c["name"]), "")):
                    return c["id"]
            return ""

        head_cat = match("Head", KIND_OVERLAY)
        chest_cat, chest_opt = self._chest_target()
        stem = lambda n: re.sub(r"(\.geo)?\.json$|\.(png|tga|jpe?g|webp|bmp)$", "", n, flags=re.I).lower()
        # (25 ก.ย.) หัวมาตรฐานมี 4 แบบตามว่าสกินมีปอยผมวาดไว้ที่ชั้นนอกของตัวด้านไหน — ดู model_tools.hair_cubes
        std_geo = {}

        def std_head_file(hair):
            if hair not in std_geo:
                std_geo[hair] = json.dumps(model_tools.std_head_geo(front=hair[0], back=hair[1]),
                                           ensure_ascii=False).encode("utf-8")
            return std_geo[hair]

        for d in owner_dirs:
            fs = groups[d]
            folder = d.rsplit("/", 1)[-1] if d else "(โฟลเดอร์ที่เลือก)"
            doc_f = next(f for f in fs if is_type(f, "doc"))
            doc = doc_f["info"].get("doc") or {}
            owner = (doc.get("xbox") or "").strip() or model_tools.strip_numbering(folder)
            role = (doc.get("role") or "").strip() or model_tools.strip_numbering(folder)
            if not doc.get("xbox"):
                notes.append(f"{folder}: ไม่เจอชื่อ Xbox ใน docx — ใช้ชื่อโฟลเดอร์ «{owner}» แทน (แก้ได้ในตาราง)")
            archives = [f for f in fs if is_type(f, "archive")]
            if archives:
                aside.append({"folder": folder, "owner": owner, "files": [f["name"] for f in archives]})
                continue
            items = []                               # (label, model sid, texture sid, src, head_only, std)
            bbs = [f for f in fs if is_type(f, "bbmodel")]
            bb_names = set()
            for bb in bbs:
                info = bb["info"].get("bb")
                if not info:
                    notes.append(f"{folder}: อ่าน {bb['name']} ไม่ได้ ({bb['info'].get('bb_error')})")
                    continue
                bb_names |= {n.lower() for n in info.get("names", [])} | {Path(n).stem.lower() for n in info.get("names", [])}
                for i, tex in enumerate(info["textures"]):
                    label = info["labels"][i] if info["variants"] else Path(bb["name"]).stem
                    items.append((label, info["model"], tex, bb["rel"], True, False))
                for wmsg in info.get("warnings", []):
                    notes.append(f"{folder}/{bb['name']}: {wmsg}")
            images = [f for f in fs if is_type(f, "image") and stem(f["name"]) not in bb_names]
            dup = [f["name"] for f in fs if is_type(f, "image") and stem(f["name"]) in bb_names]
            models = [f for f in fs if is_type(f, "model")]
            if bbs:
                # .json ที่ export จาก .bbmodel ตัวเดียวกัน (ไม่มีรูปคู่) = ซ้ำ ใช้ตัว .bbmodel ที่มีรูปในตัว
                skip = [m for m in models if not any(stem(i["name"]) == stem(m["name"]) for i in images)]
                if skip:
                    notes.append(f"{folder}: ใช้ .bbmodel แทน {', '.join(m['name'] for m in skip)} (ไฟล์ export ซ้ำ ไม่มีรูปคู่)")
                models = [m for m in models if m not in skip]
            used = set()
            pairs = []
            for m in sorted(models, key=lambda x: natural(x["rel"])):
                same = [i for i in images if i["id"] not in used and stem(i["name"]) == stem(m["name"])]
                if same:
                    used.add(same[0]["id"])
                    pairs.append((m, [same[0]]))
                else:
                    pairs.append((m, []))
            left = [i for i in sorted(images, key=lambda x: natural(x["rel"])) if i["id"] not in used]
            empty = [p for p in pairs if not p[1]]
            if empty and left:
                if len(empty) == len(left):
                    # หลายโมเดลหลายรูป ชื่อไม่เกี่ยวกัน -> จับคู่ที่ "รูปมีลายตรงจุดที่ uv ของโมเดลใช้" มากที่สุด
                    order = self._best_pairing([m for m, _ in empty], left)
                    for (m, lst), img in zip(empty, order):
                        lst.append(img)
                        used.add(img["id"])
                elif len(pairs) == 1:                     # โมเดลเดียวหลายรูป -> ชุดละรูป
                    pairs[0][1].extend(left)
                    used |= {i["id"] for i in left}
            nice = lambda n: re.sub(r"(\.geo)?\.json$|\.(png|tga|jpe?g|webp|bmp)$", "", n, flags=re.I)
            for m, imgs in pairs:
                if not imgs:
                    notes.append(f"{folder}: {m['name']} ไม่มีรูปคู่ — ใช้ลายตามชุด + สกินผู้เล่น")
                    items.append((nice(m["name"]), m["id"], None, m["rel"], True, False))
                for img in imgs:
                    label = nice(img["name"]) if len(imgs) > 1 else nice(m["name"])
                    items.append((label, m["id"], img["id"], f"{m['rel']} + {img['name']}", True, False))
            for img in [i for i in left if i["id"] not in used]:
                hair = (False, False)
                try:
                    with Image.open(img["info"]["path"]) as im:
                        kind = model_tools.classify_skin(im)
                        if kind == "head":
                            hair = model_tools.jacket_hair(im)
                except Exception:
                    kind = "?"
                if kind == "full":
                    plan.append({"name": role, "owner": owner, "cat_name": "Skin", "kind": KIND_SKIN,
                                 "category": match("Skin", KIND_SKIN), "model": None, "texture": img["id"],
                                 "icon": None, "tex_mode": "file", "src": img["rel"], "folder": folder})
                elif kind == "head":
                    sid = model_tools.std_head_id(*hair)
                    geo = self.inbox.add_bytes(sid.split(".", 1)[-1] + ".geo.json", std_head_file(hair),
                                               source="std_head")
                    items.append((nice(img["name"]), geo["id"], img["id"], img["rel"], False, True))
                    if any(hair):
                        notes.append(f"{folder}/{img['name']}: มีปอยผมที่ชั้นนอกของตัว ("
                                     + " + ".join(s for s, on in (("หน้า", hair[0]), ("หลัง", hair[1])) if on)
                                     + ") — ใช้หัวมาตรฐานแบบมีแผ่นปอยผม")
                else:
                    notes.append(f"{folder}: {img['name']} ไม่ใช่ผังสกิน — ข้าม")
            if dup:
                notes.append(f"{folder}: {', '.join(dup)} = รูปเดียวกับใน .bbmodel — ไม่เพิ่มซ้ำ")
            if not items and not any(p.get("folder") == folder for p in plan):
                notes.append(f"{folder}: ไม่มีหัว/สกินที่ใช้ได้")
            for label, model, tex, src, head_only, std in items:
                name = role if len(items) == 1 else f"{role} ({label})"
                plan.append({"name": name, "owner": owner, "cat_name": "Head", "kind": KIND_OVERLAY,
                             "category": head_cat, "model": model, "texture": tex, "icon": None,
                             "tex_mode": "file" if tex else "outfit", "src": src, "folder": folder,
                             "head_only": head_only, "std_head": std, "label": label})
            if doc.get("chest") is True:
                if chest_opt or CHEST_TEMPLATE.exists():
                    # มีชุดอกในตู้ = ใส่ชื่อเพิ่ม / ยังไม่มี = สร้างจากอกมาตรฐาน (tools/templates/chest.geo.json)
                    plan.append({"chest": True, "name": "อก", "owner": owner,
                                 "cat_name": strip_mc(chest_cat["name"]) if chest_cat else "อก (สร้างใหม่)",
                                 "kind": "chest", "category": chest_cat["id"] if chest_cat else "",
                                 "option": chest_opt["id"] if chest_opt else "",
                                 "src": doc_f["rel"], "folder": folder, "model": None, "texture": None,
                                 "tex_mode": "outfit",
                                 # (4 ต.ค.) แบบอก — คนที่ใส่แบบไหนอยู่แล้วเลือกแบบนั้นไว้ให้ / ไม่มี = อกมาตรฐาน
                                 "chest_style": next((c["id"] for c in chest_overview(self.ws.w)
                                                      if owner_key(owner) in {owner_key(o) for o in c["owners"]}), "std")})
                else:
                    notes.append(f"{folder}: ต้องการหน้าอก แต่ในตู้ยังไม่มีชุดอก — เพิ่มโมเดลอกก่อนแล้วนำเข้าใหม่")
            elif doc.get("chest_text") not in (None, "", "-", "–") and doc.get("chest") is None:
                notes.append(f"{folder}: เรื่องอกตอบว่า «{doc['chest_text']}» — ไม่ได้ใส่อกให้ (ติ๊กเพิ่มเองได้)")

        new_cats = sorted({(p["kind"], p["cat_name"]) for p in plan
                           if not p.get("category") and p["kind"] in (KIND_SKIN, KIND_OVERLAY)}, key=lambda x: x[1])
        if aside:
            notes.insert(0, "แยกไว้ทำทีหลัง (มีไฟล์แอดออน ไม่นำเข้า): "
                         + ", ".join(f"{a['folder']} [{', '.join(a['files'])}]" for a in aside))
        return {"mode": "owners", "layout": "profiles", "items": plan, "notes": notes, "aside": aside,
                "owners": sorted({p["owner"] for p in plan}, key=natural),
                "new_categories": [{"kind": k, "name": n} for k, n in new_cats],
                "counts": {"models": sum(1 for f in files if is_type(f, "model") or is_type(f, "bbmodel")),
                           "images": sum(1 for f in files if is_type(f, "image"))}}

    @staticmethod
    def _looks_like_owner_tree(files):
        """มีโฟลเดอร์ที่ "มีรูปวางตรง ๆ + มีโฟลเดอร์ย่อยที่มีโมเดล" = โครงโฟลเดอร์ชื่อ Xbox"""
        by_dir = {}
        for f in files:
            by_dir.setdefault(f["rel"].rsplit("/", 1)[0] if "/" in f["rel"] else "", []).append(f)
        for d, fs in by_dir.items():
            if not d or not any(f["info"]["type"] == "image" for f in fs):
                continue
            if any(f["info"]["type"] == "model" and f["rel"].startswith(d + "/") and f["rel"].count("/") > d.count("/") + 1
                   for f in files):
                return True
        return False

    def bulk_analyze(self, items, mode=None):
        """items = [{"id": staged_id, "rel": "path/in/zip"}] -> แผนว่าจะเป็นชุดอะไรบ้าง

        กติกา (ตามที่ผู้ใช้กำหนด)
          - มีแต่รูป            -> ทุกรูปเป็นชุดสกินทั้งตัว ชื่อ 1,2,3,...
          - โฟลเดอร์ย่อยละโมเดล+รูป -> โฟลเดอร์ละ 1 ชุด (โมเดล + สกินของโมเดล)
          - มีแต่โมเดล (.geo.json) -> โมเดลละ 1 ชุด ใช้ลายตามชุดในตู้ + สกินผู้เล่น (@outfit)
            (25 ก.ย. เดิม @player — โมเดลอก/ตัวไม่เปลี่ยนตามตอนใส่ชุดในตู้)
          - โมเดลกับรูปปนกันในโฟลเดอร์เดียว -> จับคู่ตามชื่อไฟล์ (ranka.geo.json + ranka.png)
          - (25 ก.ย.) mode="owners" หรือโครงแบบโฟลเดอร์ชื่อ Xbox -> ชุดล็อกเฉพาะคน (ดู _owner_plan)
        """
        junk = ("__macosx", ".ds_store", "thumbs.db", "desktop.ini")
        files = []
        for it in items:
            info = self.inbox.get(it["id"])
            if not info:
                continue
            rel = it.get("rel") or info["name"]
            rel = rel.replace("\\", "/")
            if any(j in rel.lower() for j in junk):
                continue
            files.append({"id": it["id"], "rel": rel, "name": Path(rel).name, "info": info})

        def natural(s):
            return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

        # (25 ก.ย.) โฟลเดอร์ชื่อ Xbox / โฟลเดอร์ผู้เล่นที่มี .docx — ต้องดูก่อนตัดโฟลเดอร์ชั้นนอก (ชั้นนอกอาจเป็นชื่อ Xbox เอง)
        has_doc = any(f["info"]["type"] == "doc" for f in files)
        if mode == "owners" or (mode is None and (has_doc or self._looks_like_owner_tree(files))):
            if has_doc:
                return self._profile_plan(files, natural)
            return self._owner_plan(self._expand_bbmodels(files), natural)
        files = self._expand_bbmodels(files)
        # ตัดโฟลเดอร์ชั้นนอกที่ทุกไฟล์มีร่วมกัน (zip ของโฟลเดอร์)
        while files:
            firsts = {f["rel"].split("/")[0] for f in files if "/" in f["rel"]}
            if len(firsts) == 1 and all("/" in f["rel"] for f in files):
                for f in files:
                    f["rel"] = f["rel"].split("/", 1)[1]
            else:
                break
        models = [f for f in files if f["info"]["type"] == "model"]
        images = [f for f in files if f["info"]["type"] == "image"]

        plan = []
        if models and not images:
            mode = "models"
            for f in sorted(models, key=lambda x: natural(x["rel"])):
                plan.append({"name": Path(f["name"]).name.replace(".geo.json", "").replace(".json", ""),
                             "model": f["id"], "texture": None, "icon": None, "tex_mode": "outfit",
                             "src": f["rel"]})
        elif images and not models:
            std_geo = {}
            for i, f in enumerate(sorted(images, key=lambda x: natural(x["rel"])), start=1):
                plan.append(self._head_or_skin(f, str(i), std_geo))
            heads = [p for p in plan if p.get("std_head")]
            mode = "heads" if heads and len(heads) == len(plan) else "skins"
            if mode == "skins":
                self._route_heads(heads)
        else:
            mode = "model_folders"
            std_geo_folders = {}
            groups = {}
            for f in models + images:
                folder = f["rel"].rsplit("/", 1)[0] if "/" in f["rel"] else ""
                groups.setdefault(folder, []).append(f)
            for folder in sorted(groups, key=natural):
                g = groups[folder]
                g_models = [f for f in g if f["info"]["type"] == "model"]
                g_images = [f for f in g if f["info"]["type"] == "image"]
                if not g_models:
                    # โฟลเดอร์ที่มีแต่รูป: สกินเต็มตัว = ชุดสกินทั้งตัว / สกินหัวล้วน = หัวซ้อน (29 ก.ย.)
                    for f in sorted(g_images, key=lambda x: natural(x["rel"])):
                        it = self._head_or_skin(f, Path(f["name"]).stem, std_geo_folders)
                        if it.get("std_head"):
                            self._route_heads([it])
                        else:
                            it["skin_only"] = True
                        plan.append(it)
                    continue
                used = set()
                for m in sorted(g_models, key=lambda x: natural(x["rel"])):
                    stem = m["name"].replace(".geo.json", "").replace(".json", "").lower()
                    cands = [f for f in g_images if f["id"] not in used]
                    # จับคู่ตามชื่อก่อน ถ้าไม่มีก็เอารูปใหญ่สุดในโฟลเดอร์ (แบบโฟลเดอร์ละชุด)
                    same = [f for f in cands if Path(f["name"]).stem.lower() == stem]
                    pick = same[0] if same else None
                    if pick is None and len(g_models) == 1 and cands:
                        big = sorted(cands, key=lambda f: (f["info"].get("image_size") or [0, 0])[0]
                                     * (f["info"].get("image_size") or [0, 0])[1], reverse=True)
                        pick = big[0]
                    icon = None
                    if pick is not None:
                        used.add(pick["id"])
                        small = [f for f in cands if f["id"] != pick["id"]
                                 and max(f["info"].get("image_size") or [0, 0]) <= 256]
                        if small and len(g_models) == 1:
                            icon = small[0]["id"]
                            used.add(icon)
                    plan.append({"name": m["name"].replace(".geo.json", "").replace(".json", ""),
                                 "model": m["id"], "texture": pick["id"] if pick else None, "icon": icon,
                                 "tex_mode": "file" if pick else "outfit", "src": m["rel"]})
        return {"mode": mode, "items": plan, "counts": {"models": len(models), "images": len(images)}}

    def _head_or_skin(self, f, name, std_geo):
        """(29 ก.ย.) รูปเดี่ยวในการนำเข้าทีเดียว -> สกินเต็มตัว = ชุดเปลี่ยนลายทั้งตัว / สกินหัวล้วน = หัวซ้อนบนตัว

        เดิมทุกรูปกลายเป็นสกินทั้งตัว -> รูปที่มีแต่หัว (ตัว/แขน/ขาโปร่งใส) ถูกใช้เป็นลายของทั้งตัว
        ใส่แล้วตัวหาย เห็นแต่หัว (ผู้ใช้เจอใน Clothes) — ใช้กติกาเดียวกับ _profile_plan:
        หัวมาตรฐาน (หัว + หมวก + แผ่นปอยผมตามลาย) ไม่ซ่อนหัวจริง ซ้อนบนสกินผู้เล่น/สกินตู้ได้
        """
        import model_tools
        kind, hair = "full", (False, False)
        try:
            with Image.open(f["info"]["path"]) as im:
                kind = model_tools.classify_skin(im)
                if kind == "head":
                    hair = model_tools.jacket_hair(im)
        except Exception:
            kind = "full"
        if kind != "head":
            return {"name": name, "model": None, "texture": f["id"], "icon": None,
                    "tex_mode": "file", "src": f["rel"]}
        if hair not in std_geo:
            sid = model_tools.std_head_id(*hair)
            data = json.dumps(model_tools.std_head_geo(front=hair[0], back=hair[1]), ensure_ascii=False).encode("utf-8")
            std_geo[hair] = self.inbox.add_bytes(sid.split(".", 1)[-1] + ".geo.json", data, source="std_head")["id"]
        return {"name": Path(f["name"]).stem, "model": std_geo[hair], "texture": f["id"], "icon": None,
                "tex_mode": "file", "src": f["rel"], "std_head": True, "kind": KIND_OVERLAY}

    @staticmethod
    def _detect_arms(path):
        """รูปสกินเต็มตัว -> "slim" / "classic" (ไม่ใช่สกินเต็มตัว / อ่านไม่ได้ = None)"""
        import model_tools
        try:
            with Image.open(path) as im:
                if model_tools.classify_skin(im) != "full":
                    return None
                return model_tools.skin_arms(im)
        except Exception:
            return None

    def _route_heads(self, items):
        """หัวที่ปนมากับสกินเต็มตัว -> ส่งไปหมวดหัวที่มีอยู่ / ยังไม่มี = สร้างหมวด "Head" (แบบโมเดล 3D)"""
        if not items:
            return
        head = next((c for c in self.ws.w.categories if c["kind"] == KIND_OVERLAY and self._headlike(c)), None)
        for it in items:
            if head:
                it["category"] = head["id"]
            else:
                it["category"] = ""
                it["new_category"] = {"kind": KIND_OVERLAY, "name": "Head"}

    def bulk_commit(self, req):
        """เพิ่มชุดทั้งหมดในแผนทีเดียว แล้ว build ครั้งเดียว"""
        items = req.get("items") or []
        color = req.get("color") or ""
        bold = bool(req.get("bold"))
        log, added, failed = [], 0, []
        created = {}        # (25 ก.ย.) หมวดใหม่จากชื่อโฟลเดอร์ (kind, ชื่อ) -> id — สร้างครั้งเดียว
        prepared = {}       # (โมเดลใน inbox, เจ้าของ, ตัดหัว) -> โมเดลที่แปลงแล้ว (หลายลายใช้โมเดลเดียวกัน)
        staged_all = set()
        chest_added = []
        chest_removed = False       # assign_chest อาจลบชุดอกแบบอื่นที่ไม่เหลือใคร -> กวาดไฟล์ของมันหลัง build
        with self.lock:
            w = self.ws.w
            for it in items:
                name = (it.get("name") or "").strip()
                if not name:
                    continue
                if it.get("chest"):
                    # (25 ก.ย.) docx บอกว่าเอาอก -> ใส่ชื่อเข้าชุดอกที่มีอยู่ (ชุดเดียว หลายเจ้าของ)
                    #   ยังไม่มีชุดอก -> สร้างจากแม่แบบ (ลายตามชุดในตู้ + สกินผู้เล่น)
                    #   (4 ต.ค.) เลือกแบบอกได้ในตารางตรวจ (chest_style) — ทางเดียวกับปุ่ม «🫁 อก + ชื่อ Xbox» (assign_chest)
                    owners = clean_owners(it.get("owners"))
                    if not owners:
                        continue
                    try:
                        for m in self.assign_chest(w, it.get("chest_style") or "std", owners, log):
                            log.append(self.log_line("info", m))
                        chest_added += owners
                        chest_removed = True
                    except ValueError as err:
                        failed.append(f"อก ({', '.join(owners)}): {err}")
                    continue
                for key in ("model", "texture", "icon"):
                    if it.get(key):
                        staged_all.add(it[key])
                if it.get("model") and (it.get("head_only") or it.get("owners")) and not it.get("std_head"):
                    it = dict(it)
                    it["model"] = self._prepare_model(it, prepared, log)
                # ชุดที่มีหมวดใหม่ของตัวเอง (เช่นหัวที่ปนมากับสกินเต็มตัว) ห้ามตกไปหมวดที่เลือกไว้บนสุด
                cat_id = it.get("category") or ("" if it.get("new_category") else req.get("category"))
                nc = it.get("new_category")
                if (not cat_id or w.category(cat_id) is None) and nc and (nc.get("name") or "").strip():
                    kind = KIND_SKIN if nc.get("kind") == KIND_SKIN else KIND_OVERLAY
                    key = (kind, nc["name"].strip().lower())
                    if key not in created:
                        skin = next((c for c in w.categories if c["kind"] == KIND_SKIN), None)
                        if kind == KIND_SKIN and skin:
                            created[key] = skin["id"]            # หมวดสกินทั้งตัวมีได้หมวดเดียว
                        else:
                            cat = w.add_category(nc["name"].strip(), kind)
                            created[key] = cat["id"]
                            log.append(self.log_line("ok", f"สร้างหมวดใหม่ «{cat['name']}» "
                                                     f"({'สกินทั้งตัว' if kind == KIND_SKIN else 'โมเดล 3D'})"))
                    cat_id = created[key]
                tex_mode = it.get("tex_mode") or "file"
                texture = ({"outfit": True} if tex_mode == "outfit" else {"player": True} if tex_mode == "player"
                           else {"staged": it["texture"]} if it.get("texture") else None)
                sub = {
                    "category": cat_id,
                    "owners": it.get("owners") if it.get("owners") is not None else req.get("owners"),
                    "name": name, "color": color, "bold": bold,
                    "model": {"staged": it["model"]} if it.get("model") else None,
                    "texture": texture,
                    "icon": {"staged": it["icon"]} if it.get("icon") else None,
                    "force_skin": False,
                    "keep_staged": True,        # หลายชุดใช้ไฟล์เดียวกันได้ (หลายลาย) — ลบทีเดียวตอนจบ
                }
                try:
                    r = self.add_outfit(sub, build=False, log=log)
                    if r.get("ok"):
                        added += 1
                        self._after_add_hide(w, r, it)
                    else:
                        failed.append(f"{name}: {r.get('error') or r.get('needs')}")
                except Exception as err:
                    failed.append(f"{name}: {err}")
            if chest_added:
                log.append(self.log_line("ok", f"ใส่ชื่อเข้าชุดอก {len(chest_added)} คน: {', '.join(chest_added)}"))
            w.save()
            res = self.ws.build()
            if chest_removed and res.ok:
                removed = prune_unused_assets(self.ws.paths, w, dry_run=False, owned_only=True)
                if removed:
                    log.append(self.log_line("ok", f"ย้ายไฟล์ของชุดที่ไม่มีใครใช้แล้วไปถังขยะ {len(removed)} ไฟล์"))
            w.save()        # build จด owned_files ของไฟล์ที่มันสร้างเอง (โหมดคู่) - ต้องเซฟตาม
            log.extend(self._report(res))
            for sid in staged_all | set(prepared.values()):
                self.inbox.drop(sid)
        for f in failed:
            log.append(self.log_line("err", "ข้าม " + f))
        log.append(self.log_line("ok", f"นำเข้าทีเดียว: เพิ่ม {added} ชุด" + (f" (ข้าม {len(failed)})" if failed else "")))
        return {"ok": True, "added": added, "failed": failed, "chest": chest_added,
                "state": self.ws.state(), "log": log}

    def _prepare_model(self, it, prepared, log):
        """(25 ก.ย.) โมเดลของชุดที่ล็อกเฉพาะคน: ตั้ง geometry id ใหม่ตามเจ้าของ (กันชนกับ geometry.unknown ของคนอื่น)
        + ถ้าเป็นหัว: ตัดตัว/แขน/ขาทิ้งเหลือแค่หัว + เติมแผ่นปอยผมถ้าลายมีแต่โมเดลไม่มีที่วาด
        คืน id ไฟล์ใหม่ใน inbox (หลายลายของโมเดลเดียวที่ต้องการปอยผมเท่ากันใช้ไฟล์เดียวกัน)"""
        import model_tools
        from companion_mode import _geometry_blocks, load_json_tolerant
        owner = (clean_owners(it.get("owners")) or ["x"])[0]
        src = self.inbox.path(it["model"])
        info = self.inbox.get(it["model"]) or {}
        if not src or not src.exists():
            return it["model"]
        blocks = _geometry_blocks(load_json_tolerant(src))
        if not blocks:
            return it["model"]
        blk = model_tools.normalize_block(blocks[0])      # ไฟล์รุ่นเก่า (1.8/1.10) -> รูปแบบใหม่
        note = ""
        if it.get("head_only"):
            blk, note = model_tools.extract_head(blk)
        # (25 ก.ย.) ปอยผมวาดไว้ที่ชั้นนอกของตัวในรูป แต่โมเดลหัวไม่มีแผ่นรองรับ -> เติมให้
        #   ลายคนละรูปต้องการคนละแบบได้ -> ปอยผมอยู่ใน key แคชและต่อท้าย geometry id
        hair = (False, False)
        tex = self.inbox.path(it["texture"]) if it.get("texture") else None
        if it.get("head_only") and tex and tex.exists():
            try:
                with Image.open(tex) as im:
                    hair = model_tools.hair_needed(blk, im)
            except Exception:
                hair = (False, False)
        key = (it["model"], owner, bool(it.get("head_only")), hair)
        if key in prepared:
            return prepared[key]
        if any(hair):
            blk, hnote = model_tools.add_hair_planes(blk, *hair)
            note = " / ".join(x for x in (note, hnote) if x)
        stem = re.sub(r"(\.geo)?\.json$", "", info.get("name") or "model", flags=re.I)
        name = f"{slugify(owner, 'p')}_{slugify(stem, 'model')}"
        if any(hair):
            name += "_" + ("f" if hair[0] else "") + ("b" if hair[1] else "")
        desc = dict(blk.get("description", {}))
        desc["identifier"] = f"geometry.{name}"
        blk = dict(blk, description=desc)
        new = self.inbox.add_bytes(f"{name}.geo.json",
                                   json.dumps({"format_version": "1.16.0", "minecraft:geometry": [blk]},
                                              ensure_ascii=False).encode("utf-8"), source=info.get("source", ""))
        if note and it.get("head_only"):
            log.append(self.log_line("info", f"{it.get('name')}: {note}"))
        prepared[key] = new["id"]
        return new["id"]

    @staticmethod
    def _headlike(cat):
        text = (cat.get("id", "") + " " + strip_mc(cat.get("name", ""))).lower()
        return any(k in text for k in ("head", "hair", "หัว", "ผม"))

    def _head_only_file(self, src, log):
        """โมเดลที่ทำมาทั้งตัว (หัว/ตัว/แขน/ขาซ้อนกัน) ใส่หมวดหัว -> ไฟล์ใหม่ที่เหลือแค่หัว (ไม่มีอะไรให้ตัด = None)"""
        import model_tools
        from companion_mode import _geometry_blocks, load_json_tolerant
        try:
            data = load_json_tolerant(src)
            blocks = _geometry_blocks(data)
            if not blocks:
                return None
            blk, note = model_tools.extract_head(model_tools.normalize_block(blocks[0]))
        except Exception:
            return None
        if not ("ตัด" in note or "ย้าย" in note):
            return None
        new = self.inbox.add_bytes(Path(src).name.split("_", 1)[-1],
                                   json.dumps({"format_version": "1.16.0", "minecraft:geometry": [blk]},
                                              ensure_ascii=False).encode("utf-8"))
        log.append(self.log_line("info", f"หมวดหัว: {note}"))
        return Path(new["path"])

    def _create_chest(self, w, owners, log, style="std"):
        """สร้างหมวด "อก" + ชุดอกจากแม่แบบของแบบนั้น (CHEST_STYLES) ลายตามชุดในตู้ + สกินผู้เล่น
        หมวดอกที่มีอยู่แล้วใช้ร่วมกันทุกแบบ (เมนูในเกม: หมวดอก -> เลือกแบบที่ล็อกให้ตัวเอง)"""
        s = chest_style(style)
        if s is None or not s["file"].exists():
            return None, None
        cat = next((c for c in w.categories if c["kind"] == KIND_OVERLAY
                    and strip_mc(c["name"]).strip() in CHEST_CAT_NAMES), None)
        if cat is None:
            cat = w.add_category("อก", KIND_OVERLAY)
            log.append(self.log_line("ok", "สร้างหมวดใหม่ «อก» (โมเดล 3D)"))
        staged = self.inbox.add_path(s["file"], source=s["label"])
        r = self.add_outfit({"category": cat["id"], "name": s["name"], "owners": owners, "color": "", "bold": False,
                             "model": {"staged": staged["id"]}, "texture": {"outfit": True}}, build=False, log=log)
        if not r.get("ok"):
            return None, None
        return cat, next((o for o in cat["options"] if o["id"] == r["option"]), None)

    def _after_add_hide(self, w, r, it):
        """หัวมาตรฐาน (สกินหัว) = ซ้อนบนหัวจริง ไม่ซ่อน / โมเดลหัว = แทนหัวจริง (ซ่อนหัวผู้เล่น)"""
        if not (it.get("std_head") or it.get("head_only")):
            return
        cat = w.category(r.get("category") or "")
        opt = next((o for o in cat["options"] if o["id"] == r.get("option")), None) if cat else None
        entry = w.models.get(opt.get("model")) if opt and opt.get("model") else None
        if entry is not None:
            entry["hide"] = 0 if it.get("std_head") else ["head"]


# ── HTTP ─────────────────────────────────────────────────────────────────────

STUDIO: Studio | None = None


def thumbnail_png(path, size):
    with Image.open(path) as im:
        im = im.convert("RGBA")
        im.thumbnail((size, size), Image.LANCZOS if max(im.size) > size * 2 else Image.NEAREST)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue()


class Handler(BaseHTTPRequestHandler):
    server_version = "WardrobeStudio/1.0"

    def log_message(self, fmt, *args):      # เงียบ ไม่ต้องพ่นทุก request
        pass

    # -- ส่งคำตอบ ------------------------------------------------------------

    def send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_bytes(self, data, ctype, cache=False):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path, cache=False):
        path = Path(path)
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif path.suffix in (".html", ".css"):
            ctype += "; charset=utf-8"
        self.send_bytes(path.read_bytes(), ctype, cache)

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def read_json(self):
        body = self.read_body()
        return json.loads(body.decode("utf-8")) if body else {}

    # -- GET -----------------------------------------------------------------

    def do_GET(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if path in ("/", "/index.html"):
                return self.send_file(WEB_DIR / "index.html")
            if path.startswith("/static/"):
                return self.send_file(WEB_DIR / path[len("/static/"):], cache=False)
            if path.startswith("/vendor/"):
                return self.send_file(WEB_DIR / "vendor" / path[len("/vendor/"):], cache=True)
            if path == "/api/state":
                return self.send_json({"ok": True, "state": STUDIO.ws.state(),
                                       "com_mojang": str(find_com_mojang() or ""),
                                       "config": STUDIO.cfg, "root": str(ROOT_DIR)})
            if path == "/api/workspaces":
                return self.send_json({"ok": True, **STUDIO.workspaces()})
            if path.startswith("/api/staged/"):
                item = STUDIO.inbox.get(path.rsplit("/", 1)[-1])
                if not item:
                    return self.send_error(404)
                return self.send_file(item["path"])
            if path.startswith("/api/rp/"):
                rel = path[len("/api/rp/"):]
                target = (STUDIO.ws.paths.rp / rel).resolve()
                if STUDIO.ws.paths.rp.resolve() not in target.parents:
                    return self.send_error(403)
                return self.send_file(target)
            if path == "/api/thumb":
                p = Path(q.get("path", ""))
                if p.suffix.lower() not in IMAGE_EXT or not p.exists():
                    return self.send_error(404)
                return self.send_bytes(thumbnail_png(p, int(q.get("size", 96))), "image/png", cache=True)
            if path == "/api/library/scan":
                root = q.get("root") or (STUDIO.cfg.get("library_roots") or [str(ROOT_DIR)])[0]
                return self.send_json({"ok": True, "root": root, **scan_assets(root)})
            if path == "/api/merge/candidates":
                return self.send_json({"ok": True, **merge_candidates()})
            if path == "/api/vanilla":
                return self.send_json({"ok": True, "vanilla": vanilla_info()})
            if path == "/api/library/roots":
                return self.send_json({"ok": True, "roots": STUDIO.cfg.get("library_roots") or []})
            if path == "/api/file":
                p = Path(q.get("path", ""))
                if not p.exists():
                    return self.send_error(404)
                return self.send_file(p)
            self.send_error(404)
        except Exception as err:
            traceback.print_exc()
            self.send_json({"ok": False, "error": str(err)}, 500)

    # -- POST ----------------------------------------------------------------

    def do_POST(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            handler = ROUTES.get(path)
            if handler is None:
                return self.send_error(404)
            result = handler(self, q)
            if isinstance(result, (bytes, bytearray)):
                return self.send_bytes(bytes(result), "image/png")
            self.send_json(result)
        except ValueError as err:
            self.send_json({"ok": False, "error": str(err)})
        except Exception as err:
            traceback.print_exc()
            self.send_json({"ok": False, "error": f"{type(err).__name__}: {err}"}, 500)


# ── routes (POST) ────────────────────────────────────────────────────────────

def r_stage(h, q):
    """รับไฟล์ดิบ 1 ไฟล์ต่อ request  ?name=ชื่อไฟล์"""
    name = q.get("name") or "file"
    data = h.read_body()
    if not data:
        raise ValueError("ไฟล์ว่าง")
    info = STUDIO.inbox.add_bytes(name, data)
    if info.get("type") == "bbmodel":
        # หน้าเพิ่มชุด: ใช้ไฟล์ลูก (โมเดล + รูป) แทนตัว .bbmodel / นำเข้าทั้งโฟลเดอร์: ใช้ตัว .bbmodel (รู้ว่ารูปไหนเป็นของมัน)
        if info.get("bb_error"):
            raise ValueError(f"อ่าน .bbmodel ไม่ได้: {info['bb_error']}")
        bb = info["bb"]
        extra = [STUDIO.inbox.get(bb["model"])] + [STUDIO.inbox.get(t) for t in bb["textures"]]
        return {"ok": True, "item": info, "extra": extra, "warnings": bb.get("warnings", [])}
    return {"ok": True, "item": info}


def r_stage_zip(h, q):
    """รับไฟล์ zip แล้วแตกทุกไฟล์เข้า inbox (คืนรายการพร้อม path ใน zip)"""
    data = h.read_body()
    if not data:
        raise ValueError("ไฟล์ว่าง")
    items = []
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("ไม่ใช่ไฟล์ zip")
    for zi in z.infolist():
        if zi.is_dir() or zi.file_size == 0 or zi.file_size > 64 * 1024 * 1024:
            continue
        rel = zi.filename
        try:
            rel = zi.filename.encode("cp437").decode("utf-8") if not (zi.flag_bits & 0x800) else zi.filename
        except Exception:
            pass
        low = rel.lower()
        if not (low.endswith(".json") or Path(low).suffix in IMAGE_EXT):
            continue
        info = STUDIO.inbox.add_bytes(Path(rel).name, z.read(zi), source=f"zip:{rel}")
        items.append({"id": info["id"], "rel": rel})
    return {"ok": True, "items": items}


def r_bulk_analyze(h, q):
    req = h.read_json()
    return {"ok": True, **STUDIO.bulk_analyze(req.get("items") or [], req.get("mode"))}


def r_bulk_commit(h, q):
    return STUDIO.bulk_commit(h.read_json())


def r_classify(h, q):
    req = h.read_json()
    ids = req.get("ids") or []
    paths = []
    by_path = {}
    for sid in ids:
        p = STUDIO.inbox.path(sid)
        if p and p.exists():
            paths.append(p)
            by_path[str(p)] = sid
    pairs = classify_files(paths, prefer=req.get("prefer"),
                           texture_filled=bool(req.get("texture_filled")))
    out = [{"id": by_path[str(p)], "kind": kind, "item": STUDIO.inbox.get(by_path[str(p)])}
           for p, kind in pairs if str(p) in by_path]
    return {"ok": True, "assignments": out}


def r_library_use(h, q):
    """หยิบไฟล์จากคลังโฟลเดอร์อื่นมาเข้า inbox (ก๊อปมา ไม่แตะต้นทาง)"""
    req = h.read_json()
    p = Path(req.get("path", ""))
    if not p.exists() or not p.is_file():
        raise ValueError("หาไฟล์ไม่เจอ")
    info = STUDIO.inbox.add_path(p, source=str(p))
    return {"ok": True, "item": info}


def r_outfit_add(h, q):
    with STUDIO.lock:
        return STUDIO.add_outfit(h.read_json())


def r_outfit_delete(h, q):
    req = h.read_json()

    def fn(w, log):
        opt = w.remove_option(req["category"], req["option"])
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        return f"ลบชุด {strip_mc(opt['name'])} แล้ว"
    return STUDIO.mutate(fn, autoclean=True)


def r_outfit_rename(h, q):
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        opt = next((o for o in cat["options"] if o["id"] == req["option"]), None) if cat else None
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        new = (req.get("name") or "").strip()
        if not new:
            raise ValueError("ชื่อว่าง")
        opt["name"] = new
        return f"เปลี่ยนชื่อชุดเป็น «{strip_mc(new)}» แล้ว"
    return STUDIO.mutate(fn)


def r_outfit_move(h, q):
    req = h.read_json()

    def fn(w, log):
        if not w.move_option(req["category"], req["option"], int(req.get("delta", 0))):
            return ""
        return "สลับลำดับแล้ว"
    return STUDIO.mutate(fn)


def r_outfit_move_to(h, q):
    """(16 ต.ค.) ลากชุดไปวางหมวดอื่น / ตำแหน่งอื่น — ผู้ใช้: "อยากให้แต่ละอันจับลากเลื่อนไปหมวดหมู่อื่นได้"
    req: category, option, to_category, index (วางก่อนชุดลำดับนี้ / ไม่ใส่ = ท้ายหมวด)"""
    req = h.read_json()

    def fn(w, log):
        import chest_armor as ca
        src_id, dst_id = req["category"], req.get("to_category") or req["category"]
        src0 = w.category(src_id)
        opt0 = next((o for o in src0["options"] if o["id"] == req["option"]), None) if src0 else None
        if not opt0:
            raise ValueError("ไม่เจอชุดนี้")
        entry = w.models.get(opt0.get("model")) or {}
        was_chest = ca.is_chest_option(src0, opt0, entry)
        opt, src, dst, moved = w.move_option_to(src_id, req["option"], dst_id, req.get("index"))
        if not moved:
            return ""
        if src is dst:
            return f"ย้าย «{strip_mc(opt['name'])}» ไปลำดับที่ {dst['options'].index(opt) + 1} ในหมวด «{strip_mc(dst['name'])}»"
        # ย้ายหมวด = แค่จัดกลุ่ม ชุดยังเป็นชนิดเดิม: หมวดชื่อ «อก» ทำให้ทุกชุดข้างในเป็นอก (ใส่เกราะแล้วซ่อนอกจริง + เปลือกเกราะ)
        #   อกที่ลากออกจากหมวดอก -> จด "chest": true ไว้ที่ชุด (ยังเป็นอก) / ชุดอื่นที่ลากเข้าหมวดอก -> "armor": false (ไม่กลายเป็นอก)
        now_chest = ca.is_chest_option(dst, opt, entry)
        if was_chest and not now_chest:
            if opt.get("armor") is False:
                opt.pop("armor")
            opt["chest"] = True
            log.append(STUDIO.log_line("info", "  ชุดนี้เป็นอก — ย้ายหมวดแล้วยังทำงานแบบอกเหมือนเดิม"))
        elif now_chest and not was_chest:
            opt.pop("chest", None)
            opt["armor"] = False
            log.append(STUDIO.log_line("info", f"  หมวด «{strip_mc(dst['name'])}» เป็นหมวดอก — ชุดนี้ไม่ได้เป็นอก เลยไม่ทำเกราะครอบให้ (เหมือนตอนอยู่หมวดเดิม)"))
        log.append(STUDIO.log_line("info", "  ผู้เล่นที่ใส่ชุดในสองหมวดนี้อยู่ อาจต้องเลือกชุดใหม่ในเกม (ลำดับ/จำนวนชุดในหมวดเปลี่ยน)"))
        return (f"ย้าย «{strip_mc(opt['name'])}» จากหมวด «{strip_mc(src['name'])}» ไปหมวด «{strip_mc(dst['name'])}» "
                f"(ลำดับที่ {dst['options'].index(opt) + 1})")
    return STUDIO.mutate(fn)


def r_outfit_icon(h, q):
    """เปลี่ยนไอคอนของชุดที่มีอยู่แล้ว (จาก inbox หรือ png base64)"""
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        opt = next((o for o in cat["options"] if o["id"] == req["option"]), None) if cat else None
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        icon = req.get("icon") or {}
        if icon.get("staged"):
            src = STUDIO.inbox.path(icon["staged"])
            opt["icon"] = import_icon(STUDIO.ws.paths, src, opt["id"])
            w.own(opt["icon"] + ".png")
            STUDIO.inbox.drop(icon["staged"])
        elif icon.get("png"):
            raw = base64.b64decode(icon["png"].split(",")[-1])
            im = Image.open(io.BytesIO(raw)).convert("RGBA")
            im = im.crop(im.getbbox() or (0, 0, im.width, im.height))
            dst = STUDIO.ws.paths.rp / f"textures/ui/bunny/{opt['id']}.png"
            im.save(dst)
            opt["icon"] = f"textures/ui/bunny/{opt['id']}"
            w.own(opt["icon"] + ".png")
        else:
            raise ValueError("ไม่มีรูปไอคอน")
        return f"เปลี่ยนไอคอนของ {strip_mc(opt['name'])} แล้ว"
    return STUDIO.mutate(fn)


def r_outfit_texture(h, q):
    """สลับสกินของชุดที่มีอยู่: ใช้สกินผู้เล่น หรือกลับไปใช้ไฟล์ png ที่มีในแอดออน"""
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        opt = next((o for o in cat["options"] if o["id"] == req["option"]), None) if cat else None
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        if req.get("player") or req.get("outfit"):
            if cat["kind"] != KIND_OVERLAY:
                raise ValueError(f"«{PLAYER_SKIN_LABEL}» ใช้ได้เฉพาะหมวดแบบโมเดล 3D")
            opt["texture"] = PLAYER_OUTFIT if req.get("outfit") else PLAYER_SKIN
            label = PLAYER_OUTFIT_LABEL if req.get("outfit") else PLAYER_SKIN_LABEL
            return f"{strip_mc(opt['name'])} เปลี่ยนไปใช้{label}แล้ว"
        rp = req.get("rp") or ""
        if not STUDIO.ws.paths.exists_texture(rp):
            raise ValueError(f"หา texture ไม่เจอ: {rp}")
        if opt.get("model") and not w.texture_allowed(opt["model"], rp):
            raise ValueError(f"โมเดล {opt['model']} ถูกล็อกไม่ให้ใช้กับ {rp}")
        opt["texture"] = rp
        return f"{strip_mc(opt['name'])} เปลี่ยนไปใช้สกิน {rp} แล้ว"
    return STUDIO.mutate(fn)


def r_outfit_owners(h, q):
    """(25 ก.ย.) ล็อกชุดให้เฉพาะคน — owners = ["ชื่อ Xbox", ...] หรือข้อความคั่นด้วย , (ว่าง = ปลดล็อก)"""
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        opt = next((o for o in cat["options"] if o["id"] == req["option"]), None) if cat else None
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        owners = w.set_owners(cat["id"], opt["id"], req.get("owners"))
        if owners:
            return f"{strip_mc(opt['name'])}: 👤 ล็อกให้เฉพาะ {', '.join(owners)}"
        return f"{strip_mc(opt['name'])}: ปลดล็อกแล้ว (ทุกคนเห็น)"
    return STUDIO.mutate(fn)


def r_outfit_arms(h, q):
    """(29 ก.ย.) แขนของชุดสกินทั้งตัว — arms = "classic" / "slim" / "auto" (= ตามสกินผู้เล่น)"""
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        opt = next((o for o in cat["options"] if o["id"] == req["option"]), None) if cat else None
        if not opt:
            raise ValueError("ไม่เจอชุดนี้")
        if cat["kind"] != KIND_SKIN:
            raise ValueError("ตั้งแขนได้เฉพาะชุดในหมวดสกินทั้งตัว")
        if STUDIO.is_single():
            raise ValueError("แพ็ก Epic Fight ใช้โมเดลตัวของ Epic Fight (แขน 3 ช่องตายตัว) — ตั้งแขนได้เฉพาะตู้ธรรมดา (Clothes)")
        arms = w.set_arms(cat["id"], opt["id"], req.get("arms"))
        return f"{strip_mc(opt['name'])}: " + (ARMS_LABEL[arms] if arms else "แขนตามสกินของผู้เล่น")
    return STUDIO.mutate(fn)


def r_category_add(h, q):
    req = h.read_json()

    def fn(w, log):
        name = (req.get("name") or "").strip()
        if not name:
            raise ValueError("ใส่ชื่อหมวดก่อนนะคะ")
        kind = KIND_SKIN if req.get("kind") == KIND_SKIN else KIND_OVERLAY
        if kind == KIND_SKIN and any(c["kind"] == KIND_SKIN for c in w.categories):
            raise ValueError("หมวดแบบ «เปลี่ยนสกินตัวผู้เล่น» มีได้หมวดเดียวค่ะ")
        slot = req.get("slot") if req.get("slot") in SLOT_IDS else None
        cat = w.add_category(name, kind, slot)
        return f"สร้างหมวดใหม่ «{strip_mc(name)}» ({SLOT_LABEL[cat['slot']]})"
    return STUDIO.mutate(fn)


def r_category_rename(h, q):
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        if not cat:
            raise ValueError("ไม่เจอหมวด")
        new = (req.get("name") or "").strip()
        if not new:
            raise ValueError("ชื่อว่าง")
        cat["name"] = new
        return f"เปลี่ยนชื่อหมวดเป็น «{strip_mc(new)}» แล้ว"
    return STUDIO.mutate(fn)


def r_category_delete(h, q):
    req = h.read_json()

    def fn(w, log):
        cat = w.remove_category(req["category"])
        if not cat:
            raise ValueError("ไม่เจอหมวด")
        return f"ลบหมวด {strip_mc(cat['name'])} แล้ว ({len(cat['options'])} ชุด)"
    return STUDIO.mutate(fn, autoclean=True)


def r_category_kind(h, q):
    req = h.read_json()

    def fn(w, log):
        cat = w.set_category_kind(req["category"], req.get("kind"))
        kind = "โมเดล (ชิ้นส่วน 3D)" if cat["kind"] == KIND_OVERLAY else "เปลี่ยนลายทั้งตัว"
        return f"เปลี่ยนหมวด {strip_mc(cat['name'])} เป็นแบบ «{kind}» แล้ว"
    return STUDIO.mutate(fn)


def r_category_slot(h, q):
    req = h.read_json()

    def fn(w, log):
        cat = w.category(req["category"])
        if not cat or req.get("slot") not in SLOT_IDS:
            raise ValueError("ข้อมูลไม่ถูกต้อง")
        cat["slot"] = req["slot"]
        return f"ย้ายหมวด {strip_mc(cat['name'])} ไปช่อง {SLOT_LABEL[cat['slot']]}"
    return STUDIO.mutate(fn)


def r_binding(h, q):
    req = h.read_json()

    def fn(w, log):
        geo = req.get("geometry")
        if geo not in w.models:
            raise ValueError("ไม่เจอโมเดลนี้ในทะเบียน")
        entry = w.models[geo]
        entry["textures"] = list(req.get("textures") or [])
        entry["locked"] = bool(req.get("locked"))
        state = "ล็อก" if entry["locked"] else "ไม่ล็อก"
        return f"บันทึกคู่ของ {geo} ({state}, {len(entry['textures'])} texture)"
    return STUDIO.mutate(fn)


# ── (3 ต.ค.) ชิ้นของโมเดลเชื่อมกับส่วนไหนของตัว ─────────────────────────────────

def attach_info(ws, geometry):
    """ชิ้นของโมเดล + ส่วนที่เชื่อม (อัตโนมัติ / ที่เลือกไว้) ตามโครงของโหมดที่แอดออนนี้ใช้ — ไม่เขียนไฟล์"""
    entry = ws.w.models.get(geometry)
    if not entry:
        raise ValueError(f"ไม่เจอโมเดล {geometry} ในทะเบียน")
    proto, mode = companion_mode.current_proto(ws.paths, ws.w)
    applies = proto is not None
    if proto is None:
        from wardrobe_core import VANILLA_PROTO
        proto = VANILLA_PROTO                       # โหมดแทรก: โชว์ได้ แต่ build ไม่ได้ใช้
    data = companion_mode.load_json_tolerant(ws.paths.rp / entry["file"])
    blk = next((b for b in companion_mode._geometry_blocks(data)
                if b.get("description", {}).get("identifier") == geometry), None)
    if blk is None:
        raise ValueError(f"ไม่เจอ {geometry} ใน RP/{entry['file']}")
    plan = companion_mode.attach_plan(blk, proto, entry.get("attach"))
    rig = plan["rig"]
    whole = entry.get("attach_part") or ""
    bones = {str(k).lower(): v for k, v in (entry.get("attach_bones") or {}).items()}
    pieces = []
    for p in plan["pieces"]:
        mine = bones.get(p["name"].lower()) or ""
        final = mine or whole or p["auto"]
        pieces.append({"name": p["name"], "cubes": p["cubes"], "center": p["center"], "binding": p["binding"],
                       "auto": p["auto"], "auto_label": rig.label(p["auto"]), "why": p["why"],
                       "choice": mine, "final_label": rig.label(final), "bone": rig.bone_for(final) or ""})
    return {"geometry": geometry, "mode": mode, "applies": applies, "attach_part": whole,
            "parts": [{"id": k, "label": rig.label(k), "bone": rig.bone_for(k) or ""} for k, _ in companion_mode.PARTS],
            "pieces": pieces}


def attach_summary(ws, geometry, limit=8):
    """บรรทัด log สั้น ๆ: ชิ้นไหนเชื่อมส่วนไหน (ใช้หลังเพิ่มชุด)"""
    try:
        info = attach_info(ws, geometry)
    except Exception:
        return []
    if not info["applies"]:
        return []
    out = [f"🔗 {p['name']} → {p['final_label']}"
           + ("" if p["choice"] or info["attach_part"] else f" ({p['why']})") for p in info["pieces"][:limit]]
    if len(info["pieces"]) > limit:
        out.append(f"… อีก {len(info['pieces']) - limit} ชิ้น")
    return out


def r_model_pieces(h, q):
    req = h.read_json()
    with STUDIO.lock:
        return {"ok": True, **attach_info(STUDIO.ws, req.get("geometry"))}


def r_model_attach(h, q):
    """part = ทั้งชิ้น ("" = อัตโนมัติ) / bones = {ชื่อชิ้น: ส่วน} ("" = ตามทั้งชิ้น)"""
    req = h.read_json()

    def fn(w, log):
        geo = req.get("geometry")
        w.set_attach(geo, req.get("part") or "", req.get("bones") if "bones" in req else None)
        for line in attach_summary(STUDIO.ws, geo, limit=20):
            log.append(STUDIO.log_line("info", line))
        e = w.models[geo]
        what = companion_mode.PART_LABEL.get(e.get("attach_part"), "อัตโนมัติ")
        n = len(e.get("attach_bones") or {})
        return f"🔗 {geo}: ทั้งชิ้น = {what}" + (f" · เลือกเองอีก {n} ชิ้น" if n else "")
    return STUDIO.mutate(fn)


def r_chest_assign(h, q):
    """(4 ต.ค.) 🫁 เลือกแบบอก + ชื่อ Xbox ของคนที่ใส่ — style = id ใน CHEST_STYLES / owners = ["ชื่อ", ...] หรือข้อความคั่นด้วย ,
    exclusive (ค่าเริ่ม true) = เอาชื่อออกจากอกแบบอื่น / autoclean: ชุดอกแบบอื่นที่ไม่เหลือใครถูกลบ -> ไฟล์ของมันไปถังขยะ"""
    req = h.read_json()

    def fn(w, log):
        msgs = STUDIO.assign_chest(w, req.get("style"), req.get("owners"), log, exclusive=req.get("exclusive", True) is not False)
        for m in msgs[:-1]:
            log.append(STUDIO.log_line("info", m))
        return msgs[-1] if msgs else ""
    return STUDIO.mutate(fn, autoclean=True)


def r_build(h, q):
    with STUDIO.lock:
        res = STUDIO.ws.build()
        STUDIO.ws.w.save()
        log = [STUDIO.log_line("ok", "เขียน " + f) for f in res.written] + STUDIO._report(res)
        STUDIO.after_build(res, log)
        return {"ok": res.ok, "state": STUDIO.ws.state(), "log": log}


# ── โลกทดสอบ / เข้าเกม ─────────────────────────────────────────────────────

def r_game_status(h, q):
    return {"ok": True, "game": STUDIO.game_status()}


def r_game_config(h, q):
    req = h.read_json()
    g = STUDIO.game()
    for key in ("world_template", "map_dir"):
        if req.get(key):
            g[key] = str(Path(req[key]))
    for key in ("auto_inject", "bump_version", "close_minecraft"):
        if key in req:
            g[key] = bool(req[key])
    if "extra_addons" in req and isinstance(req["extra_addons"], list):
        g["extra_addons"] = [str(Path(x)) for x in req["extra_addons"] if str(x).strip()]
    save_config(STUDIO.cfg)
    return {"ok": True, "game": STUDIO.game_status()}


def r_game_auto(h, q):
    req = h.read_json()
    g = STUDIO.game()
    g["auto_inject"] = bool(req.get("on", not g.get("auto_inject")))
    save_config(STUDIO.cfg)
    log = [STUDIO.log_line("ok", "อัตโนมัติ: " + ("เปิด — build เสร็จจะยัดเข้าโลก + export ให้เอง" if g["auto_inject"] else "ปิด"))]
    if g["auto_inject"]:
        with STUDIO.lock:
            ok, _ = STUDIO.game_prepare(log)
    return {"ok": True, "game": STUDIO.game_status(), "log": log}


def r_game_inject(h, q):
    log = []
    with STUDIO.lock:
        ok, out = STUDIO.game_prepare(log)
    return {"ok": ok, "path": str(out) if out else None, "game": STUDIO.game_status(), "log": log}


def r_game_enter(h, q):
    req = h.read_json()
    log = []
    with STUDIO.lock:
        ok, out = STUDIO.game_prepare(log)
        if not ok:
            return {"ok": False, "error": "ยังเข้าเกมไม่ได้ — แก้ข้อผิดพลาดก่อน", "log": log}
        try:
            close = req.get("close")
            if close is None:
                close = STUDIO.game().get("close_minecraft", True)
            if close and game_launch.minecraft_running():
                log.append(STUDIO.log_line("info", "[PLAY] Minecraft เปิดอยู่ — กำลังปิด"))
                game_launch.close_minecraft(log=lambda m: log.append(STUDIO.log_line("info", m)))
                time.sleep(0.6)
            game_launch.open_mcworld(out, log=lambda m: log.append(STUDIO.log_line("ok", m)))
        except Exception as err:
            log.append(STUDIO.log_line("err", f"เปิดเกมไม่ได้: {err}"))
            return {"ok": False, "error": str(err), "log": log}
    return {"ok": True, "path": str(out), "game": STUDIO.game_status(), "log": log}


def r_epicfight_sync(h, q):
    """ดึงโปรเจกต์ Epic Fight ต้นฉบับลงมิเรอร์ใน Auto Clothes (ต้นฉบับไม่ถูกแตะ)"""
    log = []
    with STUDIO.lock:
        src = STUDIO.epicfight_source()
        if not src:
            return {"ok": False, "error": "ยังไม่ได้เปิดโหมดคู่ Epic Fight (แท็บ «ใช้ร่วมกับแอดออนอื่น»)",
                    "epicfight": STUDIO.epicfight_status()}
        try:
            info = epicfight_link.sync(src, log=lambda m: log.append(STUDIO.log_line("ok", m)))
        except Exception as err:
            log.append(STUDIO.log_line("err", f"มิเรอร์ไม่สำเร็จ: {err}"))
            return {"ok": False, "error": str(err), "log": log}
    return {"ok": True, "info": info, "epicfight": STUDIO.epicfight_status(),
            "game": STUDIO.game_status(), "log": log}


def r_game_pack(h, q):
    """แพ็คเป็น .mcaddon อย่างเดียว (ไม่ยุ่งกับโลก) -> <โฟลเดอร์แม่>/<ชื่อแอดออน>.mcaddon"""
    with STUDIO.lock:
        res = STUDIO.ws.build()
        if not res.ok:
            return {"ok": False, "error": "ยังแพ็คไม่ได้ - แก้ข้อผิดพลาดก่อน", "log": STUDIO._report(res)}
        out = STUDIO.ws.addon_dir.parent / f"{STUDIO.ws.addon_dir.name}.mcaddon"
        lk = []   # (8 ต.ค.) สุ่ม UUID + ล็อกโค้ด (addon_lock) — แสดงในบันทึก
        export_mcaddon(STUDIO.ws.addon_dir, out, log=lk.append)
    return {"ok": True, "path": str(out),
            "log": [STUDIO.log_line("info", m.strip()) for m in lk] + [STUDIO.log_line("ok", f"แพ็คแล้ว: {out}")]}


def r_check(h, q):
    res = STUDIO.ws.validate()
    return {"ok": True, "errors": res.errors, "warnings": res.warnings,
            "log": STUDIO._report(res, verb="ตรวจสอบ")}


def r_prune(h, q):
    req = h.read_json()
    with STUDIO.lock:
        confirm = bool(req.get("confirm"))
        removed = prune_unused_assets(STUDIO.ws.paths, STUDIO.ws.w, dry_run=not confirm)
        if not confirm:
            forgot = forget_missing_owned(STUDIO.ws.w, STUDIO.ws.paths)
            if forgot:
                STUDIO.ws.w.save()
            return {"ok": True, "removed": removed, "forgot": forgot,
                    "workspace": str(STUDIO.ws.addon_dir)}
        STUDIO.ws.w.save()
        log = [STUDIO.log_line("ok", f"ลบไฟล์ที่ไม่ได้ใช้ {len(removed)} ไฟล์ ใน {STUDIO.ws.addon_dir.name}")]
        log += [STUDIO.log_line("info", "  ลบ RP/" + r) for r in removed]
        res = STUDIO.ws.build()          # สร้างไฟล์ใหม่ให้ตรงกับของที่เหลือ
        STUDIO.ws.w.save()
        log += STUDIO._report(res)
        return {"ok": True, "removed": removed, "state": STUDIO.ws.state(), "log": log}


def r_export(h, q):
    req = h.read_json()
    with STUDIO.lock:
        res = STUDIO.ws.build()
        if not res.ok:
            return {"ok": False, "error": "ยังส่งออกไม่ได้ - แก้ข้อผิดพลาดก่อน", "log": STUDIO._report(res)}
        out = Path(req.get("path") or (STUDIO.ws.addon_dir.parent / f"{STUDIO.ws.addon_dir.name}.mcaddon"))
        lk = []   # (8 ต.ค.) สุ่ม UUID + ล็อกโค้ด (addon_lock) — แสดงในบันทึก
        export_mcaddon(STUDIO.ws.addon_dir, out, log=lk.append)
        return {"ok": True, "path": str(out),
                "log": [STUDIO.log_line("info", m.strip()) for m in lk] + [STUDIO.log_line("ok", f"ส่งออกแล้ว: {out}")]}


def r_install(h, q):
    req = h.read_json()
    com = find_com_mojang()
    if com is None:
        raise ValueError("ไม่เจอโฟลเดอร์ com.mojang ของ Minecraft - ใช้ส่งออก .mcaddon แทนได้")
    targets = [str(t) for _s, t in install_targets(STUDIO.ws.addon_dir, com)]
    if not req.get("confirm"):
        return {"ok": True, "targets": targets, "needs": "confirm"}
    with STUDIO.lock:
        res = STUDIO.ws.build()
        if not res.ok:
            return {"ok": False, "error": "ยังติดตั้งไม่ได้ - แก้ข้อผิดพลาดก่อน", "log": STUDIO._report(res)}
        done = install_to_game(STUDIO.ws.addon_dir, com)
    return {"ok": True, "targets": done, "log": [STUDIO.log_line("ok", f"ติดตั้ง → {d}") for d in done]}


def merge_candidates():
    """แอดออน/แพ็คทั้งหมดที่หาเจอ พร้อมบอกว่าแตะไฟล์ player ไหม"""
    seen, out = set(), []

    def add(path, name, source):
        key = str(Path(path).resolve()).lower()
        if key in seen:
            return
        seen.add(key)
        info = inspect_player_files(path)
        out.append({
            "path": str(Path(path).resolve()), "name": name, "source": source,
            "rp_entity": bool(info["rp_entity"]), "bp_player": bool(info["bp_player"]),
            "uses_slots": info["uses_slots"], "touches_player": info["touches_player"],
        })

    cur = str(STUDIO.ws.addon_dir.resolve()).lower()
    for a in scan_addons(STUDIO.cfg.get("roots") or []):
        if a["path"].lower() != cur:
            add(a["path"], a["name"], "โฟลเดอร์แอดออน")
    com = find_com_mojang()
    if com:
        for sub in ("development_resource_packs", "resource_packs",
                    "development_behavior_packs", "behavior_packs"):
            d = com / sub
            if not d.exists():
                continue
            for pack in sorted(d.iterdir()):
                if pack.is_dir() and (pack / "manifest.json").exists():
                    if pack.name.startswith(STUDIO.ws.addon_dir.name + "_"):
                        continue          # ตัวเราเองที่ติดตั้งไว้
                    add(pack, pack.name, f"ในเกม ({sub})")
    # แพ็คที่ฝังอยู่ในโลก (เฉพาะที่แตะผู้เล่น) - โลกที่เล่นล่าสุดก่อน
    # โลกที่มีตู้เสื้อผ้าของเราอยู่ด้วย = แอดออนที่ใช้คู่กันจริง ๆ -> แนะนำให้ติ๊ก
    my_uuids = set()
    for pack in ("BP", "RP"):
        try:
            my_uuids.add(jload(STUDIO.ws.addon_dir / pack / "manifest.json")["header"]["uuid"])
        except Exception:
            pass
    suggested = set()
    try:
        worlds_with_me = set()
        packs = scan_world_packs()
        for wp in packs:
            try:
                if jload(wp["path"] / "manifest.json")["header"]["uuid"] in my_uuids:
                    worlds_with_me.add(str(wp["world_dir"]))
            except Exception:
                pass
        for wp in packs:
            try:
                head = jload(wp["path"] / "manifest.json").get("header", {})
            except Exception:
                head = {}
            if head.get("uuid") in my_uuids or wp["path"].name.startswith(STUDIO.ws.addon_dir.name + "_"):
                continue
            info = inspect_player_files(wp["path"])
            if not info["touches_player"]:
                continue
            same_world = str(wp["world_dir"]) in worlds_with_me
            pname = head.get("name", wp["path"].name)
            src = (f"★ โลกเดียวกับตู้เสื้อผ้า «{wp['world']}» ({wp['stamp']})" if same_world
                   else f"โลก «{wp['world']}» ({wp['stamp']})")
            add(wp["path"], f"{pname}  [{wp['path'].name}]", src)
            if same_world:
                suggested.add(str(Path(wp["path"]).resolve()))
    except Exception as err:
        out.append({"path": "", "name": f"สแกนโลกไม่ได้: {err}", "source": "", "rp_entity": False,
                    "bp_player": False, "uses_slots": [], "touches_player": False})
    selected = [str(Path(e["path"] if isinstance(e, dict) else e).resolve())
                for e in STUDIO.ws.w.merge_with]
    for c in out:
        c["selected"] = c["path"] in selected
        c["suggested"] = c["path"] in suggested and not selected
    out.sort(key=lambda c: (not c["touches_player"], not c["source"].startswith("★"),
                            c["source"], c["name"].lower()))
    return {"list": out, "selected": selected}


def r_merge(h, q):
    req = h.read_json()
    paths = [str(Path(p)) for p in (req.get("paths") or []) if str(p).strip()]

    def fn(w, log):
        w.data["merge_with"] = paths
        return f"ตั้งค่ารวมกับแอดออนอื่น {len(paths)} รายการ"
    return STUDIO.mutate(fn)


def r_companion(h, q):
    """เปิด/ปิดโหมดคู่ Epic Fight (แพ็กแยก ไม่มีไฟล์ผู้เล่น) — เปิด = ชี้โฟลเดอร์ EpicFight ที่มี wardrobe_protocol.json"""
    req = h.read_json()
    ef = req.get("epicfight")
    if ef:
        ef = str(Path(ef).expanduser().resolve())
        if not (Path(ef) / "wardrobe_protocol.json").exists():
            return {"ok": False, "error": f"ไม่เจอ wardrobe_protocol.json ใน {ef} — รัน python tools/build_wardrobe_host.py ในโปรเจกต์ Epic Fight ก่อน"}

    def fn(w, log):
        if ef:
            w.data["companion"] = {"epicfight": ef}
            return f"เปิดโหมดคู่ Epic Fight: {ef}"
        w.data.pop("companion", None)
        return "ปิดโหมดคู่ Epic Fight (กลับเป็นแพ็กปกติ)"
    return STUDIO.mutate(fn)


def r_vanilla_sync(h, q):
    with STUDIO.lock:
        lines = []
        ver = sync_vanilla(log=lambda m: lines.append(STUDIO.log_line("info", m)))
        if not ver:
            return {"ok": False, "error": "ดึงไฟล์ vanilla ไม่ได้ (ไม่เจอเกม และดาวน์โหลดไม่สำเร็จ)", "log": lines}
        lines.append(STUDIO.log_line("ok", f"ไฟล์ฐาน vanilla พร้อม (เกม {ver})"))
        res = STUDIO.ws.build()
        lines.extend(STUDIO._report(res))
        return {"ok": True, "version": ver, "vanilla": vanilla_info(), "state": STUDIO.ws.state(), "log": lines}


def r_workspace(h, q):
    req = h.read_json()
    return STUDIO.switch_workspace(req.get("path", ""), create=bool(req.get("create")))


def r_workspace_new(h, q):
    req = h.read_json()
    return STUDIO.new_workspace(req.get("parent") or str(ROOT_DIR), req.get("name") or "")


def r_config(h, q):
    req = h.read_json()
    for key in ("roots", "library_roots"):
        if key in req and isinstance(req[key], list):
            STUDIO.cfg[key] = [str(Path(p)) for p in req[key] if str(p).strip()]
    save_config(STUDIO.cfg)
    return {"ok": True, "config": STUDIO.cfg}


def r_open(h, q):
    req = h.read_json()
    p = Path(req.get("path") or STUDIO.ws.addon_dir)
    if not p.exists():
        raise ValueError("ไม่มีโฟลเดอร์/ไฟล์นี้")
    try:
        os.startfile(str(p))   # noqa: S606
    except Exception as err:
        raise ValueError(f"เปิดไม่ได้: {err}")
    return {"ok": True}


def r_render(h, q):
    return STUDIO.render_png(h.read_json())


def r_shutdown(h, q):
    """ปิดเซิร์ฟเวอร์จากหน้าเว็บ (สำหรับตอนเปิดแบบไม่มีหน้าต่างคอนโซล)"""
    threading.Timer(0.4, lambda: os._exit(0)).start()
    return {"ok": True}


def r_reload(h, q):
    with STUDIO.lock:
        STUDIO.ws.reload()
    return {"ok": True, "state": STUDIO.ws.state(),
            "log": [STUDIO.log_line("info", "โหลดข้อมูลจากไฟล์ใหม่แล้ว")]}


ROUTES = {
    "/api/stage": r_stage,
    "/api/stage_zip": r_stage_zip,
    "/api/bulk/analyze": r_bulk_analyze,
    "/api/bulk/commit": r_bulk_commit,
    "/api/classify": r_classify,
    "/api/library/use": r_library_use,
    "/api/outfit/add": r_outfit_add,
    "/api/outfit/delete": r_outfit_delete,
    "/api/outfit/rename": r_outfit_rename,
    "/api/outfit/move": r_outfit_move,
    "/api/outfit/move_to": r_outfit_move_to,
    "/api/outfit/icon": r_outfit_icon,
    "/api/outfit/texture": r_outfit_texture,
    "/api/outfit/owners": r_outfit_owners,
    "/api/outfit/arms": r_outfit_arms,
    "/api/category/add": r_category_add,
    "/api/category/rename": r_category_rename,
    "/api/category/delete": r_category_delete,
    "/api/category/slot": r_category_slot,
    "/api/category/kind": r_category_kind,
    "/api/binding": r_binding,
    "/api/model/pieces": r_model_pieces,
    "/api/model/attach": r_model_attach,
    "/api/chest/assign": r_chest_assign,
    "/api/build": r_build,
    "/api/check": r_check,
    "/api/prune": r_prune,
    "/api/export": r_export,
    "/api/install": r_install,
    "/api/workspace": r_workspace,
    "/api/merge": r_merge,
    "/api/companion": r_companion,
    "/api/game/status": r_game_status,
    "/api/game/config": r_game_config,
    "/api/game/auto": r_game_auto,
    "/api/game/inject": r_game_inject,
    "/api/game/enter": r_game_enter,
    "/api/game/pack": r_game_pack,
    "/api/epicfight/sync": r_epicfight_sync,
    "/api/vanilla/sync": r_vanilla_sync,
    "/api/workspace/new": r_workspace_new,
    "/api/config": r_config,
    "/api/open": r_open,
    "/api/render": r_render,
    "/api/reload": r_reload,
    "/api/shutdown": r_shutdown,
}


# ── main ─────────────────────────────────────────────────────────────────────

def free_port(start):
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def main():
    global STUDIO
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--addon", default=None)
    args = ap.parse_args()

    STUDIO = Studio(args.addon)
    port = free_port(args.port or int(STUDIO.cfg.get("port") or 8765))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Wardrobe Studio (web)  →  {url}")
    print(f"แอดออน: {STUDIO.ws.addon_dir}")
    print("กด Ctrl+C เพื่อปิด")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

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
    AddonPaths, BuildResult, Builder, KIND_MODE, KIND_OVERLAY, KIND_SKIN, MODE_ARMS,
    arms_category_data, SLOT_IDS, SLOT_LABEL,
    WardrobeData, classify_files, data_path_for, default_data, export_mcaddon,
    find_com_mojang, import_icon, import_model, import_texture, install_targets,
    install_to_game, is_addon_dir, jdump, jload, new_addon_uuids, prune_unused_assets,
    read_geometry_ids, scan_addons, scan_assets, slugify, strip_mc, unique_slug,
    IMAGE_EXT, image_size, PLAYER_SKIN, PLAYER_SKIN_LABEL,
    inspect_player_files, sync_vanilla, vanilla_info, scan_world_packs,
    PLAYER_OUTFIT, PLAYER_OUTFIT_LABEL,
)
import host_mode  # noqa: E402
import wardrobe_attach as wattach  # noqa: E402
import wardrobe_play as wplay  # noqa: E402
import zipfile  # noqa: E402,F811

DEFAULT_CONFIG = {
    "roots": [str(ROOT_DIR)],                       # ที่หาโฟลเดอร์แอดออนให้เลือก
    "library_roots": [str(ROOT_DIR)],               # ที่หาโมเดล/รูปมาใช้ (อ่านอย่างเดียว)
    "last_workspace": "",
    "port": 8765,
    "injector": "",                                 # auto_addon_injector.py (ว่าง = ให้หาเอง)
    "auto_play": True,                              # กดปุ่มเขียวแล้วเข้าเกมเลย
    "close_mc": False,                              # ปิด Minecraft ก่อนเข้าโลกใหม่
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


# ── workspace = แอดออนที่กำลังแก้อยู่ ────────────────────────────────────────

class Workspace:
    def __init__(self, addon_dir):
        self.addon_dir = Path(addon_dir).resolve()
        self.paths = AddonPaths(self.addon_dir)
        self.data_file = data_path_for(self.addon_dir)
        fresh = not self.data_file.exists()
        self.w = WardrobeData.load(self.data_file)
        self.import_summary = None
        if fresh:
            # เปิดครั้งแรก: ถ้าแอดออนมีระบบผู้เล่นของตัวเอง (เช่น Epic Fight) เข้าโหมดแทรก
            # แล้วดึงตู้เสื้อผ้าเดิมของเขามาเป็นข้อมูลเริ่มต้น
            info = host_mode.detect_host(self.addon_dir)
            if info:
                self.w.data["host"] = {"enabled": True, "reasons": info["reasons"]}
                self.import_summary = host_mode.import_host_wardrobe(self.addon_dir, self.w)
                self.w.save()
        # โมเดลที่ยังไม่รู้ว่าเกาะกระดูกไหน - อ่านจากไฟล์มาเติมให้ (ไม่เปิด «แทนที่» ให้เอง)
        if wattach.fill_missing_attach(self.paths, self.w):
            self.w.save()

    def reload(self):
        self.w = WardrobeData.load(self.data_file)

    def build(self, quiet=False):
        return Builder(self.addon_dir, self.w).build()

    def validate(self):
        res = BuildResult()
        Builder(self.addon_dir, self.w).validate(res)
        return res

    def arms_state(self):
        """สถานะโหมดแขนเล็ก/แขนใหญ่ + โมเดลไหนมีรุ่นแขนเล็กแล้วบ้าง"""
        cat = next((c for c in self.w.categories
                    if c.get("kind") == KIND_MODE and c.get("mode") == MODE_ARMS), None)
        models = {}
        for geo, entry in (self.w.models or {}).items():
            info = {"slim": bool(entry.get("slim")),
                    "slim_file": (entry.get("slim") or {}).get("file", ""),
                    "auto": bool((entry.get("slim") or {}).get("auto"))}
            try:
                path = self.paths.rp / entry.get("file", "")
                info["has_arms"] = path.exists() and wattach.has_arms(
                    wattach.bones_of(wattach.geo_block(wattach.load_geo(path), geo)))
            except Exception:
                info["has_arms"] = False
            models[geo] = info
        return {"enabled": bool(cat), "category": cat["id"] if cat else "",
                "slot": cat["slot"] if cat else "", "models": models}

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
            "used_textures": {k: len(v) for k, v in self.w.used_textures().items()},
            "used_models": {k: len(v) for k, v in self.w.used_models().items()},
            "parts": wattach.PARTS,
            "roles": wattach.ROLES,
            "arms": self.arms_state(),
            "no_hide_parts": sorted(wattach.NO_HIDE_PARTS),
            "attach": {g: wattach.model_info(self.paths, self.w, g) for g in (self.w.models or {})},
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
        start = addon_dir or self.cfg.get("last_workspace") or (ROOT_DIR / "Clothes")
        if not is_addon_dir(start):
            start = ROOT_DIR / "Clothes"
        self.ws = Workspace(start)
        self._remember(self.ws.addon_dir)

    def _remember(self, addon_dir):
        self.cfg["last_workspace"] = str(addon_dir)
        save_config(self.cfg)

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
        if not any(a["path"].lower() == cur.lower() for a in found):
            found.insert(0, {"path": cur, "name": self.ws.addon_dir.name,
                             "has_data": self.ws.data_file.exists(), "root": ""})
        return {"current": cur, "list": found, "roots": roots}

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
        cat = w.category(req.get("category"))
        if cat is None:
            raise ValueError("ยังไม่ได้เลือกหมวด")
        if cat.get("kind") == KIND_MODE:
            raise ValueError(f"หมวด «{strip_mc(cat['name'])}» เป็นหมวดโหมด (ตัวเลือกอย่างเดียว) เพิ่มชุดเข้าไม่ได้")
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
        oid = unique_slug(slugify(name, cat["id"]), w.option_ids())

        geometry = None
        if model:
            if model.get("geometry") and model["geometry"] in w.models:
                geometry = model["geometry"]
            elif model.get("staged"):
                src = self.inbox.path(model["staged"])
                if not src or not src.exists():
                    raise ValueError("ไฟล์โมเดลที่วางไว้หายไป ลองวางใหม่อีกครั้ง")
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
            # โมเดลบอกเองไหมว่าเกาะกระดูกไหน - ถ้าไม่บอก ต้องให้ผู้ใช้เลือกส่วนของร่างกาย
            found = wattach.autodetect_new_model(ws.paths, w, geometry) if geometry else None
            if found:
                log.append(self.log_line("info", found + " — เปิด/ปิด «แทนที่ส่วนนั้น» ได้ที่แท็บ «โมเดล & สกิน»"))
            elif geometry and not (w.models.get(geometry) or {}).get("attach"):
                log.append(self.log_line("warn",
                                         f"{geometry}: ไฟล์โมเดลไม่ได้บอกว่าเกาะกระดูกไหน "
                                         "— ไปเลือกส่วนของร่างกายให้ที่แท็บ «โมเดล & สกิน»"))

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

        w.add_option(cat["id"], display, tex, geometry, icon_rp, option_id=oid)
        w.save()
        log.append(self.log_line("ok", f"เพิ่ม «{name}» เข้าหมวด {strip_mc(cat['name'])} แล้ว"))
        for key in ("model", "texture", "icon"):
            obj = req.get(key) or {}
            if obj.get("staged"):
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
        log += [self.log_line("info", "› " + n) for n in getattr(res, "notes", [])]
        log += [self.log_line("warn", "! " + wv) for wv in res.warnings]
        if res.errors:
            log.append(self.log_line("err", f"{verb}ไม่ผ่าน ({len(res.errors)} ข้อ)"))
        else:
            log.append(self.log_line("ok", f"{verb}เรียบร้อย - {res.summary()}"))
        return log

    # -- แก้ไขทั่วไป: ทำแล้ว save + build + ส่ง state กลับ ----------------------

    def mutate(self, fn, verb="บันทึก"):
        with self.lock:
            log = []
            msg = fn(self.ws.w, log)
            self.ws.w.save()
            if msg:
                log.append(self.log_line("ok", msg))
            res = self.ws.build()
            log.extend(self._report(res))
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

    def bulk_analyze(self, items):
        """items = [{"id": staged_id, "rel": "path/in/zip"}] -> แผนว่าจะเป็นชุดอะไรบ้าง

        กติกา (ตามที่ผู้ใช้กำหนด)
          - มีแต่รูป            -> ทุกรูปเป็นชุดสกินทั้งตัว ชื่อ 1,2,3,...
          - โฟลเดอร์ย่อยละโมเดล+รูป -> โฟลเดอร์ละ 1 ชุด (โมเดล + สกินของโมเดล)
          - มีแต่โมเดล (.geo.json) -> โมเดลละ 1 ชุด ใช้สกินของผู้เล่นในเกม
          - โมเดลกับรูปปนกันในโฟลเดอร์เดียว -> จับคู่ตามชื่อไฟล์ (ranka.geo.json + ranka.png)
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

        def natural(s):
            return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

        plan = []
        if models and not images:
            mode = "models"
            for f in sorted(models, key=lambda x: natural(x["rel"])):
                plan.append({"name": Path(f["name"]).name.replace(".geo.json", "").replace(".json", ""),
                             "model": f["id"], "texture": None, "icon": None, "tex_mode": "player",
                             "src": f["rel"]})
        elif images and not models:
            mode = "skins"
            for i, f in enumerate(sorted(images, key=lambda x: natural(x["rel"])), start=1):
                plan.append({"name": str(i), "model": None, "texture": f["id"], "icon": None,
                             "tex_mode": "file", "src": f["rel"]})
        else:
            mode = "model_folders"
            groups = {}
            for f in models + images:
                folder = f["rel"].rsplit("/", 1)[0] if "/" in f["rel"] else ""
                groups.setdefault(folder, []).append(f)
            for folder in sorted(groups, key=natural):
                g = groups[folder]
                g_models = [f for f in g if f["info"]["type"] == "model"]
                g_images = [f for f in g if f["info"]["type"] == "image"]
                if not g_models:
                    # โฟลเดอร์ที่มีแต่รูป: ถือเป็นชุดสกินทั้งตัว
                    for i, f in enumerate(sorted(g_images, key=lambda x: natural(x["rel"])), start=1):
                        plan.append({"name": Path(f["name"]).stem, "model": None, "texture": f["id"],
                                     "icon": None, "tex_mode": "file", "src": f["rel"], "skin_only": True})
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
                                 "tex_mode": "file" if pick else "player", "src": m["rel"]})
        return {"mode": mode, "items": plan, "counts": {"models": len(models), "images": len(images)}}

    def bulk_commit(self, req):
        """เพิ่มชุดทั้งหมดในแผนทีเดียว แล้ว build ครั้งเดียว"""
        items = req.get("items") or []
        color = req.get("color") or ""
        bold = bool(req.get("bold"))
        log, added, failed = [], 0, []
        with self.lock:
            for it in items:
                name = (it.get("name") or "").strip()
                if not name:
                    continue
                tex_mode = it.get("tex_mode") or "file"
                texture = ({"outfit": True} if tex_mode == "outfit" else {"player": True} if tex_mode == "player"
                           else {"staged": it["texture"]} if it.get("texture") else None)
                sub = {
                    "category": it.get("category") or req.get("category"),
                    "name": name, "color": color, "bold": bold,
                    "model": {"staged": it["model"]} if it.get("model") else None,
                    "texture": texture,
                    "icon": {"staged": it["icon"]} if it.get("icon") else None,
                    "force_skin": False,
                }
                try:
                    r = self.add_outfit(sub, build=False, log=log)
                    if r.get("ok"):
                        added += 1
                    else:
                        failed.append(f"{name}: {r.get('error') or r.get('needs')}")
                except Exception as err:
                    failed.append(f"{name}: {err}")
            res = self.ws.build()
            log.extend(self._report(res))
        for f in failed:
            log.append(self.log_line("err", "ข้าม " + f))
        log.append(self.log_line("ok", f"นำเข้าทีเดียว: เพิ่ม {added} ชุด" + (f" (ข้าม {len(failed)})" if failed else "")))
        return {"ok": True, "added": added, "failed": failed, "state": self.ws.state(), "log": log}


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
    return {"ok": True, **STUDIO.bulk_analyze(h.read_json().get("items") or [])}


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
    return STUDIO.mutate(fn)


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
    return STUDIO.mutate(fn)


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


def r_attach(h, q):
    """ผูกโมเดลกับส่วนของร่างกาย + เลือกว่าจะซ่อนส่วนเดิมไหม"""
    req = h.read_json()
    geo = req.get("geometry")

    def fn(w, log):
        if geo not in w.models:
            raise ValueError("ไม่เจอโมเดลนี้ในทะเบียน")
        role = req.get("role")
        if role is None:                       # หน้าเว็บรุ่นเก่ายังส่ง replace: true/false
            role = "main" if req.get("replace") else "accessory"
        return wattach.apply_attach(STUDIO.ws.paths, w, geo, req.get("attach") or "", role)
    return STUDIO.mutate(fn)


def r_uuid(h, q):
    """สุ่ม UUID ใหม่ให้แพ็ค (+ บวกเวอร์ชันให้ถ้าขอ) - เกมจะมองว่าเป็นแพ็คคนละตัวกับของเดิม"""
    req = h.read_json()
    with STUDIO.lock:
        addon = STUDIO.ws.addon_dir
        info = {}
        for pack in ("BP", "RP"):
            mp = addon / pack / "manifest.json"
            if not mp.exists():
                raise ValueError(f"ไม่เจอ {pack}/manifest.json ในแอดออนนี้")
            info[pack] = {"uuid": jload(mp).get("header", {}).get("uuid", ""),
                          "version": jload(mp).get("header", {}).get("version", [])}
        if not req.get("confirm"):
            return {"ok": True, "needs": "confirm", "before": info}
        bp_uuid, rp_uuid = new_addon_uuids(addon)
        log = [STUDIO.log_line("ok", f"สุ่ม UUID ใหม่แล้ว - BP {bp_uuid}"),
               STUDIO.log_line("ok", f"                    RP {rp_uuid}")]
        bumped = []
        if req.get("bump_version"):
            for pack in ("BP", "RP"):
                mp = addon / pack / "manifest.json"
                m = jload(mp)
                ver = m.get("header", {}).get("version")
                if isinstance(ver, list) and len(ver) == 3 and all(isinstance(x, int) for x in ver):
                    ver[2] += 1
                    m["header"]["version"] = ver
                    for mod in m.get("modules", []):
                        if mod.get("version") == info[pack]["version"]:
                            mod["version"] = list(ver)
                    jdump(mp, m)
                    bumped.append(f"{pack} {'.'.join(str(x) for x in ver)}")
            if bumped:
                log.append(STUDIO.log_line("ok", "บวกเวอร์ชันเป็น " + ", ".join(bumped)))
        return {"ok": True, "bp": bp_uuid, "rp": rp_uuid, "bumped": bumped,
                "state": STUDIO.ws.state(), "log": log}


def r_host_off(h, q):
    """ถอนตู้เสื้อผ้าออกจากแอดออน host (เลิกใช้โหมดแทรก)"""
    req = h.read_json()
    with STUDIO.lock:
        ws = STUDIO.ws
        if not ws.w.host:
            return {"ok": False, "error": "แอดออนนี้ไม่ได้อยู่ในโหมดแทรกอยู่แล้ว"}
        if not req.get("confirm"):
            return {"ok": True, "needs": "confirm", "addon": str(ws.addon_dir)}
        done = host_mode.uninstall_host(ws.addon_dir, ws.w)
        log = [STUDIO.log_line("ok", d) if not d.startswith("⚠") else STUDIO.log_line("warn", d)
               for d in done]
        # โฟลเดอร์นี้ไม่ใช่ตู้เสื้อผ้าแล้ว - ย้าย workspace ไปตัวอื่น
        target = None
        for a in scan_addons(STUDIO.cfg.get("roots") or []):
            p = Path(a["path"])
            if p != ws.addon_dir and data_path_for(p).exists():
                target = p
                break
        if target is None:
            target = ROOT_DIR / "Clothes"
        out = STUDIO.switch_workspace(target)
        out["log"] = log + out.get("log", [])
        out["done"] = done
        return out


def r_arms(h, q):
    """เปิด/ปิดโหมดแขนเล็ก-แขนใหญ่ (เพิ่ม/เอาหมวดโหมดออก)"""
    req = h.read_json()

    def fn(w, log):
        cats = w.data["categories"]
        cur = next((c for c in cats if c.get("kind") == KIND_MODE and c.get("mode") == MODE_ARMS), None)
        if req.get("enabled"):
            if cur:
                return "โหมดแขนเปิดอยู่แล้ว"
            cat = arms_category_data(unique_slug("arms", {c["id"] for c in cats}))
            cat["slot"] = w.free_slot() or SLOT_IDS[-1]
            cats.append(cat)
            return (f"เปิดโหมดแขนแล้ว (ช่อง {SLOT_LABEL[cat['slot']]}) - "
                    "ผู้เล่นเลือกแขนใหญ่/แขนเล็กได้ในเมนูตู้เสื้อผ้า")
        if not cur:
            return "โหมดแขนปิดอยู่แล้ว"
        cats.remove(cur)
        return "ปิดโหมดแขนแล้ว - โมเดลจะใช้รุ่นแขนใหญ่อย่างเดียว"
    return STUDIO.mutate(fn)


def r_slim(h, q):
    """สร้าง/ลบโมเดลรุ่นแขนเล็กของโมเดลตัวหนึ่ง"""
    req = h.read_json()
    geo = req.get("geometry")

    def fn(w, log):
        if geo not in w.models:
            raise ValueError("ไม่เจอโมเดลนี้ในทะเบียน")
        if not req.get("enabled"):
            return ("ลบรุ่นแขนเล็กแล้ว" if wattach.drop_slim(STUDIO.ws.paths, w, geo)
                    else "โมเดลนี้ไม่มีรุ่นแขนเล็กอยู่แล้ว")
        res = wattach.make_slim(STUDIO.ws.paths, w, geo)
        w.own(res["file"])
        return (f"สร้างรุ่นแขนเล็ก → RP/{res['file']}  ({res['geometry']})  "
                f"แก้กระดูก {', '.join(res['bones'])}")
    return STUDIO.mutate(fn)


def r_build(h, q):
    with STUDIO.lock:
        res = STUDIO.ws.build()
        log = [STUDIO.log_line("ok", "เขียน " + f) for f in res.written] + STUDIO._report(res)
        return {"ok": res.ok, "state": STUDIO.ws.state(), "log": log,
                "written": list(res.written), "errors": list(res.errors),
                "warnings": list(res.warnings), "notes": list(getattr(res, "notes", [])),
                "summary": res.summary()}


def r_check(h, q):
    res = STUDIO.ws.validate()
    return {"ok": True, "errors": res.errors, "warnings": res.warnings,
            "log": STUDIO._report(res, verb="ตรวจสอบ")}


def r_prune(h, q):
    req = h.read_json()
    with STUDIO.lock:
        removed = prune_unused_assets(STUDIO.ws.paths, STUDIO.ws.w, dry_run=not req.get("confirm"))
        if req.get("confirm"):
            STUDIO.ws.w.save()
            log = [STUDIO.log_line("ok", f"ลบไฟล์ที่ไม่ได้ใช้ {len(removed)} ไฟล์")]
            return {"ok": True, "removed": removed, "state": STUDIO.ws.state(), "log": log}
        return {"ok": True, "removed": removed}


def r_export(h, q):
    req = h.read_json()
    with STUDIO.lock:
        res = STUDIO.ws.build()
        if not res.ok:
            return {"ok": False, "error": "ยังส่งออกไม่ได้ - แก้ข้อผิดพลาดก่อน", "log": STUDIO._report(res)}
        out = Path(req.get("path") or (STUDIO.ws.addon_dir.parent / f"{STUDIO.ws.addon_dir.name}.mcaddon"))
        export_mcaddon(STUDIO.ws.addon_dir, out)
        return {"ok": True, "path": str(out), "log": [STUDIO.log_line("ok", f"ส่งออกแล้ว: {out}")]}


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
    # รายการที่เคยติ๊กไว้แต่โฟลเดอร์หายไปแล้ว - ต้องโชว์ ไม่งั้นผู้ใช้ติ๊กออกไม่ได้
    # (เดิมหายไปจากรายการเลย แล้วขึ้นเตือน "ไม่เจอโฟลเดอร์" ทุกครั้งที่ build ตลอดไป)
    known = {c["path"] for c in out}
    for raw in STUDIO.ws.w.merge_with:
        path = Path(raw["path"] if isinstance(raw, dict) else raw)
        key = str(path.resolve())
        if key in known or not str(path).strip():
            continue
        out.insert(0, {"path": key, "name": path.name or key, "source": "⚠ หาโฟลเดอร์ไม่เจอ",
                       "rp_entity": False, "bp_player": False, "uses_slots": [],
                       "touches_player": True, "selected": True, "suggested": False,
                       "missing": True})
    for c in out:
        c.setdefault("missing", False)
    out.sort(key=lambda c: (not c.get("missing"), not c["touches_player"],
                            not c["source"].startswith("★"), c["source"], c["name"].lower()))
    return {"list": out, "selected": selected}


def r_merge(h, q):
    req = h.read_json()
    paths = [str(Path(p)) for p in (req.get("paths") or []) if str(p).strip()]

    def fn(w, log):
        w.data["merge_with"] = paths
        return f"ตั้งค่ารวมกับแอดออนอื่น {len(paths)} รายการ"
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
    if "injector" in req:
        STUDIO.cfg["injector"] = str(req["injector"] or "").strip()
    for key in ("auto_play", "close_mc"):
        if key in req:
            STUDIO.cfg[key] = bool(req[key])
    save_config(STUDIO.cfg)
    return {"ok": True, "config": STUDIO.cfg, "injector": _injector_state()}


# ── เข้าเกม: แพ็ค .mcaddon -> ยัดเข้าโลก -> เปิดเกม ──────────────────────────

def _injector_state():
    """สถานะตัว Auto Addon Injector ที่จะใช้ (หาให้เองถ้ายังไม่ได้ตั้ง)"""
    found = wplay.find_injector(STUDIO.cfg, ROOT_DIR)
    info = wplay.injector_info(found) if found else {"ok": False, "error": "หา auto_addon_injector.py ไม่เจอ"}
    info["configured"] = bool(STUDIO.cfg.get("injector"))
    info["auto_play"] = bool(STUDIO.cfg.get("auto_play", True))
    info["close_mc"] = bool(STUDIO.cfg.get("close_mc", False))
    return info


def r_injector(h, q):
    return {"ok": True, "injector": _injector_state()}


def r_play(h, q):
    """แพ็คตู้เสื้อผ้าเป็น .mcaddon -> ยัดเข้าโลกของ injector -> เปิดเกม"""
    req = h.read_json()
    with STUDIO.lock:
        log = []
        res = STUDIO.ws.build()
        log.extend([STUDIO.log_line("ok", "เขียน " + f) for f in res.written])
        log.extend(STUDIO._report(res))
        if not res.ok:
            return {"ok": False, "state": STUDIO.ws.state(), "log": log,
                    "errors": list(res.errors), "step": "build",
                    "error": "สร้างไฟล์แอดออนไม่ผ่าน - แก้ข้อผิดพลาดก่อนถึงจะเข้าเกมได้"}
        found = STUDIO.cfg.get("injector") or wplay.find_injector(STUDIO.cfg, ROOT_DIR)
        info = wplay.injector_info(found) if found else None
        if not info or not info.get("ok"):
            return {"ok": False, "state": STUDIO.ws.state(), "log": log, "step": "injector",
                    "error": (info or {}).get("error") or
                             "หา auto_addon_injector.py ไม่เจอ - ตั้ง path เองได้ที่แท็บ «สร้าง / ส่งออก»"}
        out = wplay.pack_and_play(
            STUDIO.ws.addon_dir, info["path"],
            play=req.get("play", True), close_mc=req.get("close_mc", STUDIO.cfg.get("close_mc")),
            log=lambda kind, msg: log.append(STUDIO.log_line(kind, msg)))
        out.pop("log", None)
        if not out.get("ok"):
            log.append(STUDIO.log_line("err", out.get("error", "?")))
        return {**out, "state": STUDIO.ws.state(), "log": log, "step": "play",
                "injector": info, "summary": res.summary(),
                "written": list(res.written), "notes": list(getattr(res, "notes", [])),
                "warnings": list(res.warnings)}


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


def r_ping(h, q):
    """หน้าเว็บส่งมาบอกว่า 'ยังเปิดอยู่นะ' ทุก ๆ ไม่กี่วินาที - ดู WATCHDOG"""
    LIFE["last_ping"] = time.time()
    LIFE["closing"] = False
    LIFE["seen_client"] = True
    return {"ok": True}


def r_bye(h, q):
    """หน้าเว็บกำลังจะปิด/รีเฟรช - เริ่มนับถอยหลังสั้น ๆ (ถ้ารีเฟรช ping ใหม่จะมายกเลิกให้)"""
    LIFE["closing"] = time.time()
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
    "/api/outfit/icon": r_outfit_icon,
    "/api/outfit/texture": r_outfit_texture,
    "/api/category/add": r_category_add,
    "/api/category/rename": r_category_rename,
    "/api/category/delete": r_category_delete,
    "/api/category/slot": r_category_slot,
    "/api/category/kind": r_category_kind,
    "/api/binding": r_binding,
    "/api/attach": r_attach,
    "/api/arms": r_arms,
    "/api/host/off": r_host_off,
    "/api/slim": r_slim,
    "/api/uuid": r_uuid,
    "/api/build": r_build,
    "/api/check": r_check,
    "/api/prune": r_prune,
    "/api/export": r_export,
    "/api/install": r_install,
    "/api/workspace": r_workspace,
    "/api/merge": r_merge,
    "/api/vanilla/sync": r_vanilla_sync,
    "/api/workspace/new": r_workspace_new,
    "/api/config": r_config,
    "/api/injector": r_injector,
    "/api/play": r_play,
    "/api/open": r_open,
    "/api/render": r_render,
    "/api/reload": r_reload,
    "/api/ping": r_ping,
    "/api/bye": r_bye,
    "/api/shutdown": r_shutdown,
}


# ── watchdog: ปิดเซิร์ฟเวอร์เองเมื่อไม่มีหน้าเว็บเปิดอยู่แล้ว ──────────────────
#
# เดิม: ปิดแท็บเบราว์เซอร์ไปเฉย ๆ = python ค้างอยู่เบื้องหลังตลอด (ต้องไปฆ่าใน Task Manager)
# ตอนนี้: หน้าเว็บส่ง /api/ping ทุก 3 วิ ถ้าเงียบเกิน IDLE_TIMEOUT = ไม่มีใครใช้แล้ว -> ปิดตัวเอง
#  - กดรีเฟรช / เปิดหลายแท็บ ไม่โดนปิด เพราะ ping ตัวถัดไปมาต่อทัน
#  - ปิดแท็บ -> เบราว์เซอร์ส่ง /api/bye ให้ (sendBeacon) ปิดเร็วขึ้นเหลือ CLOSE_GRACE

IDLE_TIMEOUT = 25.0        # ไม่มี ping นานเท่านี้ = ปิด
CLOSE_GRACE = 6.0          # หลังได้ /api/bye รออีกเท่านี้ (เผื่อเป็นการรีเฟรช)
START_GRACE = 90.0         # ช่วงแรกหลังเปิด ยังไม่มีใครเข้ามาก็รอไว้ก่อน

LIFE = {"last_ping": 0.0, "closing": False, "seen_client": False, "watch": True}


def watchdog(server):
    started = time.time()
    while True:
        time.sleep(2.0)
        if not LIFE["watch"]:
            continue
        now = time.time()
        if not LIFE["seen_client"]:
            if now - started > START_GRACE:
                print("ไม่มีหน้าเว็บเปิดเลยใน 90 วินาที - ปิดเซิร์ฟเวอร์")
                break
            continue
        if LIFE["closing"] and now - LIFE["closing"] > CLOSE_GRACE:
            print("ปิดหน้าเว็บแล้ว - ปิดเซิร์ฟเวอร์")
            break
        if now - LIFE["last_ping"] > IDLE_TIMEOUT:
            print("ไม่มีหน้าเว็บเปิดอยู่แล้ว - ปิดเซิร์ฟเวอร์")
            break
    try:
        threading.Thread(target=server.shutdown, daemon=True).start()
    except Exception:
        pass
    threading.Timer(3.0, lambda: os._exit(0)).start()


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
    ap.add_argument("--keep-alive", action="store_true",
                    help="ไม่ต้องปิดตัวเองตอนไม่มีหน้าเว็บเปิด (ใช้ตอนสั่งจากสคริปต์)")
    args = ap.parse_args()

    STUDIO = Studio(args.addon)
    port = free_port(args.port or int(STUDIO.cfg.get("port") or 8765))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Wardrobe Studio (web)  →  {url}")
    print(f"แอดออน: {STUDIO.ws.addon_dir}")
    print("กด Ctrl+C เพื่อปิด (ปิดแท็บเบราว์เซอร์ก็ปิดเองเหมือนกัน)")
    LIFE["watch"] = not args.keep_alive
    LIFE["last_ping"] = time.time()
    threading.Thread(target=watchdog, args=(server,), daemon=True).start()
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

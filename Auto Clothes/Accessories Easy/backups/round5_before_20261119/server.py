"""
server.py — เว็บของ AddonWeb  (รัน: python app/server.py  หรือดับเบิลคลิก START.bat)
================================================================
  [1] ตัวเฝ้าไฟล์ (watcher)  เช็กโฟลเดอร์โมเดลทุก ๆ 2 วินาที มีไฟล์ใหม่/แก้ไฟล์ -> สร้างแอดออนใหม่ให้เอง
  [2] API ที่หน้าเว็บเรียกใช้  (/api/...)
  [3] ส่งไฟล์หน้าเว็บ (app/web)
  [4] เริ่มโปรแกรม: หาพอร์ตว่าง, เปิดเบราว์เซอร์
เปิดให้เข้าได้เฉพาะเครื่องนี้ (127.0.0.1) คนอื่นในเน็ตเข้าไม่ได้
"""
import base64
import json
import mimetypes
import os
import re
import zipfile
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True                    # ไม่สร้าง __pycache__ (ไฟล์ขยะ)
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ── หลายตู้ (projects.py): ตัวคุมเปิดโปรแกรมจริงเป็นโปรเซสลูก — ลูกปิดด้วยรหัส 3 = "สลับตู้" -> เปิดใหม่ให้ทันที
#    (ทุกไฟล์อ่านที่อยู่ตู้ตอนเริ่มโปรแกรม จึงต้องเริ่มใหม่) · เว็บสาธารณะ/ตั้ง ADDONWEB_ROOT เอง = ไม่ใช้ระบบนี้
_MULTI = os.environ.get("ADDONWEB_SANDBOX") != "1" and not os.environ.get("ADDONWEB_ROOT")
if __name__ == "__main__" and _MULTI and "--child" not in sys.argv:
    _args = [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:], "--child"]
    while True:
        try:
            _rc = subprocess.call(_args)
        except KeyboardInterrupt:
            sys.exit(0)
        if _rc != 3:
            sys.exit(_rc)
        if "--no-browser" not in _args:            # เปิดใหม่หลังสลับตู้: หน้าเว็บเดิมรีโหลดเอง ไม่ต้องเปิดแท็บใหม่
            _args.insert(-1, "--no-browser")
if _MULTI:
    import projects                               # noqa: E402
    _r = projects.active_root()
    if _r != projects.HOME:
        os.environ["ADDONWEB_ROOT"] = str(_r)

import backup                                     # noqa: E402
import builder                                    # noqa: E402
import chestfit                                   # noqa: E402
import gametest                                   # noqa: E402
import items as items_mod                         # noqa: E402
import maintenance                                # noqa: E402
import settings                                   # noqa: E402
import skinfix                                    # noqa: E402
import wardrobe                                   # noqa: E402
from common import (APP, CONFIG_FILE, DATA, MODELS_DIRNAME, RECENT_LOG, ROOT, SANDBOX, load_config, log, models_dir,  # noqa: E402
                    output_dir, png_size, safe_name, write_bytes)
from items import EFFECTS, KINDS, NAME_COLORS, TOP_FOLDERS, WEAPON_FOLDERS  # noqa: E402

WEB = APP / "web"
STATUS = {"building": False, "last_change": 0.0, "watch_error": None}
MAX_UPLOAD = 40 * 1024 * 1024


# ─────────────────────────────────────────────────────────────
# [1] watcher
# ─────────────────────────────────────────────────────────────
def _signature(conf):
    sig = backup.folder_signature(models_dir(conf))
    try:
        sig += f"|cfg{CONFIG_FILE.stat().st_mtime_ns}"
    except OSError:
        pass
    return sig


def run_build(reason):
    STATUS["building"] = True
    try:
        return builder.build(reason)
    finally:
        STATUS["sig"] = _signature(load_config())     # รวมไฟล์ *.item.json ที่เพิ่งสร้าง -> ไม่ build ซ้ำ
        STATUS["building"] = False
        STATUS["last_change"] = time.time()


def watcher():
    pending = None
    while True:
        try:
            conf = load_config()
            time.sleep(conf["watch_seconds"])
            sig = _signature(conf)
            if not conf["auto_build"]:
                STATUS["sig"] = sig
                continue
            if sig != STATUS.get("sig"):
                # รอให้ไฟล์เขียนเสร็จก่อน (ลายนิ้วมือต้องเหมือนเดิม 2 รอบติด)
                if pending != sig:
                    pending = sig
                    continue
                log.info("พบไฟล์เปลี่ยน -> สร้างแอดออนใหม่อัตโนมัติ")
                run_build("auto")
                pending = None
            STATUS["watch_error"] = None
        except Exception as e:                  # watcher ห้ามตาย
            STATUS["watch_error"] = str(e)
            log.exception("watcher error")
            time.sleep(5)


# ─────────────────────────────────────────────────────────────
# [2] API
# ─────────────────────────────────────────────────────────────
def _light(r):
    return {k: v for k, v in r.items() if k not in ("files", "preview", "script", "render_controller")}


def _wlight(r):
    return {k: v for k, v in r.items() if k not in ("files", "preview", "render", "anims", "_arr_regions",
                                                    "glow_preview")}


# ─────────────────────────────────────────────────────────────
# ตู้เสื้อผ้า
# ─────────────────────────────────────────────────────────────
def _wd_result(iid):
    r = builder.LAST.get("wardrobe", {}).get(iid)
    if not r:
        raise LookupError("ไม่พบชุดนี้ในตู้เสื้อผ้า (ลองกดสร้างแอดออนใหม่)")
    return r


def _wd_item(iid):
    found, _ = wardrobe.scan(models_dir(load_config()))
    for it in found:
        if it.id == iid:
            return it
    raise LookupError("ไม่พบชุดนี้ในตู้เสื้อผ้า")


def api_wd_item(q):
    r = _wd_result(q.get("id", ""))
    out = _wlight(r)
    out["preview"] = r.get("preview")
    return out


def post_wd_save(body):
    """บันทึกค่าของชุด (ชื่อ / ตา / ฟิสิกส์ / ...) จากเว็บ"""
    it = _wd_item(str(body.get("id", "")))
    ch = body.get("changes") or {}
    allowed = {"name", "enabled", "model", "mode", "max_texture", "eyes", "physics", "physics_strength",
               "smooth_head", "hide_parts", "glow_alpha", "hair_physics", "blink", "eye_look", "follow_armor",
               "skin_follow_items", "fit_body", "chest_bounce", "include_hidden", "keep_hidden", "chest_fit", "neck_follow", "hide_under_armor"}
    clean = {k: v for k, v in ch.items() if k in allowed}
    if "chest_fit" in clean and clean["chest_fit"] not in chestfit.FIT_MODES:
        raise ValueError("chest_fit ต้องเป็น auto / wrap / own / off")
    if "include_hidden" in clean and not isinstance(clean["include_hidden"], bool):
        raise ValueError("include_hidden ต้องเป็น true/false")
    if "keep_hidden" in clean and not isinstance(clean["keep_hidden"], (list, str)):
        raise ValueError("keep_hidden ต้องเป็นรายการชื่อกลุ่ม")
    if "chest_bounce" in clean and not isinstance(clean["chest_bounce"], (dict, bool)):
        raise ValueError("chest_bounce ต้องเป็น true/false หรือ { ... }")
    if "hide_parts" in clean and not isinstance(clean["hide_parts"], list):
        raise ValueError("hide_parts ต้องเป็นรายการ")
    if "mode" in clean and clean["mode"] not in ("auto", "full", "overlay"):
        raise ValueError("mode ต้องเป็น auto / full / overlay")
    if "smooth_head" in clean and not isinstance(clean["smooth_head"], dict):
        raise ValueError("smooth_head ต้องเป็น { ... }")
    if "name" in clean and not (isinstance(clean["name"], str) and 0 < len(clean["name"].strip()) <= 60):
        raise ValueError("ชื่อต้องยาว 1-60 ตัว")
    if "name" in clean:
        clean["name"] = clean["name"].strip()
    if "model" in clean and clean["model"] not in ("auto", "classic", "slim"):
        raise ValueError("model ต้องเป็น auto / classic / slim")
    if "physics" in clean and clean["physics"] not in ("auto", "off") and not isinstance(clean["physics"], list):
        raise ValueError("physics ต้องเป็น auto / off")
    with builder.BUILD_LOCK:
        wardrobe.save_settings(it, clean)
    log.info("บันทึกค่าตู้เสื้อผ้า %s: %s", it.id, ", ".join(clean))
    s = run_build("wardrobe")
    return {"summary": s}


def post_wd_detect(body):
    """บอทหาตา (เฉพาะสกิน)"""
    it = _wd_item(str(body.get("id", "")))
    if wardrobe.ctype(it.cat) != "skin":
        raise ValueError("บอทหาตาใช้ได้กับสกินเท่านั้น — ชุด/โมเดล ให้ลากกรอบตาเองบนรูป")
    import imaging
    if not imaging.OK:
        raise RuntimeError("ต้องมี OpenCV + numpy ในเครื่อง")
    arr = imaging.load(it.texture)
    regions = imaging.detect_eyes(arr)
    if not regions:
        raise ValueError("บอทหาตาไม่เจอ — ลากกรอบตาเองบนรูปหน้าได้เลย")
    return {"regions": regions}


def _cat_order(cat):
    keys = list(wardrobe.CATS)
    return keys.index(cat) if cat in keys else len(keys)


def post_wd_cats(body):
    """หมวดในตู้เสื้อผ้า: เพิ่ม / เปลี่ยนชื่อ / เปลี่ยนชนิด / เลื่อนลำดับ / ลบ  (body: {"action", "id", "label", "type", "dir"})"""
    md = models_dir(load_config())
    with builder.BUILD_LOCK:
        cats = wardrobe.edit_categories(md, str(body.get("action", "")), body)
    log.info("หมวดตู้เสื้อผ้า (%s): %s", body.get("action"), ", ".join(f"{c['label']}[{c['type']}]" for c in cats))
    return {"categories": cats, "summary": run_build("wd_cats")}


def upload_targets():
    t = ["hat", "chest", "pants", "boots", "weapon"] + [f"weapon/{w}" for w in
                                                       ("sword", "axe", "pickaxe", "bow", "crossbow", "trident",
                                                        "spear", "mace", "shield")]
    conf = load_config()
    md = models_dir(conf)
    if md.is_dir():                              # โฟลเดอร์อาวุธที่ผู้ใช้สร้างเอง เช่น weapon/dagger
        for top in md.iterdir():
            if top.is_dir() and TOP_FOLDERS.get(top.name.lower()) == "sword":
                for sub in top.iterdir():
                    if sub.is_dir() and not sub.name.startswith(("_", ".")):
                        key = f"{top.name}/{sub.name}"
                        if key.lower() not in [x.lower() for x in t]:
                            t.append(key)
    wardrobe.load_categories(md)                            # หมวดที่ตั้งเองในเว็บ
    t += [f"wardrobe/{c['folder']}" for c in wardrobe.CATS.values()]          # ตู้เสื้อผ้า
    t.append(chestfit.FOLDER)                     # 🍒 อก: ได้ทั้งตู้เสื้อผ้า (หมวด อก) และไอเทม "อก ..." (19 พ.ย. 2026)
    return t


def api_state(q):
    conf = load_config()
    res = builder.LAST["results"]
    return {
        "addon_name": conf["addon_name"], "namespace": conf["namespace"], "auto_build": conf["auto_build"],
        "models_folder": str(models_dir(conf)), "output_folder": str(output_dir(conf)),
        "summary": builder.LAST["summary"], "building": STATUS["building"],
        "last_change": STATUS["last_change"], "watch_error": STATUS["watch_error"],
        "items": [_light(r) for r in sorted(res.values(), key=lambda r: r["rel"].lower())],
        "wardrobe": [_wlight(r) for r in sorted(builder.LAST.get("wardrobe", {}).values(),
                                                key=lambda r: (_cat_order(r["cat"]), r["rel"].lower()))],
        "wardrobe_cats": {k: v["label"] for k, v in wardrobe.CATS.items()},
        "wardrobe_cat_list": [{"id": k, **v} for k, v in wardrobe.CATS.items()],
        "wardrobe_types": wardrobe.TYPE_LABELS,
        "upload_targets": upload_targets(), "minecraft_found": builder.find_com_mojang(conf) is not None,
        "install_dev_packs": conf["install_dev_packs"], "paths": {} if SANDBOX else PATHS,
        "public": SANDBOX,
        "project": (os.environ.get("ADDONWEB_ROOT") and Path(os.environ["ADDONWEB_ROOT"]).name) or "main",
        "preview_skin": (DATA / PREVIEW_SKIN).exists(),
        **({"models_folder": MODELS_DIRNAME, "output_folder": "output"} if SANDBOX else {}),   # ไม่บอกที่อยู่ในเครื่องเจ้าของ
    }


def api_projects():
    """รายชื่อตู้ทั้งหมด + ตู้ที่เปิดอยู่ (แต่ละตู้ = แอดออนแยก)"""
    if not _MULTI:
        return {"enabled": False, "active": "main", "list": []}
    d = projects.listing()
    return {"enabled": True, **d}


def post_projects(body):
    """สร้าง / เปลี่ยนชื่อ / ลบ / สลับตู้ — สลับ = บันทึกแล้วเริ่มโปรแกรมใหม่ (ตัวคุมเปิดให้เองใน 1-2 วินาที)"""
    if not _MULTI:
        raise ValueError("โหมดนี้ใช้หลายตู้ไม่ได้")
    act = body.get("action")
    if act == "create":
        pid = projects.create(body.get("name"))
        log.info("สร้างตู้ใหม่: %s", pid)
        if body.get("open"):
            act, body = "switch", {"id": pid}
        else:
            return {"ok": True, "id": pid, **api_projects()}
    if act == "rename":
        projects.rename(body.get("id"), body.get("name"))
        return {"ok": True, **api_projects()}
    if act == "delete":
        projects.delete(body.get("id"))
        log.info("ย้ายตู้ %s ไปถังขยะ (projects_trash)", body.get("id"))
        return {"ok": True, **api_projects()}
    if act == "switch":
        pid = body.get("id") or "main"
        projects.set_active(pid)
        log.info("สลับไปตู้: %s -> เริ่มโปรแกรมใหม่", pid)

        def bye():
            for _ in range(60):                    # กำลังสร้างแอดออนอยู่ -> รอให้เสร็จก่อน (ไฟล์ไม่ค้างครึ่ง ๆ)
                if not STATUS["building"]:
                    break
                time.sleep(0.5)
            os._exit(3)
        threading.Timer(0.4, bye).start()
        return {"ok": True, "restarting": True, "id": pid}
    raise ValueError("ไม่รู้จักคำสั่งนี้")


def api_web1(q):
    """📥 (เว็บ 2) รายการตู้ในเว็บ 1 ที่ดึงมาได้"""
    if not _MULTI:
        return {"ok": False, "list": [], "error": "โหมดนี้ใช้หลายตู้ไม่ได้"}
    import web1_import
    return web1_import.listing()


def post_web1_import(body):
    """📥 (เว็บ 2) ดึงตู้จากเว็บ 1 — ของเดิมในเว็บ 2 ย้ายไป backups/import_... ก่อน · ตู้ที่เปิดอยู่ = เริ่มโปรแกรมใหม่"""
    if not _MULTI:
        raise ValueError("โหมดนี้ใช้หลายตู้ไม่ได้")
    import web1_import
    for _ in range(60):                            # กำลังสร้างแอดออนอยู่ -> รอให้เสร็จก่อน
        if not STATUS["building"]:
            break
        time.sleep(0.5)
    r = web1_import.import_project(body.get("id"))
    log.info("ดึงตู้ %s จากเว็บ 1 (สำรองของเดิม: %s)", r["id"], r["backup"] or "-")
    active = projects.listing()["active"]
    if r["id"] == active:                          # ไฟล์ของตู้ที่เปิดอยู่เปลี่ยน -> เปิดโปรแกรมใหม่ (เหมือนสลับตู้)
        threading.Timer(0.4, lambda: os._exit(3)).start()
        r["restarting"] = True
    return {"ok": True, **r}


PATHS = {}


def refresh_paths():
    """[ทุกครั้งที่เปิดโปรแกรม] หาที่อยู่ของเว็บ/โมเดล/เกมใหม่ แล้วบันทึกใน log"""
    conf = load_config()
    info = gametest.paths_info(conf)
    PATHS.clear()
    PATHS.update({"program": str(ROOT), "models": str(models_dir(conf)), "output": str(output_dir(conf)),
                  "com_mojang": info["com_mojang"], "worlds": info["worlds"]})
    if SANDBOX:
        return
    log.info("ที่อยู่โปรแกรม: %s", ROOT)
    for p in info["com_mojang"]:
        log.info("พบโฟลเดอร์เกม: %s", p)
    if not info["found"]:
        log.warning("ไม่พบโฟลเดอร์ของ Minecraft — ปุ่มทดสอบในเกมจะใช้ไม่ได้ (ตั้งเองใน config.json ช่อง minecraft_folder)")


def _find_item(iid):
    conf = load_config()
    found, _ = items_mod.scan_items(models_dir(conf))
    for it in found:
        if it.id == iid:
            return it, [i.id for i in found]
    raise LookupError("ไม่พบไอเทมนี้ (ลองกด build ใหม่)")


def post_rename(body):
    """เปลี่ยนชื่อในเกม (name) และ/หรือ ID (ชื่อไฟล์)"""
    conf = load_config()
    item, ids = _find_item(str(body.get("id", "")))
    new_id = item.id
    with builder.BUILD_LOCK:
        if body.get("name") is not None:
            items_mod.set_display_name(item, body["name"])
        if body.get("new_id"):
            backup.snapshot(models_dir(conf), "before_rename", force=True, keep=conf["keep_backups"])
            new_id = items_mod.rename_item(item, body["new_id"], ids)
            old_icon = DATA / "icons" / f"{conf['namespace']}_{item.id}.png"
            if old_icon.exists():
                os.replace(old_icon, DATA / "icons" / f"{conf['namespace']}_{new_id}.png")
    s = run_build("rename")
    return {"summary": s, "id": new_id}


def post_inject_template(body):
    """เติมโครงผม+ตา (จากเทมเพลตแอดออน) ลงไฟล์โมเดลของชิ้นนี้ — สำรองไว้ก่อนเสมอ ย้อนกลับได้ที่แท็บ Backup"""
    import tplinject
    conf = load_config()
    kind, iid = str(body.get("kind", "item")), str(body.get("id", ""))
    if kind == "wardrobe":
        path = Path(_wd_item(iid).model or "")
        if not path.is_file():
            raise ValueError("ชุดนี้ไม่มีไฟล์โมเดล (สกิน .png เติมไม่ได้)")
    else:
        path = Path(_find_item(iid)[0].geo)
    with builder.BUILD_LOCK:
        backup.snapshot(models_dir(conf), "before_template", force=True, keep=conf["keep_backups"])
        added = tplinject.inject(path, "look" if body.get("part") == "look" else "hair")
    s = run_build("template") if added else None
    return {"added": added, "file": path.name, "summary": s}


def post_item_set(body):
    """ตั้งค่าจากเว็บ: หัวสมูท (หมวก) / ซ่อนส่วนของตัว (ของที่ใส่)"""
    item, _ = _find_item(str(body.get("id", "")))
    sh, hp, ga = body.get("smooth_head"), body.get("hide_parts"), body.get("glow_alpha")
    vals = dict(body.get("values") or {})
    for k in ("hair_physics", "blink", "eye_look"):  # ผมฟิสิกส์ / ตากระพริบ / ตามองตาม: ส่งมาเป็น { ... } ทับค่าเดิมบางช่อง
        if isinstance(body.get(k), dict):
            cur, _, _ = items_mod.load_item_config(item)
            vals[k] = {**cur[k], **body[k]}
    if vals:
        with builder.BUILD_LOCK:
            items_mod.set_values(item, vals)
        if sh is None and hp is None and ga is None:
            return {"summary": run_build("settings")}
    if ga is not None:
        with builder.BUILD_LOCK:
            items_mod.set_flag(item, "glow_alpha", bool(ga))
        if sh is None and hp is None:
            return {"summary": run_build("settings")}
    if sh is None and hp is None:
        raise ValueError("ไม่มีค่าที่จะบันทึก")
    if sh is not None and not isinstance(sh, dict):
        raise ValueError("smooth_head ต้องเป็น { ... }")
    if hp is not None and not isinstance(hp, list):
        raise ValueError("hide_parts ต้องเป็นรายการ")
    with builder.BUILD_LOCK:
        if sh is not None:
            items_mod.set_smooth_head(item, sh)
        if hp is not None:
            items_mod.set_hide_parts(item, hp)
    return {"summary": run_build("settings")}


# ─────────────────────────────────────────────────────────────
# 🍒 ช่องโมเดลอก (chestfit.py) — ใส่โมเดลอกที่เดียว ทุกไอเทม/ชุดในตู้/เกราะ/สกิน ฟิกตามอกเอง
# ─────────────────────────────────────────────────────────────
def _count_models(root):
    """จำนวนไฟล์โมเดลในตู้นั้น (ไอเทม + ตู้เสื้อผ้า ไม่นับช่องโมเดลอก) — บอกผู้ใช้ว่าตู้ไหนมีของ"""
    try:
        c = json.loads((Path(root) / "config.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        c = {}
    md = Path(c.get("models_folder") or MODELS_DIRNAME)
    md = md if md.is_absolute() else Path(root) / md
    if not md.is_dir():
        return 0
    n = 0
    for p in md.rglob("*"):
        low = p.name.lower()
        if p.is_file() and chestfit.FOLDER not in p.parts and (low.endswith(".bbmodel") or low.endswith(".geo.json")):
            n += 1
    return n


def api_chest(q):
    conf = load_config()
    md = models_dir(conf)
    last = builder.LAST.get("chest") or {}
    cfg, warns = chestfit.load_settings(md)
    files = [p.name for p in chestfit.model_files(md)]
    out = {"status": last.get("status", "none" if not files else "pending"), "file": last.get("file"),
           "files": files, "report": last.get("report") or [], "settings": cfg, "summary": last.get("summary"),
           "preview": last.get("preview"), "preview_tex": last.get("preview_tex"), "not_chest": last.get("not_chest") or [],
           "folder": chestfit.FOLDER, "project": {"name": conf["addon_name"], "id": "main"}, "projects": [],
           "chests": last.get("chests") or [], "default_file": last.get("default_file") or "",
           "max_chests": chestfit.MAX_CHESTS}
    want = str(q.get("file") or "")
    if want:                                         # 👁 ดูอกแบบนี้ (หลายแบบในช่องเดียว)
        pv = (last.get("previews") or {}).get(want)
        if not pv:
            raise LookupError("ไม่พบอกแบบนี้ (ลองกดสร้างแอดออนใหม่)")
        out.update(file=want, status=pv["status"], preview=pv["preview"], preview_tex=pv["preview_tex"],
                   report=pv["report"] or [])
    if _MULTI:                                       # ตู้อื่น ๆ + จำนวนโมเดล (ให้รู้ว่าชิ้นทดสอบอยู่ตู้ไหน)
        try:
            d = projects.listing()
            out["project"]["id"] = d["active"]
            out["projects"] = [{"id": p["id"], "name": p["name"], "models": _count_models(p["root"])} for p in d["list"]]
        except Exception:                            # noqa: BLE001 — แค่ข้อมูลประกอบ ห้ามทำให้หน้าเว็บพัง
            pass
    return out


PREVIEW_SKIN = "preview_skin.png"      # 🧍 สกินหุ่นในเว็บ (สกินที่ผู้ใช้ใส่ในเกม) — ใช้ดูอย่างเดียว ไม่ใส่ในแอดออน


def post_preview_skin(body):
    """🧍 สกินหุ่นสำหรับดูในเว็บ: อัปโหลดรูปสกินที่ใช้ในเกม (64-4096) -> หุ่น + อกในเว็บใช้ลายนี้ / ล้าง = กลับเป็นหุ่นสีพื้น
    (เก็บที่ data/ ของตู้นั้น · ล้างแล้วเก็บไฟล์เดิมเป็น preview_skin.old.png ไม่ลบทิ้ง)"""
    p = DATA / PREVIEW_SKIN
    data = str(body.get("data") or "")
    if not data:
        if p.exists():
            os.replace(p, DATA / "preview_skin.old.png")
        return {"ok": True, "has": False}
    raw = base64.b64decode(data.split(",", 1)[-1])
    raw, notes = skinfix.normalize(raw)              # ทุกขนาด (64x32 แบบเก่า / 100 / 300 / 5000 ...) -> สกินที่ใช้ได้
    size = png_size(raw)
    write_bytes(p, raw)
    log.info("ตั้งสกินหุ่นในเว็บ (%dpx)%s", size[0], (" — " + " · ".join(notes)) if notes else "")
    return {"ok": True, "has": True, "size": size[0], "notes": notes}


def post_chest_move(body):
    """ไฟล์ที่ใส่ผิดช่อง (เช่นโบว์/สร้อยในช่องโมเดลอก) -> ย้ายไปเป็นชิ้นปกติในโฟลเดอร์ที่เลือก — สำรองไว้ก่อน"""
    conf = load_config()
    md = models_dir(conf)
    folder = str(body.get("folder", "")).strip().replace("\\", "/").strip("/")
    parts = [p for p in folder.split("/") if p]
    if not parts or any(p in ("..", ".") for p in parts):
        raise ValueError("เลือกโฟลเดอร์ปลายทางก่อน (ช่อง \"ใส่ในโฟลเดอร์\" ใต้ เพิ่มโมเดลใหม่)")
    if parts[0].lower() == "wardrobe":
        wardrobe.load_categories(md)
        cat = wardrobe.cat_of_folder(parts[1]) if len(parts) >= 2 else None
        if not cat:
            raise ValueError("เลือกหมวดของตู้เสื้อผ้าให้ถูก")
        if wardrobe.ctype(cat) == "skin":
            raise ValueError("หมวดสกิน HD ใช้กับรูปสกิน — ของประดับเลือกหมวดอื่น")
    elif TOP_FOLDERS.get(parts[0].lower()) is None:
        raise ValueError("เลือกโฟลเดอร์ปลายทางไม่ถูกต้อง")
    dest = md.joinpath(*parts)
    if not _inside(md, dest):
        raise ValueError("โฟลเดอร์ไม่ถูกต้อง")
    with builder.BUILD_LOCK:
        files = chestfit.model_files(md)
        if not files:
            raise ValueError("ช่องโมเดลอกว่างอยู่")
        want = str(body.get("file") or "")
        src = next((p for p in files if p.name == want), None) if want else files[0]
        if src is None:
            raise LookupError(f"ไม่พบ {want} ในช่องโมเดลอก")
        target = dest / src.name
        if target.exists():
            raise ValueError(f"ในโฟลเดอร์ {folder} มีไฟล์ชื่อ {src.name} อยู่แล้ว — เปลี่ยนชื่อไฟล์ก่อน")
        name = backup.snapshot(md, "before_rename", force=True, keep=conf["keep_backups"])
        if not name:
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ย้าย (ไฟล์เดิมอยู่ครบ)")
        dest.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(target))
    log.info("ย้าย %s จากช่องโมเดลอกไป %s — สำรองไว้ที่ %s", src.name, folder, name)
    return {"summary": run_build("move"), "moved": f"{folder}/{src.name}", "backup": name}


def _not_skin_files(files):
    """ไฟล์โมเดล (.bbmodel / .json) ที่อัปโหลดมาซึ่ง "ไม่ใช่สกินทั้งตัว" -> [ชื่อไฟล์] (รูป .png = สกิน ไม่นับ)"""
    out = []
    for f in files:
        name = str(f.get("name") or f.get("path") or "").replace("\\", "/").split("/")[-1]
        low = name.lower()
        if not low.endswith((".bbmodel", ".json")) or low.endswith(".wardrobe.json"):
            continue
        try:
            j = json.loads(base64.b64decode(str(f.get("data", "")).split(",", 1)[-1]).decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):
            continue
        if low.endswith(".json") and "minecraft:geometry" not in j:
            continue
        if low.endswith(".bbmodel") and wardrobe.is_skin_model(j):
            continue
        out.append(name)
    return out


def _chest_like_upload(files, name):
    """ไฟล์ที่อัปโหลดชื่อนี้ หน้าตาเป็นโมเดลอกไหม (.bbmodel)"""
    import bbmodel
    for f in files:
        n = str(f.get("name") or f.get("path") or "").replace("\\", "/").split("/")[-1]
        if n != name or not n.lower().endswith(".bbmodel"):
            continue
        try:
            j = json.loads(base64.b64decode(str(f.get("data", "")).split(",", 1)[-1]).decode("utf-8-sig"))
            cv = bbmodel.convert(None, data=j)
            return chestfit.looks_like_chest(cv["bones"])
        except Exception:                                  # noqa: BLE001
            return False
    return False


def post_to_chest(body):
    """ไอเทม/ชุดในตู้ที่เป็นโมเดลอก -> ย้ายไปช่อง 🍒 (ได้ทั้งตู้เสื้อผ้า หมวด อก + ไอเทม "อก ...") — สำรองก่อนเสมอ"""
    conf = load_config()
    md = models_dir(conf)
    iid = str(body.get("id", ""))
    with builder.BUILD_LOCK:
        if body.get("kind") == "wardrobe":
            it = _wd_item(iid)
            if it.figura:
                raise ValueError("โฟลเดอร์ Figura ย้ายไม่ได้")
            paths = [p for p in (it.model, it.texture, it.settings, it.icon) if p]
            model = it.model
        else:
            it, _ = _find_item(iid)
            paths = items_mod.item_files(it)
            model = it.geo
        dest = chestfit.folder_of(md)
        have = chestfit.model_files(md)
        if len(have) >= chestfit.MAX_CHESTS:
            raise ValueError(f"ช่องโมเดลอกมีได้ {chestfit.MAX_CHESTS} แบบ — ลบแบบที่ไม่ใช้ก่อน")
        if (dest / Path(model).name).exists():
            raise ValueError(f"ในช่อง 🍒 มีไฟล์ชื่อ {Path(model).name} อยู่แล้ว — เปลี่ยนชื่อไฟล์ก่อน")
        name = backup.snapshot(md, "before_rename", force=True, keep=conf["keep_backups"])
        if not name:
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ย้าย (ไฟล์เดิมอยู่ครบ)")
        dest.mkdir(parents=True, exist_ok=True)
        for p in paths:
            p = Path(p)
            if p.is_file() and _inside(md, p):
                shutil.move(str(p), str(dest / p.name))
    log.info("ย้าย %s ไปช่องโมเดลอก — สำรองไว้ที่ %s", Path(model).name, name)
    return {"summary": run_build("move"), "file": Path(model).name, "backup": name}


def _wd_fallback_folder():
    """หมวดสำหรับของประดับที่ลากใส่หมวดสกินผิด: หมวดชนิด "ชุด" อันแรก > "อื่น ๆ" > หมวดไหนก็ได้ที่ไม่ใช่สกิน"""
    for t in ("body", "extra"):
        for c in wardrobe.CATS.values():
            if c["type"] == t:
                return c["folder"]
    return next((c["folder"] for c in wardrobe.CATS.values() if c["type"] != "skin"), None)


def post_wd_move(body):
    """ย้ายชุดในตู้ 1 ชิ้นไปหมวดอื่น (เช่นโบว์ที่ลากใส่หมวดสกิน HD) — ย้ายไฟล์ทั้งชุด สำรองก่อนเสมอ"""
    conf = load_config()
    md = models_dir(conf)
    wardrobe.load_categories(md)
    folder = str(body.get("folder", "")).strip().strip("/")
    cat = wardrobe.cat_of_folder(folder) if folder else None
    if not cat:
        raise ValueError("เลือกหมวดปลายทางให้ถูก")
    if wardrobe.ctype(cat) == "skin":
        raise ValueError("หมวดสกิน HD ใช้กับรูปสกินทั้งตัว — เลือกหมวดอื่น")
    with builder.BUILD_LOCK:
        it = _wd_item(str(body.get("id", "")))
        if it.cat == cat:
            raise ValueError("ชิ้นนี้อยู่หมวดนี้อยู่แล้ว")
        if it.figura:
            raise ValueError("โฟลเดอร์ Figura ย้ายหมวดในเว็บไม่ได้ — ย้ายโฟลเดอร์เองใน Explorer")
        dest = wardrobe.wardrobe_dir(md) / wardrobe.CATS[cat]["folder"]
        paths = [p for p in (it.model, it.texture, it.settings, it.icon) if p] + list(it.anims)
        clash = [p.name for p in paths if (dest / p.name).exists()]
        if clash:
            raise ValueError(f"หมวดปลายทางมีไฟล์ชื่อ {', '.join(clash)} อยู่แล้ว — เปลี่ยนชื่อไฟล์ก่อน")
        name = backup.snapshot(md, "before_rename", force=True, keep=conf["keep_backups"])
        if not name:
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ย้าย (ไฟล์เดิมอยู่ครบ)")
        dest.mkdir(parents=True, exist_ok=True)
        for p in paths:
            shutil.move(str(p), str(dest / p.name))
    log.info("ย้าย %s ไปหมวด %s — สำรองไว้ที่ %s", it.rel, wardrobe.CATS[cat]["label"], name)
    return {"summary": run_build("move"), "id": safe_name(f"{cat}_{it.stem}"), "cat_label": wardrobe.CATS[cat]["label"],
            "backup": name}


def post_chest_set(body):
    """ตั้งค่าช่องโมเดลอก (เปิด/ปิด, ตามเกราะ, ดัน accessories, ระยะเว้น ...) -> สร้างแอดออนใหม่"""
    vals = body.get("values")
    if not isinstance(vals, dict) or not vals:
        raise ValueError("ไม่มีค่าที่จะบันทึก")
    bad = [k for k in vals if k not in chestfit.DEFAULTS]
    if bad:
        raise ValueError("ตั้งค่านี้ไม่ได้: " + ", ".join(bad))
    conf = load_config()
    md = models_dir(conf)
    with builder.BUILD_LOCK:
        backup.snapshot(md, "settings", keep=conf["keep_backups"])
        cfg = chestfit.save_settings(md, vals)
    log.info("ตั้งค่าช่องโมเดลอก: %s", ", ".join(vals))
    return {"summary": run_build("settings"), "settings": cfg}


def post_chest_delete(body):
    """เอาโมเดลอกออกจากช่อง — สำรองไว้ก่อนเสมอ ย้อนกลับได้ที่แท็บ Backup (ไฟล์ตั้งค่า chest_model.json เก็บไว้)"""
    conf = load_config()
    md = models_dir(conf)
    with builder.BUILD_LOCK:
        paths = chestfit.model_files(md)
        if not paths:
            raise ValueError("ช่องโมเดลอกยังว่างอยู่")
        want = str(body.get("file") or "")
        if want:                                     # ลบเฉพาะอกแบบนี้ (มีหลายแบบได้)
            paths = [p for p in paths if p.name == want]
            if not paths:
                raise LookupError(f"ไม่พบ {want} ในช่องโมเดลอก")
        name = backup.snapshot(md, "before_delete", force=True, keep=conf["keep_backups"])
        if not name:
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ลบ (ไฟล์เดิมอยู่ครบ)")
        n = _delete_files(paths, md)
    log.info("เอาโมเดลอกออก (%d ไฟล์) — สำรองไว้ที่ %s", n, name)
    return {"summary": run_build("delete"), "deleted": n, "backup": name}


def _delete_files(paths, md):
    """ลบไฟล์ (ต้องอยู่ในโฟลเดอร์โมเดลเท่านั้น) + ลบโฟลเดอร์ว่างที่เหลือ"""
    n = 0
    for p in paths:
        p = Path(p)
        if not _inside(md, p) or p.resolve() == md.resolve():
            continue
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
            n += 1
        elif p.exists():
            p.unlink()
            n += 1
    return n


def post_delete(body):
    """ลบโมเดล 1 ชิ้น (ไอเทม หรือ ชุดในตู้เสื้อผ้า) — สำรองไว้ก่อนเสมอ ย้อนกลับได้ที่แท็บ Backup"""
    conf = load_config()
    md = models_dir(conf)
    iid = str(body.get("id", ""))
    with builder.BUILD_LOCK:
        if body.get("kind") == "wardrobe":
            it = _wd_item(iid)
            if it.figura:                                   # โฟลเดอร์ Figura = ลบทั้งโฟลเดอร์
                paths = [it.folder]
            else:
                paths = [p for p in (it.model, it.texture, it.settings, it.icon) if p] + list(it.anims)
        else:
            it, _ = _find_item(iid)
            paths = items_mod.item_files(it)
        name = backup.snapshot(md, "before_delete", force=True, keep=conf["keep_backups"])
        if not name:
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ลบ (ไฟล์เดิมอยู่ครบ)")
        n = _delete_files(paths, md)
        icon = DATA / "icons" / f"{conf['namespace']}_{iid}.png"
        if icon.exists():
            icon.unlink()
    log.info("ลบโมเดล %s (%d ไฟล์) — สำรองไว้ที่ %s", iid, n, name)
    return {"summary": run_build("delete"), "deleted": n, "backup": name}


def post_clear_models(body):
    """ล้างโมเดลทั้งหมด (โฟลเดอร์โมเดล ว่าง พร้อมใส่ชุดใหม่) — สำรองทั้งหมดไว้ก่อน ย้อนกลับได้"""
    conf = load_config()
    md = models_dir(conf)
    with builder.BUILD_LOCK:
        name = backup.snapshot(md, "before_clear", force=True, keep=conf["keep_backups"])
        if not name and md.is_dir() and any(p.is_file() for p in md.rglob("*")):
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ล้าง (ไฟล์เดิมอยู่ครบ)")
        cat_file = wardrobe.wardrobe_dir(md) / wardrobe.CAT_FILE        # หมวดที่ตั้งเองไม่หายตอนล้างโมเดล
        cat_text = cat_file.read_text("utf-8") if cat_file.is_file() else None
        n = _delete_files(list(md.iterdir()) if md.is_dir() else [], md)
        if cat_text:
            write_bytes(cat_file, cat_text.encode("utf-8"))
        wardrobe.load_categories(md)
        for f in ("hat", "chest", "pants", "boots", "weapon", "weapon/shield", chestfit.FOLDER,
                  *(f"wardrobe/{c['folder']}" for c in wardrobe.CATS.values())):
            (md / f).mkdir(parents=True, exist_ok=True)
        icons = DATA / "icons"
        if icons.is_dir():
            for p in icons.glob("*.png"):
                p.unlink()
    log.info("ล้างโมเดลทั้งหมดแล้ว (%d รายการ) — สำรองไว้ที่ %s", n, name)
    return {"summary": run_build("clear"), "backup": name}


def post_play(body):
    """ปุ่มทดสอบในเกม: build -> ปิดเกม -> ลบของเก่า -> สร้างโลกใหม่ -> เปิดเกม"""
    s = run_build("play")
    if not s["ok"]:
        raise RuntimeError("สร้างแอดออนไม่สำเร็จ — ดู Log: " + "; ".join(s["errors"][:3]))
    r = gametest.play(load_config(), close_game=bool(body.get("close_game", True)))
    r["summary"] = s
    return r


def api_game(q):
    return {"running": gametest.minecraft_running()}


def api_settings(q):
    s = settings.get_settings()
    if SANDBOX:                                    # ไม่บอกที่อยู่ในเครื่องเจ้าของ / โลกในเกมของเจ้าของ
        s.update({"resolved": {"program": "~", "models": "~/" + MODELS_DIRNAME, "output": "~/output"},
                  "detected_minecraft": [], "worlds": [], "minecraft_folder": ""})
    return s


def post_settings(body):
    """หน้าตั้งค่าแอดออน: ชื่อ / คำอธิบาย / ผู้สร้าง / namespace / path"""
    if SANDBOX:                                  # บัญชีบนเว็บสาธารณะ: เปลี่ยนโฟลเดอร์/ติดตั้งลงเกมไม่ได้
        body = {k: v for k, v in body.items()
                if k not in ("models_folder", "output_folder", "minecraft_folder", "copy_models", "install_dev_packs")}
    with builder.BUILD_LOCK:
        notes = settings.apply_settings(body)
    refresh_paths()
    s = run_build("settings")
    return {"summary": s, "notes": notes, "settings": api_settings({})}


def post_pick_folder(body):
    p = settings.pick_folder(body.get("title"), body.get("initial"))
    return {"path": p}


def post_pack_icon(body):
    if body.get("reset"):
        settings.reset_pack_icon()
    else:
        settings.save_pack_icon(body.get("png"), body.get("jpg"))
    s = run_build("pack_icon")
    return {"summary": s}


def post_wardrobe_icon(body):
    """ไอคอนของไอเทมตู้เสื้อผ้าในเกม"""
    if body.get("reset"):
        settings.reset_wardrobe_icon()
    else:
        settings.save_wardrobe_icon(body.get("png"))
    return {"summary": run_build("wardrobe_icon")}


# โครงโมเดลเปล่า: มีแต่ group ของตัวละคร ไม่มีชิ้น ไม่มีรูป (ใส่ชิ้นต่อใน Blockbench แล้วเซฟ)
# โครงของโมเดลเปล่า: ชื่อตรงกับตัวละคร Bedrock + จุดหมุนในพิกัด Blockbench (x กลับด้านกับ Bedrock: แขนขวา Bedrock -5 = Blockbench +5)
#   เดิมใช้ "Head/RightArm" + x ฝั่งผิด -> เว็บต้องเปลี่ยนชื่อ/สลับจุดหมุนให้ทุกครั้ง ผู้ใช้เห็นรายการ "แก้ให้แล้ว" ยาว ๆ แล้วงง (18 พ.ย. 2026)
BLANK_GROUPS = (("head", [0, 24, 0]), ("body", [0, 24, 0]), ("rightArm", [5, 22, 0]), ("leftArm", [-5, 22, 0]),
                ("rightLeg", [1.9, 12, 0]), ("leftLeg", [-1.9, 12, 0]))


def post_new_blank(body):
    """➕ สร้างโมเดลเปล่าในโฟลเดอร์ที่เลือก"""
    md = models_dir(load_config())
    parts = [p for p in str(body.get("folder", "")).replace("\\", "/").split("/") if p]
    is_wd = bool(parts) and parts[0].lower() == "wardrobe"
    if not parts or any(p in ("..", ".") for p in parts) or (TOP_FOLDERS.get(parts[0].lower()) is None and not is_wd):
        raise ValueError("เลือกโฟลเดอร์ปลายทางไม่ถูกต้อง")
    if is_wd:
        wardrobe.load_categories(md)
        wc = wardrobe.cat_of_folder(parts[1]) if len(parts) >= 2 else None
        if not wc:
            raise ValueError("เลือกหมวดของตู้เสื้อผ้าให้ถูก")
        if wardrobe.ctype(wc) == "skin":
            raise ValueError("หมวดสกิน HD ใช้รูป .png — โมเดลเปล่าเลือกหมวดอื่น")
    name = "".join(ch for ch in str(body.get("name", "")) if ch.isalnum() or ch in "-_ ").strip()[:40]
    if not name:
        raise ValueError("ตั้งชื่อโมเดลก่อน")
    target = md.joinpath(*parts) / f"{name}.bbmodel"
    if not _inside(md, target):
        raise ValueError("โฟลเดอร์ไม่ถูกต้อง")
    if target.exists():
        raise ValueError(f"มีโมเดลชื่อ {name} ในโฟลเดอร์นี้แล้ว")
    doc = {"meta": {"format_version": "4.10", "model_format": "bedrock", "box_uv": True}, "name": name,
           "model_identifier": "", "resolution": {"width": 64, "height": 64}, "elements": [], "textures": [],
           "outliner": [{"name": n, "origin": o, "uuid": str(uuid.uuid4()), "isOpen": True, "children": []}
                        for n, o in BLANK_GROUPS]}
    write_bytes(target, json.dumps(doc, ensure_ascii=False, indent=1).encode("utf-8"))
    log.info("สร้างโมเดลเปล่า: %s", target.relative_to(md))
    return {"summary": run_build("new_blank"), "saved": str(target.relative_to(md)).replace("\\", "/")}


def api_item(q):
    r = builder.LAST["results"].get(q.get("id", ""))
    if not r:
        raise LookupError("ไม่พบไอเทมนี้ (ลองกด build ใหม่)")
    out = _light(r)
    out["preview"] = r.get("preview")
    return out


_ABS_PATH = re.compile(r"[A-Za-z]:[\\/][^\s'\"<>|]*")


def hide_paths(text):
    """บัญชีบนเว็บสาธารณะ: ไม่ให้เห็นที่อยู่ไฟล์ในเครื่องเจ้าของ (log / ข้อความผิดพลาด)"""
    if not SANDBOX:
        return text
    return _ABS_PATH.sub("…", str(text).replace(str(ROOT), "~"))


def _scrub(obj):
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_scrub(v) for v in obj]
    if isinstance(obj, str) and (":\\" in obj or ":/" in obj[:3]):
        return hide_paths(obj)
    return obj


def api_log(q):
    n = int(q.get("n", 300))
    return {"lines": [hide_paths(x) for x in list(RECENT_LOG)[-n:]]}


def api_backups(q):
    return {"backups": backup.list_backups()}


def api_help(q):
    return {"effects": EFFECTS, "colors": NAME_COLORS[1:], "kinds": {k: v["label"] for k, v in KINDS.items()},
            "weapon_folders": sorted(set(WEAPON_FOLDERS.values())), "top_folders": TOP_FOLDERS}


def post_build(body):
    s = run_build("manual")
    return {"summary": s}


def post_backup(body):
    conf = load_config()
    out = output_dir(conf)
    name = backup.snapshot(models_dir(conf), "manual",
                           mcaddon=out / (builder.pack_folder_name(conf, "").strip() + ".mcaddon"),
                           force=True, keep=conf["keep_backups"])
    return {"name": name}


def post_restore(body):
    conf = load_config()
    name = str(body.get("name", ""))
    backup.restore(models_dir(conf), name, keep=conf["keep_backups"])
    s = run_build("restore")
    return {"summary": s}


def post_icon(body):
    conf = load_config()
    iid = str(body.get("id", ""))
    if iid not in builder.LAST["results"] and iid not in builder.LAST.get("wardrobe", {}):
        raise LookupError("ไม่พบไอเทมนี้")
    data = str(body.get("png", ""))
    if "," in data:
        data = data.split(",", 1)[1]
    raw = base64.b64decode(data)
    if not png_size(raw) or len(raw) > 2 * 1024 * 1024:
        raise ValueError("รูปไอคอนไม่ถูกต้อง")
    write_bytes(DATA / "icons" / f"{conf['namespace']}_{iid}.png", raw)
    log.info("บันทึกไอคอนใหม่ของ %s", iid)
    s = run_build("icon")
    return {"summary": s}


def _inside(base, path):
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def post_upload(body):
    """อัปโหลดไฟล์โมเดลจากหน้าเว็บ -> โฟลเดอร์ที่เลือก (ถ้าทับไฟล์เดิม จะสำรองก่อน)"""
    conf = load_config()
    md = models_dir(conf)
    folder = str(body.get("folder", "")).strip().replace("\\", "/").strip("/")
    parts = [p for p in folder.split("/") if p]
    is_wd = bool(parts) and parts[0].lower() == "wardrobe"
    if is_wd:
        wardrobe.load_categories(md)
    is_chest = bool(parts) and parts[0].lower() == chestfit.FOLDER          # 🍒 ช่องโมเดลอก
    if is_chest:
        parts = [chestfit.FOLDER]
    if is_wd:
        if len(parts) < 2 or not wardrobe.cat_of_folder(parts[1]):
            raise ValueError("เลือกหมวดของตู้เสื้อผ้าให้ถูก (" + ", ".join(f"wardrobe/{c['folder']}" for c in wardrobe.CATS.values()) + ")")
    redirected = None
    if is_wd and wardrobe.ctype(wardrobe.cat_of_folder(parts[1])) == "skin":
        # ผู้ใช้ 19 พ.ย. 2026: ลากโบว์ใส่หมวดสกิน HD -> "พัง" + จอ 3D ว่าง -> โมเดลที่ไม่ใช่สกินทั้งตัว ไปหมวดชุดตกแต่งให้เอง
        why = _not_skin_files(body.get("files") or [])
        chest_like = [n for n in why if _chest_like_upload(body.get("files") or [], n)]
        if why and chest_like and len(why) == len(chest_like):   # โมเดลอก -> ช่อง 🍒 (ตู้เสื้อผ้า หมวด อก + ไอเทมอก)
            redirected = {"from": "/".join(parts[:2]), "to": chestfit.FOLDER, "files": why,
                          "from_label": wardrobe.CATS[wardrobe.cat_of_folder(parts[1])]["label"],
                          "to_label": "🍒 อก (ตู้เสื้อผ้า หมวด อก + ไอเทมอก)"}
            parts, is_wd, is_chest = [chestfit.FOLDER], False, True
            why = []
        if why:
            to = _wd_fallback_folder()
            if to:
                redirected = {"from": "/".join(parts[:2]), "to": f"wardrobe/{to}", "files": why,
                              "from_label": wardrobe.CATS[wardrobe.cat_of_folder(parts[1])]["label"],
                              "to_label": wardrobe.CATS[wardrobe.cat_of_folder(to)]["label"]}
                parts = ["wardrobe", to] + parts[2:]
    if not parts or any(p in ("..", ".") for p in parts) or (TOP_FOLDERS.get(parts[0].lower()) is None and not is_wd
                                                             and not is_chest):
        raise ValueError("เลือกโฟลเดอร์ปลายทางไม่ถูกต้อง")
    sub = "" if is_chest else str(body.get("subfolder", "")).strip()
    if sub:
        sub = "".join(ch for ch in sub if ch.isalnum() or ch in "-_ ").strip()
        if sub:
            parts.append(sub)
    dest = md.joinpath(*parts)
    if not _inside(md, dest):
        raise ValueError("โฟลเดอร์ไม่ถูกต้อง")
    files = body.get("files") or []
    if not files:
        raise ValueError("ไม่มีไฟล์")
    if is_chest:
        files = [f for f in files if str(f.get("name") or f.get("path") or "").lower().endswith((".bbmodel", ".json"))]
        if len(files) != 1:
            raise ValueError("ช่องโมเดลอกใส่ได้ทีละ 1 ไฟล์ (.bbmodel หรือ .geo.json)")
        nm = str(files[0].get("name") or files[0].get("path") or "").replace("\\", "/").split("/")[-1]
        files = [{**files[0], "path": nm}]               # วางตรงในช่อง (ไม่สร้างโฟลเดอร์ย่อย)
    prepared = []
    exts = (".json", ".png", ".bbmodel", ".lua")
    for f in files:
        # ลากทั้งโฟลเดอร์มาได้ (เช่นโฟลเดอร์ Figura) -> "path" = ที่อยู่ย่อยในโฟลเดอร์นั้น
        rel = str(f.get("path") or f.get("name") or "").replace("\\", "/").strip("/")
        segs = [s.strip() for s in rel.split("/") if s.strip()]
        if not segs or len(segs) > 4 or any(s in ("..", ".") or any(c in s for c in '<>:"|?*') for s in segs):
            raise ValueError(f"ชื่อไฟล์ไม่ถูกต้อง ({rel})")
        name = segs[-1]
        low = name.lower()
        if not low.endswith(exts):
            raise ValueError(f"รับเฉพาะไฟล์ .json .png .bbmodel .lua ({name})")
        raw = base64.b64decode(str(f.get("data", "")).split(",", 1)[-1])
        if low.endswith(".png") and not png_size(raw):
            raise ValueError(f"{name} ไม่ใช่ PNG จริง")
        if low.endswith(".bbmodel"):
            try:
                json.loads(raw.decode("utf-8-sig"))
            except ValueError:
                raise ValueError(f"{name} ไม่ใช่ไฟล์ Blockbench ที่ถูกต้อง") from None
        target = dest.joinpath(*segs)
        if not _inside(md, target):
            raise ValueError("ที่อยู่ไฟล์ไม่ถูกต้อง")
        if low.endswith(".lua"):
            prepared.append((target, raw))
            continue
        if low.endswith(".json"):
            try:
                json.loads(raw.decode("utf-8-sig"))
            except ValueError:
                from common import strip_jsonc
                try:
                    json.loads(strip_jsonc(raw.decode("utf-8-sig", errors="replace")))
                except ValueError as e:
                    raise ValueError(f"{name} ไม่ใช่ JSON ที่ถูกต้อง: {e}") from None
        prepared.append((target, raw))
    old_chest = []                                   # ช่องโมเดลอกมีได้หลายแบบแล้ว (ในเกมเลือกที่ตู้เสื้อผ้า หมวด อก)
    if is_chest:
        have = chestfit.model_files(md)
        if prepared[0][0] not in have and len(have) >= chestfit.MAX_CHESTS:
            raise ValueError(f"ช่องโมเดลอกมีได้ {chestfit.MAX_CHESTS} แบบ — ลบแบบที่ไม่ใช้ก่อน (🗑 ในกล่อง 🍒)")
    if is_chest and prepared[0][0].suffix.lower() == ".json" and b"minecraft:geometry" not in prepared[0][1]:
        raise ValueError("ไฟล์ .json นี้ไม่ใช่โมเดล (ต้องเป็น Bedrock geometry ที่ Export จาก Blockbench)")
    if any(p.exists() for p, _ in prepared) or old_chest:
        backup.snapshot(md, "before_upload", force=True, keep=conf["keep_backups"])
    if old_chest:                                    # ช่องโมเดลอกมีได้ไฟล์เดียว -> เอาไฟล์เดิมออก (สำรองไว้แล้ว)
        _delete_files(old_chest, md)
        log.info("ช่องโมเดลอก: แทนที่ %s", ", ".join(p.name for p in old_chest))
    for p, raw in prepared:
        write_bytes(p, raw)
        log.info("อัปโหลด: %s", p.relative_to(md))
    s = run_build("upload")
    if redirected:
        log.info("อัปโหลด: %s ไม่ใช่สกินทั้งตัว -> วางใน %s แทน %s", ", ".join(redirected["files"]), redirected["to"],
                 redirected["from"])
    return {"summary": s, "saved": [str(p.relative_to(md)).replace("\\", "/") for p, _ in prepared],
            "redirected": redirected}


def _open_path(path):
    os.startfile(str(path))           # Windows: เปิดด้วยโปรแกรมปกติ / Explorer


def _vscode(paths):
    code = shutil.which("code")
    if not code:
        for c in (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "bin" / "code.cmd",
                  Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code" / "bin" / "code.cmd"):
            if c.exists():
                code = str(c)
                break
    if not code:
        raise RuntimeError("ไม่พบ VS Code — ติดตั้งจาก https://code.visualstudio.com/")
    subprocess.Popen([code] + [str(p) for p in paths], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def post_open(body):
    conf = load_config()
    what = body.get("target")
    if what == "models":
        p = models_dir(conf)
        p.mkdir(parents=True, exist_ok=True)
        _open_path(p)
    elif what == "output":
        p = output_dir(conf)
        p.mkdir(parents=True, exist_ok=True)
        _open_path(p)
    elif what == "backups":
        _open_path(ROOT / "backups")
    elif what == "vscode":
        _vscode([ROOT])
    elif what == "config":
        _vscode([ROOT, CONFIG_FILE])
    elif what == "item":
        r = builder.LAST["results"].get(str(body.get("id", "")))
        if not r:
            raise LookupError("ไม่พบไอเทมนี้")
        _vscode([ROOT, r["config"]])
    elif what == "item_folder":
        r = builder.LAST["results"].get(str(body.get("id", "")))
        if not r:
            raise LookupError("ไม่พบไอเทมนี้")
        _open_path(Path(r["config"]).parent)
    elif what == "wd_item":
        _vscode([ROOT, _wd_result(str(body.get("id", "")))["settings_path"]])
    elif what == "wd_folder":
        _open_path(_wd_result(str(body.get("id", "")))["folder"])
    else:
        raise ValueError("ไม่รู้จักคำสั่ง")
    return {"ok": True}


def post_import(body):
    s = builder.LAST["summary"]
    if not s or not s.get("mcaddon") or not Path(s["mcaddon"]).exists():
        raise RuntimeError("ยังไม่มีไฟล์ .mcaddon — กด build ก่อน")
    _open_path(s["mcaddon"])
    log.info("เปิดไฟล์ %s ให้ Minecraft นำเข้า", Path(s["mcaddon"]).name)
    return {"ok": True}


def post_install(body):
    return {"installed": builder.install_dev(load_config())}


def post_unlock(body):
    """🔓 แกะล็อก .mcaddon ที่ล็อกโค้ดไว้ (ใช้กุญแจใน data/lock_keys ของเครื่อง/บัญชีนี้) -> โฟลเดอร์ใหม่ใน output"""
    import codelock
    raw = base64.b64decode(str(body.get("data", "")).split(",", 1)[-1])
    if not raw or len(raw) > MAX_UPLOAD:
        raise ValueError("ไฟล์ว่างหรือใหญ่เกิน 40MB")
    name = os.path.splitext(os.path.basename(str(body.get("name") or "addon")))[0]
    out = output_dir(load_config())
    out.mkdir(parents=True, exist_ok=True)
    try:
        dest, zpath = codelock.unlock(raw, DATA / "lock_keys", out, name)
    except zipfile.BadZipFile:
        raise ValueError("ไฟล์นี้ไม่ใช่ .mcaddon / .zip") from None
    log.info("🔓 แกะล็อกแล้ว -> %s", dest.name)
    return {"folder": dest.name, "zip": zpath.name}


def mcaddon_file():
    """ไฟล์ .mcaddon ล่าสุด (ให้กดดาวน์โหลดจากเว็บ)"""
    s = builder.LAST["summary"]
    p = s and s.get("mcaddon") and Path(s["mcaddon"])
    if not p or not p.exists() or not _inside(output_dir(load_config()), p):
        raise LookupError("ยังไม่มีไฟล์ .mcaddon — กด ⟳ สร้างแอดออน ก่อน")
    return p


# คำสั่งที่แตะเครื่อง (เปิดเกม/โฟลเดอร์/VS Code/หน้าต่างเลือกโฟลเดอร์) — บัญชีบนเว็บสาธารณะใช้ไม่ได้
SANDBOX_BLOCKED = {"/api/play", "/api/import", "/api/install", "/api/open", "/api/pick_folder"}


GET_ROUTES = {"/api/state": api_state, "/api/item": api_item, "/api/log": api_log, "/api/backups": api_backups,
              "/api/help": api_help, "/api/ping": lambda q: {"app": "AddonWeb"}, "/api/game": api_game,
              "/api/settings": api_settings, "/api/wd_item": api_wd_item, "/api/chest": api_chest,
              "/api/web1": api_web1}
POST_ROUTES = {"/api/build": post_build, "/api/backup": post_backup, "/api/restore": post_restore,
               "/api/icon": post_icon, "/api/upload": post_upload, "/api/open": post_open,
               "/api/import": post_import, "/api/install": post_install, "/api/rename": post_rename,
               "/api/play": post_play, "/api/settings": post_settings, "/api/pick_folder": post_pick_folder,
               "/api/pack_icon": post_pack_icon, "/api/wd_save": post_wd_save, "/api/wd_detect": post_wd_detect,
               "/api/bg": lambda b: post_bg(b), "/api/item_set": post_item_set, "/api/delete": post_delete,
               "/api/inject_template": post_inject_template, "/api/unlock": post_unlock,
               "/api/clear_models": post_clear_models, "/api/wardrobe_icon": post_wardrobe_icon,
               "/api/new_blank": post_new_blank, "/api/wd_cats": post_wd_cats, "/api/projects": post_projects,
               "/api/chest_set": post_chest_set, "/api/chest_delete": post_chest_delete,
               "/api/chest_move": post_chest_move, "/api/preview_skin": post_preview_skin, "/api/wd_move": post_wd_move, "/api/to_chest": post_to_chest,
               "/api/web1_import": post_web1_import}
GET_ROUTES["/api/projects"] = lambda q: api_projects()
SANDBOX_BLOCKED.add("/api/projects")

def _glow_img(data, mode):
    """รูปตัวอย่างเรืองแสงในเว็บ (entity_emissive_alpha): fix = พิกเซลกึ่งใสกลายเป็นทึบ / map = เฉพาะส่วนที่เรืองแสง"""
    if mode not in ("fix", "map"):
        return data
    import imaging
    if not imaging.OK:
        return data
    a = imaging.load(data)
    if a is None:
        return data
    semi = (a[:, :, 3] > 0) & (a[:, :, 3] < 255)
    out = a.copy()
    if mode == "fix":
        out[:, :, 3][semi] = 255
    else:
        out[~semi, :3] = 0
        out[:, :, 3] = 255
    return imaging.png(out)


BG_TYPES = {".gif": "image/gif", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm"}


def _bg_file():
    for ext in BG_TYPES:
        p = DATA / f"background{ext}"
        if p.exists():
            return p
    return None


def post_bg(body):
    """พื้นหลังเว็บ: รูป .gif/.png/.jpg/.webp หรือคลิป .mp4/.webm (เก็บใน data/)"""
    old = _bg_file()
    if body.get("clear"):
        if old:
            old.unlink()
        return {"ok": True}
    name = str(body.get("name", "")).lower()
    ext = os.path.splitext(name)[1]
    if ext not in BG_TYPES:
        raise ValueError("พื้นหลังใช้ได้: .gif .png .jpg .webp .mp4 .webm")
    raw = base64.b64decode(str(body.get("data", "")).split(",", 1)[-1])
    if len(raw) > MAX_UPLOAD:
        raise ValueError("ไฟล์ใหญ่เกิน 40MB")
    if old:
        old.unlink()
    write_bytes(DATA / f"background{ext}", raw)
    log.info("ตั้งพื้นหลังเว็บใหม่ (%s, %d KB)", ext, len(raw) // 1024)
    return {"ok": True, "type": BG_TYPES[ext]}


class Handler(BaseHTTPRequestHandler):
    server_version = "AddonWeb"

    def log_message(self, fmt, *args):          # ไม่พิมพ์ทุก request (รก)
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, (dict, list)):
            if SANDBOX:                             # บัญชีบนเว็บสาธารณะ: ลบที่อยู่ไฟล์ในเครื่องเจ้าของออกจากทุกคำตอบ
                body = _scrub(body)
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _err(self, e, code=400):
        self._send(code, {"error": hide_paths(str(e))})

    def _gate_ok(self):
        """โปรแกรมของบัญชีบนเว็บสาธารณะ: รับคำขอเฉพาะจากด่านหน้า (มีรหัสลับ) — โปรแกรมอื่นในเครื่องยิงตรงไม่ได้"""
        if not SANDBOX:
            return True
        import hmac
        key = os.environ.get("ADDONWEB_WORKER_KEY", "")
        return bool(key) and hmac.compare_digest(self.headers.get("X-AddonWeb-Key", ""), key)

    def version_string(self):
        return "web"

    def do_GET(self):
        if not self._gate_ok():
            return self._err("forbidden", 403)
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        path = url.path
        try:
            if path in GET_ROUTES:
                return self._send(200, GET_ROUTES[path](q))
            if path in ("/api/download", "/api/unlocked"):   # ดาวน์โหลด .mcaddon / zip ที่แกะล็อกแล้ว
                if path == "/api/unlocked":
                    zn = q.get("name", "")
                    if not re.fullmatch(r"unlocked_[^/\\]+\.zip", zn):
                        raise LookupError("ไม่พบไฟล์")
                    p = output_dir(load_config()) / zn
                    if not p.is_file():
                        raise LookupError("ไม่พบไฟล์")
                else:
                    p = mcaddon_file()
                data = p.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                fn = urllib.parse.quote(p.name)
                self.send_header("Content-Disposition", f"attachment; filename=\"addon.mcaddon\"; filename*=UTF-8''{fn}")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                return None
            if path == "/api/texture":                 # รูป texture/ไอคอนของไอเทม (ให้เว็บวาด 3D)
                r = builder.LAST["results"].get(q.get("id", ""))
                key = "icon_path" if q.get("kind") == "icon" else "texture_path"
                p = r and r.get(key)
                built = r and key == "texture_path" and r.get("settings", {}).get("glow_alpha") and next(
                    (v for k, v in r.get("files", {}).items() if k.endswith(f"/models/{r['id']}.png")), None)
                if built:                                # เปิดเรืองแสง: ใช้รูปในแพ็ก (เติมรู/ล้างสีที่ใสหมดแล้ว)
                    return self._send(200, _glow_img(built, q.get("glow")), "image/png")
                if not p or not Path(p).exists():
                    # รูปที่ฝังอยู่ใน .bbmodel (ไม่มีไฟล์ .png แยก)
                    emb = r and key == "texture_path" and next(
                        (v for k, v in r.get("files", {}).items() if k.endswith(f"/models/{r['id']}.png")), None)
                    if emb:
                        return self._send(200, _glow_img(emb, q.get("glow")), "image/png")
                    return self._send(404, {"error": "ไม่มีรูป"})
                return self._send(200, _glow_img(Path(p).read_bytes(), q.get("glow")), "image/png")
            if path == "/api/wd_tex":                    # รูปของชุดในตู้ (หลังย่อ/ทำตาแล้ว)
                r = builder.LAST.get("wardrobe", {}).get(q.get("id", ""))
                if not r or not r.get("render"):
                    if r and r.get("texture_path") and Path(r["texture_path"]).exists():
                        return self._send(200, Path(r["texture_path"]).read_bytes(), "image/png")
                    return self._send(404, {"error": "ไม่มีรูป"})
                if q.get("kind") == "glow":                # ตาเรืองแสง: รูปตาอย่างเดียว (ขอบนุ่ม) ไว้โชว์ในเว็บ
                    data = r.get("glow_preview")
                    if not data:
                        return self._send(404, {"error": "ไม่มีรูป"})
                    return self._send(200, data, "image/png")
                suffix = {"blink": "_blink"}.get(q.get("kind"), "")
                data = r["files"].get(r["render"]["tex"] + suffix + ".png")
                if data is None:
                    return self._send(404, {"error": "ไม่มีรูป"})
                return self._send(200, _glow_img(data, q.get("glow")), "image/png")
            if path == "/api/wd_icon":
                r = builder.LAST.get("wardrobe", {}).get(q.get("id", ""))
                data = r and r.get("icon") and r["files"].get(r["icon"] + ".png")
                if not data:
                    return self._send(404, {"error": "ไม่มีรูป"})
                return self._send(200, data, "image/png")
            if path == "/api/bg":
                p = _bg_file()
                if not p:
                    return self._send(404, {"error": "ไม่มีพื้นหลัง"})
                return self._send(200, p.read_bytes(), BG_TYPES[p.suffix])
            if path == "/api/preview_skin_file":         # 🧍 สกินหุ่นในเว็บ
                p = DATA / PREVIEW_SKIN
                if not p.exists():
                    return self._send(404, {"error": "ยังไม่ได้ตั้งสกินหุ่น"})
                return self._send(200, p.read_bytes(), "image/png")
            if path == "/api/pack_icon_file":            # ไอคอนแอดออนตอนนี้
                return self._send(200, settings.current_pack_icon(), "image/png")
            if path == "/api/wardrobe_icon_file":        # ไอคอนไอเทมตู้เสื้อผ้าตอนนี้
                return self._send(200, settings.current_wardrobe_icon(), "image/png")
            if path == "/api/icon_file":
                conf = load_config()
                p = DATA / "icons" / f"{conf['namespace']}_{q.get('id', '')}.png"
                if ".." in q.get("id", "") or not p.exists():
                    return self._send(404, {"error": "ไม่มีรูป"})
                return self._send(200, p.read_bytes(), "image/png")
            # [3] ไฟล์หน้าเว็บ
            rel = "index.html" if path in ("/", "") else urllib.parse.unquote(path.lstrip("/"))
            f = (WEB / rel)
            if not _inside(WEB, f) or not f.is_file():
                return self._send(404, "not found", "text/plain; charset=utf-8")
            ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            return self._send(200, f.read_bytes(), ctype, cache="vendor" in rel)
        except LookupError as e:
            return self._err(e, 404)
        except Exception as e:
            log.exception("GET %s", path)
            return self._err(e, 500)

    def do_POST(self):
        if not self._gate_ok():
            return self._err("forbidden", 403)
        path = urllib.parse.urlparse(self.path).path
        if path not in POST_ROUTES:
            return self._err("not found", 404)
        if SANDBOX and path in SANDBOX_BLOCKED:
            return self._err("คำสั่งนี้ใช้ได้เฉพาะบนเครื่องของเจ้าของเว็บ — บนเว็บกด ⬇ ดาวน์โหลด .mcaddon แล้วเปิดไฟล์ในเครื่องตัวเอง", 403)
        # กันเว็บอื่นแอบสั่งงาน: ต้องมาจากหน้าเว็บของเราเท่านั้น
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin and urllib.parse.urlparse(origin).netloc != host:
            return self._err("forbidden", 403)
        if self.headers.get("X-AddonWeb") != "1":
            return self._err("forbidden", 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_UPLOAD * 1.4:
                return self._err("ไฟล์ใหญ่เกินไป (สูงสุด 40MB)", 413)
            body = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
            if not isinstance(body, dict):
                body = {}
            return self._send(200, POST_ROUTES[path](body))
        except (ValueError, LookupError, RuntimeError) as e:
            log.warning("%s: %s", path, e)
            return self._err(e, 400)
        except Exception as e:
            log.exception("POST %s", path)
            return self._err(e, 500)


# ─────────────────────────────────────────────────────────────
# [4] เริ่มโปรแกรม
# ─────────────────────────────────────────────────────────────
def _already_running(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1) as r:
            return json.loads(r.read().decode("utf-8")).get("app") == "AddonWeb"
    except Exception:
        return False


def _exit_with_parent():
    """โปรแกรมของบัญชีบนเว็บสาธารณะ: ด่านหน้า (public_server.py) ปิดไปแล้ว -> ปิดตัวเองด้วย (ไม่ค้างกินแรม)"""
    pid = int(os.environ.get("ADDONWEB_PARENT_PID") or 0)
    if not pid:
        return
    if os.name != "nt":                                     # Linux (เซิร์ฟเวอร์ Oracle): ด่านหน้าตาย -> พ่อแม่เปลี่ยนเป็นตัวอื่น
        while True:
            time.sleep(5)
            if os.getppid() != pid:
                os._exit(0)
    import ctypes
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x00100000, False, pid)            # SYNCHRONIZE
    if not h:
        os._exit(0)
    while True:
        if k32.WaitForSingleObject(h, 5000) == 0:           # ด่านหน้าจบการทำงานแล้ว
            os._exit(0)


def main():
    conf = load_config()
    port = conf["port"]
    if SANDBOX:
        # โปรแกรมของบัญชีหนึ่งบนเว็บสาธารณะ: พอร์ตที่ public_server.py ให้มา เปิดเฉพาะในเครื่อง (ด่านหน้าเป็นคนส่งต่อ)
        port = int(os.environ["ADDONWEB_PORT"])
        httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        httpd.daemon_threads = True
        log.info("===== AddonWeb (บัญชีบนเว็บสาธารณะ) เริ่มทำงาน: %s =====", ROOT.name)
        threading.Thread(target=_exit_with_parent, daemon=True, name="parent-watch").start()
        run_build("startup")
        maintenance.cleanup(conf, set(builder.LAST["results"]) | set(builder.LAST.get("wardrobe", {})))
        threading.Thread(target=watcher, daemon=True, name="watcher").start()
        try:
            httpd.serve_forever(poll_interval=0.5)
        finally:
            httpd.server_close()
        return
    if _already_running(port):
        print(f"AddonWeb เปิดอยู่แล้ว -> http://127.0.0.1:{port}")
        if "--no-browser" not in sys.argv:
            webbrowser.open(f"http://127.0.0.1:{port}")
        return
    httpd = None
    for p in range(port, port + 20):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    if httpd is None:
        log.error("หาพอร์ตว่างไม่ได้ (%d-%d)", conf["port"], conf["port"] + 19)
        sys.exit(1)
    httpd.daemon_threads = True
    log.info("===== AddonWeb เริ่มทำงาน =====")
    log.info("โฟลเดอร์โมเดล: %s", models_dir(conf))
    refresh_paths()
    run_build("startup")
    maintenance.cleanup(conf, set(builder.LAST["results"]) | set(builder.LAST.get("wardrobe", {})))
    threading.Thread(target=watcher, daemon=True, name="watcher").start()
    url = f"http://127.0.0.1:{port}"
    log.info("เปิดเว็บที่ %s  (ปิดหน้าต่างนี้ = ปิดโปรแกรม)", url)
    if conf["open_browser"] and "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        log.info("ปิดโปรแกรมแล้ว")


if __name__ == "__main__":
    main()

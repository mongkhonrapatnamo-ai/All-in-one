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
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True                    # ไม่สร้าง __pycache__ (ไฟล์ขยะ)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import backup                                     # noqa: E402
import bbsync                                     # noqa: E402  (V3) Blockbench รวมของที่โปรแกรมทำ + อัปเดตสองทาง
import builder                                    # noqa: E402
import bulkimport                                 # noqa: E402  (V3) นำเข้าทีละเยอะ
import library                                    # noqa: E402  (V3) 📚 คลัง + เปิดใน Blockbench
import transfer                                   # noqa: E402  (V3) ย้ายไอเทม <-> ตู้เสื้อผ้า
import gametest                                   # noqa: E402
import items as items_mod                         # noqa: E402
import maintenance                                # noqa: E402
import modes                                      # noqa: E402  (V3) โหมดตู้ Epic Fight = Auto Clothes V2
import settings                                   # noqa: E402
import wardrobe                                   # noqa: E402
from common import (APP, CONFIG_FILE, DATA, RECENT_LOG, ROOT, load_config, log, models_dir,  # noqa: E402
                    output_dir, png_size, write_bytes)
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
        s = builder.build(reason)
        try:                                     # (V3) .bbmodel ใหม่/ที่แก้ -> แยกไฟล์เข้าคลัง (พังก็ไม่กระทบแอดออน)
            library.sync_bbmodels(models_dir(load_config()))
        except Exception:
            log.exception("คลัง: แยกไฟล์ .bbmodel ไม่สำเร็จ")
        try:                                     # (V3) ไฟล์ Blockbench ของชุดที่เคยเปิด -> อัปเดตตามโปรแกรม (V3 -> Blockbench)
            n = bbsync.refresh(builder.LAST.get("wardrobe", {}))
            if n:
                log.info("อัปเดตไฟล์ Blockbench ของชุดในตู้ %d ไฟล์", n)
        except Exception:
            log.exception("อัปเดตไฟล์ Blockbench ไม่สำเร็จ")
        return s
    finally:
        STATUS["sig"] = _signature(load_config())     # รวมไฟล์ *.item.json ที่เพิ่งสร้าง -> ไม่ build ซ้ำ
        STATUS["building"] = False
        STATUS["last_change"] = time.time()


def _pull_blockbench():
    """(V3) ผู้ใช้แก้ไฟล์ Blockbench ของชุดในตู้แล้วเซฟ -> เอารูปกลับเข้าต้นฉบับ + สร้างแอดออนใหม่ทันที (Blockbench -> V3)"""
    if STATUS.get("building") or not any(library.edited(f.stem) for f in library.OPEN_DIR.glob(f"{bbsync.PREFIX}*.bbmodel")):
        return
    conf = load_config()
    md = models_dir(conf)
    with builder.BUILD_LOCK:
        items = {it.id: it for it in wardrobe.scan(md)[0]}
        msgs = bbsync.pull(items, builder.LAST.get("wardrobe", {}),
                           lambda reason: backup.snapshot(md, reason, force=True, keep=conf["keep_backups"]))
    if msgs:
        for m in msgs:
            log.info("Blockbench -> โปรแกรม: %s", m)
        STATUS["bb_sync"] = {"time": time.time(), "msgs": msgs}
        run_build("blockbench_sync")


def watcher():
    pending = None
    while True:
        try:
            conf = load_config()
            time.sleep(conf["watch_seconds"])
            try:
                _pull_blockbench()
            except Exception:
                log.exception("ดึงงานจาก Blockbench ไม่สำเร็จ")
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
               "smooth_head", "hide_parts", "glow_alpha", "hair_physics", "blink", "follow_armor", "owners"}
    clean = {k: v for k, v in ch.items() if k in allowed}
    if "hide_parts" in clean and not isinstance(clean["hide_parts"], list):
        raise ValueError("hide_parts ต้องเป็นรายการ")
    if "owners" in clean and not isinstance(clean["owners"], (list, str)):
        raise ValueError("owners ต้องเป็นรายการชื่อ Xbox")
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
    if it.cat != "skin":
        raise ValueError("บอทหาตาใช้ได้กับสกินเท่านั้น — ชุด/โมเดล ให้ลากกรอบตาเองบนรูป")
    import imaging
    if not imaging.OK:
        raise RuntimeError("ต้องมี OpenCV + numpy ในเครื่อง")
    arr = imaging.load(it.texture)
    regions = imaging.detect_eyes(arr)
    if not regions:
        raise ValueError("บอทหาตาไม่เจอ — ลากกรอบตาเองบนรูปหน้าได้เลย")
    return {"regions": regions}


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
    t += [f"wardrobe/{c}" for c in wardrobe.CATS]          # ตู้เสื้อผ้า
    return t


def api_state(q):
    conf = load_config()
    res = builder.LAST["results"]
    return {
        "addon_name": conf["addon_name"], "namespace": conf["namespace"], "auto_build": conf["auto_build"],
        "models_folder": str(models_dir(conf)), "output_folder": str(output_dir(conf)),
        "summary": builder.LAST["summary"], "building": STATUS["building"],
        "last_change": STATUS["last_change"], "watch_error": STATUS["watch_error"],
        "bb_sync": STATUS.get("bb_sync"),                # (V3) ล่าสุดที่ดึงงานจาก Blockbench มาใช้
        "items": [_light(r) for r in sorted(res.values(), key=lambda r: r["rel"].lower())],
        "wardrobe": [_wlight(r) for r in sorted(builder.LAST.get("wardrobe", {}).values(),
                                                key=lambda r: (list(wardrobe.CATS).index(r["cat"]), r["rel"].lower()))],
        "wardrobe_cats": {k: v["label"] for k, v in wardrobe.CATS.items()},
        "upload_targets": upload_targets(), "minecraft_found": builder.find_com_mojang(conf) is not None,
        "use_wardrobe": conf.get("use_wardrobe", True),
        "move_defaults": {"item_to_cat": transfer.ITEM_TO_CAT, "cat_to_target": transfer.CAT_TO_TARGET},
        "install_dev_packs": conf["install_dev_packs"], "paths": PATHS,
    }


PATHS = {}


def refresh_paths():
    """[ทุกครั้งที่เปิดโปรแกรม] หาที่อยู่ของเว็บ/โมเดล/เกมใหม่ แล้วบันทึกใน log"""
    conf = load_config()
    info = gametest.paths_info(conf)
    PATHS.clear()
    PATHS.update({"program": str(ROOT), "models": str(models_dir(conf)), "output": str(output_dir(conf)),
                  "com_mojang": info["com_mojang"], "worlds": info["worlds"]})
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
        added = tplinject.inject(path)
    s = run_build("template") if added else None
    return {"added": added, "file": path.name, "summary": s}


def post_item_set(body):
    """ตั้งค่าจากเว็บ: หัวสมูท (หมวก) / ซ่อนส่วนของตัว (ของที่ใส่)"""
    item, _ = _find_item(str(body.get("id", "")))
    sh, hp, ga = body.get("smooth_head"), body.get("hide_parts"), body.get("glow_alpha")
    vals = dict(body.get("values") or {})
    for k in ("hair_physics", "blink"):             # ผมฟิสิกส์ / ตากระพริบ: ส่งมาเป็น { ... } ทับค่าเดิมบางช่อง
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
    """ล้างโมเดลทั้งหมด (โฟลเดอร์ venom ว่าง พร้อมใส่ชุดใหม่) — สำรองทั้งหมดไว้ก่อน ย้อนกลับได้"""
    conf = load_config()
    md = models_dir(conf)
    with builder.BUILD_LOCK:
        name = backup.snapshot(md, "before_clear", force=True, keep=conf["keep_backups"])
        if not name and md.is_dir() and any(p.is_file() for p in md.rglob("*")):
            raise RuntimeError("สำรองไฟล์ไม่สำเร็จ — ยังไม่ล้าง (ไฟล์เดิมอยู่ครบ)")
        n = _delete_files(list(md.iterdir()) if md.is_dir() else [], md)
        for f in ("hat", "chest", "pants", "boots", "weapon", "weapon/shield",
                  *(f"wardrobe/{c}" for c in wardrobe.CATS)):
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
    return settings.get_settings()


def post_settings(body):
    """หน้าตั้งค่าแอดออน: ชื่อ / คำอธิบาย / ผู้สร้าง / namespace / path"""
    with builder.BUILD_LOCK:
        notes = settings.apply_settings(body)
    refresh_paths()
    s = run_build("settings")
    return {"summary": s, "notes": notes, "settings": settings.get_settings()}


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


def api_item(q):
    r = builder.LAST["results"].get(q.get("id", ""))
    if not r:
        raise LookupError("ไม่พบไอเทมนี้ (ลองกด build ใหม่)")
    out = _light(r)
    out["preview"] = r.get("preview")
    return out


def api_log(q):
    n = int(q.get("n", 300))
    return {"lines": list(RECENT_LOG)[-n:]}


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
    if is_wd and (len(parts) < 2 or parts[1].lower() not in wardrobe.CAT_ALIASES):
        raise ValueError("เลือกหมวดของตู้เสื้อผ้าให้ถูก (wardrobe/skin, head, body, back, extra)")
    if not parts or any(p in ("..", ".") for p in parts) or (TOP_FOLDERS.get(parts[0].lower()) is None and not is_wd):
        raise ValueError("เลือกโฟลเดอร์ปลายทางไม่ถูกต้อง")
    sub = str(body.get("subfolder", "")).strip()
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
    if any(p.exists() for p, _ in prepared):
        backup.snapshot(md, "before_upload", force=True, keep=conf["keep_backups"])
    for p, raw in prepared:
        write_bytes(p, raw)
        log.info("อัปโหลด: %s", p.relative_to(md))
    s = run_build("upload")
    return {"summary": s, "saved": [str(p.relative_to(md)).replace("\\", "/") for p, _ in prepared]}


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
    elif what == "v2":                                   # (V3) โฟลเดอร์ Auto Clothes V2
        _open_path(modes.v2_dir())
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


# ─────────────────────────────────────────────────────────────
# (V3) 📦 นำเข้าทีละเยอะ / 📚 คลัง / 🧊 เปิดใน Blockbench
# ─────────────────────────────────────────────────────────────
BIG_POST = {"/api/bulk_import", "/api/lib/import"}           # รับ zip ใหญ่ได้ (400MB)


def _b64_files(body):
    out = []
    for f in body.get("files") or []:
        rel = str(f.get("path") or f.get("name") or "")
        out.append((rel, base64.b64decode(str(f.get("data", "")).split(",", 1)[-1])))
    return out


def post_bulk_import(body):
    """zip / .mcaddon / หลายไฟล์ / ทั้งโฟลเดอร์ (path = โฟลเดอร์ในเครื่อง) -> แยกให้เอง (bulkimport.py)"""
    conf = load_config()
    files = bulkimport.from_folder(body["path"]) if body.get("path") else _b64_files(body)
    if not files:
        raise ValueError("ไม่มีไฟล์")
    plan = bulkimport.plan(files, str(body.get("target") or "hat"))
    if not (plan["addons"] or plan["players"] or plan["items"]):
        raise ValueError("ไม่พบโมเดล / แอดออน ที่นำเข้าได้ (รับ .json .bbmodel .png .zip .mcaddon .mcpack และโฟลเดอร์ที่มี .docx)")
    with builder.BUILD_LOCK:
        backup.snapshot(models_dir(conf), "before_bulk_import", force=True, keep=conf["keep_backups"])
        rep = bulkimport.apply(plan, conf)
    s = run_build("bulk_import")                       # สร้างไฟล์ตั้งค่าของชิ้นใหม่ก่อน
    with builder.BUILD_LOCK:
        rep["locked"] = bulkimport.lock_owners(rep, conf)  # ชุดจากโฟลเดอร์ผู้เล่น -> ล็อกชื่อ Xbox
    if rep["locked"]:
        s = run_build("bulk_import_owners")
    rep.pop("owner_dirs", None)
    return {"summary": s, "report": rep}


def api_lib(q):
    return library.list_entries()


def post_lib_import(body):
    """นำเข้าคลังตรง ๆ (ไม่ทำเป็นไอเทม): แอดออน / .bbmodel / โมเดล .json หลวม ๆ"""
    files = bulkimport.from_folder(body["path"]) if body.get("path") else _b64_files(body)
    files = library.expand(files)
    if not files:
        raise ValueError("ไม่มีไฟล์")
    plan = bulkimport.plan(files)
    out = {"addons": [], "bbmodel": []}
    for a in plan["addons"]:
        name, idx = library.import_addon(a["name"], a["files"])
        out["addons"].append({"name": name, "models": len(idx["entries"])})
    taken = {r for a in plan["addons"] for r, _ in a["files"]}
    loose = []
    for rel, data in files:
        if rel.lower().endswith(".bbmodel"):
            out["bbmodel"].append(library.import_bbmodel(Path(rel).name, data))
        elif rel.lower().endswith((".json", ".png", ".tga")) and not any(rel.endswith(x) for x in taken):
            loose.append((rel, data))
    if loose and not plan["addons"]:
        # ไฟล์หลวม ๆ (ไม่มี manifest) -> เก็บเป็น "แอดออน" ชื่อตามโฟลเดอร์ จัดเป็น models/ textures/ animations/
        def sub(rel, data):
            if rel.lower().endswith((".png", ".tga")):
                return "textures"
            return "animations" if '"animations"' in data[:4096].decode("utf-8", "ignore") else "models"
        name = loose[0][0].split("/")[0] if "/" in loose[0][0] else Path(loose[0][0]).stem
        files2 = [(f"{sub(r, d)}/{Path(r).name}", d) for r, d in loose]
        n, idx = library.import_addon(name, files2)
        out["addons"].append({"name": n, "models": len(idx["entries"])})
    if not (out["addons"] or out["bbmodel"]):
        raise ValueError("ไม่พบแอดออน / .bbmodel / โมเดล ที่เก็บเข้าคลังได้")
    return out


def post_lib_open(body):
    return library.open_entry(str(body.get("id", "")))


def post_lib_make_item(body):
    conf = load_config()
    dest_parent = bulkimport._target_dir(models_dir(conf), str(body.get("target") or "hat"))
    with builder.BUILD_LOCK:
        dest = library.make_item(str(body.get("id", "")), dest_parent)
    s = run_build("library")
    return {"summary": s, "folder": str(dest.relative_to(models_dir(conf))).replace("\\", "/")}


def post_lib_delete(body):
    return library.delete_entry(str(body.get("id", "")))


def post_lib_folder(body):
    eid = str(body.get("id", ""))
    p = library.LIB
    if eid.startswith("ad:"):
        p = library.AD_DIR / eid.split(":")[1]
    elif eid.startswith("bb:"):
        p = library.BB_DIR / eid[3:]
    if not _inside(library.LIB, p) or not p.exists():
        p = library.LIB
    p.mkdir(parents=True, exist_ok=True)
    _open_path(p)
    return {"ok": True}


def _bb_target(body):
    """ไอเทม / ชุดในตู้ -> (key, ไฟล์โมเดล, รูป, อนิเมชั่น, ชื่อ, โฟลเดอร์, stem)"""
    kind, iid = str(body.get("kind", "item")), str(body.get("id", ""))
    if kind == "wd":
        it = _wd_item(iid)
        if it.model is None:
            raise ValueError("ชุดนี้เป็นรูปสกินอย่างเดียว (ไม่มีโมเดล) — เปิดใน Blockbench ไม่ได้ เปิดรูปด้วยโปรแกรมวาดรูปแทน")
        stem = it.stem
        return f"wd__{iid}", it.model, it.texture, it.anims, it.stem, it.folder, stem
    it, _ = _find_item(iid)
    stem = it.config_path.name[: -len(".item.json")]
    return f"item__{iid}", it.geo, it.texture, it.anims, it.id, it.folder, stem


def post_bb_open(body):
    key, model, tex, anims, name, _, _ = _bb_target(body)
    if str(body.get("kind")) == "wd" and not body.get("source"):
        # (V3) ชุดในตู้: เปิดไฟล์ที่รวมของที่โปรแกรมทำให้ (ผมฟิสิกส์ ตากระพริบ ตาเรืองแสง) — ผู้ใช้ขอในคลิปสอน
        iid = str(body.get("id", ""))
        r = bbsync.open_wd(iid, builder.LAST.get("wardrobe", {}).get(iid))
        if r:
            r["edited"] = library.edited(key)
            return r
    r = library.open_model(key, model, tex, anims, name)
    r["edited"] = library.edited(key)
    return r


def post_bb_adopt(body):
    key, model, tex, anims, _, folder, stem = _bb_target(body)
    if Path(model).suffix.lower() == ".bbmodel":
        raise ValueError("ชิ้นนี้ใช้ไฟล์ .bbmodel อยู่แล้ว — แก้ใน Blockbench แล้วเซฟได้เลย")
    with builder.BUILD_LOCK:
        r = library.adopt(key, folder, stem, [model, tex, *anims])
    r["summary"] = run_build("blockbench")
    return r


def post_move_to_wardrobe(body):
    """(V3) ไอเทม -> ชุดในตู้เสื้อผ้า"""
    conf = load_config()
    md = models_dir(conf)
    item, _ = _find_item(str(body.get("id", "")))
    with builder.BUILD_LOCK:
        backup.snapshot(md, "before_move", force=True, keep=conf["keep_backups"])
        dest = transfer.item_to_wardrobe(md, item, str(body.get("cat") or "extra"))
    s = run_build("move_to_wardrobe")
    return {"summary": s, "folder": str(dest.relative_to(md)).replace("\\", "/")}


def post_move_to_item(body):
    """(V3) ชุดในตู้เสื้อผ้า -> ไอเทม (ชนิดตามช่องที่เลือก)"""
    conf = load_config()
    md = models_dir(conf)
    it = _wd_item(str(body.get("id", "")))
    target = str(body.get("target") or "hat")
    if target.lower().startswith("wardrobe"):
        raise ValueError("เลือกชนิดไอเทม (hat / chest / pants / boots / weapon/...) ไม่ใช่หมวดตู้เสื้อผ้า")
    with builder.BUILD_LOCK:
        backup.snapshot(md, "before_move", force=True, keep=conf["keep_backups"])
        dest = transfer.wardrobe_to_item(md, it, bulkimport._target_dir(md, target))
    s = run_build("move_to_item")
    return {"summary": s, "folder": str(dest.relative_to(md)).replace("\\", "/")}


def post_wd_bulk_fx(body):
    """(V3) เปิด/ปิด ตาเรืองแสง + ตากระพริบ + ผมฟิสิกส์ ให้ทุกชุดในหมวด (ค่าเริ่ม: หมวดหัว) ทีเดียว"""
    cats = set(body.get("cats") or ["head"])
    ch = {}
    if "glow" in body or "blink" in body:
        ch["eyes"] = {k: bool(body[k]) for k in ("glow", "blink") if k in body}
    if "hair" in body:
        ch["hair_physics"] = {"enabled": bool(body["hair"])}
    if not ch:
        raise ValueError("ไม่มีค่าที่จะตั้ง")
    n, broken = 0, []
    with builder.BUILD_LOCK:
        for it in wardrobe.scan(models_dir(load_config()))[0]:
            if it.cat in cats and (it.model is not None or "hair_physics" not in ch):   # สกิน (รูปอย่างเดียว) = ตั้งได้แค่ตา
                wardrobe.ensure_settings(it)
                try:
                    wardrobe.save_settings(it, ch)
                    n += 1
                except ValueError:                     # ไฟล์ตั้งค่าเขียนผิด (แก้ใน VS Code ค้างไว้) -> ข้าม ไม่เขียนทับ
                    broken.append(it.rel)
    s = run_build("wd_bulk_fx")
    wd = builder.LAST.get("wardrobe", {})
    no_eyes = [r["name"] for r in wd.values() if r.get("cat") in cats and any("ยังไม่ได้กำหนดตำแหน่งตา" in x["msg"] for x in r["report"])]
    return {"summary": s, "changed": n, "no_eyes": no_eyes, "broken": broken}


def api_bb_status(q):
    kind, iid = q.get("kind", "item"), q.get("id", "")
    return {"edited": library.edited(f"{'wd' if kind == 'wd' else 'item'}__{iid}"),
            "blockbench": str(library.blockbench_exe() or "")}


GET_ROUTES = {"/api/state": api_state, "/api/item": api_item, "/api/log": api_log, "/api/backups": api_backups,
              "/api/help": api_help, "/api/ping": lambda q: {"app": "AutoClothesV3"}, "/api/game": api_game,
              "/api/settings": api_settings, "/api/wd_item": api_wd_item, "/api/v2/status": modes.v2_status,
              "/api/lib": api_lib, "/api/bb_status": api_bb_status}
POST_ROUTES = {"/api/build": post_build, "/api/backup": post_backup, "/api/restore": post_restore,
               "/api/icon": post_icon, "/api/upload": post_upload, "/api/open": post_open,
               "/api/import": post_import, "/api/install": post_install, "/api/rename": post_rename,
               "/api/play": post_play, "/api/settings": post_settings, "/api/pick_folder": post_pick_folder,
               "/api/pack_icon": post_pack_icon, "/api/wd_save": post_wd_save, "/api/wd_detect": post_wd_detect,
               "/api/bg": lambda b: post_bg(b), "/api/item_set": post_item_set, "/api/delete": post_delete,
               "/api/inject_template": post_inject_template,
               "/api/clear_models": post_clear_models,
               "/api/v2/start": modes.v2_start, "/api/v2/stop": modes.v2_stop,
               "/api/bulk_import": post_bulk_import, "/api/lib/import": post_lib_import, "/api/lib/open": post_lib_open,
               "/api/lib/make_item": post_lib_make_item, "/api/lib/delete": post_lib_delete,
               "/api/lib/folder": post_lib_folder, "/api/bb_open": post_bb_open, "/api/bb_adopt": post_bb_adopt,
               "/api/move_to_wardrobe": post_move_to_wardrobe, "/api/move_to_item": post_move_to_item,
               "/api/wd_bulk_fx": post_wd_bulk_fx}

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
        self._send(code, {"error": str(e)})

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        path = url.path
        try:
            if path in GET_ROUTES:
                return self._send(200, GET_ROUTES[path](q))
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
            if path == "/api/pack_icon_file":            # ไอคอนแอดออนตอนนี้
                return self._send(200, settings.current_pack_icon(), "image/png")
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
        path = urllib.parse.urlparse(self.path).path
        if path not in POST_ROUTES:
            return self._err("not found", 404)
        # กันเว็บอื่นแอบสั่งงาน: ต้องมาจากหน้าเว็บของเราเท่านั้น
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin and urllib.parse.urlparse(origin).netloc != host:
            return self._err("forbidden", 403)
        if self.headers.get("X-AddonWeb") != "1":
            return self._err("forbidden", 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if path in BIG_POST and n > 400 * 1024 * 1024 * 1.4:
                return self._err("ไฟล์ใหญ่เกินไป (สูงสุด 400MB) — ใช้ 📂 เลือกโฟลเดอร์ในเครื่องแทน", 413)
            if path not in BIG_POST and n > MAX_UPLOAD * 1.4:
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
            return json.loads(r.read().decode("utf-8")).get("app") == "AutoClothesV3"
    except Exception:
        return False


def main():
    conf = load_config()
    port = conf["port"]
    if _already_running(port):
        print(f"Auto Clothes V3 เปิดอยู่แล้ว -> http://127.0.0.1:{port}")
        if "--no-browser" not in sys.argv:
            webbrowser.open(f"http://127.0.0.1:{port}")
        return
    httpd = None
    # คิวรอเชื่อมต่อ: ค่าเริ่มต้นของ Python = 5 -> ตอนหน้าเว็บโหลดไอคอนตู้เสื้อผ้าหลายสิบรูปพร้อมกัน
    #   Windows ปฏิเสธการเชื่อมต่อที่เกินคิว (ERR_CONNECTION_REFUSED) ถ้าโดน app.js หน้าเว็บพังทั้งหน้า (window.AW ไม่มี)
    ThreadingHTTPServer.request_queue_size = 128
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
    log.info("===== Auto Clothes V3 เริ่มทำงาน =====")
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
        modes.shutdown_own()
        httpd.server_close()
        log.info("ปิดโปรแกรมแล้ว")


if __name__ == "__main__":
    main()

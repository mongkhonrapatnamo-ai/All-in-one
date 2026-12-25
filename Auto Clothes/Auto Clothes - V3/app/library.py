r"""
library.py — (V3 28 ต.ค.) 📚 คลังไฟล์: โมเดล / texture / อนิเมชั่น ที่เชื่อมกัน + เปิดใน Blockbench
================================================================
  library\   (อยู่นอกโฟลเดอร์โมเดล — เขียนไฟล์ในนี้ไม่ทำให้ build ใหม่)
    bbmodel\<ชื่อ>\        .bbmodel ทุกไฟล์ที่เพิ่มเข้าโปรแกรม -> แยกเป็นไฟล์จริง (แก้ .bbmodel แล้วอัปเดตเอง)
        models\<ชื่อ>.geo.json   textures\<ชื่อ>.png   animations\<ชื่อ>.animation.json   source.json
        <ชื่อ>.bbmodel           (เฉพาะไฟล์ที่นำเข้าคลังตรง ๆ — ของไอเทม/ตู้เสื้อผ้า ต้นฉบับอยู่ในโฟลเดอร์โมเดล)
    addons\<ชื่อแอดออน>\    แอดออนที่นำเข้า แยกกันคนละโฟลเดอร์: pack\ = ไฟล์เดิมทุกไฟล์ / index.json = โมเดล -> รูป + อนิเมชั่น
                             (อ่านจาก entity / attachable ว่าโมเดลไหนใช้รูปไหน อนิเมชั่นไหน)
    _blockbench\            .bbmodel ที่สร้างไว้เปิดใน Blockbench (โมเดล + รูป + อนิเมชั่นที่เชื่อมกัน ในไฟล์เดียว)
                             แก้แล้วเซฟใน Blockbench = โปรแกรมไม่สร้างทับ / ไอเทม: กด "ใช้งานที่แก้" เพื่อเอาไปใช้แทนของเดิม
"""
import copy
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path

import bbexport
import bbmodel
from common import ROOT, load_config, load_jsonc, log, png_size, safe_name, write_bytes, write_json, write_text

LIB = ROOT / "library"
BB_DIR = LIB / "bbmodel"
AD_DIR = LIB / "addons"
OPEN_DIR = LIB / "_blockbench"
ARCHIVES = (".zip", ".mcaddon", ".mcpack")
MAX_UNZIP = 600 * 1024 * 1024
_lock = threading.RLock()


# ─────────────────────────────────────────────────────────────
# [0] เครื่องมือ
# ─────────────────────────────────────────────────────────────
def disk_name(text, fallback="item"):
    """ชื่อโฟลเดอร์บนดิสก์ (ไทยได้) — ตัดตัวอักษรที่ Windows ไม่รับ"""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", str(text or "")).strip(" .")
    return s[:80] or fallback


def uniq_dir(base, name):
    p, n = base / name, 2
    while p.exists():
        p, n = base / f"{name}_{n}", n + 1
    return p


def safe_rel(rel):
    """ที่อยู่ในไฟล์ zip / โฟลเดอร์ที่ลากมา ต้องไม่ออกนอกโฟลเดอร์ (กัน zip slip)"""
    rel = str(rel).replace("\\", "/").strip("/")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." or ":" in p for p in parts):
        return None
    return "/".join(parts)


def _inside(base, p):
    try:
        Path(p).resolve().relative_to(Path(base).resolve())
        return True
    except ValueError:
        return False


def _load(path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return default


def to_png(path):
    """รูป (.png / .tga / .jpg) -> png bytes หรือ None"""
    p = Path(path)
    try:
        raw = p.read_bytes()
    except OSError:
        return None
    if png_size(raw):
        return raw
    try:
        from PIL import Image
        with Image.open(io.BytesIO(raw)) as im:
            buf = io.BytesIO()
            im.convert("RGBA").save(buf, "PNG")
            return buf.getvalue()
    except Exception:
        return None


def expand(files, depth=0):
    """[(ที่อยู่, bytes)] -> แตก .zip / .mcaddon / .mcpack ข้างใน (ซ้อนได้ 3 ชั้น) — ไฟล์ข้างในขึ้นต้นด้วยชื่อ zip"""
    out, total = [], 0
    for rel, data in files:
        rel = safe_rel(rel)
        if rel is None:
            continue
        if rel.lower().endswith(ARCHIVES) and depth < 3:
            try:
                z = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile:
                out.append((rel, data))
                continue
            stem = rel.rsplit(".", 1)[0]
            inner = []
            with z:
                for info in z.infolist():
                    name = safe_rel(info.filename)
                    if info.is_dir() or name is None or name.startswith("__MACOSX/"):
                        continue
                    total += info.file_size
                    if total > MAX_UNZIP:
                        raise ValueError("ไฟล์ zip ใหญ่เกินไป (เกิน 600MB หลังแตกไฟล์)")
                    inner.append((f"{stem}/{name}", z.read(info)))
            out += expand(inner, depth + 1)
        else:
            out.append((rel, data))
    return out


# ─────────────────────────────────────────────────────────────
# [1] .bbmodel -> แยกไฟล์ (โมเดล / รูป / อนิเมชั่น)
# ─────────────────────────────────────────────────────────────
def _clean_bones(bones):
    """bones จาก bbmodel.convert -> แบบไฟล์ .geo.json ปกติ
    (ชิ้นกึ่งใสที่ตัวแปลงแยกไว้ "<bone>_aw_blend" รวมกลับเข้า bone แม่ / ทิ้งชิ้นที่ใช้สกินผู้เล่น — เป็นของภายในโปรแกรม)"""
    by = {b["name"]: b for b in bones}
    out = []
    for b in bones:
        par = by.get(b.get("parent"))
        if re.search(r"_aw_blend\d*$", b["name"]) and par is not None and not b.get("poly_mesh"):
            par.setdefault("cubes", []).extend(b.get("cubes") or [])
            continue
        out.append(b)
    for b in out:
        b.pop("skin_cubes", None)
        b.pop("skin_poly_mesh", None)
    return out


def split_bbmodel(src, dest):
    src, dest = Path(src), Path(dest)
    conv = bbmodel.convert(src)
    stem = dest.name
    gid = f"geometry.{safe_name(stem)}"
    bones = _clean_bones(copy.deepcopy(conv["bones"]))
    fmt = "1.16.0" if any("poly_mesh" in b or "binding" in b for b in bones) else "1.12.0"
    for sub in ("models", "textures", "animations"):          # ของที่แยกไว้รอบก่อน (สร้างจาก .bbmodel ทั้งหมด)
        shutil.rmtree(dest / sub, ignore_errors=True)
    write_json(dest / "models" / f"{stem}.geo.json", {"format_version": fmt, "minecraft:geometry": [{
        "description": {"identifier": gid, "texture_width": conv["texture_width"], "texture_height": conv["texture_height"],
                        "visible_bounds_width": 3, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": bones}]})
    if conv["texture"]:
        write_bytes(dest / "textures" / f"{stem}.png", conv["texture"])
    anims = {}
    for name, a in conv["animations"].items():
        key = name if name.startswith("animation.") else f"animation.{safe_name(stem)}.{safe_name(name, 'anim')}"
        anims[key] = a
    if anims:
        write_json(dest / "animations" / f"{stem}.animation.json", {"format_version": "1.8.0", "animations": anims})
    meta = {"source": str(src), "mtime": src.stat().st_mtime, "made": time.time(), "geometry": gid,
            "animations": sorted(anims), "texture": bool(conv["texture"]), "warnings": conv["warnings"] + conv["info"]}
    write_json(dest / "source.json", meta)
    return meta


def sync_bbmodels(models_dir):
    """.bbmodel ทุกไฟล์ในโฟลเดอร์โมเดล (ไอเทม + ตู้เสื้อผ้า) + ที่นำเข้าคลัง -> แยกไฟล์ (ทำเฉพาะไฟล์ใหม่/ที่ถูกแก้)"""
    done = []
    with _lock:
        md = Path(models_dir)
        srcs = []
        if md.is_dir():
            for p in sorted(md.rglob("*.bbmodel")):
                rel = p.relative_to(md)
                if not any(x.startswith(("_", ".")) for x in rel.parts[:-1]):
                    srcs.append((p, "_".join(rel.with_suffix("").parts)))
        if BB_DIR.is_dir():
            for d in sorted(BB_DIR.iterdir()):
                if d.is_dir() and not d.name.startswith("_"):
                    for p in d.glob("*.bbmodel"):
                        srcs.append((p, d.name))
        index = _load(BB_DIR / "_index.json", {})
        changed = False
        for p, want in srcs:
            key = str(p.resolve()).lower()
            folder = index.get(key)
            if not folder:
                folder = want if (BB_DIR / want / p.name).exists() else uniq_dir(BB_DIR, disk_name(want)).name
                index[key] = folder
                changed = True
            dest = BB_DIR / folder
            meta = _load(dest / "source.json", {})
            try:
                mt = p.stat().st_mtime
            except OSError:
                continue
            if meta.get("mtime") == mt and (dest / "models").is_dir():
                continue
            try:
                split_bbmodel(p, dest)
                done.append(folder)
            except Exception as e:                       # ไฟล์แปลก ๆ ห้ามทำให้ build พัง
                log.warning("คลัง: แยกไฟล์ %s ไม่ได้: %s", p.name, e)
                write_json(dest / "source.json", {"source": str(p), "mtime": mt, "made": time.time(), "error": str(e)})
        if changed:
            write_json(BB_DIR / "_index.json", index)
    if done:
        log.info("คลัง: แยกไฟล์ .bbmodel %d ไฟล์ -> library\\bbmodel (%s)", len(done), ", ".join(done[:5]))
    return done


def import_bbmodel(name, data):
    """.bbmodel ที่นำเข้าคลังตรง ๆ (ไม่ทำเป็นไอเทม)"""
    with _lock:
        stem = disk_name(Path(name).stem, "model")
        dest = uniq_dir(BB_DIR, stem)
        write_bytes(dest / f"{dest.name}.bbmodel", data)
        split_bbmodel(dest / f"{dest.name}.bbmodel", dest)
        return dest.name


# ─────────────────────────────────────────────────────────────
# [2] แอดออน -> คลัง (แยกกันคนละโฟลเดอร์) + สารบัญ โมเดล -> รูป / อนิเมชั่น
# ─────────────────────────────────────────────────────────────
def import_addon(name, files):
    """files = [(ที่อยู่ภายในแอดออน, bytes)] -> library/addons/<ชื่อ>/pack/ + index.json"""
    with _lock:
        dest = uniq_dir(AD_DIR, disk_name(name, "addon"))
        pack = dest / "pack"
        n = 0
        for rel, data in files:
            rel = safe_rel(rel)
            if rel is None:
                continue
            t = pack.joinpath(*rel.split("/"))
            if not _inside(pack, t):
                continue
            write_bytes(t, data)
            n += 1
        idx = index_addon(dest)
        log.info("คลัง: นำเข้าแอดออน %s (%d ไฟล์, โมเดล %d)", dest.name, n, len(idx["entries"]))
        return dest.name, idx


def _pack_roots(pack):
    rps = []
    mans = sorted(pack.rglob("manifest.json"))
    dirs = [m.parent for m in mans]
    for m in mans:
        if any(d != m.parent and d in m.parent.parents for d in dirs):
            continue                               # แพ็กที่ซ้อนอยู่ในแพ็กอื่น = เกมไม่โหลด (มักเป็นไฟล์ก๊อปซ้ำ)
        try:
            d = load_jsonc(m)
        except (ValueError, OSError):
            continue
        types = {str(x.get("type")) for x in (d.get("modules") or []) if isinstance(x, dict)}
        if "resources" in types:
            rps.append(m.parent)
    if not rps:                                    # ไม่มี manifest (ไฟล์หลวม ๆ) -> โฟลเดอร์ที่มี models/
        rps = sorted({p.parent for p in pack.rglob("models") if p.is_dir()}) or [pack]
    return rps


def _tex_file(rp, t):
    for ext in (".png", ".tga", ".jpg", ".jpeg"):
        f = rp / (t + ext)
        if f.is_file():
            return f
    return None


def _jsons(folder):
    return sorted(folder.rglob("*.json")) if folder.is_dir() else []


def index_addon(dest):
    pack = dest / "pack"
    rel = lambda p: p.relative_to(pack).as_posix()       # noqa: E731
    entries, anim_files = [], {}
    for rp in _pack_roots(pack):
        for f in _jsons(rp / "animations"):
            try:
                for aid in (load_jsonc(f).get("animations") or {}):
                    anim_files.setdefault(aid, rel(f))
            except (ValueError, OSError, AttributeError):
                continue
        geos = {}
        for f in _jsons(rp / "models") or ([f for f in _jsons(rp) if "/models/" not in f.as_posix()] if rp == pack else []):
            try:
                gs = bbexport.read_geometries(f)
            except (ValueError, OSError):
                continue
            for g in gs:
                cubes = sum(len(b.get("cubes") or []) for b in g["bones"] if isinstance(b, dict))
                geos.setdefault(g["id"], {"id": g["id"], "file": rel(f), "owners": [], "textures": [], "animations": [],
                                          "cubes": cubes, "bones": len(g["bones"])})
        for sub, key in (("entity", "minecraft:client_entity"), ("attachables", "minecraft:attachable")):
            for f in _jsons(rp / sub):
                try:
                    d = load_jsonc(f)[key]["description"]
                except (ValueError, OSError, KeyError, TypeError):
                    continue
                texs = [t for t in (d.get("textures") or {}).values() if isinstance(t, str)]
                tex_files = [rel(x) for x in (_tex_file(rp, t) for t in texs) if x]
                aids = [a for a in (d.get("animations") or {}).values() if isinstance(a, str) and a.startswith("animation.")]
                for gid in (d.get("geometry") or {}).values():
                    e = geos.get(gid)
                    if not e:
                        continue
                    owner = str(d.get("identifier") or f.stem)
                    if owner not in e["owners"]:
                        e["owners"].append(owner)
                    for t in tex_files:
                        if t not in e["textures"]:
                            e["textures"].append(t)
                    for a in aids:
                        if a in anim_files and a not in [x["id"] for x in e["animations"]]:
                            e["animations"].append({"id": a, "file": anim_files[a]})
        # โมเดลที่ไม่มี entity ไหนใช้: รูปที่ชื่อเหมือนไฟล์โมเดล / ชื่อท้ายของ geometry
        pngs = [p for p in (rp / "textures").rglob("*") if p.suffix.lower() in (".png", ".tga")] if (rp / "textures").is_dir() \
            else [p for p in rp.rglob("*.png")]
        for e in geos.values():
            if e["textures"]:
                continue
            stems = {re.sub(r"(\.geo)?\.json$", "", Path(e["file"]).name, flags=re.I).lower(), e["id"].split(".")[-1].lower()}
            e["textures"] = [rel(p) for p in pngs if p.stem.lower() in stems][:3]
            if not e["animations"]:
                e["animations"] = [{"id": a, "file": f} for a, f in anim_files.items()
                                   if any(s and s in a.lower() for s in stems)][:20]
        entries.extend(geos.values())
    idx = {"name": dest.name, "made": time.time(), "entries": entries,
           "counts": {"models": len(entries), "animations": len(anim_files),
                      "textures": sum(1 for p in pack.rglob("*") if p.suffix.lower() in (".png", ".tga"))}}
    write_json(dest / "index.json", idx)
    return idx


# ─────────────────────────────────────────────────────────────
# [3] รายการในคลัง (ให้เว็บ)
# ─────────────────────────────────────────────────────────────
def _files(d, sub):
    return sorted(p.name for p in (d / sub).iterdir()) if (d / sub).is_dir() else []


def list_entries():
    out = {"bbmodel": [], "addons": [], "folder": str(LIB)}
    if BB_DIR.is_dir():
        for d in sorted(BB_DIR.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            meta = _load(d / "source.json", {})
            src = Path(meta.get("source") or "")
            out["bbmodel"].append({
                "id": f"bb:{d.name}", "name": d.name, "source": str(src), "source_ok": src.is_file(),
                "in_library": _inside(BB_DIR, src) if str(src) else False, "error": meta.get("error"),
                "models": _files(d, "models"), "textures": _files(d, "textures"), "animations": meta.get("animations", []),
                "warnings": meta.get("warnings", [])[:5]})
    if AD_DIR.is_dir():
        for d in sorted(AD_DIR.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            idx = _load(d / "index.json", None) or index_addon(d)
            out["addons"].append({
                "id": f"ad:{d.name}", "name": d.name, "counts": idx.get("counts", {}),
                "entries": [{"id": f"ad:{d.name}:{i}", "geo": e["id"], "file": e["file"], "owners": e["owners"][:4],
                             "textures": [Path(t).name for t in e["textures"]], "animations": len(e["animations"]),
                             "cubes": e.get("cubes", 0)} for i, e in enumerate(idx.get("entries", []))]})
    return out


def _entry(eid):
    """id -> ("bb", โฟลเดอร์, meta) / ("ad", โฟลเดอร์แอดออน, entry)"""
    if eid.startswith("bb:"):
        d = BB_DIR / eid[3:]
        if not d.is_dir() or not _inside(BB_DIR, d):
            raise LookupError("ไม่พบในคลัง")
        return "bb", d, _load(d / "source.json", {})
    if eid.startswith("ad:"):
        _, name, i = (eid.split(":", 2) + [""])[:3]
        d = AD_DIR / name
        if not d.is_dir() or not _inside(AD_DIR, d):
            raise LookupError("ไม่พบแอดออนนี้ในคลัง")
        ents = _load(d / "index.json", {}).get("entries", [])
        if not i.isdigit() or int(i) >= len(ents):
            raise LookupError("ไม่พบโมเดลนี้ในคลัง")
        return "ad", d, ents[int(i)]
    raise LookupError("id ไม่ถูกต้อง")


def _addon_parts(d, e):
    """โมเดลในแอดออน -> (geo, [(ชื่อรูป, png)], {อนิเมชั่น})"""
    pack = d / "pack"
    geo = next((g for g in bbexport.read_geometries(pack / e["file"]) if g["id"] == e["id"]), None)
    if geo is None:
        raise LookupError(f"ไม่พบ {e['id']} ในไฟล์ {e['file']}")
    texs = [(Path(t).stem + ".png", to_png(pack / t)) for t in e["textures"]]
    anims = {}
    for a in e["animations"]:
        try:
            data = load_jsonc(pack / a["file"]).get("animations", {}).get(a["id"])
        except (ValueError, OSError):
            data = None
        if isinstance(data, dict):
            anims[a["id"]] = data
    return geo, [(n, b) for n, b in texs if b], anims


# ─────────────────────────────────────────────────────────────
# [4] เปิดใน Blockbench
# ─────────────────────────────────────────────────────────────
def blockbench_exe():
    conf = load_config()
    for c in (conf.get("blockbench_path"), Path(os.environ.get("ProgramFiles", "")) / "Blockbench" / "Blockbench.exe",
              Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Blockbench" / "Blockbench.exe",
              Path(os.environ.get("ProgramFiles(x86)", "")) / "Blockbench" / "Blockbench.exe"):
        if c and Path(c).is_file():
            return Path(c)
    return None


def launch(path):
    exe = blockbench_exe()
    if exe:
        subprocess.Popen([str(exe), str(path)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
    else:
        os.startfile(str(path))                     # ใช้โปรแกรมที่ตั้งไว้กับไฟล์ .bbmodel
    log.info("เปิดใน Blockbench: %s", path)


def edited(key):
    """ไฟล์ที่สร้างไว้เปิด ถูกแก้แล้วเซฟใน Blockbench ไหม"""
    out, meta = OPEN_DIR / f"{key}.bbmodel", _load(OPEN_DIR / f"{key}.json", {})
    return out.is_file() and bool(meta.get("mtime")) and out.stat().st_mtime > meta["mtime"] + 1


def make_open_file(key, geo, textures, anims, name):
    """สร้าง .bbmodel ไว้เปิด — ถ้าเคยแก้แล้วเซฟใน Blockbench (ไฟล์ใหม่กว่าตอนสร้าง) ไม่สร้างทับ"""
    out = OPEN_DIR / f"{key}.bbmodel"
    if edited(key):
        return out, ["ใช้ไฟล์ที่เคยแก้ใน Blockbench (ไม่สร้างทับ) — อยากเริ่มใหม่ ลบไฟล์นี้ใน library\\_blockbench"]
    model, warns = bbexport.make_bbmodel(geo, textures, anims, name)
    write_text(out, bbexport.dumps(model))
    write_json(OPEN_DIR / f"{key}.json", {"mtime": out.stat().st_mtime, "made": time.time()})
    return out, warns


def open_entry(eid):
    kind, d, info = _entry(eid)
    if kind == "bb":
        src = Path(info.get("source") or "")
        if src.is_file():
            launch(src)
            return {"opened": str(src), "notes": ["เปิดไฟล์ .bbmodel ต้นฉบับ (มีรูป + อนิเมชั่นในตัว) — แก้แล้วเซฟ = ไอเทม/คลังอัปเดตเอง"]}
        geo_f = next(iter(sorted((d / "models").glob("*.json"))), None)
        if not geo_f:
            raise LookupError("ไฟล์ต้นฉบับหายไป และไม่มีไฟล์ที่แยกไว้")
        geo = bbexport.read_geometries(geo_f)[0]
        texs = [(p.name, p.read_bytes()) for p in sorted((d / "textures").glob("*.png"))]
        anims = {}
        for f in sorted((d / "animations").glob("*.json")):
            anims.update(load_jsonc(f).get("animations", {}))
        out, warns = make_open_file(f"bb__{d.name}", geo, texs, anims, d.name)
    else:
        geo, texs, anims = _addon_parts(d, info)
        out, warns = make_open_file(f"{d.name}__{safe_name(info['id'])}", geo, texs, anims, info["id"].replace("geometry.", ""))
        if not texs:
            warns.append("ไม่พบรูปที่เชื่อมกับโมเดลนี้ — เปิดได้แต่ไม่มี texture")
    launch(out)
    return {"opened": str(out), "notes": warns}


def open_model(key, model, texture, anim_files, name):
    """ไอเทม / ชุดในตู้: .bbmodel = เปิดตรง ๆ / .json = รวมโมเดล + รูป + อนิเมชั่น เป็น .bbmodel แล้วเปิด"""
    model = Path(model)
    if model.suffix.lower() == ".bbmodel":
        launch(model)
        return {"opened": str(model), "notes": ["เปิดไฟล์ .bbmodel ของชิ้นนี้ — แก้แล้วเซฟ = โปรแกรมสร้างแอดออนใหม่ให้เอง"]}
    geo = bbexport.read_geometries(model)[0]
    texs = [(Path(texture).name, to_png(texture))] if texture else []
    anims = {}
    for f in anim_files or []:
        try:
            anims.update(load_jsonc(f).get("animations", {}))
        except (ValueError, OSError):
            continue
    out, warns = make_open_file(key, geo, [(n, b) for n, b in texs if b], anims, name)
    launch(out)
    return {"opened": str(out), "notes": warns + ["แก้แล้วเซฟใน Blockbench แล้วกด \"⬅ ใช้งานที่แก้ใน Blockbench\" เพื่อเอามาใช้กับชิ้นนี้"]}


def adopt(key, folder, stem, old_files):
    """เอา .bbmodel ที่แก้ใน Blockbench มาใช้แทนโมเดลเดิมของชิ้นนี้ — ไฟล์เดิมย้ายไป _ก่อนแก้ใน_Blockbench_<เวลา>"""
    src = OPEN_DIR / f"{key}.bbmodel"
    if not edited(key):
        raise ValueError("ยังไม่ได้แก้แล้วเซฟใน Blockbench (กด 🧊 เปิดใน Blockbench ก่อน แก้แล้วกด Save)")
    folder = Path(folder)
    old = folder / f"_ก่อนแก้ใน_Blockbench_{time.strftime('%Y%m%d_%H%M%S')}"
    old.mkdir(parents=True, exist_ok=True)
    for f in old_files:
        f = Path(f)
        if f.is_file():
            shutil.move(str(f), str(old / f.name))
    shutil.copy2(src, folder / f"{stem}.bbmodel")
    os.utime(OPEN_DIR / f"{key}.bbmodel")
    write_json(OPEN_DIR / f"{key}.json", {"mtime": (OPEN_DIR / f"{key}.bbmodel").stat().st_mtime, "made": time.time(),
                                          "adopted": str(folder / f"{stem}.bbmodel")})
    log.info("ใช้งานที่แก้ใน Blockbench: %s -> %s (ไฟล์เดิมอยู่ใน %s)", key, folder / f"{stem}.bbmodel", old.name)
    return {"model": str(folder / f"{stem}.bbmodel"), "old": str(old)}


# ─────────────────────────────────────────────────────────────
# [5] ของในคลัง -> ไอเทม / ชุดในตู้ (ก๊อปไปโฟลเดอร์โมเดล)
# ─────────────────────────────────────────────────────────────
def make_item(eid, dest_parent):
    """ก๊อปโมเดล + รูป + อนิเมชั่นที่เชื่อมกัน -> dest_parent/<ชื่อ>/ (คืนโฟลเดอร์ที่สร้าง)"""
    kind, d, info = _entry(eid)
    dest_parent = Path(dest_parent)
    if kind == "bb":
        src = Path(info.get("source") or "")
        name = disk_name(src.stem if src.is_file() else d.name)
        dest = uniq_dir(dest_parent, name)
        if src.is_file():
            write_bytes(dest / f"{name}.bbmodel", src.read_bytes())
        else:
            for sub in ("models", "textures", "animations"):
                for f in sorted((d / sub).glob("*")):
                    write_bytes(dest / f.name.replace(d.name, name, 1), f.read_bytes())
        return dest
    geo, texs, anims = _addon_parts(d, info)
    name = disk_name(re.sub(r"^geometry\.", "", info["id"]).split(".")[-1] or "model")
    dest = uniq_dir(dest_parent, name)
    fmt = "1.16.0" if any(isinstance(b, dict) and ("poly_mesh" in b or "binding" in b) for b in geo["bones"]) else "1.12.0"
    tw, th = geo["texture_width"], geo["texture_height"]
    write_json(dest / f"{name}.geo.json", {"format_version": fmt, "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{safe_name(name)}", "texture_width": tw, "texture_height": th,
                        "visible_bounds_width": geo["visible_bounds"][0], "visible_bounds_height": geo["visible_bounds"][1],
                        "visible_bounds_offset": [0, geo["visible_bounds"][2], 0]},
        "bones": geo["bones"]}]})
    if texs:
        write_bytes(dest / f"{name}.png", texs[0][1])
        for i, (tn, tb) in enumerate(texs[1:], 2):          # รูปอื่นของโมเดลเดียวกัน (สีอื่น) เก็บไว้ในโฟลเดอร์ย่อย
            write_bytes(dest / "_รูปอื่น" / tn, tb)
    if anims:
        write_json(dest / f"{name}.animation.json", {"format_version": "1.8.0", "animations": anims})
    return dest


def recycle(path):
    """ย้ายไฟล์/โฟลเดอร์ไปถังขยะของ Windows (กู้คืนได้)"""
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    p = str(Path(path).resolve())
    # FO_DELETE + FOF_ALLOWUNDO (ถังขยะ) | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    op = SHFILEOPSTRUCTW(None, 3, p + "\0", None, 0x40 | 0x10 | 0x4 | 0x400, False, None, None)
    r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if r != 0 or Path(p).exists():
        raise OSError(f"ย้ายไปถังขยะไม่ได้ (รหัส {r})")


def delete_entry(eid):
    """ลบออกจากคลัง -> ถังขยะ: แอดออนที่นำเข้า / .bbmodel ที่นำเข้าคลังตรง ๆ
    (.bbmodel ของไอเทม/ตู้เสื้อผ้า = ลบที่ตัวไอเทมแทน — ลบแค่ในคลังเดี๋ยวก็แยกไฟล์ใหม่เอง)"""
    if eid.startswith("ad:"):
        d = AD_DIR / eid.split(":")[1]
        base = AD_DIR
    elif eid.startswith("bb:"):
        d = BB_DIR / eid[3:]
        base = BB_DIR
        src = Path(_load(d / "source.json", {}).get("source") or "")
        if src.is_file() and not _inside(BB_DIR, src):
            raise ValueError("ชิ้นนี้เป็น .bbmodel ของไอเทม/ชุดในตู้ — ลบที่ตัวไอเทมแทน (ไฟล์ในคลังจะหายตาม)")
    else:
        raise LookupError("id ไม่ถูกต้อง")
    if not d.is_dir() or not _inside(base, d) or d == base:
        raise LookupError("ไม่พบในคลัง")
    with _lock:
        recycle(d)
        if base == BB_DIR:
            index = {k: v for k, v in _load(BB_DIR / "_index.json", {}).items() if v != d.name}
            write_json(BB_DIR / "_index.json", index)
    log.info("คลัง: ลบ %s (ย้ายไปถังขยะ)", d.name)
    return {"deleted": d.name}

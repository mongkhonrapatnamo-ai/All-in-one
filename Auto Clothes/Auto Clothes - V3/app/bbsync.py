r"""
bbsync.py — (V3 31 ต.ค.) ไฟล์ Blockbench ของชุดในตู้ "รวมของที่โปรแกรมทำให้" + อัปเดตสองทาง
================================================================
  ผู้ใช้ (คลิปสอน 30 ต.ค.):
    "เวลากดเปิดในบล็อกเบน ... ส่วนของตากระพริบ ตาเรืองแสง ผมฟิสิกส์ อย่าลืมเอามาด้วย"
    "ทำให้ระบบอัปเดตแบบเรียลไทม์ ถ้าเราแก้นี้แล้ว ไปแก้ในนั้นด้วย แบบอัตโนมัติทันที"
  [1] parts()      ผลสร้างล่าสุดของชุด -> โมเดลที่ซ่อมแล้ว (โซ่ผมฟิสิกส์ ปอยละโซ่) + รูปตาเรืองแสง (รูปหลัก)
                   + รูปหลับตา (รูปที่ 2) + อนิเมชั่นที่โปรแกรมทำ (ผมฟิสิกส์ molang / อนิเมชั่นของโมเดล)
  [2] open_wd()    สร้าง library\_blockbench\wd__<id>.bbmodel แล้วเปิด (ไฟล์ที่ผู้ใช้แก้ยังไม่ซิงก์ ไม่สร้างทับ)
  [3] refresh()    หลังสร้างแอดออนทุกครั้ง: ไฟล์ที่เคยเปิด + ยังไม่ได้แก้ -> อัปเดตตามโปรแกรม     (V3 -> Blockbench)
  [4] pull()       ผู้ใช้แก้แล้วเซฟใน Blockbench -> เอา "รูป" กลับเข้าต้นฉบับทันที (สำรองก่อนเสมอ)  (Blockbench -> V3)
                   รูปหลัก -> รูปของชุด (ขนาดต้องเท่ารูปต้นฉบับ) / รูปหลับตา -> <ชื่อโมเดล>.blink.png (ตู้ใช้แทน)
                   แก้โมเดล/อนิเมชั่นในไฟล์นี้ = บอกผู้ใช้ (ยังไม่ดึงกลับอัตโนมัติ — แก้ใน .bbmodel ต้นฉบับแทน)
"""
import base64
import hashlib
import json
import time
from pathlib import Path

import imaging
import library
from common import write_json, write_text

PREFIX = "wd__"


def _key(iid):
    return f"{PREFIX}{iid}"


def _norm(v):
    """ตัวเลขให้เหมือนกัน (Blockbench เซฟแล้ว 1 อาจกลายเป็น 1.0) — ไว้ทำลายนิ้วมือ"""
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 4)
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _norm(x) for k, x in sorted(v.items())}
    return str(v)


def signature(bb):
    """ลายนิ้วมือ "โมเดล + อนิเมชั่น" ของไฟล์ .bbmodel (ไม่สนรูป/uuid) — เปลี่ยน = ผู้ใช้แก้โมเดล/อนิเมชั่น"""
    els = []
    for e in bb.get("elements") or []:
        if not isinstance(e, dict):
            continue
        faces = {k: _norm((v or {}).get("uv")) for k, v in (e.get("faces") or {}).items()} if isinstance(e.get("faces"), dict) else None
        els.append(_norm([e.get("name"), e.get("type"), e.get("from"), e.get("to"), e.get("origin"),
                          e.get("rotation"), e.get("inflate"), faces, e.get("uv_offset")]))

    def walk(o):
        if isinstance(o, dict):
            return [str(o.get("name")), _norm(o.get("origin")), _norm(o.get("rotation")),
                    [walk(c) for c in o.get("children") or []]]
        return "el"
    groups = [walk(o) for o in bb.get("outliner") or []]
    anims = []
    for a in bb.get("animations") or []:
        if not isinstance(a, dict):
            continue
        ans = {}
        for k, an in (a.get("animators") or {}).items():
            if isinstance(an, dict):
                ans[str(an.get("name") or k)] = sorted(
                    json.dumps(_norm([kf.get("channel"), kf.get("time"), kf.get("data_points")]), sort_keys=True)
                    for kf in an.get("keyframes") or [] if isinstance(kf, dict))
        anims.append([str(a.get("name")), str(a.get("loop")), ans])
    blob = json.dumps([els, groups, anims], sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()


def _meta_path(key):
    return library.OPEN_DIR / f"{key}.json"


def _meta(key):
    try:
        return json.loads(_meta_path(key).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def parts(iid, r):
    """ผลสร้างของชุด -> (geo, [(ชื่อ, png bytes)], {anim_id: data}) หรือ None"""
    if not r or not r.get("render") or not r["render"].get("geo"):
        return None
    files = r.get("files") or {}
    geo_doc = next((v for k, v in files.items() if k.endswith(f"/wardrobe/{iid}.geo.json") and isinstance(v, dict)), None)
    if not geo_doc:
        return None
    g = (geo_doc.get("minecraft:geometry") or [{}])[0]
    desc = g.get("description") or {}
    geo = {"id": desc.get("identifier", iid), "bones": g.get("bones") or [],
           "texture_width": desc.get("texture_width", 64), "texture_height": desc.get("texture_height", 64)}
    base = r["render"]["tex"]
    texs = []
    if isinstance(files.get(base + ".png"), (bytes, bytearray)):
        texs.append((f"{iid}.png", bytes(files[base + ".png"])))
    if isinstance(files.get(base + "_blink.png"), (bytes, bytearray)):
        texs.append((f"{iid}_blink.png", bytes(files[base + "_blink.png"])))
    anims = {}
    for v in (r.get("anims") or {}).values():
        if isinstance(v, (list, tuple)) and len(v) >= 2 and isinstance(v[1], dict) and v[1].get("bones"):
            anims[str(v[0])] = v[1]
    return geo, texs, anims


def _write(iid, r, force=False):
    p = parts(iid, r)
    if not p:
        return None, ["ชุดนี้ยังไม่มีผลสร้าง (หรือเป็นสกินรูปเดียว) — เปิดไฟล์ต้นฉบับแทน"]
    key = _key(iid)
    if force or not library.edited(key):
        geo, texs, anims = p
        out, warns = library.make_open_file(key, geo, texs, anims, iid)
        try:                                              # จำลายนิ้วมือโมเดล/อนิเมชั่นตอนสร้าง
            m = _meta(key)
            m["sig"] = signature(json.loads(out.read_text(encoding="utf-8")))
            write_json(_meta_path(key), m)
        except (OSError, ValueError):
            pass
        return out, warns
    return library.OPEN_DIR / f"{key}.bbmodel", []


def open_wd(iid, r):
    out, warns = _write(iid, r)
    if out is None:
        return None
    library.launch(out)
    p = parts(iid, r)
    has_blink = p is not None and any(n.endswith("_blink.png") for n, _ in p[1])
    notes = ["ไฟล์นี้รวมของที่โปรแกรมทำให้: โซ่ผมฟิสิกส์ (ปอยละโซ่) + อนิเมชั่น (aw_hair ฯลฯ)"
             + (" + รูปหลับตา (รูปที่ 2)" if has_blink else "") + " + ตาเรืองแสง (รูปหลัก: ลดความทึบตรงตา)",
             "แก้รูป (ตาเรืองแสง/รูปหลับตา) แล้วกดเซฟใน Blockbench = โปรแกรมเอาไปใช้ให้ทันที (สำรองของเดิมไว้ก่อน)",
             "ตั้งค่าในเว็บเปลี่ยน -> ไฟล์นี้อัปเดตตามเอง (เปิดใหม่ใน Blockbench เพื่อดูของล่าสุด)"]
    return {"opened": str(out), "notes": warns + notes}


def refresh(results):
    """หลังสร้างแอดออน: ไฟล์ wd__*.bbmodel ที่เคยเปิด + ผู้ใช้ยังไม่ได้แก้ -> อัปเดต"""
    n = 0
    for f in sorted(library.OPEN_DIR.glob(f"{PREFIX}*.bbmodel")):
        iid = f.stem[len(PREFIX):]
        r = results.get(iid)
        if r and not library.edited(_key(iid)):
            out, _ = _write(iid, r)
            n += out is not None
    return n


def _data_url_bytes(s):
    if isinstance(s, str) and s.startswith("data:image") and "," in s:
        return base64.b64decode(s.split(",", 1)[1])
    return None


def _same_pixels(a_bytes, b_bytes):
    """รูปเหมือนกันไหม (ไม่สนสีของจุดที่ใสหมด — Blockbench เซฟแล้วสีตรงนั้นเปลี่ยนได้)"""
    a, b = imaging.load(a_bytes), imaging.load(b_bytes)
    if a is None or b is None or a.shape != b.shape:
        return False
    a, b = a.copy(), b.copy()
    a[a[:, :, 3] == 0] = 0
    b[b[:, :, 3] == 0] = 0
    return bool((a == b).all())


def _keep_bot_glow_separate(new, built, old):
    """จุดที่ "บอท" ลบตาให้ (ในรูปที่สร้าง) แต่ผู้ใช้ไม่ได้แตะใน Blockbench -> คืนความทึบเดิมของต้นฉบับ
    (ไม่งั้นตาที่บอทลบจะติดไปกับรูปต้นฉบับ กลายเป็น "ตาที่ลบเอง" แล้วแถบระดับเรืองแสงในเว็บใช้ไม่ได้)"""
    if built is None or old is None or not (new.shape == built.shape == old.shape):
        return new
    out = new.copy()
    bot = (built[:, :, 3] != old[:, :, 3])
    untouched = bot & (new[:, :, 3] == built[:, :, 3])
    out[untouched, 3] = old[untouched, 3]
    rgb_keep = untouched & (old[:, :, 3] > 0)
    out[rgb_keep, :3] = old[rgb_keep, :3]
    return out


def _mark_synced(key):
    """ดึงงานกลับแล้ว: ไฟล์นี้ไม่นับว่า "แก้ค้าง" (หลังสร้างแอดออน อัปเดตตามโปรแกรมได้อีก)"""
    out = library.OPEN_DIR / f"{key}.bbmodel"
    m = _meta(key)
    m.update({"mtime": out.stat().st_mtime, "made": time.time(), "synced": True})
    write_json(_meta_path(key), m)


def _mark_pulled(key):
    """ดึงรูปแล้ว แต่ผู้ใช้แก้โมเดล/อนิเมชั่นด้วย -> ยังนับว่าแก้ค้าง (ไม่สร้างทับ) แต่ไม่ดึงรูปซ้ำทุกรอบ"""
    out = library.OPEN_DIR / f"{key}.bbmodel"
    m = _meta(key)
    m["pulled"] = out.stat().st_mtime
    write_json(_meta_path(key), m)


def pull(items, results, snapshot):
    """ไฟล์ wd__*.bbmodel ที่ผู้ใช้แก้แล้วเซฟใน Blockbench -> เอารูปกลับเข้าต้นฉบับ
    items = {id: WardrobeItem}, results = ผลสร้างล่าสุด, snapshot(reason) = สำรองโฟลเดอร์โมเดลก่อนแก้
    -> [ข้อความ] (ว่าง = ไม่มีอะไรเปลี่ยน)"""
    msgs = []
    for f in sorted(library.OPEN_DIR.glob(f"{PREFIX}*.bbmodel")):
        key = f.stem
        iid = key[len(PREFIX):]
        if not library.edited(key):
            continue
        meta = _meta(key)
        if meta.get("pulled") and f.stat().st_mtime <= float(meta["pulled"]) + 0.5:
            continue                                      # ดึงรอบนี้ไปแล้ว (ยังแก้โมเดลค้างอยู่)
        it, r = items.get(iid), results.get(iid)
        if it is None or not r or not r.get("render"):
            _mark_synced(key)
            continue
        try:
            bb = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue                                      # กำลังเซฟอยู่ / ไฟล์ไม่ครบ -> รอบหน้า
        texs = [t for t in bb.get("textures") or [] if isinstance(t, dict)]
        files, base = r.get("files") or {}, r["render"]["tex"]
        main = next((t for t in texs if not str(t.get("name", "")).endswith("_blink.png")), None)
        blink = next((t for t in texs if str(t.get("name", "")).endswith("_blink.png")), None)
        changed = []
        snap_done = False

        def snap():
            nonlocal snap_done
            if not snap_done:
                snapshot("before_blockbench_sync")
                snap_done = True

        # รูปหลัก (ตาเรืองแสงที่ลบเอง / ลายที่แก้)
        new_main = _data_url_bytes(main.get("source")) if main else None
        if new_main and isinstance(files.get(base + ".png"), (bytes, bytearray)) and not _same_pixels(new_main, files[base + ".png"]):
            note = _put_main(it, new_main, snap, files[base + ".png"])
            changed.append(note)
        # รูปหลับตา
        new_blink = _data_url_bytes(blink.get("source")) if blink else None
        if new_blink and not (isinstance(files.get(base + "_blink.png"), (bytes, bytearray))
                              and _same_pixels(new_blink, files[base + "_blink.png"])):
            src = it.model if it.model is not None else it.texture
            dest = src.with_name(it.stem + ".blink.png")
            snap()
            dest.write_bytes(new_blink)
            changed.append(f"รูปหลับตา -> {dest.name}")
        model_edit = bool(meta.get("sig")) and signature(bb) != meta["sig"]
        if model_edit:
            # แก้โมเดล/อนิเมชั่นด้วย: ไม่สร้างทับไฟล์นี้ (กันงานหาย) — รูปดึงไปแล้ว
            changed.append("แก้โมเดล/อนิเมชั่นในไฟล์นี้ด้วย: โปรแกรมจะไม่สร้างทับไฟล์นี้ "
                           "(ชุดที่ใช้ .json กดปุ่ม ⬅ ใช้งานที่แก้ใน Blockbench / ชุด .bbmodel แก้ในไฟล์ต้นฉบับ)")
            _mark_pulled(key)
        else:
            _mark_synced(key)
        if changed:
            msgs.append(f"{it.rel}: " + " / ".join(changed))
    return msgs


def _put_main(it, png_bytes, snap, built_bytes=None):
    """รูปหลักที่แก้ใน Blockbench -> รูปต้นฉบับของชุด (ฝังใน .bbmodel หรือไฟล์ .png) — ขนาดต้องเท่าของเดิม"""
    new = imaging.load(png_bytes)
    if new is None:
        return "รูปหลักอ่านไม่ได้ — ข้าม"
    built = imaging.load(built_bytes) if built_bytes else None
    if it.texture is not None and Path(it.texture).is_file():
        old = imaging.load(Path(it.texture).read_bytes())
        if old is None or old.shape[:2] != new.shape[:2]:
            return (f"รูปหลักขนาด {new.shape[1]}x{new.shape[0]} ไม่เท่ารูปต้นฉบับ"
                    f" {'?' if old is None else f'{old.shape[1]}x{old.shape[0]}'} (โปรแกรมย่อรูปไว้) — ไม่เขียนทับ")
        snap()
        Path(it.texture).write_bytes(imaging.png(_keep_bot_glow_separate(new, built, old)))
        return f"รูปหลัก -> {Path(it.texture).name}"
    if it.model is not None and it.model.suffix.lower() == ".bbmodel":
        try:
            src = json.loads(it.model.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "อ่าน .bbmodel ต้นฉบับไม่ได้ — ข้าม"
        tl = [t for t in src.get("textures") or [] if isinstance(t, dict) and _data_url_bytes(t.get("source"))]
        if not tl:
            return "ต้นฉบับไม่มีรูปฝังอยู่ — ข้าม"
        old = imaging.load(_data_url_bytes(tl[0]["source"]))
        if old is None or old.shape[:2] != new.shape[:2]:
            return "รูปหลักขนาดไม่เท่ารูปที่ฝังในต้นฉบับ (โปรแกรมย่อรูปไว้) — ไม่เขียนทับ"
        snap()
        fixed = imaging.png(_keep_bot_glow_separate(new, built, old))
        tl[0]["source"] = "data:image/png;base64," + base64.b64encode(fixed).decode("ascii")
        write_text(it.model, json.dumps(src, ensure_ascii=False))
        return f"รูปหลัก -> ฝังใน {it.model.name}"
    return "ไม่รู้ว่าจะเก็บรูปหลักไว้ที่ไหน — ข้าม"
